"""Build a feature table from graph + queries + benchmark runs.

Usage:
    python pipeline/extract_features.py \
      --graph data/raw/da_nang.graphml \
      --queries data/processed/da_nang_queries.csv \
      --benchmarks data/benchmarks/da_nang_runs.csv \
      --out data/processed/da_nang_features.csv
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--graph", required=True)
    p.add_argument("--queries", required=True)
    p.add_argument("--benchmarks", required=True)
    p.add_argument("--out", required=True)
    return p.parse_args()


def main() -> None:
    args = parse_args()
    try:
        import osmnx as ox
    except ImportError:
        sys.exit("Missing osmnx. Run: pip install -r requirements.txt")

    print("[1/4] Load graph")
    G = ox.load_graphml(args.graph)
    n = G.number_of_nodes()
    m = G.number_of_edges()
    degrees = np.array([d for _, d in G.degree()], dtype=float)

    print("[2/4] Load queries + benchmarks")
    q = pd.read_csv(args.queries)
    b = pd.read_csv(args.benchmarks)

    # Expect: query_id, algorithm, runtime_ms (one row per run)
    agg = (
        b.groupby(["query_id", "algorithm"])["runtime_ms"]
        .median()
        .unstack("algorithm")
        .reset_index()
    )
    agg.columns = ["query_id"] + [f"t_{c}" for c in agg.columns[1:]]
    tcols = [c for c in agg.columns if c.startswith("t_")]
    agg["label"] = agg[tcols].idxmin(axis=1).str.replace("t_", "", regex=False)
    agg["best_ms"] = agg[tcols].min(axis=1)

    df = q.merge(agg, on="query_id", how="inner")
    print(f"      merged rows={len(df):,}")

    print("[3/4] Basic features")
    df["graph_n"] = n
    df["graph_m"] = m
    df["graph_density"] = 2.0 * m / (n * (n - 1)) if n > 1 else 0.0
    df["degree_mean"] = float(degrees.mean())
    df["degree_std"] = float(degrees.std())
    df["degree_src"] = df["source"].map(dict(G.degree())).astype(float)
    df["degree_dst"] = df["target"].map(dict(G.degree())).astype(float)
    df["ratio_euclidean_graph"] = df["euclidean_m"] / df["graph_distance_m"].replace(0, np.nan)

    # TODO: A* heuristic quality, landmark distances, node expansions.
    # TODO: Add city/query bucket one-hot if training across cities.

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(f"[4/4] Wrote {len(df):,} rows -> {out}")


if __name__ == "__main__":
    main()
