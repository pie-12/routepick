"""Graph-level summary features for cross-city pooled algorithm selection.

Why this exists: a model trained across several cities needs coarse context
about each road network (size, mean segment length, one-way street share,
bounding-box diameter, and landmark lower-bound tightness) without running any
online shortest-path search. Results are persisted once per graph to
`path(slug, "graphfeat")` and reused during offline feature construction and
live API serving.

Usage:
    python pipeline/graph_features.py --graphs da_nang,ha_noi,ha_noi_big,vn_north
    python pipeline/graph_features.py --graphs all
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.graphs import ALL, GRAPHS, OLD, path  # noqa: E402
from pipeline.features import CityContext, haversine_m  # noqa: E402

SAMPLE_PAIRS = 500
SAMPLE_SEED = 7
MIN_PAIR_DIST_M = 100.0


def parse_graphs_arg(raw: str) -> list[str]:
    token = raw.strip()
    if token == "all":
        return list(ALL)
    if token == "old":
        return list(OLD)
    slugs = [s.strip() for s in token.split(",") if s.strip()]
    unknown = [s for s in slugs if s not in GRAPHS]
    if unknown:
        raise ValueError(f"Unknown graph slug(s): {unknown}; valid: {ALL}")
    return slugs


def _sample_lbtight(
    ctx: CityContext,
    n_pairs: int = SAMPLE_PAIRS,
    seed: int = SAMPLE_SEED,
    min_dist_m: float = MIN_PAIR_DIST_M,
) -> tuple[float | None, int]:
    if ctx.landmarks is None or not ctx.lb_cols or ctx.n_nodes < 2:
        return None, 0

    lat = ctx.lat.to_numpy(dtype=float)
    lon = ctx.lon.to_numpy(dtype=float)
    rng = np.random.default_rng(seed)

    s_parts: list[np.ndarray] = []
    t_parts: list[np.ndarray] = []
    collected = 0
    batch_size = max(1024, n_pairs * 2)

    for _ in range(200):
        if collected >= n_pairs:
            break
        cs = rng.integers(0, ctx.n_nodes, size=batch_size)
        ct = rng.integers(0, ctx.n_nodes, size=batch_size)
        diff = cs != ct
        if not np.any(diff):
            continue
        cs, ct = cs[diff], ct[diff]
        dist = haversine_m(lat[cs], lon[cs], lat[ct], lon[ct])
        valid = dist >= min_dist_m
        if np.any(valid):
            s_parts.append(cs[valid])
            t_parts.append(ct[valid])
            collected += int(np.sum(valid))

    if collected == 0:
        return None, 0

    s_sel = np.concatenate(s_parts)[:n_pairs]
    t_sel = np.concatenate(t_parts)[:n_pairs]
    feats = ctx.features(s_sel, t_sel)
    if "lb_over_euclid" not in feats.columns:
        return None, 0
    ratios = feats["lb_over_euclid"].to_numpy(dtype=float)
    finite = ratios[np.isfinite(ratios)]
    if len(finite) == 0:
        return None, int(len(s_sel))
    return float(np.median(finite)), int(len(s_sel))


def compute_graph_features(slug: str) -> dict:
    """Compute graph-level invariants for `slug` without running any search."""
    nodes_path = path(slug, "nodes")
    edges_path = path(slug, "edges")
    if not nodes_path.exists() or not edges_path.exists():
        raise FileNotFoundError(
            f"Missing nodes/edges for '{slug}' ({nodes_path}, {edges_path})"
        )

    ctx = CityContext(nodes_path.parent, slug)
    edges = pd.read_csv(edges_path)

    n_nodes = int(ctx.n_nodes)
    n_edges = int(len(edges))
    g_log_n = float(np.log(n_nodes)) if n_nodes > 0 else 0.0
    g_mean_edge_len = float(edges["length_m"].mean()) if n_edges > 0 else 0.0

    if n_edges > 0:
        u = edges["u"].to_numpy(dtype=np.int64)
        v = edges["v"].to_numpy(dtype=np.int64)
        stride = max(n_nodes, int(max(u.max(), v.max())) + 1)
        fwd_unique = np.unique(u * stride + v)
        rev_codes = v * stride + u
        has_reverse = np.isin(rev_codes, fwd_unique)
        g_oneway_share = float(np.mean(~has_reverse))
    else:
        g_oneway_share = 0.0

    g_deg3plus_share = float(np.mean(ctx.degree.to_numpy(dtype=float) >= 3.0)) if n_nodes > 0 else 0.0

    lat = ctx.lat.to_numpy(dtype=float)
    lon = ctx.lon.to_numpy(dtype=float)
    g_diam_m = float(
        haversine_m(float(lat.min()), float(lon.min()), float(lat.max()), float(lon.max()))
    )

    g_lbtight, n_pairs = _sample_lbtight(ctx)

    return {
        "slug": slug,
        "n_nodes": n_nodes,
        "n_edges": n_edges,
        "g_log_n": g_log_n,
        "g_mean_edge_len": g_mean_edge_len,
        "g_oneway_share": g_oneway_share,
        "g_deg3plus_share": g_deg3plus_share,
        "g_diam_m": g_diam_m,
        "g_lbtight": g_lbtight,
        "n_pairs": n_pairs,
        "computed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Compute graph-level summary features.")
    p.add_argument(
        "--graphs",
        required=True,
        help="Comma-separated graph slugs, 'old' (4 legacy graphs), or 'all' (9 graphs).",
    )
    return p.parse_args()


def main() -> None:
    args = parse_args()
    slugs = parse_graphs_arg(args.graphs)
    for slug in slugs:
        gf = compute_graph_features(slug)
        out_path = path(slug, "graphfeat")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(gf, indent=2, ensure_ascii=False), encoding="utf-8")
        lb_txt = f"{gf['g_lbtight']:.4f}" if gf["g_lbtight"] is not None else "null"
        print(
            f"[{slug:12s}] n={gf['n_nodes']:7,d} m={gf['n_edges']:7,d} "
            f"log_n={gf['g_log_n']:.3f} mean_e={gf['g_mean_edge_len']:.1f}m "
            f"oneway={gf['g_oneway_share']:.3f} deg3+={gf['g_deg3plus_share']:.3f} "
            f"diam={gf['g_diam_m']/1000.0:.2f}km lbtight={lb_txt} (pairs={gf['n_pairs']}) -> {out_path}"
        )


if __name__ == "__main__":
    main()
