"""Measure the selector's inference overhead (features + prediction per query).

A per-query selector is only useful if deciding costs far less than the runtime
it saves. This measures that cost on the same machine as the benchmark.

Usage:
    python scripts/measure_overhead.py --city da_nang --n 300
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline"))
from features import CityContext  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--city", default="da_nang")
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    ctx = CityContext(ROOT / "data" / "processed", args.city)
    queries = pd.read_csv(ROOT / "data" / "processed" / f"{args.city}_queries.csv").head(args.n)
    model_dir = ROOT / "ml" / "models" / args.city
    model = joblib.load(model_dir / "model.joblib")
    feats = json.loads((model_dir / "features.json").read_text(encoding="utf-8"))

    # Warm-up
    _ = ctx.features(queries["source"].to_numpy()[:3], queries["target"].to_numpy()[:3])

    t0 = time.perf_counter()
    X = ctx.features(queries["source"].to_numpy(), queries["target"].to_numpy())
    t_feat = time.perf_counter() - t0

    t0 = time.perf_counter()
    _ = model.predict_proba(X[feats].astype(float).fillna(0.0))
    t_pred = time.perf_counter() - t0

    runtimes = pd.read_csv(ROOT / "data" / "processed" / f"{args.city}_features.csv")
    median_search_ms = float(runtimes[["t_dijkstra", "t_astar", "t_bidir"]].median(axis=1).median())
    best_fixed_ms = float(runtimes["t_bidir"].median())

    out = {
        "city": args.city,
        "n_queries": int(len(queries)),
        "feature_extraction_us_per_query": 1e6 * t_feat / len(queries),
        "model_predict_us_per_query": 1e6 * t_pred / len(queries),
        "total_overhead_us_per_query": 1e6 * (t_feat + t_pred) / len(queries),
        "median_search_ms": median_search_ms,
        "best_fixed_median_ms": best_fixed_ms,
        "overhead_pct_of_search": 100.0 * (1e3 * (t_feat + t_pred) / len(queries)) / median_search_ms,
    }
    print(json.dumps(out, indent=2))

    out_path = Path(args.out) if args.out else ROOT / "docs" / "results" / f"overhead_{args.city}.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
