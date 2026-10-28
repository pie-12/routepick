"""Generate stratified origin-destination queries from a GraphML graph.

Usage:
    python pipeline/generate_queries.py --graph data/raw/da_nang.graphml \
        --out data/processed/da_nang_queries.csv --n 1000
"""
from __future__ import annotations

import argparse
import csv
import math
import random
import sys
from pathlib import Path


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--graph", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--n", type=int, default=1000)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--max-attempts", type=int, default=200000)
    return p.parse_args()


def main() -> None:
    args = parse_args()
    try:
        import networkx as nx
        import osmnx as ox
    except ImportError:
        sys.exit("Missing networkx/osmnx. Run: pip install -r requirements.txt")

    print(f"[1/3] Load graph: {args.graph}")
    G = ox.load_graphml(args.graph)
    nodes = list(G.nodes)
    if len(nodes) < 2:
        sys.exit("Graph has < 2 nodes")

    random.seed(args.seed)
    quotas = {
        "near": int(args.n * 0.3),
        "mid": int(args.n * 0.4),
        "far": args.n - int(args.n * 0.3) - int(args.n * 0.4),
    }
    counts = {"near": 0, "mid": 0, "far": 0}
    rows = []
    attempts = 0

    print(f"[2/3] Sample {args.n} queries")
    while len(rows) < args.n and attempts < args.max_attempts:
        attempts += 1
        u, v = random.sample(nodes, 2)
        lat1, lon1 = G.nodes[u]["y"], G.nodes[u]["x"]
        lat2, lon2 = G.nodes[v]["y"], G.nodes[v]["x"]
        d = haversine_m(lat1, lon1, lat2, lon2)
        if d < 100:
            continue
        bucket = "near" if d < 2000 else ("mid" if d <= 10000 else "far")
        if counts[bucket] >= quotas[bucket]:
            continue
        try:
            graph_d = nx.shortest_path_length(G, u, v, weight="length")
        except Exception:
            continue
        rows.append({
            "query_id": len(rows),
            "source": u,
            "target": v,
            "euclidean_m": round(d, 2),
            "graph_distance_m": round(float(graph_d), 2),
            "bucket": bucket,
        })
        counts[bucket] += 1

    if len(rows) < args.n:
        print(f"WARNING: only {len(rows)} queries after {attempts} attempts")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"[3/3] Wrote {len(rows)} queries -> {out}")


if __name__ == "__main__":
    main()
