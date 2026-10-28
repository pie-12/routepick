"""Selective prediction: abstain when confidence is low, fallback to Dijkstra.

Usage:
    python ml/selective.py --model ml/models/model.joblib \
      --features data/processed/ha_noi_features.csv \
      --out data/benchmarks/selective_ha_noi.csv
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True)
    p.add_argument("--features", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--fallback", default="dijkstra")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    model = joblib.load(args.model)
    df = pd.read_csv(args.features)
    feats = json.loads((Path(args.model).parent / "features.json").read_text(encoding="utf-8"))

    X = df[feats].fillna(0.0)
    proba = model.predict_proba(X)
    classes = np.array(model.classes_)
    pred = classes[proba.argmax(axis=1)]
    conf = proba.max(axis=1)

    tcols = [c for c in df.columns if c.startswith("t_")]
    if not tcols:
        raise SystemExit("Need runtime columns t_* for selective evaluation.")

    runtime = df[tcols].to_numpy(dtype=float)
    fallback_col = f"t_{args.fallback}"
    fallback_idx = tcols.index(fallback_col)
    best = runtime.min(axis=1)
    fallback_time = runtime[:, fallback_idx]

    rows = []
    for tau in np.arange(0.50, 0.96, 0.05):
        decide = conf >= tau
        chosen = np.where(
            decide,
            runtime[np.arange(len(df)), [tcols.index(f"t_{p}") if f"t_{p}" in tcols else 0 for p in pred]],
            fallback_time,
        )
        rows.append({
            "tau": round(float(tau), 2),
            "coverage": float(decide.mean()),
            "accuracy_on_decided": float((pred[decide] == df["label"].to_numpy()[decide]).mean()) if decide.any() else 0.0,
            "mean_speedup_vs_fallback": float(np.mean(fallback_time / chosen)),
            "mean_regret": float(np.mean((chosen - best) / np.maximum(best, 1e-9))),
            "worst_slowdown_vs_fallback": float(np.max(chosen / fallback_time)),
        })

    out = pd.DataFrame(rows)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.out, index=False)
    print(out.to_string(index=False))
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
