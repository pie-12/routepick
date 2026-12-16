"""Export a lightweight road-network GeoJSON for the offline demo basemap.

The demo must work without a tile server (defence rooms are often offline), so
the map draws the routing graph itself instead of raster tiles.

Usage:
    python pipeline/export_web_geojson.py --graph-dir data/processed --city da_nang \
        --out web/public/da_nang.geojson
    python pipeline/export_web_geojson.py --city vn_north --out web/public/vn_north.geojson \
        --min-edge-m 150 --max-mb 40
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--graph-dir", default="data/processed")
    p.add_argument("--city", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--precision", type=int, default=5, help="decimal places (5 ~ 1 m)")
    p.add_argument("--min-edge-m", type=float, default=0.0,
                   help="drop edges shorter than this (display only; routing uses the full graph)")
    p.add_argument("--max-mb", type=float, default=0.0,
                   help="warn (exit code 2) if the output exceeds this size; 0 = no check")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    nodes = pd.read_csv(Path(args.graph_dir) / f"{args.city}_nodes.csv")
    edges = pd.read_csv(Path(args.graph_dir) / f"{args.city}_edges.csv")

    lat = nodes["lat"].to_numpy()
    lon = nodes["lon"].to_numpy()
    nd = args.precision

    # Directed edge pairs are drawn once (undirected view) to halve the payload.
    seen = set()
    features = []
    for u, v, w in zip(edges["u"].to_numpy(), edges["v"].to_numpy(), edges["length_m"].to_numpy()):
        key = (u, v) if u < v else (v, u)
        if key in seen:
            continue
        seen.add(key)
        if w < args.min_edge_m:
            continue
        features.append(
            {
                "type": "Feature",
                "properties": {"l": round(float(w), 1)},
                "geometry": {
                    "type": "LineString",
                    "coordinates": [
                        [round(float(lon[key[0]]), nd), round(float(lat[key[0]]), nd)],
                        [round(float(lon[key[1]]), nd), round(float(lat[key[1]]), nd)],
                    ],
                },
            }
        )

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {"type": "FeatureCollection", "features": features}
    out.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")

    bounds = [float(lon.min()), float(lat.min()), float(lon.max()), float(lat.max())]
    (out.with_suffix(".meta.json")).write_text(
        json.dumps({"city": args.city, "bounds": bounds, "lines": len(features),
                    "edges_total": len(seen), "min_edge_m": args.min_edge_m,
                    "size_mb": round(out.stat().st_size / 1e6, 2)}, indent=2),
        encoding="utf-8",
    )
    size_mb = out.stat().st_size / 1e6
    print(f"{len(features):,} line features (of {len(seen):,}) -> {out} ({size_mb:.2f} MB)")
    print(f"bounds (lon/lat): {bounds}")
    if args.max_mb and size_mb > args.max_mb:
        print(f"WARNING: {size_mb:.1f} MB > --max-mb {args.max_mb}; raise --min-edge-m")
        raise SystemExit(2)


if __name__ == "__main__":
    main()
