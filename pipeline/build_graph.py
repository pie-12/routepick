"""Build an OSM drive graph for RoutePick.

Usage:
    python pipeline/build_graph.py --place "Da Nang, Vietnam" --out data/raw/da_nang.graphml
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Download and preprocess an OSM graph.")
    p.add_argument("--place", required=True, help='e.g. "Da Nang, Vietnam"')
    p.add_argument("--network-type", default="drive", help="drive / walk / bike")
    p.add_argument("--out", required=True, help="output .graphml path")
    p.add_argument("--stats", default=None, help="output stats json path")
    p.add_argument("--add-travel-time", action="store_true", help="add speed/travel_time edges")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    try:
        import osmnx as ox
    except ImportError:
        sys.exit("Missing osmnx. Run: pip install -r requirements.txt")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    print(f"[1/4] Download graph: {args.place} ({args.network_type})")
    G = ox.graph_from_place(args.place, network_type=args.network_type, simplify=True)
    print(f"      nodes={G.number_of_nodes():,} edges={G.number_of_edges():,}")

    print("[2/4] Keep largest strongly connected component")
    G = ox.utils_graph.get_largest_component(G, strongly=True)
    print(f"      nodes={G.number_of_nodes():,} edges={G.number_of_edges():,}")

    if args.add_travel_time:
        print("[3/4] Add edge speeds and travel times")
        G = ox.routing.add_edge_speeds(G)
        G = ox.routing.add_edge_travel_times(G)

    print("[4/4] Save GraphML")
    ox.save_graphml(G, out)

    stats = {
        "place": args.place,
        "network_type": args.network_type,
        "nodes": G.number_of_nodes(),
        "edges": G.number_of_edges(),
        "output": str(out),
    }
    stats_path = Path(args.stats) if args.stats else out.with_suffix(".stats.json")
    stats_path.write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK: {out}")
    print(f"Stats: {stats_path}")


if __name__ == "__main__":
    main()
