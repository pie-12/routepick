"""Unit tests for ml/pooled.py (`net_gated`, sample weights, models, and v1 parity)."""
from __future__ import annotations

import numpy as np
import pytest

from ml.graphs import OLD, exists
from ml.pooled import (
    ALGOS,
    FAMILIES,
    best_fixed_algo,
    fit_model,
    graph_sample_weight,
    make_model,
    net_gated,
    verify_v1_hold1,
)


def test_net_gated_synthetic_gated_ungated_and_wtl() -> None:
    # Columns: (dijkstra, astar, bidir)
    T = np.array(
        [
            [0.80, 0.90, 0.70],  # q0: km=1.5 (<10), base=bidir(0.70), pred=dijkstra(0.80)
            [1.10, 1.20, 1.00],  # q1: km=8.0 (<10), base=bidir(1.00), pred=astar(1.20)
            [4.00, 1.50, 3.00],  # q2: km=12.0 (>=10), base=bidir(3.00), pred=astar(1.50) + 0.05 = 1.55 -> WIN
            [2.50, 2.00, 2.00],  # q3: km=18.0 (>=10), base=bidir(2.00), pred=astar(2.00) + 0.05 = 2.05 -> LOSS
        ],
        dtype=float,
    )
    pred = np.array(["dijkstra", "astar", "astar", "astar"])
    km = np.array([1.5, 8.0, 12.0, 18.0])
    c_ms = 0.05

    assert best_fixed_algo(T) == "astar"  # sums: dijkstra=8.4, astar=5.6, bidir=6.7

    # 1. Gated at 10 km against base='bidir' (sum = 0.70 + 1.00 + 3.00 + 2.00 = 6.70)
    # Net times: q0=0.70 (tie), q1=1.00 (tie), q2=1.55 (win), q3=2.05 (loss) -> sum = 5.30
    res_g = net_gated(T, pred, base="bidir", km=km, gate_km=10.0, c_ms=c_ms, n_boot=500, seed=7)
    assert pytest.approx(res_g["net_speedup"], rel=1e-12) == 6.70 / 5.30
    assert res_g["W_T_L"] == [1, 2, 1]
    assert res_g["coverage"] == pytest.approx(0.5)
    assert res_g["coverage_pct"] == pytest.approx(50.0)
    # Oracle mins: 0.70 + 1.00 + 1.50 + 2.00 = 5.20
    assert pytest.approx(res_g["oracle"], rel=1e-12) == 6.70 / 5.20
    assert res_g["ci"][0] <= res_g["net_speedup"] <= res_g["ci"][1]

    # 2. Ungated (gate_km=0): all 4 queries invoke model + c_ms
    # Net times: q0=0.85 (loss vs 0.70), q1=1.25 (loss vs 1.00), q2=1.55 (win vs 3.00), q3=2.05 (loss vs 2.00) -> sum = 5.70
    res_u = net_gated(T, pred, base="bidir", km=km, gate_km=0.0, c_ms=c_ms, n_boot=500, seed=7)
    assert pytest.approx(res_u["net_speedup"], rel=1e-12) == 6.70 / 5.70
    assert res_u["W_T_L"] == [1, 0, 3]
    assert res_u["coverage"] == pytest.approx(1.0)

    # 3. Custom call_model mask + estimated fallback (Z0/F100 transfer case)
    mask = np.array([False, False, True, False])
    # Fallback below gate is 'dijkstra': q0=0.80, q1=1.10, q2=1.55 (model), q3=2.50 -> sum=5.95
    res_fb = net_gated(
        T,
        pred,
        base="bidir",
        fallback="dijkstra",
        call_model=mask,
        c_ms=c_ms,
        n_boot=200,
        seed=7,
    )
    assert pytest.approx(res_fb["net_speedup"], rel=1e-12) == 6.70 / 5.95
    assert res_fb["W_T_L"] == [1, 0, 3]


def test_sample_weights_and_model_families_smoke() -> None:
    rng = np.random.default_rng(123)
    X = rng.normal(size=(90, 6))
    T = np.array(
        [[1.0, 1.001, 2.0]] * 30  # tiny margin 0.001 -> clipped to 0.02
        + [[5.0, 1.0, 4.0]] * 30  # huge margin 3.0 -> clipped to 2.0
        + [[2.0, 3.0, 1.5]] * 30,  # margin (2.0-1.5)/1.5 = 0.3333
        dtype=float,
    )
    y = np.array([ALGOS[i] for i in T.argmin(axis=1)])

    sw = graph_sample_weight(T)
    assert sw.shape == (90,)
    assert pytest.approx(float(sw.mean()), rel=1e-12) == 1.0
    assert sw[0] < sw[60] < sw[30]

    for fam in FAMILIES:
        m = make_model(fam, cost_sensitive=True, seed=42)
        fit_model(m, X, y, sample_weight=sw)
        preds = m.predict(X[:10])
        assert len(preds) == 10
        assert set(preds).issubset(set(ALGOS))


def test_reproduce_v1_on_hold1_within_tolerance() -> None:
    missing = [
        f"{g}:{kind}"
        for g in OLD
        for kind in ("dev_feat", "hold1_feat")
        if not exists(g, kind)
    ]
    if missing:
        pytest.skip(f"Legacy feature files unavailable: {', '.join(missing)}")

    report = verify_v1_hold1(tol=0.002)
    for row in report["rows"]:
        assert row["within_tol"], (
            f"{row['slug']} hold1 net {row['reproduced_net']:.4f} "
            f"diverged from v1 {row['expected_v1_net']:.4f} (diff={row['abs_diff']:.5f} > 0.002)"
        )
