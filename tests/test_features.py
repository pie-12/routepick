"""Tests for canonical feature computation in pipeline/features.py."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pipeline.features import CityContext
from scripts.holdout_eval import features_of

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
QUERIES = ROOT / "data" / "queries" / "da_nang_queries_3k.csv"


def _require_da_nang() -> Path:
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
    return q_path


def test_da_nang_features_schema_and_landmark_order() -> None:
    q_path = _require_da_nang()
    ctx = CityContext(PROC, "da_nang")
    q = pd.read_csv(q_path).head(100)

    df = ctx.features(q["source"], q["target"])
    feats = features_of(df)

    assert len(feats) == 38, f"Expected 38 features, got {len(feats)}: {feats}"

    forbidden_exact = {"path_length_m", "label"}
    assert not (set(df.columns) & forbidden_exact)
    assert not any(c.startswith(("t_", "nodes_")) for c in df.columns)
    assert not (set(feats) & forbidden_exact)
    assert not any(c.startswith(("t_", "nodes_")) for c in feats)

    lm_cols = [f"lm_{i}" for i in range(1, 17)]
    assert all(c in df.columns for c in lm_cols)
    lm_vals = df[lm_cols].to_numpy(dtype=float)
    assert np.all(np.isfinite(lm_vals)), "NaN or inf found in lm_1..lm_16"

    # Permutation invariance: lm_1..lm_16 must be sorted descending per row.
    assert np.all(lm_vals[:, :-1] >= lm_vals[:, 1:]), "lm_1..lm_16 are not descending"
