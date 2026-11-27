"""Build a routable road graph for RoutePick from an OpenStreetMap .osm.pbf extract.

Why PBF instead of OSMnx `graph_from_place`: the campus network blocks the
Overpass/Nominatim endpoints that OSMnx needs, while Geofabrik mirrors stay
reachable. pyrosm parses the PBF locally, applies the OSM `oneway` rules and
simplifies degree-2 chains, so the result is a proper directed routing graph.

Output (per city, in --out-dir):
    <city>_nodes.csv   id,osm_id,lat,lon        (id is dense 0..n-1)
    <city>_edges.csv   u,v,length_m             (directed, both ways on 2-way roads)
    <city>_graph.json  graph statistics + provenance

Usage:
    python pipeline/build_graph.py --pbf data/raw/vietnam-latest.osm.pbf \
        --city da_nang --bbox 107.90,15.95,108.35,16.15 --out-dir data/processed
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Build a RoutePick graph from an OSM PBF extract.")
    p.add_argument("--pbf", required=True, help="path to .osm.pbf")
    p.add_argument("--city", required=True, help="city slug, e.g. da_nang")
    p.add_argument(
        "--bbox",
        required=True,
        help="lon_min,lat_min,lon_max,lat_max (WGS84); the extract is clipped to this box",
    )
    p.add_argument("--out-dir", default="data/processed")
    p.add_argument("--network-type", default="driving", help="driving / cycling / walking")
    p.add_argument("--no-simplify", action="store_true", help="keep every OSM node (bigger graph)")
    p.add_argument("--min-scc", type=int, default=1000, help="abort if largest SCC is smaller")
    p.add_argument("--scc-sample", type=int, default=0, help="0 = keep whole largest SCC")
    p.add_argument("--networkx-scc-limit", type=int, default=150000,
                   help="above this node count use scipy for SCC")
    p.add_argument("--weight-mode", choices=["length", "time_free", "time_peak"], default="length",
                   help="length = metres (default); time_* = estimated seconds from highway class")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    try:
        import networkx as nx
        from pyrosm import OSM
    except ImportError:
        sys.exit("Missing pyrosm/networkx. Run: pip install -r requirements.txt")

    bbox = [float(x) for x in args.bbox.split(",")]
    if len(bbox) != 4:
        sys.exit("--bbox must be lon_min,lat_min,lon_max,lat_max")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    print(f"[1/4] Parse {args.pbf} bbox={bbox} network={args.network_type}")
    osm = OSM(args.pbf, bounding_box=bbox)
    G = osm.get_graph(
        network_type=args.network_type,
        graph_type="networkx",
        simplify=not args.no_simplify,
        osmnx_compatible=True,
    )
    print(f"      raw graph: n={G.number_of_nodes():,} m={G.number_of_edges():,} ({time.time() - t0:.1f}s)")

    print("[2/4] Largest strongly connected component")
    comps = None
    n_comp = None
    if G.number_of_nodes() > args.networkx_scc_limit:
        # networkx SCC is too slow and memory hungry past a few hundred thousand
        # nodes; scipy does the same Tarjan-style pass in C.
        try:
            from scipy.sparse import csr_matrix
            from scipy.sparse.csgraph import connected_components

            nodes_list = list(G.nodes)
            index = {n: i for i, n in enumerate(nodes_list)}
            rows = np.fromiter((index[u] for u, v in G.edges()), dtype=np.int32, count=G.number_of_edges())
            cols = np.fromiter((index[v] for u, v in G.edges()), dtype=np.int32, count=G.number_of_edges())
            mat = csr_matrix((np.ones(len(rows), dtype=np.int8), (rows, cols)),
                             shape=(len(nodes_list), len(nodes_list)))
            n_comp, labels = connected_components(mat, directed=True, connection="strong")
            sizes = np.bincount(labels)
            biggest = int(sizes.argmax())
            keep = {nodes_list[i] for i in np.flatnonzero(labels == biggest)}
            print(f"      scipy SCC: {n_comp:,} components, largest={len(keep):,}")
        except Exception as exc:  # fall back to networkx
            print(f"      scipy SCC unavailable ({exc}); falling back to networkx")
            comps = sorted(nx.strongly_connected_components(G), key=len, reverse=True)
    else:
        comps = sorted(nx.strongly_connected_components(G), key=len, reverse=True)

    if comps is not None:
        if not comps or len(comps[0]) < args.min_scc:
            sys.exit(f"largest SCC has {len(comps[0]) if comps else 0} nodes, below --min-scc={args.min_scc}")
        keep = set(comps[0])
    if len(keep) < args.min_scc:
        sys.exit(f"largest SCC has {len(keep)} nodes, below --min-scc={args.min_scc}")
    H = G.subgraph(keep).copy()
    n_scc = len(comps) if comps is not None else n_comp
    largest = len(comps[0]) if comps is not None else len(keep)
    print(f"      kept n={H.number_of_nodes():,} m={H.number_of_edges():,} "
          f"({n_scc:,} SCCs total, largest={largest:,})")

    print("[3/4] Remap to dense ids and export CSV")
    nodes = list(H.nodes)
    nodes.sort()
    idx = {osm_id: i for i, osm_id in enumerate(nodes)}
    node_rows = [
        {
            "id": idx[n],
            "osm_id": int(n),
            "lat": float(H.nodes[n]["y"] if "y" in H.nodes[n] else H.nodes[n]["lat"]),
            "lon": float(H.nodes[n]["x"] if "x" in H.nodes[n] else H.nodes[n]["lon"]),
        }
        for n in nodes
    ]

    # Travel-time weights: speed by highway class, with an optional peak-hour factor.
    SPEED_KMH = {"motorway": 90, "motorway_link": 60, "trunk": 80, "trunk_link": 55,
                 "primary": 60, "primary_link": 45, "secondary": 50, "secondary_link": 40,
                 "tertiary": 40, "tertiary_link": 35, "unclassified": 35, "residential": 30,
                 "living_street": 15, "service": 15}
    PEAK_FACTOR = {"motorway": 0.85, "motorway_link": 0.7, "trunk": 0.80, "trunk_link": 0.65,
                   "primary": 0.70, "primary_link": 0.6, "secondary": 0.60, "secondary_link": 0.55,
                   "tertiary": 0.50, "tertiary_link": 0.5, "unclassified": 0.45,
                   "residential": 0.40, "living_street": 0.45, "service": 0.45}

    def edge_weight(length_m: float, highway: str) -> float:
        if args.weight_mode == "length":
            return length_m
        speed = SPEED_KMH.get(highway, 30)
        if args.weight_mode == "time_peak":
            speed *= PEAK_FACTOR.get(highway, 0.45)
        return length_m / (speed / 3.6)

    # Parallel edges (rare after simplification) collapse to the shortest one.
    best: dict[tuple[int, int], tuple[float, float]] = {}
    for u, v, data in H.edges(data=True):
        a, b = idx[u], idx[v]
        if a == b:
            continue
        length_m = float(data.get("length", 0.0))
        if length_m <= 0:
            continue
        w = edge_weight(length_m, str(data.get("highway", "")))
        key = (a, b)
        if key not in best or w < best[key][0]:
            best[key] = (w, length_m)
    edge_rows = [{"u": a, "v": b, "length_m": w, "physical_m": pl}
                 for (a, b), (w, pl) in best.items()]

    nodes_df = pd.DataFrame(node_rows)
    edges_df = pd.DataFrame(edge_rows)
    nodes_df.to_csv(out_dir / f"{args.city}_nodes.csv", index=False)
    edges_df.to_csv(out_dir / f"{args.city}_edges.csv", index=False)

    # Sanity: ids dense, no self loops, all endpoints exist.
    assert nodes_df["id"].tolist() == list(range(len(nodes_df))), "node ids must be 0..n-1"
    assert edges_df["u"].between(0, len(nodes_df) - 1).all()
    assert edges_df["v"].between(0, len(nodes_df) - 1).all()
    assert (edges_df["u"] != edges_df["v"]).all()

    print("[4/4] Stats")
    deg_out = edges_df.groupby("u").size()
    reciprocal = len(set(zip(edges_df["u"], edges_df["v"])) & set(zip(edges_df["v"], edges_df["u"])))
    stats = {
        "city": args.city,
        "source_pbf": args.pbf,
        "bbox_lonlat": bbox,
        "network_type": args.network_type,
        "simplify": not args.no_simplify,
        "crs": "EPSG:4326",
        "weight": args.weight_mode if args.weight_mode == "length" else f"{args.weight_mode} (seconds)",
        "nodes": int(len(nodes_df)),
        "edges_directed": int(len(edges_df)),
        "sccs_total": int(len(comps)) if comps is not None else int(n_comp),
        "largest_scc": int(len(comps[0])) if comps is not None else int(len(keep)),
        "reciprocal_edge_pairs": int(reciprocal),
        "avg_out_degree": float(deg_out.mean()),
        "max_out_degree": int(deg_out.max()),
        "length_m": {
            "mean": float(edges_df["length_m"].mean()),
            "p50": float(edges_df["length_m"].median()),
            "p95": float(edges_df["length_m"].quantile(0.95)),
            "max": float(edges_df["length_m"].max()),
        },
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    (out_dir / f"{args.city}_graph.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(stats, indent=2, ensure_ascii=False))
    print(f"OK -> {out_dir}/{args.city}_nodes.csv, {out_dir}/{args.city}_edges.csv")


if __name__ == "__main__":
    main()
