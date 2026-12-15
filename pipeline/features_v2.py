"""Scale-free per-query and graph-context feature transformations (v2).

Why this exists: v1 features include raw meter quantities (`euclidean_m`,
`dx_m`, `lm_1..lm_16`, `edge_len_*`) that lock a classifier to the spatial
scale of its training city. `add_v2_columns` is a pure transformation on top of
a v1 feature DataFrame and a precomputed `graphfeat` dictionary so that both
offline pooled training and live FastAPI inference share the exact same logic
without re-reading graph files.

Usage (verification CLI):
    python pipeline/features_v2.py --graphs old
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

logger = logging.getLogger(__name__)

_SKIP_V1 = {
    "query_id",
    "source",
    "target",
    "bucket",
    "label",
    "best_ms",
    "second_ms",
    "margin",
    "path_length_m",
    "detour_ratio",
    "oracle_speedup",
}

V0_COLUMNS: tuple[str, ...] = (
    "euclidean_m",
    "dx_m",
    "dy_m",
    "abs_dx",
    "abs_dy",
    "log_euclidean",
    "degree_src",
    "degree_dst",
    "deg_min",
    "deg_max",
    "deg_ratio",
    "nb_deg_src",
    "nb_deg_dst",
    "edge_len_src",
    "edge_len_dst",
    "hops_estimate",
    *(f"lm_{k}" for k in range(1, 17)),
    "lb_max",
    "lb_mean",
    "lb_std",
    "lb_over_euclid",
    "euclid_over_lb",
    "lb_hops",
)

S_COLUMNS: tuple[str, ...] = (
    "s_euclid_over_diam",
    "s_log_hops",
    "s_lm1_over_euclid",
    "s_lm2_over_euclid",
    "s_lm3_over_euclid",
    "s_lm4_over_euclid",
    "s_lbmean_over_euclid",
)

V1_BASE_COLUMNS: tuple[str, ...] = (
    "degree_src",
    "degree_dst",
    "deg_min",
    "deg_max",
    "deg_ratio",
    "nb_deg_src",
    "nb_deg_dst",
    "hops_estimate",
    "lb_over_euclid",
    "euclid_over_lb",
    "lb_hops",
)

G_MODEL_COLUMNS: tuple[str, ...] = (
    "g_log_n",
    "g_lbtight",
    "g_oneway_share",
    "g_mean_edge_len",
)

G_EXTRA_COLUMNS: tuple[str, ...] = (
    "g_diam_m",
    "g_deg3plus_share",
)

G_ALL_COLUMNS: tuple[str, ...] = G_MODEL_COLUMNS + G_EXTRA_COLUMNS

V1_COLUMNS: tuple[str, ...] = V1_BASE_COLUMNS + S_COLUMNS
V1A_COLUMNS: tuple[str, ...] = V1_COLUMNS + ("log_euclidean",)
V2_COLUMNS: tuple[str, ...] = V1A_COLUMNS + G_MODEL_COLUMNS

VARIANTS: tuple[str, ...] = ("V0", "V1", "V1a", "V2")

FORBIDDEN_V1_EXACT: frozenset[str] = frozenset(
    {
        "euclidean_m",
        "dx_m",
        "dy_m",
        "abs_dx",
        "abs_dy",
        "log_euclidean",
        "lb_max",
        "lb_mean",
        "lb_std",
    }
)
FORBIDDEN_V1_PREFIXES: tuple[str, ...] = ("edge_len_", "lm_")


def features_of_v1(df: pd.DataFrame) -> list[str]:
    """Replicate `scripts/holdout_eval.py::features_of` without importing it."""
    return [
        c
        for c in df.columns
        if c not in _SKIP_V1
        and not c.startswith(("t_", "nodes_", "s_", "g_"))
        and pd.api.types.is_numeric_dtype(df[c])
    ]


def variant_columns(name: str, df: pd.DataFrame | None = None) -> list[str]:
    """Return ordered feature column names for `name` in {V0, V1, V1a, V2}."""
    if name == "V0":
        return features_of_v1(df) if df is not None else list(V0_COLUMNS)
    if name == "V1":
        return list(V1_COLUMNS)
    if name == "V1a":
        return list(V1A_COLUMNS)
    if name == "V2":
        return list(V2_COLUMNS)
    raise ValueError(f"Unknown variant '{name}'; expected one of {VARIANTS}")


def _landmark_columns(df: pd.DataFrame) -> list[str]:
    indexed: list[tuple[int, str]] = []
    for c in df.columns:
        if c.startswith("lm_"):
            suffix = c[3:]
            if suffix.isdigit():
                indexed.append((int(suffix), c))
    indexed.sort(key=lambda item: item[0])
    return [c for _, c in indexed]


def add_v2_columns(df: pd.DataFrame, gf: dict) -> pd.DataFrame:
    """Return a copy of `df` with scale-free `s_*` and graph-level `g_*` columns.

    Replaces any NaN or +/-inf values in numeric feature columns with 0.0 while
    recording replacement counts in `out.attrs['n_replaced']` and
    `out.attrs['replaced_by_col']`. Neither `df` nor `gf` is mutated.
    """
    out = df.copy(deep=True)

    eucl = out["euclidean_m"].to_numpy(dtype=float, copy=True)
    with np.errstate(divide="ignore", invalid="ignore"):
        eucl_denom = np.where(eucl == 0.0, np.nan, eucl)

        diam = gf.get("g_diam_m")
        diam_val = float(diam) if (diam is not None and float(diam) != 0.0) else np.nan
        out["s_euclid_over_diam"] = eucl / diam_val

        hops = out["hops_estimate"].to_numpy(dtype=float, copy=True)
        out["s_log_hops"] = np.where(hops > -1.0, np.log1p(hops), np.nan)

        lm_cols = _landmark_columns(out)
        if lm_cols:
            lm_mat = out[lm_cols].to_numpy(dtype=float, copy=True)
            # Sort finite rows descending so s_lm1..s_lm4 remain invariant even
            # if a caller permutes lm_* columns before calling add_v2_columns.
            finite_rows = np.all(np.isfinite(lm_mat), axis=1)
            lm_ordered = lm_mat.copy()
            if np.any(finite_rows):
                lm_ordered[finite_rows] = np.sort(lm_mat[finite_rows], axis=1)[:, ::-1]
            for k in range(1, 5):
                if k <= lm_ordered.shape[1]:
                    out[f"s_lm{k}_over_euclid"] = lm_ordered[:, k - 1] / eucl_denom
                else:
                    out[f"s_lm{k}_over_euclid"] = np.nan
        else:
            for k in range(1, 5):
                out[f"s_lm{k}_over_euclid"] = np.nan

        if "lb_mean" in out.columns:
            lb_mean = out["lb_mean"].to_numpy(dtype=float, copy=True)
            out["s_lbmean_over_euclid"] = lb_mean / eucl_denom
        elif lm_cols:
            out["s_lbmean_over_euclid"] = np.mean(lm_mat, axis=1) / eucl_denom
        else:
            out["s_lbmean_over_euclid"] = np.nan

    for col in G_ALL_COLUMNS:
        val = gf.get(col)
        out[col] = float(val) if val is not None else np.nan

    feat_cols = [
        c
        for c in out.columns
        if c not in _SKIP_V1
        and not c.startswith(("t_", "nodes_"))
        and pd.api.types.is_numeric_dtype(out[c])
    ]

    replaced_by_col: dict[str, int] = {}
    total_replaced = 0
    for c in feat_cols:
        arr = out[c].to_numpy(dtype=float, copy=True)
        bad = ~np.isfinite(arr)
        n_bad = int(np.sum(bad))
        if n_bad > 0:
            arr[bad] = 0.0
            replaced_by_col[c] = n_bad
            total_replaced += n_bad
        out[c] = arr

    out.attrs["n_replaced"] = total_replaced
    out.attrs["replaced_by_col"] = replaced_by_col
    if total_replaced > 0:
        logger.info(
            "add_v2_columns: replaced %d non-finite feature cells with 0.0 (%s)",
            total_replaced,
            replaced_by_col,
        )
    return out


def main() -> None:
    from ml.graphs import ALL, GRAPHS, OLD, exists, path

    p = argparse.ArgumentParser(description="Verify v2 feature construction on existing graphs.")
    p.add_argument("--graphs", default="old", help="'old', 'all', or comma-separated slugs.")
    p.add_argument("--splits", default="dev,hold1", help="Comma-separated splits to check.")
    args = p.parse_args()

    if args.graphs == "all":
        slugs = list(ALL)
    elif args.graphs == "old":
        slugs = list(OLD)
    else:
        slugs = [s.strip() for s in args.graphs.split(",") if s.strip()]
        for s in slugs:
            if s not in GRAPHS:
                raise SystemExit(f"Unknown graph '{s}'")

    splits = [s.strip() for s in args.splits.split(",") if s.strip()]

    for v in VARIANTS:
        cols = variant_columns(v)
        print(f"variant {v:3s}: {len(cols):2d} cols -> {', '.join(cols)}")

    for slug in slugs:
        gf_path = path(slug, "graphfeat")
        if not gf_path.exists():
            print(f"[{slug:12s}] missing {gf_path} (run pipeline/graph_features.py first)")
            continue
        gf = json.loads(gf_path.read_text(encoding="utf-8"))
        for sp in splits:
            kind = f"{sp}_feat"
            if not exists(slug, kind):
                continue
            raw = pd.read_csv(path(slug, kind))
            v2 = add_v2_columns(raw, gf)
            n_rep = v2.attrs.get("n_replaced", 0)
            rep_cols = v2.attrs.get("replaced_by_col", {})
            for v in VARIANTS:
                c = variant_columns(v, v2)
                mat = v2[c].to_numpy(dtype=float)
                if not np.all(np.isfinite(mat)):
                    raise RuntimeError(f"Non-finite values remain in {slug}/{sp}/{v}")
            print(
                f"[{slug:12s} {sp:5s}] rows={len(v2):5,d} cols={len(v2.columns):2d} "
                f"replaced_cells={n_rep} {rep_cols if n_rep else ''}"
            )


if __name__ == "__main__":
    main()
