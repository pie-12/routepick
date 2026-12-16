"""Unit tests for `ml/gate.py` (learned cost-aware linear gates G2 and G3)."""
from __future__ import annotations

import builtins
import sys
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.gate import (  # noqa: E402
    apply_gate,
    compute_theta,
    extract_gate_matrix,
    fit_ridge_linear,
    gate_columns,
    gate_g2_decide,
    gate_g2_single_fast,
    gate_g3_decide,
    gate_g3_single_fast,
    predict_logT,
    prepare_fast_params,
)


def test_gate_columns_variants() -> None:
    cols_v1a = gate_columns("V1a")
    cols_v2 = gate_columns("V2")
    assert cols_v1a == ["log_euclidean", "lb_over_euclid", "s_lm1_over_euclid"]
    assert cols_v2[:3] == cols_v1a
    assert len(cols_v2) == 7
    assert set(cols_v2[3:]) == {"g_log_n", "g_lbtight", "g_oneway_share", "g_mean_edge_len"}


def test_predict_logT_and_g2_branches() -> None:
    params = {
        "columns": ["log_euclidean", "lb_over_euclid", "s_lm1_over_euclid"],
        "coef": [0.8, 0.2, 0.0],
        "intercept": 0.0,
        "mean": [8.0, 1.2, 1.1],
        "scale": [1.0, 0.2, 0.2],
    }
    # Below threshold: x gives z = [-1, 0, 0] -> log_T = -0.8 -> T_hat = exp(-0.8) ~= 0.4493 ms < 1.0 ms
    x_low = np.array([7.0, 1.2, 1.1], dtype=np.float64)
    # Above threshold: x gives z = [+1, 0, 0] -> log_T = +0.8 -> T_hat = exp(+0.8) ~= 2.2255 ms > 1.0 ms
    x_high = np.array([9.0, 1.2, 1.1], dtype=np.float64)

    assert pytest.approx(predict_logT(params, x_low), rel=1e-9) == -0.8
    assert pytest.approx(predict_logT(params, x_high), rel=1e-9) == 0.8

    # Raw vector call `predict_logT(coef, z)`
    raw_coef = np.array([0.8, 0.2, 0.0], dtype=np.float64)
    assert pytest.approx(predict_logT(raw_coef, np.array([1.0, 0.0, 0.0])), rel=1e-9) == 0.8

    theta = 1.0
    assert gate_g2_decide(params, x_low, theta) is False
    assert gate_g2_decide(params, x_high, theta) is True

    batch = np.vstack([x_low, x_high])
    mask = gate_g2_decide(params, batch, theta)
    assert mask.dtype == bool
    assert mask.tolist() == [False, True]

    c, m, s, b = prepare_fast_params(params)
    assert gate_g2_single_fast(x_low, c, m, s, b, theta) is False
    assert gate_g2_single_fast(x_high, c, m, s, b, theta) is True


def test_theta_infinite_when_phi_or_h_nonpositive() -> None:
    assert compute_theta(0.051, phi_hat=0.0, h_hat=0.10) == float("inf")
    assert compute_theta(0.051, phi_hat=-0.15, h_hat=0.10) == float("inf")
    assert compute_theta(0.051, phi_hat=0.25, h_hat=0.0) == float("inf")
    assert compute_theta(0.051, phi_hat=0.25, h_hat=-0.02) == float("inf")
    assert compute_theta(0.051, phi_hat=float("nan"), h_hat=0.10) == float("inf")

    theta_pos = compute_theta(0.051, phi_hat=0.5, h_hat=0.10)
    assert pytest.approx(theta_pos, rel=1e-9) == 1.02

    # When theta = +inf, G2 must never invoke the selector model even for very large predicted T_base
    params = {
        "columns": ["log_euclidean"],
        "coef": [2.0],
        "intercept": 5.0,
        "mean": [0.0],
        "scale": [1.0],
    }
    theta_inf = compute_theta(0.051, phi_hat=-0.05, h_hat=0.12)
    x_huge = np.array([10.0], dtype=np.float64)
    assert gate_g2_decide(params, x_huge, theta_inf) is False
    assert gate_g2_decide(params, np.vstack([x_huge, x_huge]), theta_inf).tolist() == [False, False]

    c, m, s, b = prepare_fast_params(params)
    assert gate_g2_single_fast(x_huge, c, m, s, b, theta_inf) is False


def test_g3_branches_and_extract_matrix() -> None:
    df = pd.DataFrame(
        {
            "euclidean_m": [1000.0, 20000.0],
            "log_euclidean": [np.log(1000.0), np.log(20000.0)],
            "lb_max": [1150.0, 23600.0],
            "lm_1": [1100.0, 23000.0],
        }
    )
    cols = gate_columns("V1a")
    mat = extract_gate_matrix(df, cols)
    assert mat.shape == (2, 3)
    assert pytest.approx(mat[0, 1], rel=1e-9) == 1.15
    assert pytest.approx(mat[0, 2], rel=1e-9) == 1.10

    params_g3 = {
        "columns": cols,
        "coef": [0.05, 0.0, 0.0],
        "intercept": 0.051,
        "mean": [8.5, 1.15, 1.10],
        "scale": [1.0, 1.0, 1.0],
    }
    # Row 0: log(1000)=6.9077 < 8.5 -> g_hat < 0.051 -> False; Row 1: log(20000)=9.903 > 8.5 -> g_hat > 0.051 -> True
    mask = gate_g3_decide(params_g3, mat, c_ms=0.051)
    assert mask.tolist() == [False, True]

    c, m, s, b = prepare_fast_params(params_g3)
    assert gate_g3_single_fast(mat[0], c, m, s, b, 0.051) is False
    assert gate_g3_single_fast(mat[1], c, m, s, b, 0.051) is True


def test_g2_does_not_use_onnx() -> None:
    real_import = builtins.__import__

    def forbid_onnx(name: str, *args, **kwargs):
        root = name.split(".")[0]
        if root in {"onnx", "onnxruntime", "skl2onnx"}:
            raise AssertionError(f"G2 gate must not import ONNX stack, attempted: {name}")
        return real_import(name, *args, **kwargs)

    rng = np.random.default_rng(123)
    X = rng.normal(size=(80, 3))
    y = 0.7 * X[:, 0] - 0.2 * X[:, 1] + 0.1

    blocked = {"onnx": None, "onnxruntime": None, "skl2onnx": None}
    with mock.patch.dict(sys.modules, blocked), mock.patch("builtins.__import__", side_effect=forbid_onnx):
        params = fit_ridge_linear(X, y, ["log_euclidean", "lb_over_euclid", "s_lm1_over_euclid"], seed=42)
        theta = compute_theta(0.051, phi_hat=0.35, h_hat=0.12)
        pred_batch = gate_g2_decide(params, X, theta)
        c, m, s, b = prepare_fast_params(params)
        pred_one = gate_g2_single_fast(X[0], c, m, s, b, theta)

    assert pred_batch.shape == (80,)
    assert isinstance(pred_one, bool)
    assert pred_one == bool(pred_batch[0])


def test_apply_gate_helper_all_modes() -> None:
    df = pd.DataFrame(
        {
            "log_euclidean": [7.0, 9.5],
            "lb_over_euclid": [1.2, 1.2],
            "s_lm1_over_euclid": [1.2, 1.2],
        }
    )
    km = np.array([1.1, 13.4], dtype=np.float64)

    m0, c0 = apply_gate(df, km, {"gate": "G0"})
    assert m0.tolist() == [True, True] and c0 == 0.0

    m1, c1 = apply_gate(df, km, {"gate": "G1", "gate_km": 10.0})
    assert m1.tolist() == [False, True] and c1 == 0.0

    cfg_g2 = {
        "gate": "G2",
        "gate_cost_us": 2.95,
        "columns": ["log_euclidean", "lb_over_euclid", "s_lm1_over_euclid"],
        "coef": [1.0, 0.0, 0.0],
        "intercept": 0.0,
        "mean": [8.0, 1.2, 1.2],
        "scale": [1.0, 1.0, 1.0],
        "theta_rule": {"pooled_theta_ms": 1.0},
    }
    m2, c2 = apply_gate(df, km, cfg_g2)
    assert m2.tolist() == [False, True]
    assert pytest.approx(c2, rel=1e-9) == 0.00295

