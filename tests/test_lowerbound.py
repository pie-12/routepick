"""Tests that ALT landmark lower bounds are admissible against true Dijkstra distances."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra

from pipeline.features import CityContext

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
QUERIES = ROOT / "data" / "queries" / "da_nang_queries_3k.csv"


def test_landmark_lower_bound_admissible() -> None:
    q_path = QUERIES if QUERIES.exists() else PROC / "da_nang_queries_3k.csv"
    needed = [
        PROC / "da_nang_nodes.csv",
        PROC / "da_nang_edges.csv",
        PROC / "da_nang_landmarks.csv",
        q_path,
    ]
    missing = [str(p.relative_to(ROOT)) for p in needed if not p.exists()]
    if missing:
        pytest.skip(f"Missing Da Nang data files: {', '.join(missing)}")

    nodes = pd.read_csv(PROC / "da_nang_nodes.csv")
    edges = pd.read_csv(PROC / "da_nang_edges.csv")
    n = len(nodes)
    graph = csr_matrix(
        (edges["length_m"].to_numpy(dtype=float), (edges["u"].to_numpy(dtype=int), edges["v"].to_numpy(dtype=int))),
        shape=(n, n),
    )

    q = pd.read_csv(q_path).head(50)
    ctx = CityContext(PROC, "da_nang")
    feat = ctx.features(q["source"], q["target"])
    lb_max = feat["lb_max"].to_numpy(dtype=float)

    assert np.all(lb_max >= 0.0), "lb_max must be non-negative"

    sources = q["source"].to_numpy(dtype=int)
    targets = q["target"].to_numpy(dtype=int)
    unique_sources, inv = np.unique(sources, return_inverse=True)
    dist_matrix = dijkstra(graph, directed=True, indices=unique_sources)
    true_d = dist_matrix[inv, targets]

    finite = np.isfinite(true_d)
    assert np.all(lb_max[finite] <= true_d[finite] + 1e-6), "Admissibility violated: lb_max > true_d"
