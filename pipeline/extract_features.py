"""Build the per-query feature table used by the selector.

The heavy lifting lives in pipeline/features.py, which the API also imports, so
training rows and live demo queries are produced by the same code path.

Inputs
    <graph-dir>/<city>_nodes.csv / <city>_edges.csv
    <queries>                  query_id,source,target,euclidean_m,bucket
    <runs>                     query_id,algorithm,run,runtime_ms,nodes_expanded,path_length_m
    <landmarks> (optional)     node,l0..lk

Usage:
    python pipeline/extract_features.py --graph-dir data/processed --city da_nang \
        --queries data/processed/da_nang_queries.csv \
        --runs data/benchmarks/da_nang_runs.csv \
        --landmarks data/processed/da_nang_landmarks.csv \
        --out data/processed/da_nang_features.csv
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from features import CityContext  # noqa: E402

ALGOS = ("dijkstra", "astar", "bidir")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--graph-dir", default="data/processed")
    p.add_argument("--city", required=True)
    p.add_argument("--queries", required=True)
    p.add_argument("--runs", required=True)
    p.add_argument("--landmarks", default=None, help="kept for CLI compatibility; the context loads it")
    p.add_argument(
        "--algos",
        default=",".join(ALGOS),
        help="comma-separated algorithm portfolio (default: dijkstra,astar,bidir)",
    )
    p.add_argument("--out", required=True)
    return p.parse_args()


def main() -> None:
    args = parse_args()
    algos = tuple(a.strip() for a in args.algos.split(",") if a.strip())
    if not algos:
        sys.exit("--algos must contain at least one algorithm")
    queries = pd.read_csv(args.queries)
    runs = pd.read_csv(args.runs)

    ctx = CityContext(args.graph_dir, args.city)
    print(f"[1/5] graph n={ctx.n_nodes:,} m={ctx.n_edges:,} queries={len(queries):,} runs={len(runs):,}")

    med = runs.groupby(["query_id", "algorithm"])["runtime_ms"].median().unstack("algorithm")
    exp = runs.groupby(["query_id", "algorithm"])["nodes_expanded"].median().unstack("algorithm")
    plen = runs.groupby(["query_id", "algorithm"])["path_length_m"].median().unstack("algorithm")
    missing = [a for a in algos if a not in med.columns]
    if missing:
        sys.exit(f"runs file is missing algorithms: {missing}")

    agg = pd.DataFrame(index=med.index)
    for a in algos:
        agg[f"t_{a}"] = med[a]
        agg[f"nodes_{a}"] = exp[a]
    path_ref = "dijkstra" if "dijkstra" in plen.columns else algos[0]
    agg["path_length_m"] = plen[path_ref]
    t_cols = [f"t_{a}" for a in algos]
    agg["label"] = agg[t_cols].idxmin(axis=1).str.removeprefix("t_")
    agg["best_ms"] = agg[t_cols].min(axis=1)
    if len(algos) >= 2:
        agg["second_ms"] = agg[t_cols].apply(lambda r: r.nsmallest(2).iloc[-1], axis=1)
    else:
        agg["second_ms"] = agg["best_ms"]
    agg["margin"] = (agg["second_ms"] - agg["best_ms"]) / agg["best_ms"].replace(0, np.nan)
    agg = agg.reset_index()

    feats = ctx.features(queries["source"].to_numpy(), queries["target"].to_numpy())
    df = pd.concat(
        [queries[["query_id", "source", "target", "bucket"]].reset_index(drop=True),
         feats.drop(columns=["source", "target"]).reset_index(drop=True)],
        axis=1,
    )
    df = df.merge(agg, on="query_id", how="inner")
    print(f"[2/5] merged {len(df):,} queries; label mix: {df['label'].value_counts().to_dict()}")

    df["detour_ratio"] = df["path_length_m"] / df["euclidean_m"].replace(0, np.nan)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)

    best_fixed = min(algos, key=lambda a: df[f"t_{a}"].mean())
    stats = {
        "city": args.city,
        "queries": int(len(df)),
        "label_mix": {k: int(v) for k, v in df["label"].value_counts().items()},
        "median_ms": {a: float(df[f"t_{a}"].median()) for a in algos},
        "median_nodes": {a: float(df[f"nodes_{a}"].median()) for a in algos},
        "best_fixed": best_fixed,
        "oracle_vs_best_fixed": float((df[f"t_{best_fixed}"] / df["best_ms"]).mean()),
        "columns": list(df.columns),
    }
    out.with_suffix(".stats.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")

    print("[3/5] label mix:")
    print(df["label"].value_counts().to_string())
    print("[4/5] median runtime (ms) / nodes expanded:")
    for a in algos:
        print(f"  {a:9s} t={df[f't_{a}'].median():7.3f} ms  nodes={df[f'nodes_{a}'].median():9.0f}")
    print(f"[5/5] Wrote {len(df):,} rows x {len(df.columns)} cols -> {out}")


if __name__ == "__main__":
    main()
