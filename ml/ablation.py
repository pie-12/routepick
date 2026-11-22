"""Feature-group ablation for the RoutePick selector.

Answers the question "where does the signal come from?": query geometry,
local graph structure, or the offline landmark lower bounds.

Usage:
    python ml/ablation.py --features data/processed/da_nang_features.csv \
        --out docs/results/ablation_da_nang.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import StratifiedKFold

sys.path.insert(0, str(Path(__file__).resolve().parent))
from policy import ALGOS, policy_metrics  # noqa: E402

GROUPS = {
    "geometry": ["euclidean_m", "dx_m", "dy_m", "abs_dx", "abs_dy", "log_euclidean"],
    "graph": [
        "degree_src", "degree_dst", "deg_min", "deg_max", "deg_ratio",
        "nb_deg_src", "nb_deg_dst", "edge_len_src", "edge_len_dst", "hops_estimate",
    ],
    "landmark": None,  # filled dynamically: every column starting with lb_ plus the ratios
}
COMBOS = [
    ("geometry", ["geometry"]),
    ("graph", ["graph"]),
    ("landmark", ["landmark"]),
    ("geometry+graph", ["geometry", "graph"]),
    ("geometry+landmark", ["geometry", "landmark"]),
    ("all", ["geometry", "graph", "landmark"]),
]


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--features", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--folds", type=int, default=5)
    p.add_argument("--seed", type=int, default=42)
    return p.parse_args()


def main() -> None:
    args = parse_args()
    df = pd.read_csv(args.features)
    dynamic = [c for c in df.columns if c.startswith("lb_") or c.startswith("euclid_over")]
    GROUPS["landmark"] = dynamic

    y = df["label"].astype(str).to_numpy()
    runtime = df[[f"t_{a}" for a in ALGOS]].copy()
    runtime.columns = list(ALGOS)

    skf = StratifiedKFold(n_splits=args.folds, shuffle=True, random_state=args.seed)
    results = {}
    for name, groups in COMBOS:
        cols = []
        for g in groups:
            cols += GROUPS[g] if isinstance(GROUPS[g], list) else []
        cols = [c for c in dict.fromkeys(cols) if c in df.columns]
        X = df[cols].astype(float).fillna(0.0)
        oof = np.empty(len(y), dtype=object)
        for tr, te in skf.split(X, y):
            model = HistGradientBoostingClassifier(
                max_iter=300, learning_rate=0.08, max_leaf_nodes=31, l2_regularization=1e-3,
                random_state=args.seed,
            )
            model.fit(X.iloc[tr], y[tr])
            oof[te] = model.predict(X.iloc[te])
        m = policy_metrics(y, oof.astype(str), runtime)
        results[name] = {
            "n_features": len(cols),
            "accuracy": m["accuracy"],
            "macro_f1": m["macro_f1"],
            "mean_speedup_vs_best_fixed": m["mean_speedup_vs_best_fixed"],
            "mean_regret": m["mean_regret"],
        }
        print(f"[{name:19s}] k={len(cols):2d} acc={m['accuracy']:.4f} F1={m['macro_f1']:.4f} "
              f"speedup={m['mean_speedup_vs_best_fixed']:.4f} regret={m['mean_regret']:.4f}")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
