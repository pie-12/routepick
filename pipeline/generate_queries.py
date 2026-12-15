"""Generate stratified origin-destination queries for a RoutePick graph.

Buckets follow the proposal: near (<2 km), mid (2-10 km), far (>10 km).
Pairs closer than --min-m are rejected so the query is never trivial.
Only Euclidean distance is computed here; the exact graph distance and the
per-algorithm runtimes come from the C++ benchmark.

Usage:
    python pipeline/generate_queries.py --graph-dir data/processed --city da_nang \
        --out data/processed/da_nang_queries.csv --n 1000
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--graph-dir", default="data/processed")
    p.add_argument("--city", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--n", type=int, default=1000)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--near-m", type=float, default=2000.0)
    p.add_argument("--far-m", type=float, default=10000.0)
    p.add_argument("--min-m", type=float, default=100.0)
    p.add_argument("--pool-mult", type=int, default=40, help="candidate pool = n * pool-mult")
    p.add_argument(
        "--mode",
        choices=["stratified", "uniform"],
        default="stratified",
        help="stratified = 30/40/30 near/mid/far quotas; uniform = random pairs without quotas",
    )
    return p.parse_args()


def haversine_m(lat1, lon1, lat2, lon2):
    r = 6371000.0
    p1 = np.radians(lat1)
    p2 = np.radians(lat2)
    dp = np.radians(lat2 - lat1)
    dl = np.radians(lon2 - lon1)
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * r * np.arcsin(np.sqrt(a))


def main() -> None:
    args = parse_args()
    nodes = pd.read_csv(Path(args.graph_dir) / f"{args.city}_nodes.csv")
    if len(nodes) < 2:
        sys.exit("graph has fewer than 2 nodes")
    lat = nodes["lat"].to_numpy()
    lon = nodes["lon"].to_numpy()
    n_nodes = len(nodes)

    rng = np.random.default_rng(args.seed)
    pool_size = args.n * args.pool_mult
    a = rng.integers(0, n_nodes, pool_size)
    b = rng.integers(0, n_nodes, pool_size)
    ok = a != b
    a, b = a[ok], b[ok]
    d = haversine_m(lat[a], lon[a], lat[b], lon[b])
    keep = d >= args.min_m
    a, b, d = a[keep], b[keep], d[keep]

    # De-duplicate unordered pairs, keeping the first occurrence.
    keys = np.minimum(a, b).astype(np.int64) * n_nodes + np.maximum(a, b).astype(np.int64)
    _, first = np.unique(keys, return_index=True)
    a, b, d = a[first], b[first], d[first]

    bucket = np.where(d < args.near_m, "near", np.where(d <= args.far_m, "mid", "far"))
    if args.mode == "uniform":
        take = min(args.n, len(a))
        if take < args.n:
            print(f"WARNING: only {take} candidate pairs available (requested {args.n})")
        selected = rng.choice(np.arange(len(a)), size=take, replace=False)
    else:
        quotas = {"near": int(round(args.n * 0.3)), "mid": int(round(args.n * 0.4))}
        quotas["far"] = args.n - quotas["near"] - quotas["mid"]

        picks = []
        shortfall = {}
        for name in ("near", "mid", "far"):
            idx = np.flatnonzero(bucket == name)
            take = min(quotas[name], len(idx))
            if take < quotas[name]:
                shortfall[name] = quotas[name] - take
            picks.append(rng.choice(idx, size=take, replace=False) if take else np.array([], dtype=int))

        selected = np.concatenate(picks) if picks else np.array([], dtype=int)
        if len(selected) < args.n:
            deficit = args.n - len(selected)
            print(f"WARNING: buckets short by {deficit} ({shortfall}); filling from remaining candidates")
            remaining = np.setdiff1d(np.arange(len(a)), selected)
            extra = rng.choice(remaining, size=min(deficit, len(remaining)), replace=False)
            selected = np.concatenate([selected, extra])

        rng.shuffle(selected)
    df = pd.DataFrame(
        {
            "query_id": np.arange(len(selected)),
            "source": a[selected].astype(int),
            "target": b[selected].astype(int),
            "euclidean_m": np.round(d[selected], 2),
            "bucket": bucket[selected],
        }
    )

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(df["bucket"].value_counts().to_string())
    print(f"euclidean km: mean={df['euclidean_m'].mean()/1000:.2f} "
          f"p50={df['euclidean_m'].median()/1000:.2f} max={df['euclidean_m'].max()/1000:.2f}")
    print(f"Wrote {len(df)} queries -> {out}")


if __name__ == "__main__":
    main()
