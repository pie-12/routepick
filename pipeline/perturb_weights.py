"""Create localized incident travel-time graphs (<g>_tinc) from free-flow graphs (<g>_tfree).

Why: ALT landmarks precomputed on free-flow travel times (time_free) remain valid,
consistent lower bounds under any traffic slowdown that only increases edge weights
(w_new >= w_tfree). To simulate localized incidents rather than a uniform city-wide
rush hour, this script multiplies free-flow edge weights by a slowdown factor (3x)
for edges whose midpoint falls within 5 circular zones of radius 1.5 km around
randomly sampled vertices (seed 11).

Inputs (in --graph-dir):
    <city>_tfree_nodes.csv
    <city>_tfree_edges.csv
    <city>_tfree_graph.json

Outputs (in --graph-dir):
    <city>_tinc_nodes.csv
    <city>_tinc_edges.csv
    <city>_tinc_graph.json
    <city>_tinc_zones.json

Usage:
    python pipeline/perturb_weights.py --city da_nang --graph-dir data/processed
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from features import haversine_m  # noqa: E402


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Perturb <city>_tfree weights into localized incident regime <city>_tinc.")
    p.add_argument("--city", required=True, help="base graph slug (e.g. da_nang) or <slug>_tfree")
    p.add_argument("--graph-dir", default="data/processed", help="directory containing processed graph CSVs")
    p.add_argument("--src-city", default=None, help="override source graph slug (default: <city>_tfree)")
    p.add_argument("--dst-city", default=None, help="override output graph slug (default: <city>_tinc)")
    p.add_argument("--n-zones", type=int, default=5, help="number of circular incident zones (default: 5)")
    p.add_argument("--radius-m", type=float, default=1500.0, help="zone radius in metres (default: 1500.0)")
    p.add_argument("--factor", type=float, default=3.0, help="weight multiplier inside incident zones (default: 3.0)")
    p.add_argument("--seed", type=int, default=11, help="RNG seed for sampling center vertices (default: 11)")
    return p.parse_args()


def _git_commit() -> str:
    try:
        out = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], stderr=subprocess.DEVNULL, text=True)
        return out.strip()
    except Exception:
        return "unknown"


def main() -> None:
    args = parse_args()
    if args.factor < 1.0:
        sys.exit("--factor must be >= 1.0 so free-flow landmarks stay admissible (w_tinc >= w_tfree)")

    base = args.city[:-6] if args.city.endswith("_tfree") else args.city
    src_city = args.src_city or f"{base}_tfree"
    dst_city = args.dst_city or f"{base}_tinc"
    gdir = Path(args.graph_dir)

    src_nodes = gdir / f"{src_city}_nodes.csv"
    src_edges = gdir / f"{src_city}_edges.csv"
    src_json = gdir / f"{src_city}_graph.json"
    for p in (src_nodes, src_edges, src_json):
        if not p.exists():
            sys.exit(f"missing input file: {p}")

    nodes_df = pd.read_csv(src_nodes)
    edges_df = pd.read_csv(src_edges)
    n_nodes = len(nodes_df)
    if nodes_df["id"].tolist() != list(range(n_nodes)):
        sys.exit(f"{src_nodes}: node ids must be dense 0..n-1")

    rng = np.random.default_rng(args.seed)
    k = min(args.n_zones, n_nodes)
    center_ids = rng.choice(n_nodes, size=k, replace=False)

    lat_arr = nodes_df["lat"].to_numpy(dtype=float)
    lon_arr = nodes_df["lon"].to_numpy(dtype=float)
    osm_arr = nodes_df["osm_id"].to_numpy(dtype=np.int64)

    u = edges_df["u"].to_numpy(dtype=int)
    v = edges_df["v"].to_numpy(dtype=int)
    mid_lat = 0.5 * (lat_arr[u] + lat_arr[v])
    mid_lon = 0.5 * (lon_arr[u] + lon_arr[v])

    in_any_zone = np.zeros(len(edges_df), dtype=bool)
    zones_meta: list[dict] = []
    for idx, cid in enumerate(center_ids):
        c_lat = float(lat_arr[cid])
        c_lon = float(lon_arr[cid])
        dist_m = haversine_m(mid_lat, mid_lon, c_lat, c_lon)
        in_zone = dist_m <= args.radius_m
        in_any_zone |= in_zone
        zones_meta.append({
            "zone_id": idx,
            "center_node": int(cid),
            "center_osm_id": int(osm_arr[cid]),
            "lat": c_lat,
            "lon": c_lon,
            "radius_m": float(args.radius_m),
            "edges_in_zone": int(in_zone.sum()),
        })

    w_free = edges_df["length_m"].to_numpy(dtype=float)
    w_inc = np.where(in_any_zone, w_free * args.factor, w_free)
    if not np.all(w_inc >= w_free):
        n_bad = int(np.sum(w_inc < w_free))
        sys.exit(f"monotonicity check failed: {n_bad} edges have w_tinc < w_tfree")

    out_edges_df = edges_df.copy()
    out_edges_df["length_m"] = w_inc

    dst_nodes = gdir / f"{dst_city}_nodes.csv"
    dst_edges = gdir / f"{dst_city}_edges.csv"
    dst_json = gdir / f"{dst_city}_graph.json"
    dst_zones = gdir / f"{dst_city}_zones.json"

    shutil.copyfile(src_nodes, dst_nodes)
    out_edges_df.to_csv(dst_edges, index=False)

    graph_meta = json.loads(src_json.read_text(encoding="utf-8"))
    graph_meta["city"] = dst_city
    graph_meta["weight"] = (
        f"time_incident (seconds; {src_city} x{args.factor:g} within {k} zones of {args.radius_m:g}m, seed={args.seed})"
    )
    graph_meta["length_m"] = {
        "mean": float(out_edges_df["length_m"].mean()),
        "p50": float(out_edges_df["length_m"].median()),
        "p95": float(out_edges_df["length_m"].quantile(0.95)),
        "max": float(out_edges_df["length_m"].max()),
    }
    graph_meta["incident_zones_file"] = dst_zones.name
    graph_meta["affected_edges"] = int(in_any_zone.sum())
    graph_meta["built_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    dst_json.write_text(json.dumps(graph_meta, indent=2, ensure_ascii=False), encoding="utf-8")

    zones_payload = {
        "city": dst_city,
        "source_city": src_city,
        "seed": int(args.seed),
        "n_zones": int(k),
        "radius_m": float(args.radius_m),
        "factor": float(args.factor),
        "nodes": int(n_nodes),
        "edges_total": int(len(edges_df)),
        "edges_affected": int(in_any_zone.sum()),
        "edges_affected_share": float(in_any_zone.mean()) if len(edges_df) else 0.0,
        "monotonic_w_tinc_ge_w_tfree": True,
        "git_commit": _git_commit(),
        "built_at": graph_meta["built_at"],
        "zones": zones_meta,
    }
    dst_zones.write_text(json.dumps(zones_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    print(
        f"[perturb_weights] {src_city} -> {dst_city}: n={n_nodes:,} m={len(edges_df):,} "
        f"affected={int(in_any_zone.sum()):,} ({100.0 * in_any_zone.mean():.2f}%) "
        f"zones={dst_zones}"
    )


if __name__ == "__main__":
    main()
