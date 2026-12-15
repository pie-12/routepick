"""Unit tests for v2 scale-free and graph-context feature transformations."""
from __future__ import annotations

import copy
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pipeline.features import CityContext
from pipeline.features_v2 import (
    FORBIDDEN_V1_EXACT,
    FORBIDDEN_V1_PREFIXES,
    G_EXTRA_COLUMNS,
    VARIANTS,
    add_v2_columns,
    variant_columns,
)

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"


def _synthetic_v1_df(n: int = 12, seed: int = 11) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    eucl = rng.uniform(500.0, 25000.0, size=n)
    dx = rng.uniform(-10000.0, 10000.0, size=n)
    dy = rng.uniform(-10000.0, 10000.0, size=n)
    deg_s = rng.integers(1, 5, size=n).astype(float)
    deg_t = rng.integers(1, 5, size=n).astype(float)
    deg_min = np.minimum(deg_s, deg_t)
    deg_max = np.maximum(deg_s, deg_t)
    mean_e = 100.0

    raw_lb = rng.uniform(400.0, 28000.0, size=(n, 16))
    lb_sorted = np.sort(raw_lb, axis=1)[:, ::-1]

    data: dict[str, np.ndarray] = {
        "query_id": np.arange(n),
        "source": np.arange(n),
        "target": np.arange(n) + 10,
        "bucket": np.where(eucl < 2000, "near", np.where(eucl < 10000, "mid", "far")),
        "euclidean_m": eucl,
        "dx_m": dx,
        "dy_m": dy,
        "abs_dx": np.abs(dx),
        "abs_dy": np.abs(dy),
        "log_euclidean": np.log1p(eucl),
        "degree_src": deg_s,
        "degree_dst": deg_t,
        "deg_min": deg_min,
        "deg_max": deg_max,
        "deg_ratio": deg_min / deg_max,
        "nb_deg_src": rng.uniform(1.5, 4.0, size=n),
        "nb_deg_dst": rng.uniform(1.5, 4.0, size=n),
        "edge_len_src": rng.uniform(30.0, 200.0, size=n),
        "edge_len_dst": rng.uniform(30.0, 200.0, size=n),
        "hops_estimate": eucl / mean_e,
    }
    for k in range(16):
        data[f"lm_{k + 1}"] = lb_sorted[:, k]
    data["lb_max"] = lb_sorted[:, 0]
    data["lb_mean"] = raw_lb.mean(axis=1)
    data["lb_std"] = raw_lb.std(axis=1)
    data["lb_over_euclid"] = data["lb_max"] / eucl
    data["euclid_over_lb"] = eucl / data["lb_max"]
    data["lb_hops"] = data["lb_max"] / mean_e
    return pd.DataFrame(data)


def _synthetic_gf() -> dict:
    return {
        "slug": "synthetic",
        "g_log_n": 10.5,
        "g_mean_edge_len": 100.0,
        "g_oneway_share": 0.25,
        "g_deg3plus_share": 0.62,
        "g_diam_m": 40000.0,
        "g_lbtight": 1.12,
        "n_pairs": 500,
        "computed_at": "2026-12-15T21:00:00+0700",
    }


def test_variant_columns_counts_and_no_absolute_meters_in_v1() -> None:
    v0 = variant_columns("V0")
    v1 = variant_columns("V1")
    v1a = variant_columns("V1a")
    v2 = variant_columns("V2")

    assert len(v0) == 38
    assert len(v1) == 18
    assert len(v1a) == 19
    assert len(v2) == 23

    assert v1a == v1 + ["log_euclidean"]
    assert v2 == v1a + ["g_log_n", "g_lbtight", "g_oneway_share", "g_mean_edge_len"]

    # V1 must contain zero absolute-meter columns
    for col in v1:
        assert col not in FORBIDDEN_V1_EXACT, f"Forbidden meter column '{col}' in V1"
        assert not col.startswith(FORBIDDEN_V1_PREFIXES), f"Forbidden prefix column '{col}' in V1"

    # Extra graph columns are kept in table only, never in model features
    for extra_col in G_EXTRA_COLUMNS:
        for name in VARIANTS:
            assert extra_col not in variant_columns(name)

    with pytest.raises(ValueError):
        variant_columns("V99")


def test_add_v2_columns_is_pure_and_exact() -> None:
    df = _synthetic_v1_df(10)
    gf = _synthetic_gf()
    df_before = df.copy(deep=True)
    gf_before = copy.deepcopy(gf)

    out = add_v2_columns(df, gf)

    # Purity: inputs untouched
    pd.testing.assert_frame_equal(df, df_before)
    assert gf == gf_before

    # Mutating output does not mutate input
    out.loc[0, "euclidean_m"] = -999.0
    assert df.loc[0, "euclidean_m"] == df_before.loc[0, "euclidean_m"]

    out2 = add_v2_columns(df, gf)
    assert np.allclose(out2["s_euclid_over_diam"], df["euclidean_m"] / gf["g_diam_m"])
    assert np.allclose(out2["s_log_hops"], np.log1p(df["hops_estimate"]))
    for k in range(1, 5):
        assert np.allclose(out2[f"s_lm{k}_over_euclid"], df[f"lm_{k}"] / df["euclidean_m"])
    assert np.allclose(out2["s_lbmean_over_euclid"], df["lb_mean"] / df["euclidean_m"])

    # Extra graph columns exist on table
    assert np.allclose(out2["g_diam_m"], gf["g_diam_m"])
    assert np.allclose(out2["g_deg3plus_share"], gf["g_deg3plus_share"])
    assert variant_columns("V0", out2) == variant_columns("V0")


def test_add_v2_columns_nan_and_inf_sanitization_counted() -> None:
    df = _synthetic_v1_df(6)
    gf = _synthetic_gf()
    gf["g_lbtight"] = None  # 6 NaN cells in g_lbtight
    df.loc[0, "euclidean_m"] = 0.0  # triggers NaN in 5 ratios (s_lm1..4, s_lbmean)
    df.loc[1, "deg_ratio"] = np.nan
    df.loc[2, "euclid_over_lb"] = np.inf
    df.loc[3, "lb_over_euclid"] = -np.inf

    out = add_v2_columns(df, gf)

    for v in VARIANTS:
        mat = out[variant_columns(v, out)].to_numpy(dtype=float)
        assert np.all(np.isfinite(mat)), f"Non-finite values found in {v}"

    assert out.attrs["n_replaced"] == 6 + 5 + 3
    assert out.attrs["replaced_by_col"]["g_lbtight"] == 6


def test_add_v2_columns_landmark_permutation_invariance(tmp_path: Path) -> None:
    # 1. Direct permutation of lm_1..lm_16 columns on DataFrame
    df = _synthetic_v1_df(15, seed=23)
    gf = _synthetic_gf()
    base_out = add_v2_columns(df, gf)

    rng = np.random.default_rng(99)
    perm = rng.permutation(16)
    df_perm = df.copy(deep=True)
    orig_lm = df[[f"lm_{k + 1}" for k in range(16)]].to_numpy()
    for k in range(16):
        df_perm[f"lm_{k + 1}"] = orig_lm[:, perm[k]]

    perm_out = add_v2_columns(df_perm, gf)
    for v in ("V1", "V1a", "V2"):
        cols = variant_columns(v)
        np.testing.assert_allclose(
            base_out[cols].to_numpy(),
            perm_out[cols].to_numpy(),
            rtol=1e-12,
            atol=1e-12,
        )

    # 2. End-to-end CityContext landmark-pair permutation invariance
    nodes = pd.DataFrame(
        {
            "id": [0, 1, 2, 3],
            "osm_id": [10, 11, 12, 13],
            "lat": [16.00, 16.02, 16.05, 16.08],
            "lon": [108.10, 108.12, 108.15, 108.19],
        }
    )
    edges = pd.DataFrame(
        {
            "u": [0, 1, 2, 3],
            "v": [1, 2, 3, 0],
            "length_m": [2500.0, 3800.0, 4200.0, 9500.0],
        }
    )
    lm_data: dict[str, np.ndarray] = {"node": np.array([0, 1, 2, 3])}
    for i in range(4):
        lm_data[f"l{i}_out"] = rng.uniform(0.0, 12000.0, size=4)
        lm_data[f"l{i}_in"] = rng.uniform(0.0, 12000.0, size=4)
    lm_df = pd.DataFrame(lm_data)

    city_a, city_b = "mini_a", "mini_b"
    nodes.to_csv(tmp_path / f"{city_a}_nodes.csv", index=False)
    edges.to_csv(tmp_path / f"{city_a}_edges.csv", index=False)
    lm_df.to_csv(tmp_path / f"{city_a}_landmarks.csv", index=False)

    perm4 = [2, 0, 3, 1]
    lm_perm_data: dict[str, np.ndarray] = {"node": np.array([0, 1, 2, 3])}
    for new_i, old_i in enumerate(perm4):
        lm_perm_data[f"l{new_i}_out"] = lm_data[f"l{old_i}_out"]
        lm_perm_data[f"l{new_i}_in"] = lm_data[f"l{old_i}_in"]
    nodes.to_csv(tmp_path / f"{city_b}_nodes.csv", index=False)
    edges.to_csv(tmp_path / f"{city_b}_edges.csv", index=False)
    pd.DataFrame(lm_perm_data).to_csv(tmp_path / f"{city_b}_landmarks.csv", index=False)

    ctx_a = CityContext(tmp_path, city_a)
    ctx_b = CityContext(tmp_path, city_b)
    src = np.array([0, 1, 0, 2])
    dst = np.array([3, 3, 2, 1])

    v2_a = add_v2_columns(ctx_a.features(src, dst), gf)
    v2_b = add_v2_columns(ctx_b.features(src, dst), gf)
    for col in variant_columns("V2"):
        np.testing.assert_allclose(v2_a[col].to_numpy(), v2_b[col].to_numpy(), rtol=1e-12, atol=1e-12)
