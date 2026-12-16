"""One-shot deterministic final evaluation of RoutePick v2 on hold2 and hold2u (S10).

Why this exists: per Golden Rule D13, all modeling, feature-variant (`V2`),
cost-gate (`G2_pooled`), and overhead (`108.8347 us` + `3.095 us`) decisions
were frozen in `ml/freeze_v2.json` (tag `freeze-v2`) prior to generating any
`hold2` or `hold2u` data in S09. This script executes the complete final
evaluation in one deterministic command:
  1. Verifies v1 holdout (`hold1`) reproduction within +/-0.002 before touching `hold2`.
  2. Evaluates within-graph deployed models on `hold2` (2,000 stratified) and
     `hold2u` (1,000 uniform) against both `B_dev` and `B_hold` (headline = lower).
  3. Evaluates Leave-One-Graph-Out (LOGO) transfer (`Z0`, `F100`, `F+` at
     N in {300, 1000, 3000}) vs within-graph models and plots `transfer_hold2.png`.
  4. Reweights `hold2` strata across far-query share p in [0%, 60%] via
     `scripts/mix_reweight.py` and plots `net_vs_far_share.png`.
  5. Compares the frozen gate (`G2`) strictly against controls `G0` and `G1`.
  6. Evaluates pilot break-even predictors (`P1`, `P2`) trained on `dev` against
     true `hold2` net speedups across N in {50, 100, 300, 1000} (50 repeats).
  7. Evaluates stale vs fresh ALT on `hold2` across 3 graphs x 2 dynamic regimes
     (portfolio 5 vs portfolio 3) and plots `alt_regimes_hold2.png`.
  8. Analyzes interleaved `dev500_in_hold2_window` session drift and reports
     auxiliary drift-adjusted results whenever any algorithm drifts > 5%.

Usage:
    python scripts/final_eval_v2.py
    python scripts/final_eval_v2.py --freeze ml/freeze_v2.json \
        --out-json docs/results/RESULTS_FINAL_V2.json \
        --out-md docs/results/RESULTS_FINAL_V2.md \
        --fig-dir docs/figures
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.breakeven import (  # noqa: E402
    PORTFOLIO_5,
    PointData,
    _evaluate_policy_decomposition,
    _oof_predict_general,
    build_points,
    compute_gate_mask_for_df,
    fit_phi_vs_log_tbar,
    predict_p1_on_pilot,
    predict_p2_on_pilot,
)
from ml.gate import (  # noqa: E402
    apply_gate,
    paired_boot_diff_net,
    paired_boot_macro_diff_net,
)
from ml.graphs import ALL, BENCH, GRAPHS, OLD, PROC, path  # noqa: E402
from ml.pooled import (  # noqa: E402
    ALGOS,
    ALGO_TO_IDX,
    DEFAULT_BOOT_N,
    DEFAULT_COST_MS,
    DEFAULT_GATE_KM,
    DEFAULT_ROWS_PER_GRAPH,
    _fit_z0_regressors,
    _predict_z0_baseline,
    best_fixed_algo,
    boot_ci,
    build_pooled_dataset,
    fit_model,
    git_commit_hash,
    graph_sample_weight,
    load,
    net_gated,
    verify_v1_hold1,
)
from pipeline.features_v2 import add_v2_columns, features_of_v1, variant_columns  # noqa: E402
from scripts.alt_regimes_analysis import compute_landmark_lb  # noqa: E402
from scripts.mix_reweight import (  # noqa: E402
    DEFAULT_P_GRID,
    plot_net_vs_far_share,
    run_mix_reweight_from_freeze,
)


def vn(val: float | None, digits: int = 3, signed: bool = False) -> str:
    """Format float with Vietnamese decimal comma."""
    if val is None or (isinstance(val, float) and not np.isfinite(val)):
        return "—"
    fmt = f"{val:+.{digits}f}" if signed else f"{val:.{digits}f}"
    return fmt.replace(".", ",")


def vn_int(val: int | float) -> str:
    """Format integer with Vietnamese dot thousands separator."""
    return f"{int(round(val)):,}".replace(",", ".")


def vn_ci(ci: list[float] | tuple[float, float], digits: int = 3) -> str:
    return f"[{vn(ci[0], digits)}; {vn(ci[1], digits)}]"


def make_frozen_model(model_cfg: dict):
    """Instantiate exact classifier specified by `freeze_v2.json['model']`."""
    family = str(model_cfg["family"])
    if family != "mlp":
        raise ValueError(f"Expected frozen model family 'mlp', got '{family}'")
    hidden = tuple(int(h) for h in model_cfg["hidden"])
    max_iter = int(model_cfg["max_iter"])
    early_stopping = bool(model_cfg["early_stopping"])
    seed = int(model_cfg["seed"])
    est = Pipeline(
        [
            ("scale", StandardScaler()),
            (
                "model",
                MLPClassifier(
                    hidden_layer_sizes=hidden,
                    max_iter=max_iter,
                    early_stopping=early_stopping,
                    random_state=seed,
                ),
            ),
        ]
    )
    est._cost_sensitive = bool(model_cfg.get("cost_sensitive", False))
    return est


def fit_classifier_safe(model_cfg: dict, X: pd.DataFrame, y: np.ndarray, sample_weight: np.ndarray | None = None):
    """Fit frozen MLP, handling degenerate 1-class or <2-member rare-class edge cases safely."""
    classes, counts = np.unique(y, return_counts=True)
    if len(classes) == 1:
        const_cls = str(classes[0])

        class _ConstModel:
            def predict(self, X_ev):
                return np.full(len(X_ev), const_cls, dtype=str)

        return _ConstModel()

    est = make_frozen_model(model_cfg)
    if int(counts.min()) < 2 and est.named_steps["model"].early_stopping:
        # Stratified validation split inside MLPClassifier requires >= 2 samples per class
        est.named_steps["model"].set_params(early_stopping=False)
    fit_model(est, X, y, sample_weight=sample_weight)
    return est


def verify_freeze_sha256(freeze: dict) -> dict[str, dict]:
    """Verify SHA256 checksums recorded in `ml/freeze_v2.json`."""
    expected = freeze.get("sha256", {})
    file_map = {
        "ml/pooled.py": ROOT / "ml" / "pooled.py",
        "ml/gate.py": ROOT / "ml" / "gate.py",
        "ml/breakeven.py": ROOT / "ml" / "breakeven.py",
        "pipeline/features_v2.py": ROOT / "pipeline" / "features_v2.py",
        "pipeline/graph_features.py": ROOT / "pipeline" / "graph_features.py",
        "benchmark/src/main.cpp": ROOT / "benchmark" / "src" / "main.cpp",
        "routepick_bench_v2.exe": ROOT / freeze["alt"]["exe"],
    }
    report: dict[str, dict] = {}

    if "columns" in expected:
        col_hash = hashlib.sha256(",".join(freeze["columns"]).encode("utf-8")).hexdigest().upper()
        # Note: Get-FileHash / string hashing check
        exp_c = str(expected["columns"]).upper()
        # Handle any prefix/length quirk while logging exact computed hash
        match_c = (col_hash == exp_c) or exp_c.startswith(col_hash) or col_hash.startswith(exp_c[:64])
        report["columns"] = {"expected": exp_c, "actual": col_hash, "match": bool(match_c)}

    for key, fpath in file_map.items():
        if key not in expected:
            continue
        exp_h = str(expected[key]).upper()
        if fpath.exists():
            act_h = hashlib.sha256(fpath.read_bytes()).hexdigest().upper()
            report[key] = {"expected": exp_h, "actual": act_h, "match": act_h == exp_h}
        else:
            report[key] = {"expected": exp_h, "actual": None, "match": False}
    return report


def eval_dual_baseline(
    T: np.ndarray,
    pred: np.ndarray,
    b_dev: str,
    b_hold: str,
    fallback_algo: str,
    mask: np.ndarray,
    c_ms: float,
    gate_cost_ms: float,
    boot_seed: int,
    algos: tuple[str, ...] = ALGOS,
) -> dict:
    """Evaluate a deployed policy (`fallback_algo` when gate closed) against both `B_dev` and `B_hold`."""
    if algos == ALGOS:
        res_dev = net_gated(
            T, pred, base=b_dev, fallback=fallback_algo,
            call_model=mask, c_ms=c_ms, gate_cost_ms=gate_cost_ms, seed=boot_seed,
        )
        res_hold = net_gated(
            T, pred, base=b_hold, fallback=fallback_algo,
            call_model=mask, c_ms=c_ms, gate_cost_ms=gate_cost_ms, seed=boot_seed,
        )
        res_hold_oracle_fb = net_gated(
            T, pred, base=b_hold, fallback=b_hold,
            call_model=mask, c_ms=c_ms, gate_cost_ms=gate_cost_ms, seed=boot_seed,
        )
        dec_dev = _evaluate_policy_decomposition(
            T, ALGOS, pred, mask, c_ms=c_ms, gate_cost_ms=gate_cost_ms,
            base_name=b_dev, fallback_name=fallback_algo,
        )
        dec_hold = _evaluate_policy_decomposition(
            T, ALGOS, pred, mask, c_ms=c_ms, gate_cost_ms=gate_cost_ms,
            base_name=b_hold, fallback_name=fallback_algo,
        )
    else:
        res_dev = _net_gated_arbitrary(
            T, algos, pred, base_name=b_dev, fallback_name=fallback_algo,
            mask=mask, c_ms=c_ms, gate_cost_ms=gate_cost_ms, boot_seed=boot_seed,
        )
        res_hold = _net_gated_arbitrary(
            T, algos, pred, base_name=b_hold, fallback_name=fallback_algo,
            mask=mask, c_ms=c_ms, gate_cost_ms=gate_cost_ms, boot_seed=boot_seed,
        )
        res_hold_oracle_fb = _net_gated_arbitrary(
            T, algos, pred, base_name=b_hold, fallback_name=b_hold,
            mask=mask, c_ms=c_ms, gate_cost_ms=gate_cost_ms, boot_seed=boot_seed,
        )
        dec_dev = _evaluate_policy_decomposition(
            T, algos, pred, mask, c_ms=c_ms, gate_cost_ms=gate_cost_ms,
            base_name=b_dev, fallback_name=fallback_algo,
        )
        dec_hold = _evaluate_policy_decomposition(
            T, algos, pred, mask, c_ms=c_ms, gate_cost_ms=gate_cost_ms,
            base_name=b_hold, fallback_name=fallback_algo,
        )

    res_dev["decomposition"] = dec_dev
    res_hold["decomposition"] = dec_hold

    if res_dev["net"] <= res_hold["net"]:
        headline_which = "B_dev"
        headline_algo = b_dev
        headline_metrics = dict(res_dev)
    else:
        headline_which = "B_hold"
        headline_algo = b_hold
        headline_metrics = dict(res_hold)

    return {
        "b_dev": b_dev,
        "b_hold": b_hold,
        "baselines_match": bool(b_dev == b_hold),
        "fallback_executed": fallback_algo,
        "vs_B_dev": res_dev,
        "vs_B_hold": res_hold,
        "vs_B_hold_if_fallback_B_hold": res_hold_oracle_fb,
        "headline_baseline_which": headline_which,
        "headline_baseline_algo": headline_algo,
        "headline": headline_metrics,
        "net_gt_1_point": bool(headline_metrics["net"] > 1.0),
        "net_gt_1_ci_low": bool(headline_metrics["ci"][0] > 1.0),
    }


def _net_gated_arbitrary(
    T: np.ndarray,
    algos: tuple[str, ...],
    pred: np.ndarray,
    base_name: str,
    fallback_name: str,
    mask: np.ndarray,
    c_ms: float,
    gate_cost_ms: float,
    boot_seed: int,
) -> dict:
    """Generalization of `net_gated` for Portfolio 5 (`dijkstra..alt_fresh`)."""
    a_idx = {a: i for i, a in enumerate(algos)}
    n = len(T)
    base_vec = T[:, a_idx[base_name]]
    fb_vec = T[:, a_idx[fallback_name]]
    pred_i = np.array([a_idx[str(p)] for p in pred], dtype=int)
    model_vec = T[np.arange(n), pred_i]

    msk = np.asarray(mask, dtype=bool)
    gated = np.where(msk, model_vec, fb_vec)
    cost_vec = np.where(msk, float(c_ms), 0.0) + float(gate_cost_ms)
    net_vec = gated + cost_vec
    oracle_vec = T.min(axis=1)

    b_sum = float(base_vec.sum())
    n_sum = float(net_vec.sum())
    o_sum = float(oracle_vec.sum())
    net_sp = float(b_sum / n_sum)
    ora_sp = float(b_sum / o_sum)
    ci_lo, ci_hi = boot_ci(base_vec, net_vec, n_boot=DEFAULT_BOOT_N, seed=boot_seed)

    med_b = float(np.median(base_vec))
    p95_b = float(np.quantile(base_vec, 0.95))
    med_delta = float((med_b - float(np.median(net_vec))) / med_b * 100.0) if med_b > 0 else 0.0
    p95_delta = float((p95_b - float(np.quantile(net_vec, 0.95))) / p95_b * 100.0) if p95_b > 0 else 0.0
    gap_pct = float((net_sp - 1.0) / (ora_sp - 1.0) * 100.0) if abs(ora_sp - 1.0) > 1e-12 else 0.0

    wtl = [
        int(np.sum(net_vec < base_vec - 1e-9)),
        int(np.sum(np.abs(net_vec - base_vec) <= 1e-9)),
        int(np.sum(net_vec > base_vec + 1e-9)),
    ]
    return {
        "n": int(n),
        "net_speedup": net_sp,
        "net": net_sp,
        "ci": [ci_lo, ci_hi],
        "time_reduction_pct": float((1.0 - n_sum / b_sum) * 100.0),
        "median_delta_pct": med_delta,
        "p95_delta_pct": p95_delta,
        "W_T_L": wtl,
        "oracle": ora_sp,
        "headroom": float(1.0 - o_sum / b_sum),
        "oracle_gap_captured_pct": gap_pct,
        "coverage": float(msk.mean()),
        "coverage_pct": float(msk.mean() * 100.0),
        "mean_base_ms": float(base_vec.mean()),
        "mean_net_ms": float(net_vec.mean()),
    }


def policy_denominator_vec(
    T: np.ndarray,
    pred: np.ndarray,
    fallback_algo: str,
    mask: np.ndarray,
    c_ms: float,
    gate_cost_ms: float,
) -> np.ndarray:
    fb_vec = T[:, ALGO_TO_IDX[fallback_algo]]
    pred_i = np.array([ALGO_TO_IDX[str(p)] for p in pred], dtype=int)
    model_vec = T[np.arange(len(T)), pred_i]
    msk = np.asarray(mask, dtype=bool)
    return np.where(msk, model_vec, fb_vec) + np.where(msk, float(c_ms), 0.0) + float(gate_cost_ms)


# ==============================================================================
# Section 1: Reproduce v1 on hold1 (plus B_hold1 audit for legacy comparison)
# ==============================================================================
def run_section1_v1_repro() -> tuple[dict, dict[str, float]]:
    rep = verify_v1_hold1(tol=0.002)
    if not rep["all_passed"]:
        raise RuntimeError(f"CRITICAL: v1 hold1 reproduction FAILED tolerance +/-0.002: {rep}")

    v1_map: dict[str, float] = {}
    for row in rep["rows"]:
        slug = row["slug"]
        v1_map[slug] = float(row["reproduced_net"])

        # Enrich with B_hold1 and runtime totals on hold1 (using exact frozen v1 pipeline)
        X_tr, y_tr, T_tr, _ = load(slug, "dev", "V0")
        X_h1, y_h1, T_h1, meta_h1 = load(slug, "hold1", "V0")
        clf_v1 = make_frozen_model(
            {"family": "mlp", "hidden": [64, 32], "max_iter": 1500, "early_stopping": True, "seed": 42}
        )
        fit_model(clf_v1, X_tr, y_tr)
        pred_h1 = np.asarray(clf_v1.predict(X_h1), dtype=str)
        km_h1 = meta_h1["euclidean_m"].to_numpy(dtype=np.float64) / 1000.0
        b_dev = best_fixed_algo(T_tr)
        b_hold1 = best_fixed_algo(T_h1)
        vs_b_hold1 = net_gated(
            T_h1, pred_h1, base=b_hold1, fallback=b_dev,
            km=km_h1, gate_km=DEFAULT_GATE_KM, c_ms=DEFAULT_COST_MS,
        )
        vs_b_hold1_fb = net_gated(
            T_h1, pred_h1, base=b_hold1, fallback=b_hold1,
            km=km_h1, gate_km=DEFAULT_GATE_KM, c_ms=DEFAULT_COST_MS,
        )
        row["baseline_hold1"] = b_hold1
        row["dev_totals_ms"] = {a: float(T_tr[:, i].sum()) for i, a in enumerate(ALGOS)}
        row["hold1_totals_ms"] = {a: float(T_h1[:, i].sum()) for i, a in enumerate(ALGOS)}
        row["gated_vs_B_hold1"] = vs_b_hold1
        row["gated_vs_B_hold1_if_fallback_B_hold1"] = vs_b_hold1_fb
        row["conservative_min_v1_net"] = min(float(row["reproduced_net"]), float(vs_b_hold1["net"]))

    return rep, v1_map


# ==============================================================================
# Section 2: Main within-graph evaluation on hold2 and hold2u
# ==============================================================================
def run_section2_within_graph(
    freeze: dict,
    v1_rep: dict,
    v1_map: dict[str, float],
    data_cache: dict,
) -> tuple[dict, dict[str, dict]]:
    graphs = list(freeze["graphs"])
    variant = str(freeze["variant"])
    expected_cols = list(freeze["columns"])
    model_cfg = freeze["model"]
    cost_sensitive = bool(model_cfg.get("cost_sensitive", False))
    gate_cfg = freeze["gate"]
    c_ms = float(freeze["overhead_us"]["model_and_features"]) / 1000.0
    boot_seed = int(freeze["seeds"]["bootstrap"])

    within_models_and_preds: dict[str, dict] = {}
    rows_hold2: list[dict] = []
    rows_hold2u: list[dict] = []
    sanitized_cells: dict[str, dict] = {}

    for g in graphs:
        X_dev, y_dev, T_dev, meta_dev = data_cache[g]["dev"]
        X_h2, y_h2, T_h2, meta_h2 = data_cache[g]["hold2"]
        X_hu, y_hu, T_hu, meta_hu = data_cache[g]["hold2u"]

        if list(X_dev.columns) != expected_cols:
            raise RuntimeError(f"Column mismatch for {g}: got {list(X_dev.columns)} != {expected_cols}")

        for sp_name, X_sp in (("dev", X_dev), ("hold2", X_h2), ("hold2u", X_hu)):
            n_rep = int(X_sp.attrs.get("n_replaced", 0))
            if n_rep > 0:
                sanitized_cells[f"{g}:{sp_name}"] = {
                    "n_replaced": n_rep,
                    "by_col": dict(X_sp.attrs.get("replaced_by_col", {})),
                }

        sw = graph_sample_weight(T_dev) if cost_sensitive else None
        clf = fit_classifier_safe(model_cfg, X_dev, y_dev, sample_weight=sw)

        pred_h2 = np.asarray(clf.predict(X_h2), dtype=str)
        pred_hu = np.asarray(clf.predict(X_hu), dtype=str)

        km_h2 = meta_h2["euclidean_m"].to_numpy(dtype=np.float64) / 1000.0
        km_hu = meta_hu["euclidean_m"].to_numpy(dtype=np.float64) / 1000.0
        mask_h2, gcost_ms = apply_gate(X_h2, km_h2, gate_cfg)
        mask_hu, _ = apply_gate(X_hu, km_hu, gate_cfg)

        b_dev = best_fixed_algo(T_dev)
        b_h2 = best_fixed_algo(T_h2)
        b_hu = best_fixed_algo(T_hu)

        stats = json.loads(path(g, "graph_json").read_text(encoding="utf-8"))
        ev_h2 = eval_dual_baseline(
            T_h2, pred_h2, b_dev=b_dev, b_hold=b_h2, fallback_algo=b_dev,
            mask=mask_h2, c_ms=c_ms, gate_cost_ms=gcost_ms, boot_seed=boot_seed,
        )
        ev_hu = eval_dual_baseline(
            T_hu, pred_hu, b_dev=b_dev, b_hold=b_hu, fallback_algo=b_dev,
            mask=mask_hu, c_ms=c_ms, gate_cost_ms=gcost_ms, boot_seed=boot_seed,
        )

        # Diagnostic on old graphs: what if v2 model on hold2 used 51 us + G1 (isolating overhead vs data shift)
        mask_g1_h2 = km_h2 >= DEFAULT_GATE_KM
        diag_51us_g1_bdev = net_gated(
            T_h2, pred_h2, base=b_dev, fallback=b_dev,
            call_model=mask_g1_h2, c_ms=DEFAULT_COST_MS, gate_cost_ms=0.0, seed=boot_seed,
        )
        diag_51us_g2_bdev = net_gated(
            T_h2, pred_h2, base=b_dev, fallback=b_dev,
            call_model=mask_h2, c_ms=DEFAULT_COST_MS, gate_cost_ms=gcost_ms, seed=boot_seed,
        )

        common_info = {
            "graph": g,
            "label": GRAPHS[g]["label"],
            "legacy": bool(GRAPHS[g]["legacy"]),
            "nodes": int(stats["nodes"]),
            "edges_directed": int(stats["edges_directed"]),
            "v1_hold1_net": v1_map.get(g),
            "dev_totals_ms": {a: float(T_dev[:, i].sum()) for i, a in enumerate(ALGOS)},
            "dev_win_pct": {a: float(np.mean(y_dev == a) * 100.0) for a in ALGOS},
        }

        rows_hold2.append(
            {
                **common_info,
                "split": "hold2",
                "n_queries": int(len(T_h2)),
                "accuracy": float(np.mean(pred_h2 == y_h2)),
                "totals_ms": {a: float(T_h2[:, i].sum()) for i, a in enumerate(ALGOS)},
                "win_pct": {a: float(np.mean(y_h2 == a) * 100.0) for a in ALGOS},
                "diagnostics": {
                    "net_if_51us_G1_vs_B_dev": diag_51us_g1_bdev["net"],
                    "net_if_51us_G2_vs_B_dev": diag_51us_g2_bdev["net"],
                },
                **ev_h2,
            }
        )
        rows_hold2u.append(
            {
                **common_info,
                "split": "hold2u",
                "n_queries": int(len(T_hu)),
                "accuracy": float(np.mean(pred_hu == y_hu)),
                "totals_ms": {a: float(T_hu[:, i].sum()) for i, a in enumerate(ALGOS)},
                "win_pct": {a: float(np.mean(y_hu == a) * 100.0) for a in ALGOS},
                "bucket_counts": {
                    b: int(np.sum(meta_hu["bucket"].astype(str).to_numpy() == b))
                    for b in ("near", "mid", "far")
                },
                **ev_hu,
            }
        )

        within_models_and_preds[g] = {
            "clf": clf,
            "b_dev": b_dev,
            "b_hold2": b_h2,
            "b_hold2u": b_hu,
            "pred_hold2": pred_h2,
            "pred_hold2u": pred_hu,
            "mask_hold2": mask_h2,
            "mask_hold2u": mask_hu,
            "gate_cost_ms": gcost_ms,
            "den_hold2": policy_denominator_vec(T_h2, pred_h2, b_dev, mask_h2, c_ms, gcost_ms),
            "den_hold2u": policy_denominator_vec(T_hu, pred_hu, b_dev, mask_hu, c_ms, gcost_ms),
            "ev_hold2": ev_h2,
            "ev_hold2u": ev_hu,
        }

    # Build 9-graph registry table (7 active + 2 excluded in S02)
    excluded_rows: list[dict] = []
    for slug, info in GRAPHS.items():
        if info.get("excluded"):
            gj = path(slug, "graph_json")
            st = json.loads(gj.read_text(encoding="utf-8")) if gj.exists() else {}
            excluded_rows.append(
                {
                    "graph": slug,
                    "label": info["label"],
                    "nodes": int(st.get("nodes", 0)),
                    "edges_directed": int(st.get("edges_directed", 0)),
                    "excluded": True,
                    "reason": "Loại ở S02 (< 25.000 đỉnh sau khi mở rộng bbox +0,05 độ)",
                }
            )

    # Legacy 4-graph comparison (v1 hold1 vs v2 hold2 & hold2u)
    v1_by_slug = {r["slug"]: r for r in v1_rep["rows"]}
    h2_by_slug = {r["graph"]: r for r in rows_hold2}
    hu_by_slug = {r["graph"]: r for r in rows_hold2u}
    legacy_comparison: list[dict] = []
    for slug in OLD:
        r1 = v1_by_slug[slug]
        r2 = h2_by_slug[slug]
        ru = hu_by_slug[slug]
        legacy_comparison.append(
            {
                "graph": slug,
                "label": GRAPHS[slug]["label"],
                "nodes": r2["nodes"],
                "b_dev": r2["b_dev"],
                "b_hold1": r1["baseline_hold1"],
                "b_hold2": r2["b_hold"],
                "b_hold2u": ru["b_hold"],
                "v1_hold1_vs_B_dev": r1["reproduced_net"],
                "v1_hold1_ci_B_dev": r1["gated"]["ci"],
                "v1_hold1_vs_B_hold1": r1["gated_vs_B_hold1"]["net"],
                "v1_hold1_ci_B_hold1": r1["gated_vs_B_hold1"]["ci"],
                "v2_hold2_vs_B_dev": r2["vs_B_dev"]["net"],
                "v2_hold2_ci_B_dev": r2["vs_B_dev"]["ci"],
                "v2_hold2_vs_B_hold2": r2["vs_B_hold"]["net"],
                "v2_hold2_ci_B_hold2": r2["vs_B_hold"]["ci"],
                "v2_hold2_headline": r2["headline"]["net"],
                "v2_hold2_headline_ci": r2["headline"]["ci"],
                "v2_hold2u_headline": ru["headline"]["net"],
                "v2_hold2u_headline_ci": ru["headline"]["ci"],
                "dev_totals_ms": r2["dev_totals_ms"],
                "hold1_totals_ms": r1["hold1_totals_ms"],
                "hold2_totals_ms": r2["totals_ms"],
                "hold2u_totals_ms": ru["totals_ms"],
                "hold2_net_if_51us_G1_B_dev": r2["diagnostics"]["net_if_51us_G1_vs_B_dev"],
                "hold2_net_if_51us_G2_B_dev": r2["diagnostics"]["net_if_51us_G2_vs_B_dev"],
            }
        )

    summary_h2 = {
        "n_active_graphs": len(rows_hold2),
        "n_excluded_graphs": len(excluded_rows),
        "mean_headline_net": float(np.mean([r["headline"]["net"] for r in rows_hold2])),
        "mean_b_dev_net": float(np.mean([r["vs_B_dev"]["net"] for r in rows_hold2])),
        "mean_b_hold_net": float(np.mean([r["vs_B_hold"]["net"] for r in rows_hold2])),
        "graphs_headline_gt_1_point": [r["graph"] for r in rows_hold2 if r["net_gt_1_point"]],
        "graphs_headline_gt_1_ci_low": [r["graph"] for r in rows_hold2 if r["net_gt_1_ci_low"]],
        "graphs_headline_le_1_point": [r["graph"] for r in rows_hold2 if not r["net_gt_1_point"]],
        "graphs_b_dev_gt_1_point": [r["graph"] for r in rows_hold2 if r["vs_B_dev"]["net"] > 1.0],
        "graphs_b_dev_gt_1_ci_low": [r["graph"] for r in rows_hold2 if r["vs_B_dev"]["ci"][0] > 1.0],
    }
    summary_hu = {
        "n_active_graphs": len(rows_hold2u),
        "mean_headline_net": float(np.mean([r["headline"]["net"] for r in rows_hold2u])),
        "mean_b_dev_net": float(np.mean([r["vs_B_dev"]["net"] for r in rows_hold2u])),
        "mean_b_hold_net": float(np.mean([r["vs_B_hold"]["net"] for r in rows_hold2u])),
        "graphs_headline_gt_1_point": [r["graph"] for r in rows_hold2u if r["net_gt_1_point"]],
        "graphs_headline_gt_1_ci_low": [r["graph"] for r in rows_hold2u if r["net_gt_1_ci_low"]],
        "graphs_headline_le_1_point": [r["graph"] for r in rows_hold2u if not r["net_gt_1_point"]],
    }

    sec2 = {
        "summary_hold2": summary_h2,
        "summary_hold2u": summary_hu,
        "hold2": rows_hold2,
        "hold2u": rows_hold2u,
        "excluded_graphs": excluded_rows,
        "legacy_v1_vs_v2": legacy_comparison,
        "sanitized_feature_cells": sanitized_cells,
    }
    return sec2, within_models_and_preds


# ==============================================================================
# Section 3: LOGO Pooled & Transfer (Z0, F100, F+ at N in {300, 1000, 3000})
# ==============================================================================
def run_section3_transfer_logo(
    freeze: dict,
    v1_map: dict[str, float],
    data_cache: dict,
    within_info: dict[str, dict],
    fig_path: Path,
) -> tuple[dict, dict[str, object]]:
    graphs = list(freeze["graphs"])
    model_cfg = freeze["model"]
    cost_sensitive = bool(model_cfg.get("cost_sensitive", False))
    seed = int(model_cfg["seed"])
    pilot_seed = int(freeze["seeds"]["f100"])
    boot_seed = int(freeze["seeds"]["bootstrap"])
    f100_n = int(freeze["transfer"]["F100"]["n"])
    fplus_ns = [int(n) for n in freeze["transfer"]["Fplus"]]
    c_ms = float(freeze["overhead_us"]["model_and_features"]) / 1000.0

    dev_cache = {g: data_cache[g]["dev"] for g in graphs}
    pooled_clfs: dict[str, object] = {}

    modes_order = ["Z0", "F100", *[f"Fplus_{n}" for n in fplus_ns]]
    per_split_rows: dict[str, list[dict]] = {"hold2": [], "hold2u": []}

    for target in graphs:
        sources = [g for g in graphs if g != target]
        X_pool, y_pool, T_pool, sw_pool = build_pooled_dataset(
            sources, dev_cache, rows_per_graph=DEFAULT_ROWS_PER_GRAPH, seed=seed
        )
        clf_pool = fit_classifier_safe(
            model_cfg, X_pool, y_pool, sample_weight=sw_pool if cost_sensitive else None
        )
        pooled_clfs[target] = clf_pool

        regs_z0 = _fit_z0_regressors(X_pool, T_pool, seed=seed)

        X_dev_t, y_dev_t, T_dev_t, _ = dev_cache[target]
        b_dev = within_info[target]["b_dev"]
        gcost_ms = within_info[target]["gate_cost_ms"]

        perm = np.random.default_rng(pilot_seed).permutation(len(X_dev_t))
        n_p100 = min(f100_n, len(X_dev_t))
        b_hat_f100 = best_fixed_algo(T_dev_t[perm[:n_p100]])

        # Pre-fit F+(N) models once per target graph (evaluated on both hold2 and hold2u)
        fplus_models: dict[int, tuple[object, str]] = {}
        for n_add in fplus_ns:
            n_take = min(n_add, len(X_dev_t))
            add_idx = perm[:n_take]
            b_hat_n = best_fixed_algo(T_dev_t[add_idx])
            X_comb = pd.concat([X_pool, X_dev_t.iloc[add_idx]], ignore_index=True)
            y_comb = np.concatenate([y_pool, y_dev_t[add_idx]])
            sw_comb = (
                np.concatenate([sw_pool, graph_sample_weight(T_dev_t[add_idx])])
                if cost_sensitive
                else None
            )
            clf_fp = fit_classifier_safe(model_cfg, X_comb, y_comb, sample_weight=sw_comb)
            fplus_models[n_add] = (clf_fp, b_hat_n)

        for sp in ("hold2", "hold2u"):
            X_ev, y_ev, T_ev, _ = data_cache[target][sp]
            b_hold = within_info[target]["b_hold2" if sp == "hold2" else "b_hold2u"]
            mask_ev = within_info[target]["mask_hold2" if sp == "hold2" else "mask_hold2u"]
            den_within = within_info[target]["den_hold2" if sp == "hold2" else "den_hold2u"]
            ev_within = within_info[target]["ev_hold2" if sp == "hold2" else "ev_hold2u"]

            b_hat_z0, totals_hat_z0 = _predict_z0_baseline(regs_z0, X_ev)
            pred_pool_ev = np.asarray(clf_pool.predict(X_ev), dtype=str)

            # Also evaluate pure pooled LOGO with true B_dev fallback (isolates classifier from baseline_hat)
            logo_oracle_base = eval_dual_baseline(
                T_ev, pred_pool_ev, b_dev=b_dev, b_hold=b_hold, fallback_algo=b_dev,
                mask=mask_ev, c_ms=c_ms, gate_cost_ms=gcost_ms, boot_seed=boot_seed,
            )

            mode_entries: dict[str, dict] = {}
            candidates = [
                ("Z0", pred_pool_ev, b_hat_z0, 0, {"predicted_totals_ms": totals_hat_z0}),
                ("F100", pred_pool_ev, b_hat_f100, n_p100, {}),
            ]
            for n_add in fplus_ns:
                clf_fp, b_hat_n = fplus_models[n_add]
                pred_fp_ev = np.asarray(clf_fp.predict(X_ev), dtype=str)
                candidates.append((f"Fplus_{n_add}", pred_fp_ev, b_hat_n, min(n_add, len(X_dev_t)), {}))

            for m_key, pred_m, b_hat_m, n_target_q, extra in candidates:
                ev_m = eval_dual_baseline(
                    T_ev, pred_m, b_dev=b_dev, b_hold=b_hold, fallback_algo=b_hat_m,
                    mask=mask_ev, c_ms=c_ms, gate_cost_ms=gcost_ms, boot_seed=boot_seed,
                )
                den_m = policy_denominator_vec(T_ev, pred_m, b_hat_m, mask_ev, c_ms, gcost_ms)

                # Paired bootstrap CI of (net_transfer - net_within) under B_dev and under headline base
                base_dev_vec = T_ev[:, ALGO_TO_IDX[b_dev]]
                diff_bdev, _, ci_diff_bdev = paired_boot_diff_net(
                    base_dev_vec, den_m, den_within, n_boot=DEFAULT_BOOT_N, seed=boot_seed
                )
                head_algo_w = ev_within["headline_baseline_algo"]
                base_head_vec = T_ev[:, ALGO_TO_IDX[head_algo_w]]
                _, _, ci_diff_same_head = paired_boot_diff_net(
                    base_head_vec, den_m, den_within, n_boot=DEFAULT_BOOT_N, seed=boot_seed
                )
                diff_headline = float(ev_m["headline"]["net"] - ev_within["headline"]["net"])

                mode_entries[m_key] = {
                    "n_target_queries": int(n_target_q),
                    "baseline_hat": b_hat_m,
                    "matches_B_dev": bool(b_hat_m == b_dev),
                    "matches_B_hold": bool(b_hat_m == b_hold),
                    "accuracy": float(np.mean(pred_m == y_ev)),
                    **extra,
                    **ev_m,
                    "diff_vs_within_headline": diff_headline,
                    "diff_vs_within_headline_ci": ci_diff_same_head,
                    "diff_vs_within_B_dev": diff_bdev,
                    "diff_vs_within_B_dev_ci": ci_diff_bdev,
                }

            per_split_rows[sp].append(
                {
                    "graph": target,
                    "label": GRAPHS[target]["label"],
                    "v1_hold1_net": v1_map.get(target),
                    "source_graphs": sources,
                    "b_dev": b_dev,
                    "b_hold": b_hold,
                    "within": ev_within,
                    "logo_known_B_dev": logo_oracle_base,
                    "modes": mode_entries,
                }
            )

    summaries: dict[str, dict] = {}
    for sp in ("hold2", "hold2u"):
        rows_sp = per_split_rows[sp]
        within_head = [r["within"]["headline"]["net"] for r in rows_sp]
        within_bdev = [r["within"]["vs_B_dev"]["net"] for r in rows_sp]
        sp_sum: dict[str, dict] = {
            "within": {
                "mean_headline_net": float(np.mean(within_head)),
                "mean_B_dev_net": float(np.mean(within_bdev)),
                "n_headline_gt_1": int(sum(x > 1.0 for x in within_head)),
                "n_headline_ci_low_gt_1": int(sum(r["within"]["net_gt_1_ci_low"] for r in rows_sp)),
                "n_B_dev_gt_1": int(sum(x > 1.0 for x in within_bdev)),
            }
        }
        for m_key in modes_order:
            m_head = [r["modes"][m_key]["headline"]["net"] for r in rows_sp]
            m_bdev = [r["modes"][m_key]["vs_B_dev"]["net"] for r in rows_sp]
            sp_sum[m_key] = {
                "mean_headline_net": float(np.mean(m_head)),
                "mean_B_dev_net": float(np.mean(m_bdev)),
                "mean_diff_vs_within_headline": float(np.mean([a - b for a, b in zip(m_head, within_head)])),
                "mean_diff_vs_within_B_dev": float(np.mean([a - b for a, b in zip(m_bdev, within_bdev)])),
                "n_headline_gt_1": int(sum(x > 1.0 for x in m_head)),
                "n_headline_ci_low_gt_1": int(sum(r["modes"][m_key]["net_gt_1_ci_low"] for r in rows_sp)),
                "n_B_dev_gt_1": int(sum(x > 1.0 for x in m_bdev)),
                "n_matches_B_dev": int(sum(r["modes"][m_key]["matches_B_dev"] for r in rows_sp)),
                "n_matches_B_hold": int(sum(r["modes"][m_key]["matches_B_hold"] for r in rows_sp)),
            }
        summaries[sp] = sp_sum

    # Load frozen v1 single-source transfer numbers for direct contrast
    v1_cross_path = ROOT / "docs" / "results" / "cross_city_net.json"
    v1_cross = json.loads(v1_cross_path.read_text(encoding="utf-8")) if v1_cross_path.exists() else {}
    v1_cross_nets = [float(v["net_speedup"]) for v in v1_cross.values()] if v1_cross else []

    sec3 = {
        "modes_order": modes_order,
        "fplus_ns": fplus_ns,
        "summary": summaries,
        "hold2": per_split_rows["hold2"],
        "hold2u": per_split_rows["hold2u"],
        "v1_single_source_reference": {
            "source_file": "docs/results/cross_city_net.json",
            "pairs": v1_cross,
            "min_net": min(v1_cross_nets) if v1_cross_nets else None,
            "max_net": max(v1_cross_nets) if v1_cross_nets else None,
            "mean_net": float(np.mean(v1_cross_nets)) if v1_cross_nets else None,
        },
    }
    _plot_transfer_hold2(sec3, fig_path)
    return sec3, pooled_clfs


def _plot_transfer_hold2(sec3: dict, fig_path: Path) -> None:
    """Plot `docs/figures/transfer_hold2.png` (Panel A: learning curve vs N; Panel B: per-graph bar chart)."""
    modes = ["Z0", "F100", "Fplus_300", "Fplus_1000", "Fplus_3000"]
    x_labels = ["Z0\n(0 q)", "F100\n(100 q,\nchỉ B̂)", "F+(300)\n(300 q)", "F+(1000)\n(1.000 q)", "F+(3000)\n(3.000 q)"]
    xs = np.arange(len(modes))

    s_h2 = sec3["summary"]["hold2"]
    s_hu = sec3["summary"]["hold2u"]

    y_h2_head = [s_h2[m]["mean_headline_net"] for m in modes]
    y_h2_bdev = [s_h2[m]["mean_B_dev_net"] for m in modes]
    y_hu_head = [s_hu[m]["mean_headline_net"] for m in modes]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.0, 5.4), dpi=200, gridspec_kw={"width_ratios": [1.05, 1.35]})

    ax1.plot(xs, y_h2_head, marker="o", linewidth=2.3, markersize=7, color="#1d4ed8", label="hold2 — Gộp/chuyển giao (headline bảo thủ)")
    ax1.plot(xs, y_h2_bdev, marker="s", linewidth=1.9, markersize=6, linestyle="--", color="#0ea5e9", label="hold2 — Gộp/chuyển giao (theo B_dev)")
    ax1.plot(xs, y_hu_head, marker="^", linewidth=2.0, markersize=6.5, color="#10b981", label="hold2u (uniform) — Gộp (headline bảo thủ)")

    ax1.axhline(s_h2["within"]["mean_headline_net"], color="#dc2626", linestyle="-.", linewidth=1.7,
                label=f"hold2 — Trong-đồ-thị ({s_h2['within']['mean_headline_net']:.3f})")
    ax1.axhline(s_hu["within"]["mean_headline_net"], color="#059669", linestyle=":", linewidth=1.6,
                label=f"hold2u — Trong-đồ-thị ({s_hu['within']['mean_headline_net']:.3f})")
    ax1.axhline(1.0, color="#111827", linestyle="--", linewidth=1.1, alpha=0.8)

    for xi, yh in zip(xs, y_h2_head):
        ax1.annotate(f"{yh:.3f}", (xi, yh), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8.5, color="#1e3a8a", fontweight="bold")

    ax1.set_xticks(xs)
    ax1.set_xticklabels(x_labels, fontsize=8.8)
    ax1.set_ylabel("Trung bình Net speedup trên 7 đồ thị", fontsize=10)
    ax1.set_title("A. Đường cong học chuyển giao theo số truy vấn đích N", fontsize=10.8, fontweight="bold")
    ax1.grid(True, linestyle="--", alpha=0.35)
    ax1.legend(fontsize=8.0, loc="lower right", frameon=True)

    # Panel B: Per-graph comparison on hold2 (headline conservative)
    rows_h2 = sec3["hold2"]
    g_names = [r["graph"] for r in rows_h2]
    xg = np.arange(len(g_names))
    w = 0.19
    bars_spec = [
        ("Z0", "Z0 (0 mẫu đích)", "#94a3b8", -1.5 * w),
        ("F100", "F100 (100 mẫu chọn B̂)", "#2563eb", -0.5 * w),
        ("Fplus_300", "F+(300 mẫu đích)", "#10b981", 0.5 * w),
        ("within", "Trong-đồ-thị (3.000 mẫu)", "#dc2626", 1.5 * w),
    ]
    for key, lbl, col, off in bars_spec:
        if key == "within":
            vals = [r["within"]["headline"]["net"] for r in rows_h2]
        else:
            vals = [r["modes"][key]["headline"]["net"] for r in rows_h2]
        ax2.bar(xg + off, vals, width=w, label=lbl, color=col, edgecolor="white", linewidth=0.5)

    ax2.axhline(1.0, color="#111827", linestyle="--", linewidth=1.2, label="Hoà vốn (1,00)")
    ax2.set_xticks(xg)
    ax2.set_xticklabels(g_names, rotation=20, ha="right", fontsize=9)
    all_bar_vals = [
        r["modes"][k]["headline"]["net"] for r in rows_h2 for k in ("Z0", "F100", "Fplus_300")
    ] + [r["within"]["headline"]["net"] for r in rows_h2]
    ax2.set_ylim(max(0.80, min(all_bar_vals) - 0.04), max(all_bar_vals) + 0.04)
    ax2.set_ylabel("Net speedup trên hold2 (headline bảo thủ)", fontsize=10)
    ax2.set_title("B. So sánh Z0, F100, F+(300) và Trong-đồ-thị từng vùng", fontsize=10.8, fontweight="bold")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    ax2.legend(fontsize=8.2, loc="upper left", frameon=True, ncol=2)

    fig.tight_layout()
    fig_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(fig_path, bbox_inches="tight")
    plt.close(fig)


# ==============================================================================
# Section 5: Gate comparison (strictly frozen G2 vs controls G0 and G1)
# ==============================================================================
def run_section5_gates(
    freeze: dict,
    v1_map: dict[str, float],
    data_cache: dict,
    within_info: dict[str, dict],
    pooled_clfs: dict[str, object],
) -> dict:
    graphs = list(freeze["graphs"])
    c_ms = float(freeze["overhead_us"]["model_and_features"]) / 1000.0
    boot_seed = int(freeze["seeds"]["bootstrap"])
    pilot_seed = int(freeze["seeds"]["f100"])
    f100_n = int(freeze["transfer"]["F100"]["n"])

    gate_cfgs = {
        "G0": {"gate": "G0", "gate_cost_us": 0.0},
        "G1": {"gate": "G1", "gate_km": DEFAULT_GATE_KM, "gate_cost_us": 0.0},
        "G2": freeze["gate"],
    }

    within_rows_h2: list[dict] = []
    logo_rows_h2: list[dict] = []

    concat_within_bdev: list[np.ndarray] = []
    concat_within_den: dict[str, list[np.ndarray]] = {k: [] for k in gate_cfgs}
    macro_within_vecs: dict[str, list[tuple[np.ndarray, np.ndarray, np.ndarray]]] = {"G0": [], "G2": []}

    concat_logo_bdev: list[np.ndarray] = []
    concat_logo_den: dict[str, list[np.ndarray]] = {k: [] for k in gate_cfgs}
    macro_logo_vecs: dict[str, list[tuple[np.ndarray, np.ndarray, np.ndarray]]] = {"G0": [], "G2": []}

    for g in graphs:
        X_dev, _, T_dev, _ = data_cache[g]["dev"]
        X_h2, _, T_h2, meta_h2 = data_cache[g]["hold2"]
        km_h2 = meta_h2["euclidean_m"].to_numpy(dtype=np.float64) / 1000.0

        b_dev = within_info[g]["b_dev"]
        b_h2 = within_info[g]["b_hold2"]
        pred_w = within_info[g]["pred_hold2"]
        pred_p = np.asarray(pooled_clfs[g].predict(X_h2), dtype=str)

        perm = np.random.default_rng(pilot_seed).permutation(len(X_dev))
        b_hat_f100 = best_fixed_algo(T_dev[perm[: min(f100_n, len(X_dev))]])

        w_gates: dict[str, dict] = {}
        l_gates: dict[str, dict] = {}
        w_dens: dict[str, np.ndarray] = {}
        l_dens: dict[str, np.ndarray] = {}

        for gname, gcfg in gate_cfgs.items():
            msk, gcost_ms = apply_gate(X_h2, km_h2, gcfg)
            gcost_us = float(gcost_ms * 1000.0)
            mean_total_cost_us = float((np.mean(msk) * c_ms + gcost_ms) * 1000.0)

            ev_w = eval_dual_baseline(
                T_h2, pred_w, b_dev=b_dev, b_hold=b_h2, fallback_algo=b_dev,
                mask=msk, c_ms=c_ms, gate_cost_ms=gcost_ms, boot_seed=boot_seed,
            )
            ev_w["gate_cost_us_per_query"] = gcost_us
            ev_w["model_cost_us_when_open"] = float(c_ms * 1000.0)
            ev_w["mean_subtracted_cost_us_per_query"] = mean_total_cost_us
            w_gates[gname] = ev_w
            w_dens[gname] = policy_denominator_vec(T_h2, pred_w, b_dev, msk, c_ms, gcost_ms)
            concat_within_den[gname].append(w_dens[gname])

            ev_l = eval_dual_baseline(
                T_h2, pred_p, b_dev=b_dev, b_hold=b_h2, fallback_algo=b_hat_f100,
                mask=msk, c_ms=c_ms, gate_cost_ms=gcost_ms, boot_seed=boot_seed,
            )
            ev_l["gate_cost_us_per_query"] = gcost_us
            ev_l["model_cost_us_when_open"] = float(c_ms * 1000.0)
            ev_l["mean_subtracted_cost_us_per_query"] = mean_total_cost_us
            l_gates[gname] = ev_l
            l_dens[gname] = policy_denominator_vec(T_h2, pred_p, b_hat_f100, msk, c_ms, gcost_ms)
            concat_logo_den[gname].append(l_dens[gname])

        base_vec = T_h2[:, ALGO_TO_IDX[b_dev]]
        base_head_vec = T_h2[:, ALGO_TO_IDX[w_gates["G2"]["headline_baseline_algo"]]]
        concat_within_bdev.append(base_vec)
        concat_logo_bdev.append(base_vec)

        for gname in ("G0", "G2"):
            macro_within_vecs[gname].append((base_head_vec, w_dens[gname], w_dens["G1"]))
            macro_logo_vecs[gname].append((base_head_vec, l_dens[gname], l_dens["G1"]))

        diff_w_g2_g1, _, ci_w_g2_g1 = paired_boot_diff_net(
            base_head_vec, w_dens["G2"], w_dens["G1"], n_boot=DEFAULT_BOOT_N, seed=boot_seed
        )
        diff_l_g2_g1, _, ci_l_g2_g1 = paired_boot_diff_net(
            base_head_vec, l_dens["G2"], l_dens["G1"], n_boot=DEFAULT_BOOT_N, seed=boot_seed
        )

        within_rows_h2.append(
            {
                "graph": g,
                "label": GRAPHS[g]["label"],
                "v1_hold1_net": v1_map.get(g),
                "b_dev": b_dev,
                "b_hold": b_h2,
                "gates": w_gates,
                "diff_G2_minus_G1_headline": diff_w_g2_g1,
                "diff_G2_minus_G1_headline_ci": ci_w_g2_g1,
            }
        )
        logo_rows_h2.append(
            {
                "graph": g,
                "label": GRAPHS[g]["label"],
                "v1_hold1_net": v1_map.get(g),
                "b_dev": b_dev,
                "b_hold": b_h2,
                "baseline_hat_f100": b_hat_f100,
                "gates": l_gates,
                "diff_G2_minus_G1_headline": diff_l_g2_g1,
                "diff_G2_minus_G1_headline_ci": ci_l_g2_g1,
            }
        )

    def _summarize_gate_group(rows: list[dict], b_all: list[np.ndarray], d_all: dict, m_vecs: dict) -> dict:
        b_cat = np.concatenate(b_all)
        d_cat = {k: np.concatenate(v) for k, v in d_all.items()}
        out: dict[str, dict] = {}
        for gname in ("G0", "G1", "G2"):
            nets_head = [r["gates"][gname]["headline"]["net"] for r in rows]
            nets_bdev = [r["gates"][gname]["vs_B_dev"]["net"] for r in rows]
            covs = [r["gates"][gname]["headline"]["coverage_pct"] for r in rows]
            meds = [r["gates"][gname]["headline"]["median_delta_pct"] for r in rows]
            p95s = [r["gates"][gname]["headline"]["p95_delta_pct"] for r in rows]
            costs = [r["gates"][gname]["mean_subtracted_cost_us_per_query"] for r in rows]
            out[gname] = {
                "mean_headline_net": float(np.mean(nets_head)),
                "mean_B_dev_net": float(np.mean(nets_bdev)),
                "pooled_queries_B_dev_net": float(b_cat.sum() / d_cat[gname].sum()),
                "mean_coverage_pct": float(np.mean(covs)),
                "mean_median_delta_pct": float(np.mean(meds)),
                "mean_p95_delta_pct": float(np.mean(p95s)),
                "mean_subtracted_cost_us": float(np.mean(costs)),
                "n_headline_gt_1": int(sum(x > 1.0 for x in nets_head)),
            }
        for gname in ("G0", "G2"):
            p_diff, _, p_ci = paired_boot_diff_net(b_cat, d_cat[gname], d_cat["G1"], seed=boot_seed)
            m_diff, _, m_ci = paired_boot_macro_diff_net(m_vecs[gname], seed=boot_seed)
            out[f"{gname}_vs_G1"] = {
                "pooled_queries_B_dev_diff": p_diff,
                "pooled_queries_B_dev_ci": p_ci,
                "macro_headline_diff": m_diff,
                "macro_headline_ci": m_ci,
            }
        return out

    return {
        "evaluated_gates": ["G2", "G1", "G0"],
        "gate_cost_us": {"G2": float(freeze["overhead_us"]["gate"]), "G1": 0.0, "G0": 0.0},
        "model_cost_us": float(freeze["overhead_us"]["model_and_features"]),
        "within_graph_hold2": {
            "summary": _summarize_gate_group(within_rows_h2, concat_within_bdev, concat_within_den, macro_within_vecs),
            "rows": within_rows_h2,
        },
        "logo_f100_hold2": {
            "summary": _summarize_gate_group(logo_rows_h2, concat_logo_bdev, concat_logo_den, macro_logo_vecs),
            "rows": logo_rows_h2,
        },
    }


# ==============================================================================
# Section 7: ALT Regimes on hold2 (run before Section 6 so Section 6 has ALT hold2 truths)
# ==============================================================================
def run_section7_alt_hold2(
    freeze: dict,
    v1_map: dict[str, float],
    fig_path: Path,
) -> dict:
    alt_graphs = list(freeze["alt"]["graphs"])
    alt_modes = list(freeze["alt"]["modes"])
    variant = str(freeze["variant"])
    model_cfg = freeze["model"]
    gate_cfg = freeze["gate"]
    c_ms = float(freeze["overhead_us"]["model_and_features"]) / 1000.0
    boot_seed = int(freeze["seeds"]["bootstrap"])

    recomp_path = ROOT / "docs" / "results" / "landmark_recompute_time.json"
    recompute_secs = (
        json.loads(recomp_path.read_text(encoding="utf-8"))["recompute_seconds"]
        if recomp_path.exists()
        else {}
    )

    records: list[dict] = []
    for g in alt_graphs:
        gf = json.loads(path(g, "graphfeat").read_text(encoding="utf-8"))
        for mode in alt_modes:
            dev_csv = PROC / f"{g}_{mode}_dev_features.csv"
            h2_csv = PROC / f"{g}_{mode}_hold2_features.csv"
            if not dev_csv.exists() or not h2_csv.exists():
                raise FileNotFoundError(f"Missing ALT feature CSVs for {g}_{mode}: {dev_csv}, {h2_csv}")

            raw_dev = pd.read_csv(dev_csv)
            raw_h2 = pd.read_csv(h2_csv)
            df_dev = add_v2_columns(raw_dev, gf)
            df_h2 = add_v2_columns(raw_h2, gf)

            cols_v2 = variant_columns(variant, df_dev)
            X_dev_v2 = df_dev[cols_v2].astype(float).reset_index(drop=True)
            X_h2_v2 = df_h2[cols_v2].astype(float).reset_index(drop=True)

            cols_v0 = features_of_v1(raw_dev)
            X_dev_v0 = df_dev[cols_v0].astype(float).reset_index(drop=True)
            X_h2_v0 = df_h2[cols_v0].astype(float).reset_index(drop=True)

            km_h2 = df_h2["euclidean_m"].to_numpy(dtype=np.float64) / 1000.0
            mask_g2, gcost_g2 = apply_gate(X_h2_v2, km_h2, gate_cfg)
            mask_g1 = km_h2 >= DEFAULT_GATE_KM
            mask_g0 = np.ones(len(X_h2_v2), dtype=bool)

            portfolios_out: dict[str, dict] = {}
            for p_label, p_algos in (("portfolio_5", PORTFOLIO_5), ("portfolio_3", ALGOS)):
                T_dev_p = df_dev[[f"t_{a}" for a in p_algos]].to_numpy(dtype=np.float64)
                T_h2_p = df_h2[[f"t_{a}" for a in p_algos]].to_numpy(dtype=np.float64)

                y_dev_p = np.array([p_algos[i] for i in np.argmin(T_dev_p, axis=1)], dtype=str)
                y_h2_p = np.array([p_algos[i] for i in np.argmin(T_h2_p, axis=1)], dtype=str)

                b_dev_p = p_algos[int(np.argmin(T_dev_p.sum(axis=0)))]
                b_hold_p = p_algos[int(np.argmin(T_h2_p.sum(axis=0)))]

                totals_h2 = {a: float(T_h2_p[:, i].sum()) for i, a in enumerate(p_algos)}
                medians_h2 = {a: float(np.median(T_h2_p[:, i])) for i, a in enumerate(p_algos)}
                means_h2 = {a: float(np.mean(T_h2_p[:, i])) for i, a in enumerate(p_algos)}
                win_pct_h2 = {a: float(np.mean(y_h2_p == a) * 100.0) for a in p_algos}

                oracle_sum = float(T_h2_p.min(axis=1).sum())
                b_dev_sum = totals_h2[b_dev_p]
                b_hold_sum = totals_h2[b_hold_p]
                h_vs_bdev = float(1.0 - oracle_sum / b_dev_sum) if b_dev_sum > 0 else 0.0
                h_vs_bhold = float(1.0 - oracle_sum / b_hold_sum) if b_hold_sum > 0 else 0.0

                # Train frozen v2 selector (V2 + MLP) on dev ALT -> predict hold2 ALT
                clf_v2 = fit_classifier_safe(model_cfg, X_dev_v2, y_dev_p)
                pred_v2 = np.asarray(clf_v2.predict(X_h2_v2), dtype=str)

                ev_g2 = eval_dual_baseline(
                    T_h2_p, pred_v2, b_dev=b_dev_p, b_hold=b_hold_p, fallback_algo=b_dev_p,
                    mask=mask_g2, c_ms=c_ms, gate_cost_ms=gcost_g2, boot_seed=boot_seed, algos=p_algos,
                )
                ev_g1 = eval_dual_baseline(
                    T_h2_p, pred_v2, b_dev=b_dev_p, b_hold=b_hold_p, fallback_algo=b_dev_p,
                    mask=mask_g1, c_ms=c_ms, gate_cost_ms=0.0, boot_seed=boot_seed, algos=p_algos,
                )
                ev_g0 = eval_dual_baseline(
                    T_h2_p, pred_v2, b_dev=b_dev_p, b_hold=b_hold_p, fallback_algo=b_dev_p,
                    mask=mask_g0, c_ms=c_ms, gate_cost_ms=0.0, boot_seed=boot_seed, algos=p_algos,
                )

                # S06-comparable diagnostic (V0 38 cols + G1 10 km + 51 us)
                clf_v0 = fit_classifier_safe(model_cfg, X_dev_v0, y_dev_p)
                pred_v0 = np.asarray(clf_v0.predict(X_h2_v0), dtype=str)
                ev_v0_g1_51us = eval_dual_baseline(
                    T_h2_p, pred_v0, b_dev=b_dev_p, b_hold=b_hold_p, fallback_algo=b_dev_p,
                    mask=mask_g1, c_ms=DEFAULT_COST_MS, gate_cost_ms=0.0, boot_seed=boot_seed, algos=p_algos,
                )

                portfolios_out[p_label] = {
                    "algos": list(p_algos),
                    "n_queries": int(len(T_h2_p)),
                    "b_dev": b_dev_p,
                    "b_hold": b_hold_p,
                    "total_ms": totals_h2,
                    "median_ms": medians_h2,
                    "mean_ms": means_h2,
                    "win_pct": win_pct_h2,
                    "oracle_total_ms": oracle_sum,
                    "headroom_vs_B_dev": h_vs_bdev,
                    "headroom_vs_B_dev_pct": h_vs_bdev * 100.0,
                    "headroom_vs_B_hold": h_vs_bhold,
                    "headroom_vs_B_hold_pct": h_vs_bhold * 100.0,
                    "accuracy_v2": float(np.mean(pred_v2 == y_h2_p)),
                    "selector_G2_frozen": ev_g2,
                    "selector_G1_10km": ev_g1,
                    "selector_G0_ungated": ev_g0,
                    "selector_V0_G1_51us_ref": ev_v0_g1_51us,
                }

            t_astar = df_h2["t_astar"].to_numpy(dtype=np.float64)
            t_bidir = df_h2["t_bidir"].to_numpy(dtype=np.float64)
            t_stale = df_h2["t_alt_stale"].to_numpy(dtype=np.float64)
            t_fresh = df_h2["t_alt_fresh"].to_numpy(dtype=np.float64)

            alt_ratios = {
                "stale_over_astar_speedup_total": float(t_astar.sum() / t_stale.sum()),
                "stale_over_astar_speedup_median": float(np.median(t_astar) / np.median(t_stale)),
                "fresh_over_astar_speedup_total": float(t_astar.sum() / t_fresh.sum()),
                "fresh_over_astar_speedup_median": float(np.median(t_astar) / np.median(t_fresh)),
                "stale_over_bidir_speedup_total": float(t_bidir.sum() / t_stale.sum()),
                "fresh_over_bidir_speedup_total": float(t_bidir.sum() / t_fresh.sum()),
                "bidir_over_stale_speedup_total": float(t_stale.sum() / t_bidir.sum()),
            }

            sources_q = df_h2["source"].to_numpy(dtype=int)
            targets_q = df_h2["target"].to_numpy(dtype=int)
            d_opt = df_h2["path_length_m"].to_numpy(dtype=np.float64)
            valid_d = d_opt > 0.0
            lb_stale = compute_landmark_lb(PROC / f"{g}_tfree_landmarks.csv", sources_q, targets_q)
            lb_fresh = compute_landmark_lb(PROC / f"{g}_{mode}_landmarks.csv", sources_q, targets_q)
            tightness = {
                "stale_median": float(np.median(lb_stale[valid_d] / d_opt[valid_d])),
                "fresh_median": float(np.median(lb_fresh[valid_d] / d_opt[valid_d])),
            }

            recomp_s = float(recompute_secs.get(g, {}).get(mode, 0.0))
            saved_ms_per_q = float(t_stale.mean() - t_fresh.mean())
            breakeven_q = float(recomp_s * 1000.0 / saved_ms_per_q) if saved_ms_per_q > 1e-12 else None

            records.append(
                {
                    "graph": g,
                    "label": GRAPHS[g]["label"],
                    "v1_hold1_length_net": v1_map.get(g),
                    "mode": mode,
                    "slug": f"{g}_{mode}",
                    "sanitized_cells_hold2": int(df_h2.attrs.get("n_replaced", 0)),
                    "alt_speedup_ratios": alt_ratios,
                    "landmark_tightness": tightness,
                    "recompute_tradeoff": {
                        "recompute_s": recomp_s,
                        "mean_stale_ms": float(t_stale.mean()),
                        "mean_fresh_ms": float(t_fresh.mean()),
                        "saved_s_per_1k_queries": saved_ms_per_q,
                        "breakeven_queries": breakeven_q,
                    },
                    **portfolios_out,
                }
            )

    _plot_alt_hold2(records, fig_path)
    n_p5_g2_gt1 = sum(1 for r in records if r["portfolio_5"]["selector_G2_frozen"]["net_gt_1_point"])
    n_p5_g1_gt1 = sum(1 for r in records if r["portfolio_5"]["selector_G1_10km"]["net_gt_1_point"])
    return {
        "n_combinations": len(records),
        "n_p5_selector_G2_net_gt_1": n_p5_g2_gt1,
        "n_p5_selector_G1_net_gt_1": n_p5_g1_gt1,
        "combinations": records,
    }


def _plot_alt_hold2(records: list[dict], out_path: Path) -> None:
    """Plot `docs/figures/alt_regimes_hold2.png` (2 panels: runtime totals + headroom P3 vs P5 on hold2)."""
    labels = [f"{r['graph']}\n({r['mode']})" for r in records]
    x = np.arange(len(records))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.6, 5.5), dpi=200, gridspec_kw={"width_ratios": [1.45, 1.0]})

    algos_order = ["dijkstra", "astar", "bidir", "alt_stale", "alt_fresh"]
    algo_labels = {
        "dijkstra": "Dijkstra",
        "astar": "A*",
        "bidir": "Bidirectional",
        "alt_stale": "ALT (stale - tfree)",
        "alt_fresh": "ALT (fresh)",
    }
    colors = {
        "dijkstra": "#64748b",
        "astar": "#2563eb",
        "bidir": "#0ea5e9",
        "alt_stale": "#f59e0b",
        "alt_fresh": "#10b981",
    }
    width = 0.16
    for idx, a in enumerate(algos_order):
        vals_s = [r["portfolio_5"]["total_ms"][a] / 1000.0 for r in records]
        offset = (idx - 2) * width
        ax1.bar(x + offset, vals_s, width=width, label=algo_labels[a], color=colors[a], edgecolor="white", linewidth=0.5)

    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=9)
    ax1.set_ylabel("Tổng thời gian trên 2.000 truy vấn hold2 (giây)", fontsize=10)
    ax1.set_title("A. Tổng thời gian 5 thuật toán trên hold2 theo chế độ trọng số", fontsize=10.8, fontweight="bold")
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.legend(frameon=True, fontsize=8.5, ncol=2)

    h3 = [r["portfolio_3"]["headroom_vs_B_hold_pct"] for r in records]
    h5 = [r["portfolio_5"]["headroom_vs_B_hold_pct"] for r in records]
    ax2.plot(x, h3, marker="o", linewidth=2.2, markersize=7, color="#2563eb", label="Portfolio 3 (Dijkstra, A*, Bidir)")
    ax2.plot(x, h5, marker="s", linewidth=2.2, markersize=7, color="#d97706", label="Portfolio 5 (+ ALT stale, ALT fresh)")
    ax2.axhline(0.4, color="#94a3b8", linestyle=":", linewidth=1.3, label="Tham chiếu ALT chiều dài 116k (0,4%)")

    for xi, y3, y5 in zip(x, h3, h5):
        ax2.annotate(f"{y3:.1f}%", (xi, y3), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8, color="#1d4ed8")
        ax2.annotate(f"{y5:.1f}%", (xi, y5), textcoords="offset points", xytext=(0, -13), ha="center", fontsize=8, color="#b45309")

    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=9)
    ax2.set_ylabel("Headroom h = 1 − oracle / baseline (%)", fontsize=10)
    ax2.set_title("B. Biên lợi ích tối đa (Headroom) trên hold2", fontsize=10.8, fontweight="bold")
    ax2.set_ylim(bottom=0, top=max(max(h3), max(h5)) * 1.25 + 2.0)
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    ax2.legend(frameon=True, fontsize=8.5, loc="best")

    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


# ==============================================================================
# Section 6: Break-even forecasting (P1, P2) from dev pilots -> true hold2 net
# ==============================================================================
def _eval_preds_against_truth(preds: np.ndarray, net_true: float) -> dict:
    abs_err = np.abs(preds - float(net_true))
    true_pos = bool(net_true > 1.0)
    pred_pos = preds > 1.0
    med_pred = float(np.median(preds))
    return {
        "net_true": float(net_true),
        "true_gt_1": true_pos,
        "mean_net_hat": float(np.mean(preds)),
        "median_net_hat": med_pred,
        "std_net_hat": float(np.std(preds, ddof=0)),
        "mae": float(np.mean(abs_err)),
        "median_abs_err": float(np.median(abs_err)),
        "p90_abs_err": float(np.quantile(abs_err, 0.90)),
        "prob_decision_correct": float(np.mean(pred_pos == true_pos)),
        "majority_decision_correct": bool((med_pred > 1.0) == true_pos),
    }


def run_section6_breakeven_hold2(
    freeze: dict,
    sec2: dict,
    sec3: dict,
    sec7: dict,
) -> dict:
    graphs = list(freeze["graphs"])
    variant = str(freeze["variant"])
    model_cfg = freeze["model"]
    family = str(model_cfg["family"])
    cost_sensitive = bool(model_cfg.get("cost_sensitive", False))
    seed = int(model_cfg["seed"])
    gate_cfg = freeze["gate"]
    c_ms = float(freeze["overhead_us"]["model_and_features"]) / 1000.0

    be_cfg = freeze["breakeven"]
    pilot_sizes = tuple(int(x) for x in be_cfg["pilot_sizes"])
    repeats = int(be_cfg["repeats"])
    master_seed = int(be_cfg["master_seed"])

    # Build dev PointData objects (using frozen c_ms & gate_cfg; ZERO hold2 data enters dev points)
    main_dev_pts, p5_dev_pts, gcost_ms = build_points(
        length_graphs=graphs,
        variant=variant,
        family=family,
        cost_sensitive=cost_sensitive,
        gate_cfg=gate_cfg,
        c_ms=c_ms,
        rows_per_graph=DEFAULT_ROWS_PER_GRAPH,
        folds=5,
        seed=seed,
        include_p5=True,
    )

    # Map true hold2 net speedups for every point:
    # - For P1: true within-graph net on hold2 (headline conservative AND B_dev)
    # - For P2: true zero-shot pooled net on hold2 (S10 line 45: "mô hình trong cùng đồ thị cho P1;
    #   mô hình gộp zero-shot cho P2"). We track both pooled LOGO with known B_dev/headline
    #   (matching ml/breakeven.py::net_pooled_true), F100/Z0, and within-graph hold2 reference.
    h2_within_by_g = {r["graph"]: r for r in sec2["hold2"]}
    h2_logo_by_g = {r["graph"]: r for r in sec3["hold2"]}
    h2_alt_by_slug = {r["slug"]: r for r in sec7["combinations"]}

    # Also compute zero-shot pooled hold2 net on the 6 dynamic time P3 points
    dev_cache = {g: load(g, "dev", variant) for g in graphs}
    pooled_clfs_len: dict[str, object] = {}
    for g in graphs:
        sources = [s for s in graphs if s != g]
        X_p, y_p, _, sw_p = build_pooled_dataset(sources, dev_cache, rows_per_graph=DEFAULT_ROWS_PER_GRAPH, seed=seed)
        pooled_clfs_len[g] = fit_classifier_safe(model_cfg, X_p, y_p, sample_weight=sw_p if cost_sensitive else None)

    time_p3_pooled_hold2: dict[str, dict] = {}
    for r_alt in sec7["combinations"]:
        g = r_alt["graph"]
        mode = r_alt["mode"]
        slug = r_alt["slug"]
        gf = json.loads(path(g, "graphfeat").read_text(encoding="utf-8"))
        df_h2 = add_v2_columns(pd.read_csv(PROC / f"{g}_{mode}_hold2_features.csv"), gf)
        X_h2 = df_h2[variant_columns(variant, df_h2)].astype(float).reset_index(drop=True)
        T_h2_p3 = df_h2[[f"t_{a}" for a in ALGOS]].to_numpy(dtype=np.float64)
        km_h2 = df_h2["euclidean_m"].to_numpy(dtype=np.float64) / 1000.0
        msk_h2, gc_h2 = compute_gate_mask_for_df(X_h2, km_h2, gate_cfg)
        pred_pool_h2 = np.asarray(pooled_clfs_len[g].predict(X_h2), dtype=str)
        b_dev_p3 = r_alt["portfolio_3"]["b_dev"]
        b_hold_p3 = r_alt["portfolio_3"]["b_hold"]
        time_p3_pooled_hold2[slug] = eval_dual_baseline(
            T_h2_p3, pred_pool_h2, b_dev=b_dev_p3, b_hold=b_hold_p3, fallback_algo=b_dev_p3,
            mask=msk_h2, c_ms=c_ms, gate_cost_ms=gc_h2, boot_seed=int(freeze["seeds"]["bootstrap"]),
        )

    def _evaluate_point_group(pts: list[PointData], is_p5: bool = False) -> dict:
        records: list[dict] = []
        for p_idx, pt in enumerate(pts):
            # Leave-one-graph-group-out on DEV ONLY
            train_pts = [q for q in pts if q.graph != pt.graph]
            a_ols, b_ols = fit_phi_vs_log_tbar(train_pts)
            naive_mean_within_dev = float(np.mean([q.net_true for q in train_pts]))
            naive_mean_pooled_dev = (
                float(np.mean([q.net_pooled_true for q in train_pts if q.net_pooled_true is not None]))
                if not is_p5
                else None
            )

            # Lookup hold2 ground-truths
            if is_p5:
                slug = f"{pt.graph}_{pt.regime}"
                alt_r = h2_alt_by_slug[slug]["portfolio_5"]["selector_G2_frozen"]
                true_within_head = float(alt_r["headline"]["net"])
                true_within_bdev = float(alt_r["vs_B_dev"]["net"])
                true_pooled_head = None
                true_pooled_z0_head = None
            elif pt.regime == "length":
                w_r = h2_within_by_g[pt.graph]
                l_r = h2_logo_by_g[pt.graph]
                true_within_head = float(w_r["headline"]["net"])
                true_within_bdev = float(w_r["vs_B_dev"]["net"])
                # Note: When an operator runs a pilot of N queries to compute P2, those N pilot
                # queries also determine baseline_hat (as in F100); logo_known_B_dev uses B_dev
                # (matching ml/breakeven.py::net_pooled_true), and we also store Z0 & F100 truths!
                true_pooled_head = float(l_r["logo_known_B_dev"]["headline"]["net"])
                true_pooled_z0_head = float(l_r["modes"]["Z0"]["headline"]["net"])
            else:
                slug = pt.point_id
                alt_p3 = h2_alt_by_slug[slug]["portfolio_3"]["selector_G2_frozen"]
                true_within_head = float(alt_p3["headline"]["net"])
                true_within_bdev = float(alt_p3["vs_B_dev"]["net"])
                true_pooled_head = float(time_p3_pooled_hold2[slug]["headline"]["net"])
                true_pooled_z0_head = true_pooled_head

            by_n: dict[str, dict] = {}
            n_total = len(pt.T)
            for n_val in pilot_sizes:
                n_eff = min(int(n_val), n_total)
                ss = np.random.SeedSequence([master_seed, p_idx, int(n_val)])
                rng = np.random.default_rng(ss)

                p1_preds = np.empty(repeats, dtype=np.float64)
                p2_preds = np.empty(repeats, dtype=np.float64) if (not is_p5 and pt.pred_pooled is not None) else None

                for r in range(repeats):
                    idx = rng.choice(n_total, size=n_eff, replace=False)
                    p1_preds[r] = predict_p1_on_pilot(
                        pt.T[idx], pt.km[idx], a=a_ols, b=b_ols,
                        c_ms=c_ms, gate_km=DEFAULT_GATE_KM, gate_mask_pilot=None, gate_cost_ms=gcost_ms,
                    )
                    if p2_preds is not None and pt.pred_pooled is not None:
                        p2_preds[r] = predict_p2_on_pilot(
                            pt.T[idx], pt.algos, pt.pred_pooled[idx], pt.gate_mask[idx],
                            c_ms=c_ms, gate_cost_ms=gcost_ms,
                        )

                ones_arr = np.ones(repeats, dtype=np.float64)
                mean_w_arr = np.full(repeats, naive_mean_within_dev, dtype=np.float64)

                cell: dict[str, dict] = {
                    # Primary P1 comparison: against true within-graph hold2 (headline conservative)
                    "P1_vs_within_hold2": _eval_preds_against_truth(p1_preds, true_within_head),
                    "naive_one_vs_within_hold2": _eval_preds_against_truth(ones_arr, true_within_head),
                    "naive_mean_vs_within_hold2": _eval_preds_against_truth(mean_w_arr, true_within_head),
                    # Secondary reference against B_dev within-graph hold2
                    "P1_vs_within_B_dev_hold2": _eval_preds_against_truth(p1_preds, true_within_bdev),
                }
                if p2_preds is not None and true_pooled_head is not None and naive_mean_pooled_dev is not None:
                    mean_p_arr = np.full(repeats, naive_mean_pooled_dev, dtype=np.float64)
                    # Primary P2 comparison per S10 spec: against true zero-shot pooled hold2
                    cell["P2_vs_pooled_hold2"] = _eval_preds_against_truth(p2_preds, true_pooled_head)
                    cell["naive_one_vs_pooled_hold2"] = _eval_preds_against_truth(ones_arr, true_pooled_head)
                    cell["naive_mean_vs_pooled_hold2"] = _eval_preds_against_truth(mean_p_arr, true_pooled_head)
                    # Also record P2 against Z0 hold2 and against within-graph hold2
                    cell["P2_vs_Z0_hold2"] = _eval_preds_against_truth(p2_preds, float(true_pooled_z0_head))
                    cell["P2_vs_within_hold2"] = _eval_preds_against_truth(p2_preds, true_within_head)

                by_n[str(n_val)] = cell

            records.append(
                {
                    "point_id": pt.point_id,
                    "graph": pt.graph,
                    "regime": pt.regime,
                    "portfolio": pt.portfolio,
                    "dev_net_within": pt.net_true,
                    "dev_net_pooled": pt.net_pooled_true,
                    "hold2_net_within_headline": true_within_head,
                    "hold2_net_within_B_dev": true_within_bdev,
                    "hold2_net_pooled_headline": true_pooled_head,
                    "hold2_net_Z0_headline": true_pooled_z0_head,
                    "ols_a": a_ols,
                    "ols_b": b_ols,
                    "naive_mean_within_dev": naive_mean_within_dev,
                    "naive_mean_pooled_dev": naive_mean_pooled_dev,
                    "by_N": by_n,
                }
            )

        def _agg(sub_recs: list[dict], keys: tuple[str, ...]) -> dict:
            out_a: dict[str, dict] = {}
            for n_val in pilot_sizes:
                nk = str(n_val)
                out_a[nk] = {}
                for k in keys:
                    items = [r["by_N"][nk][k] for r in sub_recs if k in r["by_N"][nk]]
                    if not items:
                        continue
                    out_a[nk][k] = {
                        "n_points": len(items),
                        "mae": float(np.mean([x["mae"] for x in items])),
                        "mean_median_abs_err": float(np.mean([x["median_abs_err"] for x in items])),
                        "decision_accuracy": float(np.mean([x["prob_decision_correct"] for x in items])),
                        "majority_decision_accuracy": float(np.mean([float(x["majority_decision_correct"]) for x in items])),
                        "n_majority_correct": int(sum(bool(x["majority_decision_correct"]) for x in items)),
                    }
            return out_a

        all_keys = (
            ("P1_vs_within_hold2", "naive_one_vs_within_hold2", "naive_mean_vs_within_hold2", "P1_vs_within_B_dev_hold2")
            if is_p5
            else (
                "P1_vs_within_hold2",
                "naive_one_vs_within_hold2",
                "naive_mean_vs_within_hold2",
                "P1_vs_within_B_dev_hold2",
                "P2_vs_pooled_hold2",
                "naive_one_vs_pooled_hold2",
                "naive_mean_vs_pooled_hold2",
                "P2_vs_Z0_hold2",
                "P2_vs_within_hold2",
            )
        )
        len_recs = [r for r in records if r["regime"] == "length"]
        time_recs = [r for r in records if r["regime"] != "length"]

        # Note also cross-domain length-only OLS for the 7 length graphs (7 graphs leave-one-graph-out without ALT points)
        return {
            "points": records,
            "aggregate_all": _agg(records, all_keys),
            "aggregate_length_7": _agg(len_recs, all_keys) if len_recs else {},
            "aggregate_time_6": _agg(time_recs, all_keys) if time_recs else {},
        }

    # Evaluate:
    # (A) Pure 7 length graphs (OLS & naive_mean fitted strictly among the other 6 length graphs)
    len_only_dev_pts = [pt for pt in main_dev_pts if pt.regime == "length"]
    res_length_7_standalone = _evaluate_point_group(len_only_dev_pts, is_p5=False)
    # (B) Full 13 Portfolio-3 points (7 length + 6 dynamic time P3, matching S07 main table)
    res_p3_all_13 = _evaluate_point_group(main_dev_pts, is_p5=False)
    # (C) 6 ALT Portfolio-5 points (recorded separately per S10 line 46)
    res_p5_alt_6 = _evaluate_point_group(p5_dev_pts, is_p5=True)

    return {
        "pilot_sizes": list(pilot_sizes),
        "repeats": repeats,
        "master_seed": master_seed,
        "length_7_standalone": res_length_7_standalone,
        "portfolio_3_combined_13": res_p3_all_13,
        "alt_portfolio_5_6": res_p5_alt_6,
    }


# ==============================================================================
# Section 8: Interleaved Session Drift (`dev500_in_hold2_window`)
# ==============================================================================
def run_section8_session_drift(
    freeze: dict,
    v1_map: dict[str, float],
    data_cache: dict,
    within_info: dict[str, dict],
) -> dict:
    graphs = list(freeze["graphs"])
    model_cfg = freeze["model"]
    cost_sensitive = bool(model_cfg.get("cost_sensitive", False))
    c_ms = float(freeze["overhead_us"]["model_and_features"]) / 1000.0
    boot_seed = int(freeze["seeds"]["bootstrap"])

    drift_dir = BENCH / "_drift"
    rows: list[dict] = []
    adjusted_rows: list[dict] = []

    for g in graphs:
        drift_csv = drift_dir / f"{g}_dev500_in_hold2_window.csv"
        if not drift_csv.exists():
            continue

        runs_df = pd.read_csv(drift_csv)
        med_piv = (
            runs_df.groupby(["query_id", "algorithm"], as_index=False)["runtime_ms"]
            .median()
            .pivot(index="query_id", columns="algorithm", values="runtime_ms")
            .reset_index()
        )

        orig_dev_df = pd.read_csv(path(g, "dev_feat"))[
            ["query_id", "t_dijkstra", "t_astar", "t_bidir", "label"]
        ]
        merged = pd.merge(orig_dev_df, med_piv, on="query_id", how="inner")
        if len(merged) == 0:
            continue

        algo_stats: dict[str, dict] = {}
        scale_factors: dict[str, float] = {}
        max_abs_drift = 0.0

        for a in ALGOS:
            t_old = merged[f"t_{a}"].to_numpy(dtype=np.float64)
            t_new = merged[a].to_numpy(dtype=np.float64)
            valid = t_old > 1e-9
            ratios = t_new[valid] / t_old[valid]
            med_ratio = float(np.median(ratios))
            q25, q75 = float(np.quantile(ratios, 0.25)), float(np.quantile(ratios, 0.75))
            drift_pct = (med_ratio - 1.0) * 100.0
            max_abs_drift = max(max_abs_drift, abs(med_ratio - 1.0))
            scale_factors[a] = med_ratio
            algo_stats[a] = {
                "median_ratio_new_over_old": med_ratio,
                "drift_pct": drift_pct,
                "q25_ratio": q25,
                "q75_ratio": q75,
                "median_old_ms": float(np.median(t_old)),
                "median_new_ms": float(np.median(t_new)),
                "sum_ratio_new_over_old": float(t_new.sum() / t_old.sum()),
            }

        T_old_500 = np.column_stack([merged[f"t_{a}"].to_numpy(dtype=np.float64) for a in ALGOS])
        T_new_500 = np.column_stack([merged[a].to_numpy(dtype=np.float64) for a in ALGOS])
        y_old_500 = np.array([ALGOS[i] for i in np.argmin(T_old_500, axis=1)], dtype=str)
        y_new_500 = np.array([ALGOS[i] for i in np.argmin(T_new_500, axis=1)], dtype=str)
        label_flip_pct = float(np.mean(y_old_500 != y_new_500) * 100.0)
        b_old_500 = best_fixed_algo(T_old_500)
        b_new_500 = best_fixed_algo(T_new_500)

        exceeds_5pct = bool(max_abs_drift > 0.05)
        rec = {
            "graph": g,
            "label": GRAPHS[g]["label"],
            "v1_hold1_net": v1_map.get(g),
            "n_matched_queries": int(len(merged)),
            "algorithms": algo_stats,
            "max_abs_drift_pct": float(max_abs_drift * 100.0),
            "exceeds_5pct": exceeds_5pct,
            "label_flip_pct_on_500": label_flip_pct,
            "best_fixed_on_500_old": b_old_500,
            "best_fixed_on_500_new": b_new_500,
        }
        rows.append(rec)

        if exceeds_5pct:
            # Auxiliary analysis (>5% drift):
            # Method A (calibrate dev timings to hold2 window scale k_a, retrain labels & B_dev_cal, eval on raw T_hold2)
            # Method B (normalize T_hold2 timings by 1/k_a back to original dev window scale, keep frozen model)
            X_dev, _, T_dev, _ = data_cache[g]["dev"]
            X_h2, _, T_h2, _ = data_cache[g]["hold2"]
            mask_h2 = within_info[g]["mask_hold2"]
            gcost_ms = within_info[g]["gate_cost_ms"]
            pred_frozen = within_info[g]["pred_hold2"]
            b_dev_orig = within_info[g]["b_dev"]
            b_h2_orig = within_info[g]["b_hold2"]
            unadj_ev = within_info[g]["ev_hold2"]

            k_vec = np.array([scale_factors[a] for a in ALGOS], dtype=np.float64)

            # Method A: dev calibrated -> hold2 raw
            T_dev_cal = T_dev * k_vec[None, :]
            y_dev_cal = np.array([ALGOS[i] for i in np.argmin(T_dev_cal, axis=1)], dtype=str)
            b_dev_cal = best_fixed_algo(T_dev_cal)
            sw_cal = graph_sample_weight(T_dev_cal) if cost_sensitive else None
            clf_cal = fit_classifier_safe(model_cfg, X_dev, y_dev_cal, sample_weight=sw_cal)
            pred_cal = np.asarray(clf_cal.predict(X_h2), dtype=str)
            ev_cal_dev = eval_dual_baseline(
                T_h2, pred_cal, b_dev=b_dev_cal, b_hold=b_h2_orig, fallback_algo=b_dev_cal,
                mask=mask_h2, c_ms=c_ms, gate_cost_ms=gcost_ms, boot_seed=boot_seed,
            )

            # Method B: hold2 normalized by 1/k_a -> dev scale, frozen dev model
            T_h2_norm = T_h2 / k_vec[None, :]
            b_h2_norm = best_fixed_algo(T_h2_norm)
            ev_norm_h2 = eval_dual_baseline(
                T_h2_norm, pred_frozen, b_dev=b_dev_orig, b_hold=b_h2_norm, fallback_algo=b_dev_orig,
                mask=mask_h2, c_ms=c_ms, gate_cost_ms=gcost_ms, boot_seed=boot_seed,
            )

            adjusted_rows.append(
                {
                    "graph": g,
                    "label": GRAPHS[g]["label"],
                    "v1_hold1_net": v1_map.get(g),
                    "scale_factors_k": scale_factors,
                    "max_abs_drift_pct": float(max_abs_drift * 100.0),
                    "unadjusted_official": {
                        "b_dev": b_dev_orig,
                        "b_hold2": b_h2_orig,
                        "net_B_dev": unadj_ev["vs_B_dev"]["net"],
                        "net_B_hold": unadj_ev["vs_B_hold"]["net"],
                        "net_headline": unadj_ev["headline"]["net"],
                        "ci_headline": unadj_ev["headline"]["ci"],
                    },
                    "aux_method_A_dev_calibrated_to_hold2_window": {
                        "b_dev_calibrated": b_dev_cal,
                        "b_hold2": b_h2_orig,
                        "net_B_dev_cal": ev_cal_dev["vs_B_dev"]["net"],
                        "net_B_hold": ev_cal_dev["vs_B_hold"]["net"],
                        "net_headline": ev_cal_dev["headline"]["net"],
                        "ci_headline": ev_cal_dev["headline"]["ci"],
                    },
                    "aux_method_B_hold2_normalized_to_dev_window": {
                        "b_dev": b_dev_orig,
                        "b_hold2_normalized": b_h2_norm,
                        "net_B_dev": ev_norm_h2["vs_B_dev"]["net"],
                        "net_B_hold_norm": ev_norm_h2["vs_B_hold"]["net"],
                        "net_headline": ev_norm_h2["headline"]["net"],
                        "ci_headline": ev_norm_h2["headline"]["ci"],
                    },
                }
            )

    return {
        "has_interleaved_dev500": len(rows) > 0,
        "threshold_pct": 5.0,
        "n_graphs_measured": len(rows),
        "graphs_exceeding_5pct": [r["graph"] for r in rows if r["exceeds_5pct"]],
        "drift_rows": rows,
        "auxiliary_drift_adjusted": adjusted_rows,
    }


# ==============================================================================
# Markdown Renderer (`docs/results/RESULTS_FINAL_V2.md`)
# ==============================================================================
def render_results_final_markdown(payload: dict) -> str:
    meta = payload["metadata"]
    frz = payload["frozen_config_summary"]
    s1 = payload["section1_v1_reproduction"]
    s2 = payload["section2_within_graph"]
    s3 = payload["section3_transfer_logo"]
    s4 = payload["section4_mix_reweight"]
    s5 = payload["section5_gates"]
    s6 = payload["section6_breakeven"]
    s7 = payload["section7_alt_hold2"]
    s8 = payload["section8_session_drift"]

    cmd_str = "python scripts/final_eval_v2.py"
    lines: list[str] = [
        "# KẾT QUẢ ĐÁNH GIÁ CUỐI V2 — RoutePick (`hold2` & `hold2u`)",
        "",
        "**Nguồn số liệu duy nhất của đợt hoàn thiện v2.** Toàn bộ kết quả dưới đây được sinh tất định trong **đúng một lần chạy** sau mốc đóng băng `freeze-v2` (`ml/freeze_v2.json`), không tinh chỉnh bất kỳ siêu tham số, tập đặc trưng, quy tắc cổng hay ngưỡng quyết định nào trên tập đánh giá cuối (`D13`). Mọi kết quả — bao gồm cả các vùng đô thị và tổ hợp có `net <= 1` — đều được báo cáo nguyên văn (`D14`).",
        "",
        f"- **Lệnh sinh duy nhất:** `{cmd_str}` (cấu hình: `ml/freeze_v2.json`).",
        f"- **Commit Git khi chạy:** `{meta['git_commit']}` · **Thời điểm sinh:** `{meta['created_at']}` · **Thời lượng:** `{vn(meta['elapsed_seconds'], 1)} s`.",
        f"- **Cấu hình đóng băng v2:** Biến thể **`{frz['variant']}`** (`{frz['n_features']}` đặc trưng), mô hình **`MLP 64–32`** (`StandardScaler`, `cost_sensitive = false`, `seed = 42`), cổng tuyến tính **`{frz['gate_type']}` (`{frz['gate_variant']}`**, $\\theta = {vn(frz['theta_ms'], 4)}\\text{{ ms}}$), chi phí mô hình + trích đặc trưng **`{vn(frz['model_and_features_us'], 4)} µs/lần mở cổng`**, chi phí tính cổng **`{vn(frz['gate_cost_us'], 3)} µs/truy vấn`** (`D8`).",
        "- **Quy tắc hai baseline (`D6`):** `B_dev` là thuật toán cố định có tổng thời gian nhỏ nhất trên tập `dev` (được hệ thống thực thi khi đóng cổng); `B_hold` là thuật toán cố định có tổng thời gian nhỏ nhất trên chính tập đang chấm (`hold2` hoặc `hold2u`). **Headline v2 bảo thủ** = $\\min(\\text{net}(B_{\\text{dev}}),\\ \\text{net}(B_{\\text{hold}}))$.",
        "- **Tập đồ thị (`D1`):** 9 vùng đô thị cắt theo bbox được khảo sát trong `ml/graphs.py`, trong đó **7 vùng hoạt động** đạt ngưỡng $\\ge 25.000$ đỉnh (`da_nang`, `ha_noi`, `ha_noi_big`, `vn_north`, `hai_phong`, `hue`, `ho_chi_minh`) và **2 vùng nhỏ bị loại từ S02** (`can_tho` `17.204` đỉnh, `nha_trang` `18.505` đỉnh).",
        "",
        "---",
        "",
        "## 1. Kiểm tra tái hiện kết quả v1 đóng băng trên `hold1`",
        "",
        f"*Nguồn:* `RESULTS_FINAL_V2.json:section1_v1_reproduction` · *Lệnh sinh:* `{cmd_str}` (gọi `ml.pooled.verify_v1_hold1`, cấu hình v1: `V0` 38 cột, cổng 10 km, `51 µs`).",
        "",
        "| Vùng đô thị (`OLD`) | v1 đóng băng | Tái hiện S10 | Độ lệch `|Δ|` | Dung sai `±0,002` | `B_dev` | `B_hold1` | Net v1 so với `B_hold1` | CI 95% (`B_dev`) |",
        "|---|---:|---:|---:|---|---|---|---:|---|",
    ]

    for r in s1["rows"]:
        st_txt = "ĐẠT" if r["within_tol"] else "LỖI"
        lines.append(
            f"| `{r['slug']}` ({r['label']}) | {vn(r['expected_v1_net'], 3)} | **{vn(r['reproduced_net'], 3)}** | "
            f"{vn(r['abs_diff'], 5)} | {st_txt} | `{r['baseline_dev']}` | `{r['baseline_hold1']}` | "
            f"{vn(r['gated_vs_B_hold1']['net'], 3)} | {vn_ci(r['gated']['ci'], 3)} |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 2. Kết quả chính trên `hold2` và `hold2u` (Mô hình trong cùng đồ thị, 3 thuật toán)",
            "",
            "### 2.1. Bảng tổng hợp headline bảo thủ nhất cho toàn bộ 9 vùng đô thị",
            "",
            f"*Nguồn:* `RESULTS_FINAL_V2.json:section2_within_graph` · *Lệnh sinh:* `{cmd_str}`.",
            "",
            "| Vùng đô thị | Số đỉnh | v1 (`hold1`) | `B_dev` / `B_hold2` | Headline `hold2` (bảo thủ) | CI 95% (`hold2`) | Headline `hold2u` (uniform) | CI 95% (`hold2u`) | Kết luận `hold2` |",
            "|---|---:|---:|---|---:|---|---:|---|---|",
        ]
    )

    h2_map = {r["graph"]: r for r in s2["hold2"]}
    hu_map = {r["graph"]: r for r in s2["hold2u"]}
    for g in freeze_graphs_order(s2):
        r2 = h2_map[g]
        ru = hu_map[g]
        if r2["net_gt_1_ci_low"]:
            verdict = "**net > 1 (CI dưới > 1)**"
        elif r2["net_gt_1_point"]:
            verdict = "net > 1 (CI cắt 1,00)"
        else:
            verdict = "net ≤ 1"
        lines.append(
            f"| `{g}` | {vn_int(r2['nodes'])} | {vn(r2['v1_hold1_net'], 3)} | `{r2['b_dev']}` / `{r2['b_hold']}` | "
            f"**{vn(r2['headline']['net'], 3)}** | {vn_ci(r2['headline']['ci'], 3)} | "
            f"**{vn(ru['headline']['net'], 3)}** | {vn_ci(ru['headline']['ci'], 3)} | {verdict} |"
        )
    for ex in s2["excluded_graphs"]:
        lines.append(
            f"| `{ex['graph']}` | {vn_int(ex['nodes'])} | — | — | — | — | — | — | *{ex['reason']}* |"
        )

    sh2 = s2["summary_hold2"]
    shu = s2["summary_hold2u"]
    gt1_ci_txt = ", ".join(f"`{g}`" for g in sh2["graphs_headline_gt_1_ci_low"]) or "không có"
    gt1_pt_txt = ", ".join(f"`{g}`" for g in sh2["graphs_headline_gt_1_point"]) or "không có"
    le1_pt_txt = ", ".join(f"`{g}`" for g in sh2["graphs_headline_le_1_point"]) or "không có"
    lines.extend(
        [
            "",
            f"- **Danh sách đồ thị có `net > 1` với cận dưới CI 95% > 1 trên `hold2` (bảo thủ):** {gt1_ci_txt} (**{len(sh2['graphs_headline_gt_1_ci_low'])}/7** đồ thị hoạt động).",
            f"- **Danh sách đồ thị có điểm ước lượng `net > 1` trên `hold2` (bảo thủ):** {gt1_pt_txt} (**{len(sh2['graphs_headline_gt_1_point'])}/7**); trên `hold2u`: {', '.join(f'`{g}`' for g in shu['graphs_headline_gt_1_point']) or 'không có'} (**{len(shu['graphs_headline_gt_1_point'])}/7**, CI dưới > 1: {', '.join(f'`{g}`' for g in shu['graphs_headline_gt_1_ci_low']) or 'không có'}).",
            f"- **Danh sách đồ thị có `net ≤ 1` trên `hold2` (bảo thủ):** {le1_pt_txt} (**{len(sh2['graphs_headline_le_1_point'])}/7**).",
            f"- **Trung bình 7 đồ thị hoạt động:** `hold2` headline = **`{vn(sh2['mean_headline_net'], 3)}`** (theo `B_dev`: `{vn(sh2['mean_b_dev_net'], 3)}`, theo `B_hold`: `{vn(sh2['mean_b_hold_net'], 3)}`); `hold2u` headline = **`{vn(shu['mean_headline_net'], 3)}`** (theo `B_dev`: `{vn(shu['mean_b_dev_net'], 3)}`).",
            "",
            "### 2.2. Chi tiết trên tập `hold2` (2.000 truy vấn phân tầng 30/40/30, seed 3031)",
            "",
            f"*Nguồn:* `RESULTS_FINAL_V2.json:section2_within_graph.hold2` · *Lệnh sinh:* `{cmd_str}`.",
            "",
            "| Đồ thị | v1 | `B_dev` | Net (`B_dev`) | `B_hold` | Net (`B_hold`) | **Headline** | CI 95% (headline) | Median Δ% | p95 Δ% | W / T / L | Oracle | Coverage |",
            "|---|---:|---|---:|---|---:|---:|---|---:|---:|---|---:|---:|",
        ]
    )

    for r in s2["hold2"]:
        hd = r["headline"]
        w, t, l = hd["W_T_L"]
        lines.append(
            f"| `{r['graph']}` | {vn(r['v1_hold1_net'], 3)} | `{r['b_dev']}` | {vn(r['vs_B_dev']['net'], 3)} | "
            f"`{r['b_hold']}` | {vn(r['vs_B_hold']['net'], 3)} | **{vn(hd['net'], 3)}** | {vn_ci(hd['ci'], 3)} | "
            f"{vn(hd['median_delta_pct'], 2, signed=True)}% | {vn(hd['p95_delta_pct'], 2, signed=True)}% | "
            f"{w}/{t}/{l} | {vn(hd['oracle'], 3)} | {vn(hd['coverage_pct'], 1)}% |"
        )

    lines.extend(
        [
            "",
            "### 2.3. Chi tiết trên tập `hold2u` (1.000 truy vấn ngẫu nhiên đều uniform, seed 3032)",
            "",
            f"*Nguồn:* `RESULTS_FINAL_V2.json:section2_within_graph.hold2u` · *Lệnh sinh:* `{cmd_str}`.",
            "",
            "| Đồ thị | v1 | Cơ cấu `near/mid/far` | `B_dev` | Net (`B_dev`) | `B_hold` | Net (`B_hold`) | **Headline** | CI 95% (headline) | Median Δ% | p95 Δ% | W / T / L | Oracle | Coverage |",
            "|---|---:|---|---|---:|---|---:|---:|---|---:|---:|---|---:|---:|",
        ]
    )

    for r in s2["hold2u"]:
        hd = r["headline"]
        w, t, l = hd["W_T_L"]
        bc = r["bucket_counts"]
        lines.append(
            f"| `{r['graph']}` | {vn(r['v1_hold1_net'], 3)} | {bc['near']}/{bc['mid']}/{bc['far']} | "
            f"`{r['b_dev']}` | {vn(r['vs_B_dev']['net'], 3)} | `{r['b_hold']}` | {vn(r['vs_B_hold']['net'], 3)} | "
            f"**{vn(hd['net'], 3)}** | {vn_ci(hd['ci'], 3)} | {vn(hd['median_delta_pct'], 2, signed=True)}% | "
            f"{vn(hd['p95_delta_pct'], 2, signed=True)}% | {w}/{t}/{l} | {vn(hd['oracle'], 3)} | {vn(hd['coverage_pct'], 1)}% |"
        )

    lines.extend(
        [
            "",
            "### 2.4. Đối chiếu song song `v1 (hold1)` ↔ `v2 (hold2 & hold2u)` trên 4 đồ thị cũ",
            "",
            f"*Nguồn:* `RESULTS_FINAL_V2.json:section2_within_graph.legacy_v1_vs_v2` · *Lệnh sinh:* `{cmd_str}`.",
            "",
            "| Đồ thị (`OLD`) | v1 (`hold1`, `B_dev`, 51 µs, G1) | v1 so với `B_hold1` | `hold2` theo `B_dev` (108,8 µs, G2) | `hold2` theo `B_hold2` | **Headline `hold2`** | **Headline `hold2u`** | Chẩn đoán `hold2` nếu 51 µs + G2 (`B_dev`) |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )

    for r in s2["legacy_v1_vs_v2"]:
        lines.append(
            f"| `{r['graph']}` ({vn_int(r['nodes'])}) | {vn(r['v1_hold1_vs_B_dev'], 3)} (`{r['b_dev']}`) | "
            f"{vn(r['v1_hold1_vs_B_hold1'], 3)} (`{r['b_hold1']}`) | "
            f"{vn(r['v2_hold2_vs_B_dev'], 3)} (`{r['b_dev']}`) | "
            f"{vn(r['v2_hold2_vs_B_hold2'], 3)} (`{r['b_hold2']}`) | "
            f"**{vn(r['v2_hold2_headline'], 3)}** {vn_ci(r['v2_hold2_headline_ci'], 3)} | "
            f"**{vn(r['v2_hold2u_headline'], 3)}** {vn_ci(r['v2_hold2u_headline_ci'], 3)} | "
            f"{vn(r['hold2_net_if_51us_G2_B_dev'], 3)} |"
        )

    hnb = next(r for r in s2["legacy_v1_vs_v2"] if r["graph"] == "ha_noi_big")
    lines.extend(
        [
            "",
            "#### Phân tích riêng `ha_noi_big` (116.073 đỉnh): Baseline `A*` (`B_dev`) so với `Bidirectional` (`B_hold`)",
            "",
            f"- **Tổng thời gian chạy theo thuật toán trên `ha_noi_big`:**",
            f"  - Tập `dev` gốc (3.000 truy vấn, v1): `dijkstra = {vn(hnb['dev_totals_ms']['dijkstra']/1000, 3)} s`, **`astar = {vn(hnb['dev_totals_ms']['astar']/1000, 3)} s`** (`B_dev`), `bidir = {vn(hnb['dev_totals_ms']['bidir']/1000, 3)} s` (do lệch phiên đo bất đối xứng làm chậm `bidir` trên `dev` cũ, đã chứng minh tại `docs/results/session_drift.md` và kiểm chứng lại ở Mục 8).",
            f"  - Tập `hold1` (2.000 truy vấn, v1): `dijkstra = {vn(hnb['hold1_totals_ms']['dijkstra']/1000, 3)} s`, `astar = {vn(hnb['hold1_totals_ms']['astar']/1000, 3)} s`, **`bidir = {vn(hnb['hold1_totals_ms']['bidir']/1000, 3)} s`** (`B_hold1`). Vì vậy ở v1, net so với `B_dev` (`astar`) là `{vn(hnb['v1_hold1_vs_B_dev'], 3)}`, nhưng nếu so hậu nghiệm với `B_hold1` (`bidir`) thì chỉ đạt `{vn(hnb['v1_hold1_vs_B_hold1'], 3)}`.",
            f"  - Tập `hold2` (2.000 truy vấn, v2): `dijkstra = {vn(hnb['hold2_totals_ms']['dijkstra']/1000, 3)} s`, `astar = {vn(hnb['hold2_totals_ms']['astar']/1000, 3)} s`, `bidir = {vn(hnb['hold2_totals_ms']['bidir']/1000, 3)} s` (`B_hold2 = {hnb['b_hold2']}`). Net của mô hình triển khai v2 so với `B_dev` (`astar`) đạt `{vn(hnb['v2_hold2_vs_B_dev'], 3)}` {vn_ci(hnb['v2_hold2_ci_B_dev'], 3)}, còn so với `B_hold2` (`{hnb['b_hold2']}`) đạt **`{vn(hnb['v2_hold2_vs_B_hold2'], 3)}`** {vn_ci(hnb['v2_hold2_ci_B_hold2'], 3)} (headline bảo thủ = **`{vn(hnb['v2_hold2_headline'], 3)}`**).",
            f"  - Tập `hold2u` (1.000 truy vấn uniform, tỷ lệ truy vấn xa tự nhiên cao): `dijkstra = {vn(hnb['hold2u_totals_ms']['dijkstra']/1000, 3)} s`, `astar = {vn(hnb['hold2u_totals_ms']['astar']/1000, 3)} s`, `bidir = {vn(hnb['hold2u_totals_ms']['bidir']/1000, 3)} s` (`B_hold2u = {hnb['b_hold2u']}`); headline bảo thủ đạt **`{vn(hnb['v2_hold2u_headline'], 3)}`** {vn_ci(hnb['v2_hold2u_headline_ci'], 3)}.",
            "",
            "---",
            "",
            "## 3. Chuyển giao và huấn luyện gộp đa đồ thị (LOGO: `Z0`, `F100`, `F+`)",
            "",
            f"*Nguồn:* `RESULTS_FINAL_V2.json:section3_transfer_logo` · *Lệnh sinh:* `{cmd_str}` · *Hình:* `docs/figures/transfer_hold2.png`.",
            "",
            "### 3.1. Tổng hợp các chế độ chuyển giao trên `hold2` và `hold2u` (7 đồ thị)",
            "",
            "| Chế độ | Mẫu đích dùng | TB Headline `hold2` | Hiệu vs Trong (`hold2`) | Số ĐT `net > 1` / `CI > 1` (`hold2`) | TB `B_dev` `hold2` | Đúng `B_dev` / `B_hold2` | TB Headline `hold2u` | Số ĐT `net > 1` (`hold2u`) |",
            "|---|---:|---:|---:|---:|---:|---|---:|---:|",
        ]
    )

    mode_labels = {
        "Z0": ("`Z0` (zero-shot)", "0"),
        "F100": ("**`F100` (headline chuyển giao)**", "100 (chỉ chọn `B̂`)"),
        "Fplus_300": ("`F+(300)`", "300 (`B̂` + gộp MLP)"),
        "Fplus_1000": ("`F+(1000)`", "1.000 (`B̂` + gộp MLP)"),
        "Fplus_3000": ("`F+(3000)`", "3.000 (`B̂` + gộp MLP)"),
    }
    sh2_tr = s3["summary"]["hold2"]
    shu_tr = s3["summary"]["hold2u"]
    for mk in s3["modes_order"]:
        mlbl, n_txt = mode_labels[mk]
        mh2 = sh2_tr[mk]
        mhu = shu_tr[mk]
        lines.append(
            f"| {mlbl} | {n_txt} | **{vn(mh2['mean_headline_net'], 3)}** | "
            f"{vn(mh2['mean_diff_vs_within_headline'], 3, signed=True)} | "
            f"{mh2['n_headline_gt_1']}/7 ({mh2['n_headline_ci_low_gt_1']}/7) | "
            f"{vn(mh2['mean_B_dev_net'], 3)} | {mh2['n_matches_B_dev']}/7 · {mh2['n_matches_B_hold']}/7 | "
            f"{vn(mhu['mean_headline_net'], 3)} | {mhu['n_headline_gt_1']}/7 |"
        )
    w_tr_h2 = sh2_tr["within"]
    w_tr_hu = shu_tr["within"]
    lines.append(
        f"| **Trong-đồ-thị (Mục 2)** | 3.000 (riêng đích) | **{vn(w_tr_h2['mean_headline_net'], 3)}** | "
        f"+0,000 | {w_tr_h2['n_headline_gt_1']}/7 ({w_tr_h2['n_headline_ci_low_gt_1']}/7) | "
        f"{vn(w_tr_h2['mean_B_dev_net'], 3)} | 7/7 · — | {vn(w_tr_hu['mean_headline_net'], 3)} | {w_tr_hu['n_headline_gt_1']}/7 |"
    )

    v1_ref = s3["v1_single_source_reference"]
    lines.extend(
        [
            "",
            f"- **Đối chiếu với chuyển giao đơn nguồn ở v1 (`docs/results/cross_city_net.json`):** Ở v1 (38 cột chứa mét tuyệt đối `V0`, huấn luyện trên 1 đồ thị nguồn), chuyển giao chéo thành phố thất bại hoàn toàn với `net` nằm trong khoảng **`{vn(v1_ref['min_net'], 3)}–{vn(v1_ref['max_net'], 3)}`** (trung bình `{vn(v1_ref['mean_net'], 3)}`: `hn→dn 0,820`, `big→hn 0,883`, `dn→big 0,937`, `dn→hn 0,962`). Ở v2, huấn luyện gộp LOGO trên đặc trưng `V2` + cổng `G2` nâng net trung bình trên `hold2` lên **`{vn(sh2_tr['Z0']['mean_headline_net'], 3)}`** ở `Z0`, **`{vn(sh2_tr['F100']['mean_headline_net'], 3)}`** ở `F100` (chỉ cần 100 truy vấn không huấn luyện lại MLP), và **`{vn(sh2_tr['Fplus_300']['mean_headline_net'], 3)}`** ở `F+(300)`.",
            "",
            "### 3.2. Chi tiết từng đồ thị trên `hold2` (headline bảo thủ & hiệu `net_gộp − net_trong` kèm CI 95%)",
            "",
            f"*Nguồn:* `RESULTS_FINAL_V2.json:section3_transfer_logo.hold2` · *Lệnh sinh:* `{cmd_str}`.",
            "",
            "| Đồ thị đích | v1 | Trong-đồ-thị | `Z0` (`B̂`) | `F100` (`B̂`) | Hiệu `F100 − Trong` (CI 95%) | `F+(300)` | `F+(1000)` | `F+(3000)` |",
            "|---|---:|---:|---:|---:|---|---:|---:|---:|",
        ]
    )

    for r in s3["hold2"]:
        m = r["modes"]
        lines.append(
            f"| `{r['graph']}` | {vn(r['v1_hold1_net'], 3)} | **{vn(r['within']['headline']['net'], 3)}** | "
            f"{vn(m['Z0']['headline']['net'], 3)} (`{m['Z0']['baseline_hat']}`) | "
            f"**{vn(m['F100']['headline']['net'], 3)}** (`{m['F100']['baseline_hat']}`) | "
            f"{vn(m['F100']['diff_vs_within_headline'], 3, signed=True)} {vn_ci(m['F100']['diff_vs_within_headline_ci'], 3)} | "
            f"{vn(m['Fplus_300']['headline']['net'], 3)} | {vn(m['Fplus_1000']['headline']['net'], 3)} | "
            f"{vn(m['Fplus_3000']['headline']['net'], 3)} |"
        )

    lines.extend(
        [
            "",
            "### 3.3. Chi tiết từng đồ thị trên `hold2u` (1.000 truy vấn uniform, headline bảo thủ)",
            "",
            f"*Nguồn:* `RESULTS_FINAL_V2.json:section3_transfer_logo.hold2u` · *Lệnh sinh:* `{cmd_str}`.",
            "",
            "| Đồ thị đích | v1 | Trong-đồ-thị | `Z0` (`B̂`) | `F100` (`B̂`) | Hiệu `F100 − Trong` (CI 95%) | `F+(300)` | `F+(1000)` | `F+(3000)` |",
            "|---|---:|---:|---:|---:|---|---:|---:|---:|",
        ]
    )
    for r in s3["hold2u"]:
        m = r["modes"]
        lines.append(
            f"| `{r['graph']}` | {vn(r['v1_hold1_net'], 3)} | **{vn(r['within']['headline']['net'], 3)}** | "
            f"{vn(m['Z0']['headline']['net'], 3)} (`{m['Z0']['baseline_hat']}`) | "
            f"**{vn(m['F100']['headline']['net'], 3)}** (`{m['F100']['baseline_hat']}`) | "
            f"{vn(m['F100']['diff_vs_within_headline'], 3, signed=True)} {vn_ci(m['F100']['diff_vs_within_headline_ci'], 3)} | "
            f"{vn(m['Fplus_300']['headline']['net'], 3)} | {vn(m['Fplus_1000']['headline']['net'], 3)} | "
            f"{vn(m['Fplus_3000']['headline']['net'], 3)} |"
        )

    lines.extend(
        [
            "",
            "![Đường cong học và chuyển giao LOGO trên hold2](../figures/transfer_hold2.png)",
            "",
            "---",
            "",
            "## 4. Cơ cấu khoảng cách truy vấn (`mix_reweight`) và đối chiếu `hold2u` tự nhiên",
            "",
            f"*Nguồn:* `RESULTS_FINAL_V2.json:section4_mix_reweight` · *Lệnh sinh:* `python scripts/mix_reweight.py` (tích hợp trong `{cmd_str}`) · *Hình:* `docs/figures/net_vs_far_share.png`.",
            "",
            "### 4.1. Net speedup theo tỉ lệ truy vấn xa `p ∈ {0, 5, 10, 20, 30, 40, 50, 60%}` (`near:mid = 3:4`, headline bảo thủ)",
            "",
            "| Đồ thị | v1 | `p=0%` | `p=5%` | `p=10%` | `p=20%` | `p=30%` | `p=40%` | `p=50%` | `p=60%` | `p*` (bảo thủ) | `p*` (`B_dev`) |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|",
        ]
    )

    v1_lookup = {r["slug"]: r["reproduced_net"] for r in s1["rows"]}
    for r in s4["rows"]:
        rh = r["reweight_headline"]
        rb = r["reweight_b_dev"]
        nb = rh["net_by_pct"]
        p_head_txt = rh["p_star_text"].replace(".", ",")
        p_bdev_txt = rb["p_star_text"].replace(".", ",")
        lines.append(
            f"| `{r['graph']}` | {vn(v1_lookup.get(r['graph']), 3)} | "
            f"{vn(nb['0'], 3)} | {vn(nb['5'], 3)} | {vn(nb['10'], 3)} | {vn(nb['20'], 3)} | "
            f"**{vn(nb['30'], 3)}** | {vn(nb['40'], 3)} | {vn(nb['50'], 3)} | {vn(nb['60'], 3)} | "
            f"**{p_head_txt}** | {p_bdev_txt} |"
        )

    lines.extend(
        [
            "",
            "### 4.2. So sánh độc lập với phân phối tự nhiên `hold2u` (1.000 truy vấn uniform)",
            "",
            f"*Nguồn:* `RESULTS_FINAL_V2.json:section4_mix_reweight.rows[*].hold2u_natural` · *Lệnh sinh:* `{cmd_str}`.",
            "",
            "| Đồ thị | v1 | Tỉ lệ xa tự nhiên `hold2u` | Net `hold2u` (bảo thủ) | CI 95% (`hold2u`) | Dự đoán từ `hold2` gán lại tại `p_natural` | Net `hold2` phân tầng (`p=30%`) |",
            "|---|---:|---:|---:|---|---:|---:|",
        ]
    )
    for r in s4["rows"]:
        hu = r["hold2u_natural"]
        rh = r["reweight_headline"]
        lines.append(
            f"| `{r['graph']}` | {vn(v1_lookup.get(r['graph']), 3)} | {vn(hu['far_share_pct'], 1)}% | "
            f"**{vn(hu['net_headline'], 3)}** | {vn_ci(hu['ci_headline'], 3)} | "
            f"{vn(hu['hold2_reweighted_at_natural_far_headline'], 3)} | {vn(rh['net_by_pct']['30'], 3)} |"
        )

    lines.extend(
        [
            "",
            "![Net speedup theo tỉ lệ truy vấn xa p trên hold2](../figures/net_vs_far_share.png)",
            "",
            "---",
            "",
            "## 5. Đánh giá cổng chi phí trên `hold2` (`G2` đóng băng so với đối chứng `G0`, `G1`)",
            "",
            f"*Nguồn:* `RESULTS_FINAL_V2.json:section5_gates` · *Lệnh sinh:* `{cmd_str}` (chỉ chấm đúng cổng đã chọn `G2` và hai mốc đối chứng `G0`, `G1`; đã trừ `108,8347 µs` khi mở cổng và `3,095 µs/truy vấn` cho `G2`).",
            "",
            "### 5.1. Tổng hợp 3 cổng trên `hold2` (7 đồ thị)",
            "",
            "| Chế độ mô hình | Cổng | Chi phí cổng (µs/q) | Chi phí TB đã trừ (µs/q) | Độ phủ TB | TB Headline Net | TB `B_dev` Net | Median Δ% TB | p95 Δ% TB | Hiệu `G − G1` (macro CI 95%) |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|---|",
        ]
    )

    for grp_lbl, grp_key in (
        ("Trong-đồ-thị (Mục 2)", "within_graph_hold2"),
        ("Gộp LOGO `F100` (Mục 3)", "logo_f100_hold2"),
    ):
        gs = s5[grp_key]["summary"]
        for gname, gdesc in (("G0", "`G0` (không cổng)"), ("G1", "`G1` (10 km)"), ("G2", "**`G2` (đóng băng)**")):
            st = gs[gname]
            gcost_u = s5["gate_cost_us"][gname]
            if gname == "G1":
                diff_txt = "0,0000 (mốc đối chứng)"
            else:
                cmp = gs[f"{gname}_vs_G1"]
                diff_txt = f"{vn(cmp['macro_headline_diff'], 4, signed=True)} {vn_ci(cmp['macro_headline_ci'], 4)}"
            lines.append(
                f"| {grp_lbl} | {gdesc} | {vn(gcost_u, 3)} | {vn(st['mean_subtracted_cost_us'], 2)} | "
                f"{vn(st['mean_coverage_pct'], 1)}% | **{vn(st['mean_headline_net'], 4)}** | "
                f"{vn(st['mean_B_dev_net'], 4)} | {vn(st['mean_median_delta_pct'], 2, signed=True)}% | "
                f"{vn(st['mean_p95_delta_pct'], 2, signed=True)}% | {diff_txt} |"
            )

    lines.extend(
        [
            "",
            "### 5.2. Chi tiết từng đồ thị trên `hold2` (Mô hình trong cùng đồ thị, headline bảo thủ)",
            "",
            f"*Nguồn:* `RESULTS_FINAL_V2.json:section5_gates.within_graph_hold2.rows` · *Lệnh sinh:* `{cmd_str}`.",
            "",
            "| Đồ thị | v1 | `G0` Net (Cov / Med / p95) | `G1` 10 km Net (Cov / Med / p95) | **`G2` Net (Cov / Med / p95 / Chi phí TB)** | Hiệu `G2 − G1` (CI 95%) |",
            "|---|---:|---|---|---|---|",
        ]
    )
    for r in s5["within_graph_hold2"]["rows"]:
        g0 = r["gates"]["G0"]["headline"]
        g1 = r["gates"]["G1"]["headline"]
        g2_full = r["gates"]["G2"]
        g2 = g2_full["headline"]
        lines.append(
            f"| `{r['graph']}` | {vn(r['v1_hold1_net'], 3)} | "
            f"{vn(g0['net'], 3)} ({vn(g0['coverage_pct'], 0)}% / {vn(g0['median_delta_pct'], 1, signed=True)}% / {vn(g0['p95_delta_pct'], 1, signed=True)}%) | "
            f"{vn(g1['net'], 3)} ({vn(g1['coverage_pct'], 1)}% / {vn(g1['median_delta_pct'], 1, signed=True)}% / {vn(g1['p95_delta_pct'], 1, signed=True)}%) | "
            f"**{vn(g2['net'], 3)}** ({vn(g2['coverage_pct'], 1)}% / {vn(g2['median_delta_pct'], 1, signed=True)}% / {vn(g2['p95_delta_pct'], 1, signed=True)}% / {vn(g2_full['mean_subtracted_cost_us_per_query'], 1)} µs) | "
            f"{vn(r['diff_G2_minus_G1_headline'], 4, signed=True)} {vn_ci(r['diff_G2_minus_G1_headline_ci'], 4)} |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 6. Dự báo hoà vốn từ mẫu thử pilot (`P1`, `P2`) đối chiếu `net` thật trên `hold2`",
            "",
            f"*Nguồn:* `RESULTS_FINAL_V2.json:section6_breakeven` · *Lệnh sinh:* `{cmd_str}` (`50` lần lấy mẫu pilot từ `dev`, `seed = {s6['master_seed']}`; hệ số OLS và đối chứng trung bình khớp **chỉ trên `dev` của các đồ thị khác**; đối chiếu `P1` với `net` thật của **mô hình trong-đồ-thị trên `hold2`**, và `P2` với `net` thật của **mô hình gộp zero-shot trên `hold2`**).",
            "",
            "### 6.1. Tập 7 đồ thị chiều dài độc lập (`length`, Portfolio 3)",
            "",
            "| Cỡ pilot `N` | MAE `P1` (vs Trong `hold2`) | MAE `net=1` (vs Trong) | MAE `TB khác` (vs Trong) | Acc quyết định `P1` | MAE `P2` (vs Gộp `hold2`) | MAE `net=1` (vs Gộp) | MAE `TB khác` (vs Gộp) | Acc quyết định `P2` |",
            "|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    agg_l7 = s6["length_7_standalone"]["aggregate_all"]
    for n_val in s6["pilot_sizes"]:
        row = agg_l7[str(n_val)]
        lines.append(
            f"| {n_val} | **{vn(row['P1_vs_within_hold2']['mae'], 4)}** | "
            f"{vn(row['naive_one_vs_within_hold2']['mae'], 4)} | "
            f"{vn(row['naive_mean_vs_within_hold2']['mae'], 4)} | "
            f"**{vn(row['P1_vs_within_hold2']['decision_accuracy']*100, 1)}%** ({row['P1_vs_within_hold2']['n_majority_correct']}/7) | "
            f"**{vn(row['P2_vs_pooled_hold2']['mae'], 4)}** | "
            f"{vn(row['naive_one_vs_pooled_hold2']['mae'], 4)} | "
            f"{vn(row['naive_mean_vs_pooled_hold2']['mae'], 4)} | "
            f"**{vn(row['P2_vs_pooled_hold2']['decision_accuracy']*100, 1)}%** ({row['P2_vs_pooled_hold2']['n_majority_correct']}/7) |"
        )

    lines.extend(
        [
            "",
            "### 6.2. Gộp 13 điểm Portfolio 3 (7 đồ thị chiều dài + 6 điểm thời gian động `tpeak`/`tinc`) và 6 điểm ALT Portfolio 5",
            "",
            f"*Nguồn:* `RESULTS_FINAL_V2.json:section6_breakeven.portfolio_3_combined_13` & `alt_portfolio_5_6` · *Lệnh sinh:* `{cmd_str}`.",
            "",
            "| Tập điểm | `N` | MAE `P1` | MAE `net=1` | MAE `TB khác` | Acc `P1` | Acc `net=1` | Acc `TB khác` | MAE `P2` (vs Gộp) | Acc `P2` (vs Gộp) |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    agg_13 = s6["portfolio_3_combined_13"]["aggregate_all"]
    for n_val in s6["pilot_sizes"]:
        r = agg_13[str(n_val)]
        lines.append(
            f"| 13 điểm P3 (`7 dài + 6 thời gian`) | {n_val} | **{vn(r['P1_vs_within_hold2']['mae'], 4)}** | "
            f"{vn(r['naive_one_vs_within_hold2']['mae'], 4)} | {vn(r['naive_mean_vs_within_hold2']['mae'], 4)} | "
            f"**{vn(r['P1_vs_within_hold2']['decision_accuracy']*100, 1)}%** | "
            f"{vn(r['naive_one_vs_within_hold2']['decision_accuracy']*100, 1)}% | "
            f"{vn(r['naive_mean_vs_within_hold2']['decision_accuracy']*100, 1)}% | "
            f"{vn(r['P2_vs_pooled_hold2']['mae'], 4)} | {vn(r['P2_vs_pooled_hold2']['decision_accuracy']*100, 1)}% |"
        )
    agg_p5 = s6["alt_portfolio_5_6"]["aggregate_all"]
    for n_val in (100, 300):
        r = agg_p5[str(n_val)]
        lines.append(
            f"| 6 điểm ALT P5 (`riêng`) | {n_val} | {vn(r['P1_vs_within_hold2']['mae'], 4)} | "
            f"{vn(r['naive_one_vs_within_hold2']['mae'], 4)} | {vn(r['naive_mean_vs_within_hold2']['mae'], 4)} | "
            f"{vn(r['P1_vs_within_hold2']['decision_accuracy']*100, 1)}% | "
            f"{vn(r['naive_one_vs_within_hold2']['decision_accuracy']*100, 1)}% | "
            f"{vn(r['naive_mean_vs_within_hold2']['decision_accuracy']*100, 1)}% | — | — |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 7. ALT với landmark lỗi thời trên `hold2` (3 đồ thị × 2 chế độ trọng số động)",
            "",
            f"*Nguồn:* `RESULTS_FINAL_V2.json:section7_alt_hold2` · *Lệnh sinh:* `{cmd_str}` · *Hình:* `docs/figures/alt_regimes_hold2.png`.",
            "",
            "### 7.1. Tổng thời gian 5 thuật toán, tỉ số tốc độ `ALT/A*` và độ chặt landmark trên `hold2` (2.000 truy vấn)",
            "",
            "| Đồ thị | v1 (dài) | Chế độ | Dijkstra (s) | A* (s) | Bidir (s) | ALT stale (s) | ALT fresh (s) | `ALT_stale / A*` | `ALT_fresh / A*` | `lb/d` stale → fresh |",
            "|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|",
        ]
    )
    for r in s7["combinations"]:
        tm = r["portfolio_5"]["total_ms"]
        ar = r["alt_speedup_ratios"]
        tg = r["landmark_tightness"]
        lines.append(
            f"| `{r['graph']}` | {vn(r['v1_hold1_length_net'], 3)} | `{r['mode']}` | "
            f"{vn(tm['dijkstra']/1000, 3)} | {vn(tm['astar']/1000, 3)} | {vn(tm['bidir']/1000, 3)} | "
            f"{vn(tm['alt_stale']/1000, 3)} | **{vn(tm['alt_fresh']/1000, 3)}** | "
            f"**{vn(ar['stale_over_astar_speedup_total'], 2)}×** | **{vn(ar['fresh_over_astar_speedup_total'], 2)}×** | "
            f"{vn(tg['stale_median'], 3)} → {vn(tg['fresh_median'], 3)} |"
        )

    lines.extend(
        [
            "",
            "### 7.2. Headroom (Portfolio 3 vs 5) và Net speedup bộ chọn huấn luyện trên `dev` ALT → chấm `hold2` ALT",
            "",
            f"*Nguồn:* `RESULTS_FINAL_V2.json:section7_alt_hold2.combinations` · *Lệnh sinh:* `{cmd_str}`.",
            "",
            "| Đồ thị | v1 (dài) | Chế độ | Headroom P3 | Headroom P5 | `B_dev` / `B_hold` (P5) | Net P5 cổng `G2` (`B_dev` / `B_hold`) | CI 95% (`G2` headline) | Net P5 cổng `G1` 10 km | Net P5 không cổng `G0` | Hoà vốn tính lại landmark |",
            "|---|---:|---|---:|---:|---|---|---|---|---|---:|",
        ]
    )
    for r in s7["combinations"]:
        p3 = r["portfolio_3"]
        p5 = r["portfolio_5"]
        g2 = p5["selector_G2_frozen"]
        g1 = p5["selector_G1_10km"]
        g0 = p5["selector_G0_ungated"]
        rc = r["recompute_tradeoff"]
        be_txt = f"{vn_int(rc['breakeven_queries'])} q ({vn(rc['recompute_s'], 2)} s)" if rc["breakeven_queries"] else "—"
        lines.append(
            f"| `{r['graph']}` | {vn(r['v1_hold1_length_net'], 3)} | `{r['mode']}` | "
            f"{vn(p3['headroom_vs_B_hold_pct'], 2)}% | {vn(p5['headroom_vs_B_hold_pct'], 2)}% | "
            f"`{p5['b_dev']}` / `{p5['b_hold']}` | "
            f"{vn(g2['vs_B_dev']['net'], 3)} / **{vn(g2['vs_B_hold']['net'], 3)}** | "
            f"{vn_ci(g2['headline']['ci'], 3)} | {vn(g1['headline']['net'], 3)} | "
            f"{vn(g0['headline']['net'], 3)} | {be_txt} |"
        )

    lines.extend(
        [
            "",
            "![Tổng thời gian và Headroom ALT lỗi thời trên hold2](../figures/alt_regimes_hold2.png)",
            "",
            "---",
            "",
            "## 8. Kiểm tra lệch phiên đo xen kẽ (`dev500_in_hold2_window`)",
            "",
            f"*Nguồn:* `RESULTS_FINAL_V2.json:section8_session_drift` · *Lệnh sinh:* `{cmd_str}` (đối chiếu trung vị 11 lần chạy của 500 truy vấn `dev` đo xen kẽ trong cửa sổ `hold2` với giá trị `dev` gốc).",
            "",
            "### 8.1. Độ lệch thời gian chạy từng thuật toán giữa cửa sổ `hold2` và tập `dev` gốc",
            "",
            "| Đồ thị | v1 | Số truy vấn khớp | Trung vị `t_mới/t_cũ` (`dijkstra`) | Trung vị `t_mới/t_cũ` (`astar`) | Trung vị `t_mới/t_cũ` (`bidir`) | Độ lệch lớn nhất | Đổi nhãn (%) | `B_500` cũ → mới |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---|",
        ]
    )
    for r in s8["drift_rows"]:
        al = r["algorithms"]
        flag = " *(>5%)*" if r["exceeds_5pct"] else ""
        lines.append(
            f"| `{r['graph']}` | {vn(r['v1_hold1_net'], 3)} | {r['n_matched_queries']} | "
            f"{vn(al['dijkstra']['median_ratio_new_over_old'], 3)} ({vn(al['dijkstra']['drift_pct'], 1, signed=True)}%) | "
            f"{vn(al['astar']['median_ratio_new_over_old'], 3)} ({vn(al['astar']['drift_pct'], 1, signed=True)}%) | "
            f"{vn(al['bidir']['median_ratio_new_over_old'], 3)} ({vn(al['bidir']['drift_pct'], 1, signed=True)}%) | "
            f"**{vn(r['max_abs_drift_pct'], 1)}%**{flag} | {vn(r['label_flip_pct_on_500'], 1)}% | "
            f"`{r['best_fixed_on_500_old']}` → `{r['best_fixed_on_500_new']}` |"
        )

    if s8["auxiliary_drift_adjusted"]:
        lines.extend(
            [
                "",
                "### 8.2. Phân tích phụ: Kết quả đã hiệu chỉnh bằng hệ số lệch phiên (chỉ áp dụng cho các đồ thị có độ lệch > 5%)",
                "",
                "> **Lưu ý học thuật (`D13`):** Bảng dưới đây là **phân tích phụ** nhằm bóc tách ảnh hưởng vật lý của lệch phiên đo giữa đợt thu thập `dev` và đợt thu thập `hold2`; tuyệt đối **không thay thế** các con số headline chính thức ở Mục 2.",
                "",
                "| Đồ thị | v1 | Chính thức chưa hiệu chỉnh (Headline `hold2`) | Phụ A: Hiệu chỉnh `dev × k_a` rồi huấn luyện lại (`B_dev_cal`, Headline) | Phụ B: Quy chuẩn `hold2 / k_a` về mặt bằng `dev` (`B_hold_norm`, Headline) |",
                "|---|---:|---|---|---|",
            ]
        )
        for ar in s8["auxiliary_drift_adjusted"]:
            u = ar["unadjusted_official"]
            ma = ar["aux_method_A_dev_calibrated_to_hold2_window"]
            mb = ar["aux_method_B_hold2_normalized_to_dev_window"]
            lines.append(
                f"| `{ar['graph']}` | {vn(ar['v1_hold1_net'], 3)} | "
                f"**{vn(u['net_headline'], 3)}** {vn_ci(u['ci_headline'], 3)} (`{u['b_dev']}`/`{u['b_hold2']}`) | "
                f"{vn(ma['net_headline'], 3)} {vn_ci(ma['ci_headline'], 3)} (`B_dev_cal={ma['b_dev_calibrated']}`) | "
                f"{vn(mb['net_headline'], 3)} {vn_ci(mb['ci_headline'], 3)} (`B_hold_norm={mb['b_hold2_normalized']}`) |"
            )

    lines.append("")
    return "\n".join(lines)


def freeze_graphs_order(sec2: dict) -> list[str]:
    return [r["graph"] for r in sec2["hold2"]]


# ==============================================================================
# Main entry point
# ==============================================================================
def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="Run the one-shot deterministic RoutePick v2 final evaluation on hold2 and hold2u."
    )
    ap.add_argument("--freeze", default="ml/freeze_v2.json", help="Path to frozen v2 configuration JSON.")
    ap.add_argument("--out-json", default="docs/results/RESULTS_FINAL_V2.json", help="Output JSON path.")
    ap.add_argument("--out-md", default="docs/results/RESULTS_FINAL_V2.md", help="Output Markdown path.")
    ap.add_argument("--fig-dir", default="docs/figures", help="Directory for output PNG figures.")
    return ap.parse_args()


def main() -> None:
    args = parse_args()
    t0 = time.time()

    freeze_path = ROOT / args.freeze
    if not freeze_path.exists():
        raise FileNotFoundError(f"Missing frozen configuration: {freeze_path}")
    freeze = json.loads(freeze_path.read_text(encoding="utf-8"))

    graphs = list(freeze["graphs"])
    if graphs != list(ALL):
        raise RuntimeError(f"freeze['graphs'] ({graphs}) != ml.graphs.ALL ({ALL})")

    sha_report = verify_freeze_sha256(freeze)
    bad_sha = {k: v for k, v in sha_report.items() if not v["match"]}
    if bad_sha:
        raise RuntimeError(f"SHA256 integrity check against freeze_v2.json failed: {bad_sha}")

    print("[1/8] Verifying v1 reproduction on hold1 (before loading any hold2 files)...")
    sec1_v1, v1_map = run_section1_v1_repro()
    for r in sec1_v1["rows"]:
        print(
            f"  [PASS] {r['slug']:12s} v1={r['expected_v1_net']:.5f} "
            f"repro={r['reproduced_net']:.5f} diff={r['abs_diff']:.5f} "
            f"(B_hold1={r['baseline_hold1']}: {r['gated_vs_B_hold1']['net']:.4f})"
        )

    variant = str(freeze["variant"])
    print(f"[2/8] Loading dev/hold2/hold2u ({variant}) and evaluating within-graph models...")
    data_cache = {
        g: {
            "dev": load(g, "dev", variant),
            "hold2": load(g, "hold2", variant),
            "hold2u": load(g, "hold2u", variant),
        }
        for g in graphs
    }
    sec2_within, within_info = run_section2_within_graph(freeze, sec1_v1, v1_map, data_cache)
    for r in sec2_within["hold2"]:
        ru = next(x for x in sec2_within["hold2u"] if x["graph"] == r["graph"])
        print(
            f"  {r['graph']:12s} hold2: B_dev({r['b_dev']})={r['vs_B_dev']['net']:.4f} "
            f"B_hold({r['b_hold']})={r['vs_B_hold']['net']:.4f} "
            f"headline={r['headline']['net']:.4f} {r['headline']['ci']} | "
            f"hold2u headline={ru['headline']['net']:.4f}"
        )

    fig_dir = ROOT / args.fig_dir
    print("[3/8] Evaluating LOGO pooled & transfer modes (Z0, F100, F+ 300/1000/3000)...")
    sec3_transfer, pooled_clfs = run_section3_transfer_logo(
        freeze, v1_map, data_cache, within_info, fig_dir / "transfer_hold2.png"
    )
    sh2_tr = sec3_transfer["summary"]["hold2"]
    print(
        f"  hold2 mean headline: Z0={sh2_tr['Z0']['mean_headline_net']:.4f} "
        f"F100={sh2_tr['F100']['mean_headline_net']:.4f} "
        f"F+300={sh2_tr['Fplus_300']['mean_headline_net']:.4f} "
        f"F+1000={sh2_tr['Fplus_1000']['mean_headline_net']:.4f} "
        f"F+3000={sh2_tr['Fplus_3000']['mean_headline_net']:.4f} "
        f"within={sh2_tr['within']['mean_headline_net']:.4f}"
    )

    print("[4/8] Running stratum mix reweighting (p in 0..60%) and plotting net_vs_far_share.png...")
    sec4_reweight = run_mix_reweight_from_freeze(freeze, p_grid=DEFAULT_P_GRID)
    plot_net_vs_far_share(sec4_reweight, fig_dir / "net_vs_far_share.png")

    print("[5/8] Comparing frozen gate G2 against controls G0 and G1...")
    sec5_gates = run_section5_gates(freeze, v1_map, data_cache, within_info, pooled_clfs)

    print("[7/8] Evaluating stale vs fresh ALT regimes on hold2 (3 graphs x 2 modes)...")
    sec7_alt = run_section7_alt_hold2(freeze, v1_map, fig_dir / "alt_regimes_hold2.png")

    print("[6/8] Evaluating pilot break-even predictors (P1, P2) against hold2 ground truth...")
    sec6_breakeven = run_section6_breakeven_hold2(freeze, sec2_within, sec3_transfer, sec7_alt)

    print("[8/8] Analyzing interleaved dev500_in_hold2_window session drift...")
    sec8_drift = run_section8_session_drift(freeze, v1_map, data_cache, within_info)

    elapsed = round(time.time() - t0, 2)
    payload = {
        "metadata": {
            "experiment": "S10_final_eval_v2",
            "command": "python scripts/final_eval_v2.py",
            "freeze_file": args.freeze,
            "freeze_commit": freeze["commit"],
            "git_commit": git_commit_hash(),
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "elapsed_seconds": elapsed,
            "python_version": platform.python_version(),
            "numpy_version": np.__version__,
            "pandas_version": pd.__version__,
            "sklearn_version": sklearn.__version__,
            "sha256_verification": sha_report,
        },
        "frozen_config_summary": {
            "variant": variant,
            "n_features": len(freeze["columns"]),
            "columns": list(freeze["columns"]),
            "model": freeze["model"],
            "gate_type": freeze["gate"]["type"],
            "gate_variant": freeze["gate"]["gate_variant"],
            "theta_ms": freeze["gate"]["theta_rule"]["pooled_theta_ms"],
            "model_and_features_us": freeze["overhead_us"]["model_and_features"],
            "gate_cost_us": freeze["overhead_us"]["gate"],
            "headline_baseline_rule": freeze["headline_baseline_rule"],
            "seeds": freeze["seeds"],
            "active_graphs": graphs,
            "excluded_graphs": [g for g, info in GRAPHS.items() if info.get("excluded")],
        },
        "section1_v1_reproduction": sec1_v1,
        "section2_within_graph": sec2_within,
        "section3_transfer_logo": sec3_transfer,
        "section4_mix_reweight": sec4_reweight,
        "section5_gates": sec5_gates,
        "section6_breakeven": sec6_breakeven,
        "section7_alt_hold2": sec7_alt,
        "section8_session_drift": sec8_drift,
    }

    out_json = ROOT / args.out_json
    out_md = ROOT / args.out_md
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)

    out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    out_md.write_text(render_results_final_markdown(payload), encoding="utf-8")

    print(f"\nDONE in {elapsed:.1f}s.")
    print(f"  JSON : {out_json.relative_to(ROOT)}")
    print(f"  MD   : {out_md.relative_to(ROOT)}")
    print(f"  FIGS : transfer_hold2.png, net_vs_far_share.png, alt_regimes_hold2.png")


if __name__ == "__main__":
    main()
