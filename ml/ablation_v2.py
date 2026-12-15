"""Corrected feature-group ablation including all 22 landmark columns (v2).

Why this exists: `ml/ablation.py` (frozen v1) filtered landmark columns by
`startswith("lb_") | startswith("euclid_over")`, inadvertently omitting the 16
sorted per-landmark lower bounds `lm_1..lm_16` (using 6/22 landmark columns and
22/38 total columns). This v2 script restores the full 6 + 10 + 22 = 38 feature
partition and runs across all graphs with `dev_feat`.

Usage:
    python ml/ablation_v2.py --graphs old --out docs/results/ablation_v2_smoke.json
    python ml/ablation_v2.py --out docs/results/ablation_v2.json
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import StratifiedKFold

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.graphs import ALL, GRAPHS, OLD, exists, path  # noqa: E402
from ml.policy import ALGOS, policy_metrics  # noqa: E402
from ml.pooled import best_fixed_algo, git_commit_hash, net_gated  # noqa: E402

GROUPS: dict[str, list[str]] = {
    "geometry": [
        "euclidean_m",
        "dx_m",
        "dy_m",
        "abs_dx",
        "abs_dy",
        "log_euclidean",
    ],
    "graph": [
        "degree_src",
        "degree_dst",
        "deg_min",
        "deg_max",
        "deg_ratio",
        "nb_deg_src",
        "nb_deg_dst",
        "edge_len_src",
        "edge_len_dst",
        "hops_estimate",
    ],
    "landmark": [
        *(f"lm_{k}" for k in range(1, 17)),
        "lb_max",
        "lb_mean",
        "lb_std",
        "lb_over_euclid",
        "euclid_over_lb",
        "lb_hops",
    ],
}

COMBOS: list[tuple[str, list[str]]] = [
    ("geometry", ["geometry"]),
    ("graph", ["graph"]),
    ("landmark", ["landmark"]),
    ("geometry+graph", ["geometry", "graph"]),
    ("geometry+landmark", ["geometry", "landmark"]),
    ("graph+landmark", ["graph", "landmark"]),
    ("all", ["geometry", "graph", "landmark"]),
]


def resolve_graphs(raw: str) -> list[str]:
    token = raw.strip()
    if token == "available":
        return [g for g in ALL if exists(g, "dev_feat")]
    if token == "all":
        return list(ALL)
    if token == "old":
        return list(OLD)
    slugs = [s.strip() for s in token.split(",") if s.strip()]
    unknown = [s for s in slugs if s not in GRAPHS]
    if unknown:
        raise ValueError(f"Unknown graph slug(s): {unknown}; valid: {ALL}")
    return slugs


def run_ablation_df(df: pd.DataFrame, folds: int = 5, seed: int = 42) -> dict[str, dict]:
    y = df["label"].astype(str).to_numpy()
    runtime = df[[f"t_{a}" for a in ALGOS]].copy()
    runtime.columns = list(ALGOS)
    T_mat = runtime.to_numpy(dtype=float)
    b_dev = best_fixed_algo(T_mat)
    km = df["euclidean_m"].to_numpy(dtype=float) / 1000.0

    skf = StratifiedKFold(n_splits=folds, shuffle=True, random_state=seed)
    results: dict[str, dict] = {}

    for combo_name, group_names in COMBOS:
        cols: list[str] = []
        for g in group_names:
            cols.extend(GROUPS[g])
        cols = [c for c in dict.fromkeys(cols) if c in df.columns]

        arr = df[cols].to_numpy(dtype=float, copy=True)
        bad = ~np.isfinite(arr)
        n_replaced = int(np.sum(bad))
        if n_replaced > 0:
            arr[bad] = 0.0
        X = pd.DataFrame(arr, columns=cols)

        oof = np.empty(len(y), dtype=object)
        for tr, te in skf.split(X, y):
            model = HistGradientBoostingClassifier(
                max_iter=300,
                learning_rate=0.08,
                max_leaf_nodes=31,
                l2_regularization=1e-3,
                random_state=seed,
            )
            model.fit(X.iloc[tr], y[tr])
            oof[te] = model.predict(X.iloc[te])

        preds = oof.astype(str)
        pm = policy_metrics(y, preds, runtime)
        gated = net_gated(T_mat, preds, base=b_dev, km=km, gate_km=10.0, c_ms=0.051)
        results[combo_name] = {
            "n_features": len(cols),
            "n_replaced_cells": n_replaced,
            "accuracy": pm["accuracy"],
            "macro_f1": pm["macro_f1"],
            "mean_speedup_vs_best_fixed": pm["mean_speedup_vs_best_fixed"],
            "mean_regret": pm["mean_regret"],
            "baseline_dev": b_dev,
            "net_gated_10km": gated["net_speedup"],
            "net_ci_95": gated["ci"],
        }
    return results


def format_ablation_markdown(payload: dict) -> str:
    cfg = payload["config"]
    lines = [
        "# Ablation nhóm đặc trưng v2 (đầy đủ 38 cột)\n",
        f"- **Nhóm:** `geometry` (6), `graph` (10), `landmark` (22: `lm_1..lm_16` + 6 cột tổng hợp), `all` (38)",
        f"- **Mô hình:** `HistGradientBoostingClassifier` · **CV:** `{cfg['folds']}-fold Stratified` (`seed={cfg['seed']}`)",
        f"- **Đồ thị:** `{', '.join(cfg['graphs'])}` · **Commit:** `{cfg['git_commit'][:10]}`\n",
        "| Đồ thị | Tổ hợp nhóm | Số cột | Accuracy | Macro-F1 | Mean Speedup (policy_metrics) | Mean Regret | Net Gated 10 km |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for slug, combos in payload["graphs"].items():
        for cname, m in combos.items():
            lines.append(
                f"| {slug} | {cname} | {m['n_features']} | {m['accuracy']:.4f} | "
                f"{m['macro_f1']:.4f} | {m['mean_speedup_vs_best_fixed']:.4f} | "
                f"{m['mean_regret']:.4f} | {m['net_gated_10km']:.3f} |"
            )
    return "\n".join(lines) + "\n"


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Feature-group ablation v2 (full 22 landmark features).")
    p.add_argument(
        "--graphs",
        default="available",
        help="'available' (all graphs with dev_feat), 'old', 'all', or comma-separated slugs.",
    )
    p.add_argument("--out", default="docs/results/ablation_v2.json", help="Output JSON path.")
    p.add_argument("--folds", type=int, default=5)
    p.add_argument("--seed", type=int, default=42)
    return p.parse_args()


def main() -> None:
    args = parse_args()
    slugs = resolve_graphs(args.graphs)
    if not slugs:
        raise SystemExit("No graphs with dev_feat found.")

    t0 = time.time()
    graph_results: dict[str, dict] = {}
    for slug in slugs:
        feat_file = path(slug, "dev_feat")
        if not feat_file.exists():
            raise FileNotFoundError(f"Missing dev_feat for '{slug}': {feat_file}")
        df = pd.read_csv(feat_file)
        res = run_ablation_df(df, folds=args.folds, seed=args.seed)
        graph_results[slug] = res
        print(f"=== {slug} (rows={len(df):,}) ===")
        for cname, m in res.items():
            print(
                f"  [{cname:17s}] k={m['n_features']:2d} acc={m['accuracy']:.4f} "
                f"F1={m['macro_f1']:.4f} speedup={m['mean_speedup_vs_best_fixed']:.4f} "
                f"regret={m['mean_regret']:.4f} net10km={m['net_gated_10km']:.3f}"
            )

    payload = {
        "config": {
            "graphs": slugs,
            "group_sizes": {k: len(v) for k, v in GROUPS.items()},
            "folds": args.folds,
            "seed": args.seed,
            "model": {
                "family": "HistGradientBoostingClassifier",
                "max_iter": 300,
                "learning_rate": 0.08,
                "max_leaf_nodes": 31,
                "l2_regularization": 1e-3,
            },
            "git_commit": git_commit_hash(),
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "elapsed_seconds": round(time.time() - t0, 2),
        },
        "graphs": graph_results,
    }

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    md_path = out_path.with_suffix(".md")
    md_path.write_text(format_ablation_markdown(payload), encoding="utf-8")
    print(f"Wrote {out_path} and {md_path}")


if __name__ == "__main__":
    main()
