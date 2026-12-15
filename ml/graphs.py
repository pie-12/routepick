"""Registry of every graph and dataset file used by the v2 experiments.

One place for names, so scripts do not hard-code lists (as scripts/holdout_eval.py
does for v1). The four legacy graphs keep their original file names; the five
new ones follow the v2 convention.

    from ml.graphs import GRAPHS, ALL, OLD, NEW, path

    path("ha_noi_big", "dev_feat")      -> data/processed/ha_noi_big_features_3k.csv
    path("hue", "hold2_runs")           -> data/benchmarks/hue_hold2_runs.csv
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
BENCH = ROOT / "data" / "benchmarks"

# bbox = lon_min, lat_min, lon_max, lat_max. New bboxes are first guesses: S02 must
# check node counts and adjust (target 30k-200k nodes, >=90% kept after SCC).
GRAPHS: dict[str, dict] = {
    "da_nang": {
        "label": "Da Nang", "legacy": True, "bbox": (107.90, 15.95, 108.35, 16.15),
        "dev_q": "da_nang_queries_3k.csv", "dev_runs": "da_nang_runs_3k.csv", "dev_feat": "da_nang_features_3k.csv",
        "hold1_q": "da_nang_holdout_queries.csv", "hold1_runs": "da_nang_holdout_runs.csv",
        "hold1_feat": "da_nang_holdout_features.csv",
    },
    "ha_noi": {
        "label": "Ha Noi", "legacy": True, "bbox": (105.70, 20.90, 105.95, 21.15),
        "dev_q": "ha_noi_queries_3k.csv", "dev_runs": "ha_noi_runs_3k.csv", "dev_feat": "ha_noi_features_3k.csv",
        "hold1_q": "ha_noi_holdout_queries.csv", "hold1_runs": "ha_noi_holdout_runs.csv",
        "hold1_feat": "ha_noi_holdout_features.csv",
    },
    "ha_noi_big": {
        "label": "Ha Noi extended", "legacy": True, "bbox": (105.62, 20.82, 106.02, 21.22),
        "dev_q": "ha_noi_big_queries_3k.csv", "dev_runs": "ha_noi_big_runs_3k.csv",
        "dev_feat": "ha_noi_big_features_3k.csv",
        "hold1_q": "ha_noi_big_holdout_queries.csv", "hold1_runs": "ha_noi_big_holdout_runs.csv",
        "hold1_feat": "ha_noi_big_holdout_features.csv",
    },
    "vn_north": {
        "label": "Northern Vietnam", "legacy": True, "bbox": (105.40, 20.50, 106.21, 21.30),
        "dev_q": "vn_north_queries.csv", "dev_runs": "vn_north_runs.csv", "dev_feat": "vn_north_features.csv",
        "hold1_q": "vn_north_holdout_queries.csv", "hold1_runs": "vn_north_holdout_runs.csv",
        "hold1_feat": "vn_north_holdout_features.csv",
    },
    "hai_phong": {"label": "Hai Phong", "legacy": False, "bbox": (106.50, 20.72, 106.85, 20.98)},
    "hue": {"label": "Hue", "legacy": False, "bbox": (107.35, 16.23, 107.80, 16.63)},
    "can_tho": {
        "label": "Can Tho", "legacy": False, "bbox": (105.55, 9.85, 106.00, 10.25),
        "excluded": True,  # S02: 17,204 nodes (< 25k) even after +0.05 deg bbox expansion
    },
    "nha_trang": {
        "label": "Nha Trang", "legacy": False, "bbox": (109.00, 12.05, 109.40, 12.50),
        "excluded": True,  # S02: 18,505 nodes (< 25k) even after +0.05 deg bbox expansion
    },
    "ho_chi_minh": {"label": "Ho Chi Minh (core)", "legacy": False, "bbox": (106.60, 10.68, 106.90, 10.92)},
}

OLD = [g for g, v in GRAPHS.items() if v["legacy"]]
NEW = [g for g, v in GRAPHS.items() if not v["legacy"] and not v.get("excluded")]
ALL = OLD + NEW

# kind -> (directory, v2 file-name template). Legacy overrides live in GRAPHS[slug].
_TEMPLATES = {
    "nodes": (PROC, "{g}_nodes.csv"),
    "edges": (PROC, "{g}_edges.csv"),
    "graph_json": (PROC, "{g}_graph.json"),
    "landmarks": (PROC, "{g}_landmarks.csv"),
    "graphfeat": (PROC, "{g}_graphfeat.json"),
    "dev_q": (PROC, "{g}_dev_queries.csv"),
    "dev_runs": (BENCH, "{g}_dev_runs.csv"),
    "dev_feat": (PROC, "{g}_dev_features.csv"),
    "hold1_q": (PROC, "{g}_holdout_queries.csv"),
    "hold1_runs": (BENCH, "{g}_holdout_runs.csv"),
    "hold1_feat": (PROC, "{g}_holdout_features.csv"),
    "hold2_q": (PROC, "{g}_hold2_queries.csv"),
    "hold2_runs": (BENCH, "{g}_hold2_runs.csv"),
    "hold2_feat": (PROC, "{g}_hold2_features.csv"),
    "hold2u_q": (PROC, "{g}_hold2u_queries.csv"),
    "hold2u_runs": (BENCH, "{g}_hold2u_runs.csv"),
    "hold2u_feat": (PROC, "{g}_hold2u_features.csv"),
}
_BENCH_KINDS = {"dev_runs", "hold1_runs", "hold2_runs", "hold2u_runs"}


def path(slug: str, kind: str) -> Path:
    """Absolute path of a dataset file. Legacy graphs use their original names."""
    if slug not in GRAPHS:
        raise KeyError(f"unknown graph '{slug}'; known: {ALL}")
    if kind not in _TEMPLATES:
        raise KeyError(f"unknown kind '{kind}'; known: {sorted(_TEMPLATES)}")
    legacy_name = GRAPHS[slug].get(kind)
    if legacy_name:
        return (BENCH if kind in _BENCH_KINDS else PROC) / legacy_name
    directory, template = _TEMPLATES[kind]
    return directory / template.format(g=slug)


def exists(slug: str, kind: str) -> bool:
    return path(slug, kind).exists()


if __name__ == "__main__":
    for g in ALL:
        have = [k for k in _TEMPLATES if exists(g, k)]
        print(f"{g:12s} {len(have):2d}/{len(_TEMPLATES)}  {' '.join(have)}")
