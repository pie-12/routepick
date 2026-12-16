"""API features must equal the training features (dev_feat) for the same queries.

The demo computes features live with `CityContext.features` + `add_v2_columns`;
the model was trained on `<graph>_dev_features.csv` passed through `add_v2_columns`.
Any drift between the two would silently feed the model out-of-distribution
inputs, so 20 dev queries per graph are compared to 1e-6.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from ml.graphs import path
from pipeline.features_v2 import add_v2_columns

main = pytest.importorskip("api.main")

GRAPHS_UNDER_TEST = ["da_nang", "ha_noi", "hue", "ha_noi_big"]
N_QUERIES = 20
TOL = 1e-6


@pytest.mark.parametrize("graph", GRAPHS_UNDER_TEST)
def test_api_features_match_dev_features(graph: str) -> None:
    if not main.is_deployed(graph):
        pytest.skip(f"{graph} is not deployed (graph files or ml/models/{graph}_deploy_v2 missing)")
    feat_path = path(graph, "dev_feat")
    gf_path = path(graph, "graphfeat")
    if not feat_path.exists() or not gf_path.exists():
        pytest.skip(f"missing dev features or graphfeat for {graph}")

    cfg = main.deploy_config(graph)
    cols = list(cfg["columns"])
    gf = json.loads(gf_path.read_text(encoding="utf-8"))
    raw = pd.read_csv(feat_path)
    train = add_v2_columns(raw, gf)
    sample = train.sample(n=N_QUERIES, random_state=0)

    ctx = main.context(graph)
    for _, r in sample.iterrows():
        live = main.query_features(graph, ctx, cfg, int(r["source"]), int(r["target"]))
        got = live[cols].to_numpy(dtype=float)[0]
        want = r[cols].to_numpy(dtype=float)
        assert np.allclose(got, want, rtol=0.0, atol=TOL), {
            c: (g, w) for c, g, w in zip(cols, got, want) if abs(g - w) > TOL
        }
