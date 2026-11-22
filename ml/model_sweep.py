"""Sweep model size against decision cost and net throughput.

The selector pays a fixed cost per query (feature extraction + inference). At
~1-3 ms per search that cost dominates, so the smallest model that keeps the
policy quality is often the best choice. This script, for each candidate:

  1. runs 5-fold CV and keeps out-of-fold predictions,
  2. fits on all data and exports ONNX,
  3. measures single-row and batched inference latency,
  4. recomputes total-time speedup with that latency charged per query.

Usage:
    python ml/model_sweep.py --features data/processed/ha_noi_big_features.csv \
        --out docs/results/sweep_ha_noi_big.json
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ALGOS = ("dijkstra", "astar", "bidir")
FEATURE_EXTRACTION_US = 3.0


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--features", required=True)
    p.add_argument("--folds", type=int, default=5)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--hybrid-km", type=float, default=0.8)
    p.add_argument("--out", required=True)
    return p.parse_args()


def feature_columns(df: pd.DataFrame) -> list[str]:
    skip = {"query_id", "source", "target", "bucket", "label", "best_ms", "second_ms", "margin",
            "path_length_m", "detour_ratio"}
    return [c for c in df.columns
            if c not in skip and not c.startswith(("t_", "nodes_")) and pd.api.types.is_numeric_dtype(df[c])]


def build(name: str, seed: int):
    if name.startswith("rf"):
        n = int("".join(ch for ch in name[2:] if ch.isdigit()))
        return RandomForestClassifier(n_estimators=n, min_samples_leaf=3, class_weight="balanced",
                                      n_jobs=-1, random_state=seed)
    if name.startswith("hgb"):
        n = int(name[3:])
        return HistGradientBoostingClassifier(max_iter=n, learning_rate=0.08, max_leaf_nodes=31,
                                              l2_regularization=1e-3, random_state=seed)
    if name == "mlp":
        from sklearn.neural_network import MLPClassifier
        return Pipeline([("s", StandardScaler()),
                         ("m", MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=1500,
                                             early_stopping=True, random_state=seed))])
    if name == "logreg":
        return Pipeline([("s", StandardScaler()),
                         ("m", LogisticRegression(max_iter=5000, class_weight="balanced", C=1.0))])
    raise ValueError(name)


def measure_onnx_latency(model, X: np.ndarray, feats: int):
    from skl2onnx import convert_sklearn
    from skl2onnx.common.data_types import FloatTensorType
    import onnxruntime as ort

    onx = convert_sklearn(model, initial_types=[("input", FloatTensorType([None, feats]))],
                          options={id(model): {"zipmap": False}})
    sess = ort.InferenceSession(onx.SerializeToString(), providers=["CPUExecutionProvider"])
    name = sess.get_inputs()[0].name
    row = X[[0]].astype(np.float32)
    batch = X[:256].astype(np.float32)

    for _ in range(30):
        sess.run(None, {name: row})
    t0 = time.perf_counter()
    for _ in range(300):
        sess.run(None, {name: row})
    single_us = (time.perf_counter() - t0) / 300 * 1e6

    for _ in range(5):
        sess.run(None, {name: batch})
    t0 = time.perf_counter()
    for _ in range(20):
        sess.run(None, {name: batch})
    batch_us = (time.perf_counter() - t0) / 20 / len(batch) * 1e6
    return single_us, batch_us


def main() -> None:
    args = parse_args()
    df = pd.read_csv(args.features)
    feats = feature_columns(df)
    X = df[feats].astype(float).fillna(0.0).to_numpy()
    y = df["label"].astype(str).to_numpy()
    t = {a: df[f"t_{a}"].to_numpy(dtype=float) for a in ALGOS}
    km = df["euclidean_m"].to_numpy() / 1000.0

    totals = {a: float(t[a].sum()) for a in ALGOS}
    best_fixed = min(totals, key=totals.get)
    base = t[best_fixed]
    print(f"n={len(df)}  features={len(feats)}  best fixed by total time: {best_fixed}")

    configs = ["logreg", "mlp", "rf50", "rf100", "rf400"]
    skf = StratifiedKFold(n_splits=args.folds, shuffle=True, random_state=args.seed)
    results = {}

    for name in configs:
        oof = np.empty(len(y), dtype=object)
        for tr, te in skf.split(X, y):
            m = build(name, args.seed)
            m.fit(X[tr], y[tr])
            oof[te] = m.predict(X[te])

        full = build(name, args.seed)
        if name.endswith("w"):
            w = np.maximum(np.minimum.reduce([t[a] for a in ALGOS]) * 0 + np.sort(np.vstack([t[a] for a in ALGOS]), axis=0)[1] - np.min(np.vstack([t[a] for a in ALGOS]), axis=0), 1e-6)
            full.fit(X, y, sample_weight=w)
        else:
            full.fit(X, y)
        try:
            single_us, batch_us = measure_onnx_latency(full, X, len(feats))
        except Exception as exc:
            print(f"  [{name}] ONNX export failed: {type(exc).__name__}; measuring sklearn instead")
            row = X[[0]]
            for _ in range(20):
                full.predict_proba(row)
            t0 = time.perf_counter()
            for _ in range(100):
                full.predict_proba(row)
            single_us = (time.perf_counter() - t0) / 100 * 1e6
            batch_us = float("nan")

        pred = oof.astype(str)
        chosen = np.array([t[p][i] for i, p in enumerate(pred)])
        hybrid = np.where(km < args.hybrid_km, "dijkstra", pred)
        h_chosen = np.array([t[p][i] for i, p in enumerate(hybrid)])

        rows = {}
        for tag, ch, ovh in (
            ("model", chosen, np.full(len(df), (single_us + FEATURE_EXTRACTION_US) / 1000.0)),
            ("hybrid", h_chosen, np.where(km < args.hybrid_km, FEATURE_EXTRACTION_US / 1000.0,
                                          (single_us + FEATURE_EXTRACTION_US) / 1000.0)),
            ("model_batch", chosen, np.full(len(df), (batch_us + FEATURE_EXTRACTION_US) / 1000.0)),
        ):
            net = ch + ovh
            rows[tag] = {
                "total_ms": float(net.sum()),
                "speedup_total": float(base.sum() / net.sum()),
                "median_ms": float(np.median(net)),
                "median_improvement_pct": float(100 * (np.median(base) - np.median(net)) / np.median(base)),
                "p95_ms": float(np.quantile(net, 0.95)),
            }
        results[name] = {
            "accuracy": float(np.mean(pred == y)),
            "onnx_single_row_us": single_us,
            "onnx_batch256_us_per_row": batch_us,
            "inference_plus_features_us": single_us + FEATURE_EXTRACTION_US,
            **{f"{tag}": v for tag, v in rows.items()},
        }
        print(f"{name:8s} acc={results[name]['accuracy']:.3f} "
              f"onnx={single_us:6.1f}us batch={batch_us:4.1f}us "
              f"| net={rows['model']['speedup_total']:.3f} "
              f"hybrid={rows['hybrid']['speedup_total']:.3f} "
              f"batch={rows['model_batch']['speedup_total']:.3f} "
              f"med={rows['hybrid']['median_improvement_pct']:+.1f}%")

    out = {
        "features_file": args.features,
        "n": int(len(df)),
        "best_fixed": best_fixed,
        "totals_ms": totals,
        "feature_extraction_us": FEATURE_EXTRACTION_US,
        "configs": results,
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\nWrote {args.out}")


if __name__ == "__main__":
    main()
