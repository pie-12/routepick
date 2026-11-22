"""Choose the hybrid threshold: how short a query should skip the model entirely.

The decision cost is paid per query, so on sub-millisecond queries it dominates
the median. Skipping the model below a distance threshold protects typical
latency at the price of coverage. This sweeps the threshold and reports the
trade-off for each deployable model.

Usage:
    python scripts/hybrid_sweep.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "docs" / "results"
ALGOS = ("dijkstra", "astar", "bidir")
MODEL_OVERHEAD_MS = {"mlp": 0.066, "rf": 0.050}
FEATURE_US = 0.003
THRESHOLDS = (0.0, 0.8, 1.5, 2.5, 4.0, 6.0, 10.0)

DATASETS = [
    ("Da Nang", 24576, "da_nang_features_3k.csv", "da_nang_3k"),
    ("Ha Noi", 50909, "ha_noi_features_3k.csv", "ha_noi_3k"),
    ("Ha Noi extended", 116073, "ha_noi_big_features_3k.csv", "ha_noi_big_3k"),
    ("Northern Vietnam", 297114, "vn_north_features.csv", "vn_north"),
]


def main() -> None:
    out = {}
    for name, nodes, feature_file, model_dir in DATASETS:
        df = pd.read_csv(ROOT / "data" / "processed" / feature_file)
        preds = pd.read_csv(ROOT / "ml" / "models" / model_dir / "oof_preds.csv")
        df = df.merge(preds, on="query_id", how="left")
        t = {a: df[f"t_{a}"].to_numpy(float) for a in ALGOS}
        totals = {a: t[a].sum() for a in ALGOS}
        base_name = min(totals, key=totals.get)
        base = t[base_name]
        km = df.euclidean_m.to_numpy() / 1000.0
        oracle = np.minimum.reduce([t[a] for a in ALGOS])

        rows = []
        for model, overhead in MODEL_OVERHEAD_MS.items():
            pred = df[model].astype(str).to_numpy()
            with_model = np.array([t[p][i] for i, p in enumerate(pred)])
            for thr in THRESHOLDS:
                skip = km < thr
                # short queries fall back to the dataset's best fixed algorithm,
                # not Dijkstra: paying the model cost to pick a slow algorithm is
                # the worst of both worlds
                chosen = np.where(skip, base, with_model)
                cost = np.where(skip, FEATURE_US, overhead)
                net = chosen + cost
                rows.append({
                    "model": model,
                    "threshold_km": thr,
                    "coverage_pct": float((1 - skip.mean()) * 100),
                    "net_speedup": float(base.sum() / net.sum()),
                    "median_ms": float(np.median(net)),
                    "median_delta_pct": float((np.median(base) - np.median(net)) / np.median(base) * 100),
                    "p95_ms": float(np.quantile(net, 0.95)),
                    "p95_delta_pct": float((np.quantile(base, 0.95) - np.quantile(net, 0.95)) / np.quantile(base, 0.95) * 100),
                    "oracle": float(base.sum() / oracle.sum()),
                })

        out[name] = {"nodes": nodes, "best_fixed": base_name, "rows": rows}

        print(f"\n=== {name} ({nodes:,} nodes), best fixed = {base_name}")
        print(f"{'model':5s} {'thr km':>6s} {'cov%':>6s} {'net':>6s} {'median':>8s} {'p95':>8s}")
        for r in rows:
            print(f"{r['model']:5s} {r['threshold_km']:6.1f} {r['coverage_pct']:6.1f} "
                  f"{r['net_speedup']:6.3f} {r['median_delta_pct']:+7.1f}% {r['p95_delta_pct']:+7.1f}%")

    RES.mkdir(parents=True, exist_ok=True)
    (RES / "hybrid_sweep.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\nWrote {RES / 'hybrid_sweep.json'}")


if __name__ == "__main__":
    main()
