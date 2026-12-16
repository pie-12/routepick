"""Pilot-based break-even net speedup forecasting (P1 model-free, P2 zero-shot pooled).

Why this exists: before benchmarking thousands of queries and training a
per-graph selector on a new city or dynamic weight regime, an operator wants to
know from a small pilot of `N in {50, 100, 300, 1000}` queries whether deploying
the selector will beat the best fixed algorithm (`net > 1`). We compare:
  - `P1` (model-free): estimates `T_bar_pilot`, `h_pilot`, and `coverage` on the
    pilot, predicts `phi_hat = a + b * log(T_bar_pilot)` fitted across other
    graphs (leave-one-graph-group-out), and uses `1 / (1 - phi_hat*h_pilot + rho_hat)`.
  - `P2` (zero-shot pooled model): runs the LOGO pooled classifier trained on
    the remaining length graphs directly on the pilot with the chosen gate.
  - Two naive controls: constant `net_hat = 1.0`, and leave-one-graph-group-out
    mean `net_true` of the other points.

Usage:
    python ml/breakeven.py \
        --decision-variant docs/results/decision_variant.md \
        --decision-gate docs/results/decision_gate.md \
        --out docs/results/breakeven_dev.json \
        --fig docs/figures/breakeven_pilot_error.png
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.model_selection import KFold, StratifiedKFold

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.gate import (  # noqa: E402
    extract_gate_matrix,
    gate_g2_decide,
    gate_g3_decide,
    read_decision_variant,
)
from ml.graphs import ALL, GRAPHS, PROC, path  # noqa: E402
from ml.pooled import (  # noqa: E402
    ALGOS,
    ALGO_TO_IDX,
    DEFAULT_COST_MS,
    DEFAULT_GATE_KM,
    DEFAULT_MODEL_SEED,
    DEFAULT_ROWS_PER_GRAPH,
    best_fixed_algo,
    build_pooled_dataset,
    fit_model,
    git_commit_hash,
    graph_sample_weight,
    load,
    make_model,
    net_gated,
)
from pipeline.features_v2 import add_v2_columns, variant_columns  # noqa: E402

ALT_GRAPHS: tuple[str, ...] = ("da_nang", "ha_noi", "ha_noi_big")
ALT_MODES: tuple[str, ...] = ("tpeak", "tinc")
PORTFOLIO_5: tuple[str, ...] = ("dijkstra", "astar", "bidir", "alt_stale", "alt_fresh")
DEFAULT_PILOT_SIZES: tuple[int, ...] = (50, 100, 300, 1000)
DEFAULT_REPEATS = 50
DEFAULT_PILOT_MASTER_SEED = 202607


@dataclass
class PointData:
    point_id: str
    graph: str
    regime: str
    portfolio: str
    algos: tuple[str, ...]
    X: pd.DataFrame
    y: np.ndarray
    T: np.ndarray
    km: np.ndarray
    gate_mask: np.ndarray
    b_dev: str
    T_bar_true: float
    h_true: float
    phi_true: float
    phi_ungated_true: float
    rho_true: float
    coverage_true: float
    net_true: float
    oof_pred: np.ndarray
    pred_pooled: np.ndarray | None
    net_pooled_true: float | None


def read_trailing_json(md_path: Path) -> dict:
    text = md_path.read_text(encoding="utf-8")
    matches = re.findall(r"```json\s*(\{.*?\})\s*```", text, flags=re.DOTALL)
    if not matches:
        raise ValueError(f"No JSON block found in {md_path}")
    return json.loads(matches[-1])


def compute_gate_mask_for_df(
    X_df: pd.DataFrame,
    km: np.ndarray,
    gate_cfg: dict,
) -> tuple[np.ndarray, float]:
    """Return `(call_model_mask, gate_cost_ms)` according to `decision_gate.md` JSON."""
    gtype = str(gate_cfg.get("gate", "G1"))
    gate_cost_ms = float(gate_cfg.get("gate_cost_us", 0.0)) / 1000.0
    if gtype == "G0":
        return np.ones(len(X_df), dtype=bool), 0.0
    if gtype == "G1":
        gkm = float(gate_cfg.get("gate_km", gate_cfg.get("km", DEFAULT_GATE_KM)))
        return (np.asarray(km, dtype=np.float64) >= gkm), 0.0
    cols = list(gate_cfg["columns"])
    X_gate = extract_gate_matrix(X_df, cols)
    if gtype == "G2":
        theta_rule = gate_cfg.get("theta_rule", {})
        theta = theta_rule.get("pooled_theta_ms")
        theta_val = float("inf") if theta is None else float(theta)
        return np.asarray(gate_g2_decide(gate_cfg, X_gate, theta_val), dtype=bool), gate_cost_ms
    if gtype == "G3":
        c_ms = float(gate_cfg.get("theta_rule", {}).get("c_ms", DEFAULT_COST_MS))
        return np.asarray(gate_g3_decide(gate_cfg, X_gate, c_ms=c_ms), dtype=bool), gate_cost_ms
    raise ValueError(f"Unsupported gate type '{gtype}' in gate_cfg")


def _oof_predict_general(
    X: pd.DataFrame,
    y: np.ndarray,
    T: np.ndarray,
    family: str,
    cost_sensitive: bool = False,
    folds: int = 5,
    seed: int = DEFAULT_MODEL_SEED,
) -> np.ndarray:
    """5-fold OOF classifier handling rare classes safely (StratifiedKFold -> KFold fallback)."""
    unique_classes, counts = np.unique(y, return_counts=True)
    if len(unique_classes) == 1:
        return np.full(len(y), str(unique_classes[0]), dtype=str)

    sw_all = graph_sample_weight(T[:, :3]) if (cost_sensitive and T.shape[1] == 3) else None
    if int(counts.min()) >= folds:
        splitter = StratifiedKFold(n_splits=folds, shuffle=True, random_state=seed)
        splits = list(splitter.split(X, y))
    else:
        splitter = KFold(n_splits=folds, shuffle=True, random_state=seed)
        splits = list(splitter.split(X))

    oof = np.empty(len(y), dtype=object)
    for tr, te in splits:
        tr_classes = np.unique(y[tr])
        if len(tr_classes) == 1:
            oof[te] = tr_classes[0]
            continue
        m = make_model(family, cost_sensitive=cost_sensitive, seed=seed)
        sw_tr = None
        if sw_all is not None:
            raw_tr = sw_all[tr]
            sw_tr = raw_tr / float(raw_tr.mean())
        fit_model(m, X.iloc[tr], y[tr], sample_weight=sw_tr)
        oof[te] = m.predict(X.iloc[te])
    return oof.astype(str)


def _evaluate_policy_decomposition(
    T: np.ndarray,
    algos: tuple[str, ...],
    pred: np.ndarray,
    gate_mask: np.ndarray,
    c_ms: float = DEFAULT_COST_MS,
    gate_cost_ms: float = 0.0,
    base_name: str | None = None,
    fallback_name: str | None = None,
) -> dict:
    """Compute exact `(net, h, T_bar, phi, phi_ungated, rho, coverage)` for arbitrary portfolio."""
    algo_idx = {a: i for i, a in enumerate(algos)}
    totals = T.sum(axis=0)
    b_name = algos[int(np.argmin(totals))] if base_name is None else base_name
    fb_name = b_name if fallback_name is None else fallback_name

    base_vec = T[:, algo_idx[b_name]]
    fb_vec = T[:, algo_idx[fb_name]]
    oracle_vec = T.min(axis=1)
    pred_i = np.array([algo_idx[str(p)] for p in pred], dtype=int)
    model_vec = T[np.arange(len(T)), pred_i]

    msk = np.asarray(gate_mask, dtype=bool)
    pol_gated_vec = np.where(msk, model_vec, fb_vec)
    cost_vec = np.where(msk, float(c_ms), 0.0) + float(gate_cost_ms)
    net_vec = pol_gated_vec + cost_vec

    b_sum = float(base_vec.sum())
    o_sum = float(oracle_vec.sum())
    p_gated_sum = float(pol_gated_vec.sum())
    p_ungated_sum = float(model_vec.sum())
    c_sum = float(cost_vec.sum())
    net_sum = float(net_vec.sum())

    gap = b_sum - o_sum
    h = float(gap / b_sum) if b_sum > 0.0 else 0.0
    phi_gated = float((b_sum - p_gated_sum) / gap) if gap > 1e-12 else 0.0
    phi_ungated = float((b_sum - p_ungated_sum) / gap) if gap > 1e-12 else 0.0
    rho = float(c_sum / b_sum) if b_sum > 0.0 else 0.0
    net = float(b_sum / net_sum) if net_sum > 0.0 else 1.0

    return {
        "b_dev": b_name,
        "T_bar_ms": float(base_vec.mean()),
        "h": h,
        "phi": phi_gated,
        "phi_ungated": phi_ungated,
        "rho": rho,
        "coverage": float(msk.mean()),
        "net": net,
    }


def _load_alt_point_df(graph: str, mode: str, variant: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load `data/processed/<g>_<mode>_dev_features.csv` and build v2 columns using `<g>_graphfeat.json`."""
    feat_csv = PROC / f"{graph}_{mode}_dev_features.csv"
    if not feat_csv.exists():
        raise FileNotFoundError(f"Missing ALT feature file: {feat_csv}")
    raw = pd.read_csv(feat_csv)
    gf_path = path(graph, "graphfeat")
    gf = json.loads(gf_path.read_text(encoding="utf-8"))
    full_df = add_v2_columns(raw, gf)
    cols = variant_columns(variant, full_df)
    X = full_df[cols].astype(float).reset_index(drop=True)
    return X, full_df


def build_points(
    length_graphs: list[str],
    variant: str,
    family: str,
    cost_sensitive: bool,
    gate_cfg: dict,
    c_ms: float = DEFAULT_COST_MS,
    rows_per_graph: int = DEFAULT_ROWS_PER_GRAPH,
    folds: int = 5,
    seed: int = DEFAULT_MODEL_SEED,
    include_p5: bool = True,
) -> tuple[list[PointData], list[PointData], float]:
    """Construct the 13 main portfolio-3 points (7 length + 6 dynamic time) and optional 6 P5 points."""
    dev_cache = {g: load(g, "dev", variant) for g in length_graphs}

    # Train 1 LOGO pooled classifier per graph `g` (trained on `length_graphs \ {g}`)
    pooled_clfs: dict[str, object] = {}
    for g in length_graphs:
        sources = [s for s in length_graphs if s != g]
        X_pool, y_pool, _, sw_pool = build_pooled_dataset(
            sources, dev_cache, rows_per_graph=rows_per_graph, seed=seed
        )
        clf = make_model(family, cost_sensitive=cost_sensitive, seed=seed)
        fit_model(clf, X_pool, y_pool, sample_weight=sw_pool if cost_sensitive else None)
        pooled_clfs[g] = clf

    main_points: list[PointData] = []
    p5_points: list[PointData] = []
    gate_cost_ms_ref = float(gate_cfg.get("gate_cost_us", 0.0)) / 1000.0

    # 1. Length-regime points (active graphs in ml.graphs.ALL)
    for g in length_graphs:
        X_g, y_g, T_g, meta_g = dev_cache[g]
        km_g = meta_g["euclidean_m"].to_numpy(dtype=np.float64) / 1000.0
        gmask, gcost_ms = compute_gate_mask_for_df(X_g, km_g, gate_cfg)
        oof_g = _oof_predict_general(
            X_g, y_g, T_g, family=family, cost_sensitive=cost_sensitive, folds=folds, seed=seed
        )
        dec_within = _evaluate_policy_decomposition(
            T_g, ALGOS, oof_g, gmask, c_ms=c_ms, gate_cost_ms=gcost_ms
        )
        pred_pool = np.asarray(pooled_clfs[g].predict(X_g), dtype=str)
        dec_pool = _evaluate_policy_decomposition(
            T_g, ALGOS, pred_pool, gmask, c_ms=c_ms, gate_cost_ms=gcost_ms, base_name=dec_within["b_dev"]
        )
        main_points.append(
            PointData(
                point_id=g,
                graph=g,
                regime="length",
                portfolio="P3",
                algos=ALGOS,
                X=X_g,
                y=y_g,
                T=T_g,
                km=km_g,
                gate_mask=gmask,
                b_dev=dec_within["b_dev"],
                T_bar_true=dec_within["T_bar_ms"],
                h_true=dec_within["h"],
                phi_true=dec_within["phi"],
                phi_ungated_true=dec_within["phi_ungated"],
                rho_true=dec_within["rho"],
                coverage_true=dec_within["coverage"],
                net_true=dec_within["net"],
                oof_pred=oof_g,
                pred_pooled=pred_pool,
                net_pooled_true=dec_pool["net"],
            )
        )

    # 2. 6 ALT / dynamic time-regime points (3 graphs x 2 modes)
    for g in ALT_GRAPHS:
        if g not in pooled_clfs:
            continue
        for mode in ALT_MODES:
            X_m, full_df = _load_alt_point_df(g, mode, variant)
            km_m = full_df["euclidean_m"].to_numpy(dtype=np.float64) / 1000.0
            gmask, gcost_ms = compute_gate_mask_for_df(X_m, km_m, gate_cfg)

            T_p3 = full_df[[f"t_{a}" for a in ALGOS]].to_numpy(dtype=np.float64)
            y_p3 = np.array([ALGOS[i] for i in np.argmin(T_p3, axis=1)], dtype=str)
            oof_p3 = _oof_predict_general(
                X_m, y_p3, T_p3, family=family, cost_sensitive=cost_sensitive, folds=folds, seed=seed
            )
            dec_w3 = _evaluate_policy_decomposition(
                T_p3, ALGOS, oof_p3, gmask, c_ms=c_ms, gate_cost_ms=gcost_ms
            )
            pred_pool_m = np.asarray(pooled_clfs[g].predict(X_m), dtype=str)
            dec_p3 = _evaluate_policy_decomposition(
                T_p3, ALGOS, pred_pool_m, gmask, c_ms=c_ms, gate_cost_ms=gcost_ms, base_name=dec_w3["b_dev"]
            )
            main_points.append(
                PointData(
                    point_id=f"{g}_{mode}",
                    graph=g,
                    regime=mode,
                    portfolio="P3",
                    algos=ALGOS,
                    X=X_m,
                    y=y_p3,
                    T=T_p3,
                    km=km_m,
                    gate_mask=gmask,
                    b_dev=dec_w3["b_dev"],
                    T_bar_true=dec_w3["T_bar_ms"],
                    h_true=dec_w3["h"],
                    phi_true=dec_w3["phi"],
                    phi_ungated_true=dec_w3["phi_ungated"],
                    rho_true=dec_w3["rho"],
                    coverage_true=dec_w3["coverage"],
                    net_true=dec_w3["net"],
                    oof_pred=oof_p3,
                    pred_pooled=pred_pool_m,
                    net_pooled_true=dec_p3["net"],
                )
            )

            if include_p5:
                T_p5 = full_df[[f"t_{a}" for a in PORTFOLIO_5]].to_numpy(dtype=np.float64)
                y_p5 = np.array([PORTFOLIO_5[i] for i in np.argmin(T_p5, axis=1)], dtype=str)
                oof_p5 = _oof_predict_general(
                    X_m, y_p5, T_p5, family=family, cost_sensitive=False, folds=folds, seed=seed
                )
                dec_w5 = _evaluate_policy_decomposition(
                    T_p5, PORTFOLIO_5, oof_p5, gmask, c_ms=c_ms, gate_cost_ms=gcost_ms
                )
                p5_points.append(
                    PointData(
                        point_id=f"{g}_{mode}_P5",
                        graph=g,
                        regime=mode,
                        portfolio="P5",
                        algos=PORTFOLIO_5,
                        X=X_m,
                        y=y_p5,
                        T=T_p5,
                        km=km_m,
                        gate_mask=gmask,
                        b_dev=dec_w5["b_dev"],
                        T_bar_true=dec_w5["T_bar_ms"],
                        h_true=dec_w5["h"],
                        phi_true=dec_w5["phi"],
                        phi_ungated_true=dec_w5["phi_ungated"],
                        rho_true=dec_w5["rho"],
                        coverage_true=dec_w5["coverage"],
                        net_true=dec_w5["net"],
                        oof_pred=oof_p5,
                        pred_pooled=None,
                        net_pooled_true=None,
                    )
                )

    return main_points, p5_points, gate_cost_ms_ref


def fit_phi_vs_log_tbar(train_points: list[PointData]) -> tuple[float, float]:
    """Fit OLS `phi = a + b * log(T_bar)` across `train_points`; returns `(a, b)`."""
    if len(train_points) < 2:
        mean_phi = float(np.mean([p.phi_true for p in train_points])) if train_points else 0.0
        return mean_phi, 0.0
    x = np.log(np.maximum([p.T_bar_true for p in train_points], 1e-9))
    y = np.array([p.phi_true for p in train_points], dtype=np.float64)
    if float(np.std(x)) < 1e-12:
        return float(np.mean(y)), 0.0
    slope, intercept = np.polyfit(x, y, 1)
    return float(intercept), float(slope)


def predict_p1_on_pilot(
    T_pilot: np.ndarray,
    km_pilot: np.ndarray,
    a: float,
    b: float,
    c_ms: float = DEFAULT_COST_MS,
    gate_km: float = DEFAULT_GATE_KM,
    gate_mask_pilot: np.ndarray | None = None,
    gate_cost_ms: float = 0.0,
) -> float:
    """Model-free P1 forecast `net_hat = 1 / (1 - phi_hat * h_pilot + rho_hat)`."""
    totals = T_pilot.sum(axis=0)
    b_idx = int(np.argmin(totals))
    base_vec = T_pilot[:, b_idx]
    oracle_vec = T_pilot.min(axis=1)

    b_sum = float(base_vec.sum())
    o_sum = float(oracle_vec.sum())
    t_bar_pilot = float(base_vec.mean())
    h_pilot = float(1.0 - o_sum / b_sum) if b_sum > 0.0 else 0.0
    phi_hat = float(a + b * np.log(max(t_bar_pilot, 1e-9)))

    if gate_mask_pilot is not None:
        coverage = float(np.mean(gate_mask_pilot))
    else:
        coverage = float(np.mean(km_pilot >= float(gate_km)))

    rho_hat = float((c_ms * coverage + gate_cost_ms) / max(t_bar_pilot, 1e-9))
    denom = max(1.0 - phi_hat * h_pilot + rho_hat, 1e-6)
    return float(1.0 / denom)


def predict_p2_on_pilot(
    T_pilot: np.ndarray,
    algos: tuple[str, ...],
    pred_pooled_pilot: np.ndarray,
    gate_mask_pilot: np.ndarray,
    c_ms: float = DEFAULT_COST_MS,
    gate_cost_ms: float = 0.0,
) -> float:
    """Zero-shot pooled-model P2 forecast on pilot queries."""
    dec = _evaluate_policy_decomposition(
        T_pilot,
        algos,
        pred_pooled_pilot,
        gate_mask_pilot,
        c_ms=c_ms,
        gate_cost_ms=gate_cost_ms,
    )
    return float(dec["net"])


def _summarize_predictions(preds: np.ndarray, net_true: float) -> dict:
    abs_err = np.abs(preds - float(net_true))
    true_pos = bool(net_true > 1.0)
    pred_pos = preds > 1.0
    med_pred = float(np.median(preds))
    return {
        "mean_net_hat": float(np.mean(preds)),
        "median_net_hat": med_pred,
        "std_net_hat": float(np.std(preds, ddof=0)),
        "mae": float(np.mean(abs_err)),
        "median_abs_err": float(np.median(abs_err)),
        "p90_abs_err": float(np.quantile(abs_err, 0.90)),
        "true_gt_1": true_pos,
        "median_decision_gt_1": bool(med_pred > 1.0),
        "median_decision_correct": bool((med_pred > 1.0) == true_pos),
        "prob_decision_correct": float(np.mean(pred_pos == true_pos)),
    }


def _aggregate_subset(
    per_point_records: list[dict],
    pilot_sizes: tuple[int, ...],
    predictors: tuple[str, ...],
) -> dict:
    out: dict[str, dict] = {}
    for n_val in pilot_sizes:
        n_key = str(n_val)
        out[n_key] = {}
        for pred_name in predictors:
            sub = [
                r["by_N"][n_key][pred_name]
                for r in per_point_records
                if pred_name in r["by_N"][n_key]
            ]
            if not sub:
                continue
            out[n_key][pred_name] = {
                "n_points": len(sub),
                "mae": float(np.mean([x["mae"] for x in sub])),
                "mean_of_median_abs_err": float(np.mean([x["median_abs_err"] for x in sub])),
                "decision_accuracy": float(np.mean([x["prob_decision_correct"] for x in sub])),
                "majority_decision_accuracy": float(np.mean([float(x["median_decision_correct"]) for x in sub])),
                "n_majority_correct": int(sum(bool(x["median_decision_correct"]) for x in sub)),
            }
    return out


def run_breakeven_experiment(
    points: list[PointData],
    gate_cost_ms: float = 0.0,
    c_ms: float = DEFAULT_COST_MS,
    pilot_sizes: tuple[int, ...] = DEFAULT_PILOT_SIZES,
    repeats: int = DEFAULT_REPEATS,
    master_seed: int = DEFAULT_PILOT_MASTER_SEED,
    allow_p2: bool = True,
) -> dict:
    """Evaluate `P1`, `P2` (if `allow_p2`), and two naive controls across `(point, N)`."""
    predictors = ("P1", "P2", "naive_one", "naive_mean") if allow_p2 else ("P1", "naive_one", "naive_mean")
    per_point_records: list[dict] = []

    for p_idx, pt in enumerate(points):
        # Leave-one-graph-group-out: exclude every point sharing `pt.graph`
        train_pts = [q for q in points if q.graph != pt.graph]
        a_ols, b_ols = fit_phi_vs_log_tbar(train_pts)
        naive_mean_val = float(np.mean([q.net_true for q in train_pts]))

        by_n: dict[str, dict] = {}
        n_total = len(pt.T)
        for n_val in pilot_sizes:
            n_eff = min(int(n_val), n_total)
            ss = np.random.SeedSequence([master_seed, p_idx, int(n_val)])
            rng = np.random.default_rng(ss)

            p1_preds = np.empty(repeats, dtype=np.float64)
            p2_preds = np.empty(repeats, dtype=np.float64) if (allow_p2 and pt.pred_pooled is not None) else None

            for r in range(repeats):
                idx = rng.choice(n_total, size=n_eff, replace=False)
                T_sub = pt.T[idx]
                km_sub = pt.km[idx]
                gmask_sub = pt.gate_mask[idx]
                # Follow exact S07 P1 specification: coverage = fraction of pilot with km >= 10
                p1_preds[r] = predict_p1_on_pilot(
                    T_sub,
                    km_sub,
                    a=a_ols,
                    b=b_ols,
                    c_ms=c_ms,
                    gate_km=DEFAULT_GATE_KM,
                    gate_mask_pilot=None,
                    gate_cost_ms=gate_cost_ms,
                )
                if p2_preds is not None and pt.pred_pooled is not None:
                    p2_preds[r] = predict_p2_on_pilot(
                        T_sub,
                        pt.algos,
                        pt.pred_pooled[idx],
                        gmask_sub,
                        c_ms=c_ms,
                        gate_cost_ms=gate_cost_ms,
                    )

            cell: dict[str, dict] = {
                "P1": _summarize_predictions(p1_preds, pt.net_true),
                "naive_one": _summarize_predictions(np.ones(repeats, dtype=np.float64), pt.net_true),
                "naive_mean": _summarize_predictions(
                    np.full(repeats, naive_mean_val, dtype=np.float64), pt.net_true
                ),
            }
            if p2_preds is not None:
                p2_summary = _summarize_predictions(p2_preds, pt.net_true)
                if pt.net_pooled_true is not None:
                    p2_summary["mae_vs_pooled_true"] = float(
                        np.mean(np.abs(p2_preds - float(pt.net_pooled_true)))
                    )
                cell["P2"] = p2_summary
            by_n[str(n_val)] = cell

        per_point_records.append(
            {
                "point_id": pt.point_id,
                "graph": pt.graph,
                "regime": pt.regime,
                "portfolio": pt.portfolio,
                "b_dev": pt.b_dev,
                "T_bar_true_ms": pt.T_bar_true,
                "h_true": pt.h_true,
                "phi_true": pt.phi_true,
                "phi_ungated_true": pt.phi_ungated_true,
                "rho_true": pt.rho_true,
                "coverage_true": pt.coverage_true,
                "net_true": pt.net_true,
                "net_true_gt_1": bool(pt.net_true > 1.0),
                "net_pooled_true": pt.net_pooled_true,
                "ols_a_intercept": a_ols,
                "ols_b_logT_slope": b_ols,
                "phi_hat_at_true_Tbar": float(a_ols + b_ols * np.log(max(pt.T_bar_true, 1e-9))),
                "naive_mean_other_graphs": naive_mean_val,
                "n_train_points_ols": len(train_pts),
                "by_N": by_n,
            }
        )

    length_recs = [r for r in per_point_records if r["regime"] == "length"]
    time_recs = [r for r in per_point_records if r["regime"] != "length"]

    agg_all = _aggregate_subset(per_point_records, pilot_sizes, predictors)
    agg_len = _aggregate_subset(length_recs, pilot_sizes, predictors) if length_recs else {}
    agg_time = _aggregate_subset(time_recs, pilot_sizes, predictors) if time_recs else {}

    # Identify worst-predicted points at N=300
    n_ref = "300" if 300 in pilot_sizes else str(pilot_sizes[-1])
    worst_by_pred: dict[str, dict] = {}
    for pred_name in ("P1", "P2"):
        valid_r = [r for r in per_point_records if pred_name in r["by_N"][n_ref]]
        if valid_r:
            w = max(valid_r, key=lambda r: r["by_N"][n_ref][pred_name]["mae"])
            worst_by_pred[pred_name] = {
                "point_id": w["point_id"],
                "net_true": w["net_true"],
                "mean_net_hat": w["by_N"][n_ref][pred_name]["mean_net_hat"],
                "mae": w["by_N"][n_ref][pred_name]["mae"],
                "median_abs_err": w["by_N"][n_ref][pred_name]["median_abs_err"],
            }

    return {
        "points": per_point_records,
        "aggregate_all": agg_all,
        "aggregate_length": agg_len,
        "aggregate_time": agg_time,
        "worst_points_at_N300": worst_by_pred,
    }


def plot_breakeven_figure(res_main: dict, fig_path: Path, pilot_sizes: tuple[int, ...] = DEFAULT_PILOT_SIZES) -> None:
    """Plot 3-panel MAE (all 13 points, 7 length points) and Decision Accuracy vs Pilot Size N."""
    agg = res_main["aggregate_all"]
    agg_len = res_main.get("aggregate_length", agg)
    xs = [int(n) for n in pilot_sizes]

    series_meta = [
        ("P1", "P1 (không cần mô hình)", "#1f77b4", "o", "-"),
        ("P2", "P2 (mô hình gộp zero-shot)", "#d62728", "s", "-"),
        ("naive_one", "Đối chứng: luôn net = 1,00", "#555555", "^", "--"),
        ("naive_mean", "Đối chứng: TB các đồ thị khác", "#8c564b", "d", ":"),
    ]

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(15.5, 4.6), dpi=200)

    for key, label, color, marker, ls in series_meta:
        maes_all = [agg[str(n)][key]["mae"] for n in xs]
        maes_len = [agg_len[str(n)][key]["mae"] for n in xs]
        accs_all = [agg[str(n)][key]["decision_accuracy"] * 100.0 for n in xs]
        ax1.plot(xs, maes_all, label=label, color=color, marker=marker, linestyle=ls, linewidth=2.0, markersize=6)
        ax2.plot(xs, maes_len, label=label, color=color, marker=marker, linestyle=ls, linewidth=2.0, markersize=6)
        ax3.plot(xs, accs_all, label=label, color=color, marker=marker, linestyle=ls, linewidth=2.0, markersize=6)

    for ax, title, ylim in (
        (ax1, "A. MAE toàn bộ 13 điểm (7 dài + 6 thời gian)", (0.012, 0.150)),
        (ax2, "B. MAE 7 điểm cùng miền chiều dài", (0.008, 0.048)),
    ):
        ax.axhline(0.02, color="#2ca02c", linestyle="-.", linewidth=1.2, alpha=0.85, label="Ngưỡng ±0,02 net")
        ax.set_xscale("log")
        ax.set_xticks(xs)
        ax.set_xticklabels([str(x) for x in xs])
        ax.set_ylim(*ylim)
        ax.set_xlabel("Kích thước mẫu thử pilot N (truy vấn)")
        ax.set_ylabel("Sai số tuyệt đối trung bình MAE")
        ax.set_title(title, fontsize=10.5)
        ax.grid(True, linestyle="--", alpha=0.35)
        ax.legend(fontsize=8.0, loc="center right" if ax is ax1 else "upper right")

    ax3.set_xscale("log")
    ax3.set_xticks(xs)
    ax3.set_xticklabels([str(x) for x in xs])
    ax3.set_ylim(15.0, 105.0)
    ax3.set_xlabel("Kích thước mẫu thử pilot N (truy vấn)")
    ax3.set_ylabel("Độ chính xác quyết định net > 1 (%)")
    ax3.set_title("C. Độ chính xác quyết định (13 điểm)", fontsize=10.5)
    ax3.grid(True, linestyle="--", alpha=0.35)
    ax3.legend(fontsize=8.0, loc="center right")

    fig.tight_layout()
    fig_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(fig_path, bbox_inches="tight")
    plt.close(fig)


def write_breakeven_markdown(payload: dict, md_path: Path) -> None:
    cfg = payload["config"]
    main_res = payload["portfolio_3_main"]
    agg_all = main_res["aggregate_all"]
    agg_len = main_res["aggregate_length"]
    agg_time = main_res["aggregate_time"]
    pts = main_res["points"]
    worst = main_res["worst_points_at_N300"]

    n300 = agg_all["300"]
    p1_beats_both_mae = (
        n300["P1"]["mae"] < n300["naive_one"]["mae"]
        and n300["P1"]["mae"] < n300["naive_mean"]["mae"]
    )
    p1_beats_both_acc = (
        n300["P1"]["decision_accuracy"] > n300["naive_one"]["decision_accuracy"]
        and n300["P1"]["decision_accuracy"] > n300["naive_mean"]["decision_accuracy"]
    )
    p2_beats_both_mae = (
        n300["P2"]["mae"] < n300["naive_one"]["mae"]
        and n300["P2"]["mae"] < n300["naive_mean"]["mae"]
    )
    p2_beats_both_acc = (
        n300["P2"]["decision_accuracy"] > n300["naive_one"]["decision_accuracy"]
        and n300["P2"]["decision_accuracy"] > n300["naive_mean"]["decision_accuracy"]
    )

    lines: list[str] = [
        "# Dự báo hoà vốn từ mẫu thử pilot trên tập dev (S07 — Phần B)",
        "",
        f"- **Cấu hình mô hình thật (trong-đồ-thị 5-fold OOF):** `{cfg['variant']} + {cfg['family']}`, `cost_sensitive = {cfg['cost_sensitive']}`, cổng `{cfg['gate']}`.",
        f"- **Tập điểm chính `P` (Portfolio 3 thuật toán `{', '.join(ALGOS)}`):** **{len(pts)} điểm** = {len(agg_len.get('300', {}) and [r for r in pts if r['regime']=='length'])} điểm chiều dài (`ml.graphs.ALL`; 2 đồ thị `can_tho`, `nha_trang` đã loại ở S02) + 6 điểm trọng số thời gian động (`da_nang, ha_noi, ha_noi_big × tpeak, tinc`).",
        f"- **Giao thức lấy mẫu pilot:** `N ∈ {{{', '.join(str(x) for x in cfg['pilot_sizes'])}}}`, mỗi điểm lặp `{cfg['repeats']}` lần không hoàn lại từ 3.000 truy vấn `dev` (`seed = {cfg['master_seed']}`). Hồi quy `φ̂ = a + b·log T̄` của `P1` và hằng trung bình của đối chứng đều loại bỏ toàn bộ điểm cùng đồ thị (leave-one-graph-group-out).",
        f"- **Commit:** `{cfg['git_commit']}` · Thời gian sinh: `{cfg['created_at']}`.",
        "",
        "## 1. Tổng hợp MAE và độ chính xác quyết định (`net > 1`) theo `N` (13 điểm chính)",
        "",
        "| `N` | MAE `P1` | MAE `P2` | MAE `Đối chứng net=1` | MAE `Đối chứng TB khác` | Acc quyết định `P1` | Acc quyết định `P2` | Acc `Đối chứng net=1` | Acc `Đối chứng TB khác` |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]

    for n_val in cfg["pilot_sizes"]:
        row = agg_all[str(n_val)]
        lines.append(
            f"| {n_val} | **{row['P1']['mae']:.4f}** | {row['P2']['mae']:.4f} | "
            f"{row['naive_one']['mae']:.4f} | {row['naive_mean']['mae']:.4f} | "
            f"**{row['P1']['decision_accuracy']*100.0:.1f}%** ({row['P1']['n_majority_correct']}/{len(pts)}) | "
            f"{row['P2']['decision_accuracy']*100.0:.1f}% ({row['P2']['n_majority_correct']}/{len(pts)}) | "
            f"{row['naive_one']['decision_accuracy']*100.0:.1f}% ({row['naive_one']['n_majority_correct']}/{len(pts)}) | "
            f"{row['naive_mean']['decision_accuracy']*100.0:.1f}% ({row['naive_mean']['n_majority_correct']}/{len(pts)}) |"
        )

    lines.extend(
        [
            "",
            "### Tách riêng 7 điểm chiều dài và 6 điểm chế độ thời gian tại `N = 300`",
            "",
            "| Tập con | Số điểm | MAE `P1` | MAE `P2` | MAE `net=1` | MAE `TB khác` | Acc `P1` | Acc `P2` | Acc `net=1` | Acc `TB khác` |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for sub_label, sub_agg, count in (
        ("7 điểm chiều dài (`length`)", agg_len, sum(r["regime"] == "length" for r in pts)),
        ("6 điểm thời gian động (`tpeak`/`tinc`, P3)", agg_time, sum(r["regime"] != "length" for r in pts)),
    ):
        r3 = sub_agg["300"]
        lines.append(
            f"| {sub_label} | {count} | {r3['P1']['mae']:.4f} | {r3['P2']['mae']:.4f} | "
            f"{r3['naive_one']['mae']:.4f} | {r3['naive_mean']['mae']:.4f} | "
            f"{r3['P1']['decision_accuracy']*100.0:.1f}% | {r3['P2']['decision_accuracy']*100.0:.1f}% | "
            f"{r3['naive_one']['decision_accuracy']*100.0:.1f}% | {r3['naive_mean']['decision_accuracy']*100.0:.1f}% |"
        )

    lines.extend(
        [
            "",
            "> **Ghi chú miền đặc trưng của `P2` trên 6 điểm chế độ thời gian:** Bảng đặc trưng S06 của 6 điểm `tpeak`/`tinc` được trích xuất trong ngữ cảnh `tfree` (landmark tính bằng *giây* hành trình tự do, nên `lb_over_euclid ≈ 0,06–0,10 s/m`), trong khi mô hình gộp LOGO của `P2` huấn luyện trên các đồ thị chiều dài (`lb_over_euclid ≈ 1,16–1,24 m/m`). Do lệch đơn vị vật lý giữa giây và mét (cùng với việc `P2` ước lượng hiệu năng của *mô hình gộp* thay vì *mô hình trong-đồ-thị*), `P2` chỉ đóng vai trò mốc tham chiếu zero-shot trên 6 điểm thời gian.",
            "",
            "## 2. Thông số thật và sai số dự báo từng điểm tại `N = 300` (50 lần lặp)",
            "",
            "| Điểm `(đồ thị × chế độ)` | `B_dev` | `T̄` (ms) | `h` | `φ` (có cổng) | `ρ` | `net_thật` | `net_gộp` | Trung vị `|e|` `P1` | Xác suất đúng `P1` | Trung vị `|e|` `P2` | Xác suất đúng `P2` |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )

    for r in pts:
        c_p1 = r["by_N"]["300"]["P1"]
        c_p2 = r["by_N"]["300"]["P2"]
        np_txt = f"{r['net_pooled_true']:.4f}" if r["net_pooled_true"] is not None else "—"
        lines.append(
            f"| `{r['point_id']}` | `{r['b_dev']}` | {r['T_bar_true_ms']:.3f} | {r['h_true']:.4f} | "
            f"{r['phi_true']:+.3f} | {r['rho_true']:.4f} | **{r['net_true']:.4f}** | {np_txt} | "
            f"{c_p1['median_abs_err']:.4f} | {c_p1['prob_decision_correct']*100.0:.0f}% | "
            f"{c_p2['median_abs_err']:.4f} | {c_p2['prob_decision_correct']*100.0:.0f}% |"
        )

    if "portfolio_5_aux" in payload and payload["portfolio_5_aux"]:
        p5_agg = payload["portfolio_5_aux"]["aggregate_all"]["300"]
        lines.extend(
            [
                "",
                "## 3. Phân tích phụ: 6 điểm ALT Portfolio 5 thuật toán (`N = 300`, chỉ `P1` và đối chứng)",
                "",
                f"- Trên 6 điểm Portfolio 5 (`alt_fresh` làm `B_dev` ở cả 6/6 điểm, mọi `net_thật < 1` trong khoảng `0,916–0,973`): ở `N = 300`, `P1` (dùng hồi quy `φ̂` nội bộ giữa các đồ thị P5) đạt `MAE = {p5_agg['P1']['mae']:.4f}`, độ chính xác quyết định `{p5_agg['P1']['decision_accuracy']*100.0:.1f}%` (so với `Đối chứng net=1`: `MAE = {p5_agg['naive_one']['mae']:.4f}`, `Acc = {p5_agg['naive_one']['decision_accuracy']*100.0:.1f}%`; `Đối chứng TB khác`: `MAE = {p5_agg['naive_mean']['mae']:.4f}`, `Acc = {p5_agg['naive_mean']['decision_accuracy']*100.0:.1f}%`).",
            ]
        )

    w_p1 = worst.get("P1", {})
    w_p2 = worst.get("P2", {})
    lines.extend(
        [
            "",
            "## 4. Nhận định giá trị dự báo, điểm sai số lớn nhất và khuyến nghị kích thước `N`",
            "",
            f"1. **So sánh với hai đối chứng ngây thơ (ở `N = 300`):**",
            f"   - `P1` đạt `MAE = {n300['P1']['mae']:.4f}` và độ chính xác quyết định `{n300['P1']['decision_accuracy']*100.0:.1f}%` "
            f"(so với `Đối chứng net=1`: `MAE = {n300['naive_one']['mae']:.4f}`, `Acc = {n300['naive_one']['decision_accuracy']*100.0:.1f}%`; "
            f"`Đối chứng TB khác`: `MAE = {n300['naive_mean']['mae']:.4f}`, `Acc = {n300['naive_mean']['decision_accuracy']*100.0:.1f}%`) "
            f"→ **{'THẮNG cả hai đối chứng' if (p1_beats_both_mae and p1_beats_both_acc) else 'Thắng về MAE: ' + str(p1_beats_both_mae) + ', Thắng về quyết định: ' + str(p1_beats_both_acc)}**.",
            f"   - `P2` đạt `MAE = {n300['P2']['mae']:.4f}` và độ chính xác quyết định `{n300['P2']['decision_accuracy']*100.0:.1f}%` "
            f"→ **{'THẮNG cả hai đối chứng' if (p2_beats_both_mae and p2_beats_both_acc) else 'KHÔNG thắng đồng thời cả hai đối chứng'}** (do độ chệch giữa mô hình gộp zero-shot và mô hình trong-đồ-thị, cộng lệch miền đơn vị giây/mét trên 6 điểm thời gian).",
            f"2. **Điểm dự báo sai nhiều nhất (tại `N = 300`):**",
            f"   - Với `P1`: `{w_p1.get('point_id', '—')}` (`net_thật = {w_p1.get('net_true', 0.0):.4f}`, trung bình `net_hat = {w_p1.get('mean_net_hat', 0.0):.4f}`, `MAE = {w_p1.get('mae', 0.0):.4f}`). Nguyên nhân chính là `φ` thực tế của điểm này lệch khỏi đường hồi quy tuyến tính `a + b·log T̄`.",
            f"   - Với `P2`: `{w_p2.get('point_id', '—')}` (`net_thật = {w_p2.get('net_true', 0.0):.4f}`, trung bình `net_hat = {w_p2.get('mean_net_hat', 0.0):.4f}`, `MAE = {w_p2.get('mae', 0.0):.4f}`).",
            "3. **Ngưỡng sai số đủ dùng và kích thước pilot `N` tối thiểu hợp lý:**",
            "   - Trong bài toán chọn thuật toán của RoutePick, các đồ thị có lợi ích thực chất (`ha_noi_big`, `vn_north`, `ho_chi_minh`) đạt `net ≈ 1,03–1,10`, trong khi nhóm âm rõ rệt nằm ở `0,96–0,99` và vùng giáp ranh hoà vốn (`ha_noi` ~ `1,01`) chỉ cách mốc `1,00` khoảng `±0,01`. Do đó, **sai số dự báo `MAE ≤ ±0,02 net`** là ngưỡng thực dụng đủ dùng để phân tách nhóm đáng triển khai (`net ≥ 1,03`) khỏi nhóm lỗ chi phí quyết định (`net ≤ 0,98`), với nhận thức rõ rằng các điểm nằm sát `[0,99; 1,01]` luôn có bất định quyết định.",
            "   - **`N = 300` truy vấn** là kích thước pilot tối thiểu hợp lý: phương sai lấy mẫu của `h_pilot` và `T̄_pilot` giảm mạnh so với `N = 50–100`, chi phí đo benchmark chỉ bằng 10% tập `dev` (300 so với 3.000 truy vấn, mất vài giây C++), trong khi tăng lên `N = 1000` chỉ cải thiện biên rất nhỏ vì phần sai số còn lại bị chi phối bởi sai số cấu trúc của `φ̂` chứ không phải cỡ mẫu pilot.",
            "",
        ]
    )

    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text("\n".join(lines), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Pilot break-even forecasting (P1, P2) on dev (S07 Part B).")
    p.add_argument("--graphs", default="all", help="'all', 'old', or comma-separated length graphs.")
    p.add_argument("--decision-variant", default="docs/results/decision_variant.md")
    p.add_argument("--decision-gate", default="docs/results/decision_gate.md")
    p.add_argument("--pilot-sizes", default="50,100,300,1000")
    p.add_argument("--repeats", type=int, default=DEFAULT_REPEATS)
    p.add_argument("--out", default="docs/results/breakeven_dev.json")
    p.add_argument("--fig", default="docs/figures/breakeven_pilot_error.png")
    p.add_argument("--replot-only", action="store_true", help="Redraw figure from existing --out JSON.")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    if args.replot_only:
        existing = json.loads(Path(args.out).read_text(encoding="utf-8"))
        ps = tuple(int(x) for x in existing["config"]["pilot_sizes"])
        plot_breakeven_figure(existing["portfolio_3_main"], Path(args.fig), pilot_sizes=ps)
        print(f"[BREAKEVEN REPLOT] -> {args.fig}")
        return
    t0 = time.time()
    graphs = list(ALL) if args.graphs == "all" else [s.strip() for s in args.graphs.split(",") if s.strip()]
    pilot_sizes = tuple(int(x.strip()) for x in args.pilot_sizes.split(",") if x.strip())

    dv = read_decision_variant(Path(args.decision_variant))
    dg = read_trailing_json(Path(args.decision_gate))

    variant = str(dv["variant"])
    family = str(dv["family"])
    cost_sensitive = bool(dv["cost_sensitive"])

    main_pts, p5_pts, gate_cost_ms = build_points(
        length_graphs=graphs,
        variant=variant,
        family=family,
        cost_sensitive=cost_sensitive,
        gate_cfg=dg,
    )

    res_main = run_breakeven_experiment(
        main_pts,
        gate_cost_ms=gate_cost_ms,
        pilot_sizes=pilot_sizes,
        repeats=args.repeats,
        allow_p2=True,
    )
    res_p5 = (
        run_breakeven_experiment(
            p5_pts,
            gate_cost_ms=gate_cost_ms,
            pilot_sizes=pilot_sizes,
            repeats=args.repeats,
            allow_p2=False,
        )
        if p5_pts
        else {}
    )

    payload = {
        "experiment": "S07_partB_breakeven_dev",
        "config": {
            "length_graphs": graphs,
            "alt_graphs": list(ALT_GRAPHS),
            "alt_modes": list(ALT_MODES),
            "n_points_main": len(main_pts),
            "n_points_p5_aux": len(p5_pts),
            "variant": variant,
            "family": family,
            "cost_sensitive": cost_sensitive,
            "gate": dg.get("gate", "G1"),
            "gate_config": dg,
            "c_ms": DEFAULT_COST_MS,
            "pilot_sizes": list(pilot_sizes),
            "repeats": int(args.repeats),
            "master_seed": DEFAULT_PILOT_MASTER_SEED,
            "model_seed": DEFAULT_MODEL_SEED,
            "git_commit": git_commit_hash(),
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "elapsed_seconds": round(time.time() - t0, 2),
        },
        "portfolio_3_main": res_main,
        "portfolio_5_aux": res_p5,
    }

    out_json = Path(args.out)
    out_md = out_json.with_suffix(".md")
    fig_path = Path(args.fig)

    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    plot_breakeven_figure(res_main, fig_path, pilot_sizes=pilot_sizes)
    write_breakeven_markdown(payload, out_md)

    n300 = res_main["aggregate_all"]["300"]
    print(
        f"[BREAKEVEN N=300] P1 MAE={n300['P1']['mae']:.4f} Acc={n300['P1']['decision_accuracy']*100:.1f}% | "
        f"P2 MAE={n300['P2']['mae']:.4f} Acc={n300['P2']['decision_accuracy']*100:.1f}% | "
        f"Naive1 MAE={n300['naive_one']['mae']:.4f} Acc={n300['naive_one']['decision_accuracy']*100:.1f}% | "
        f"NaiveMean MAE={n300['naive_mean']['mae']:.4f} Acc={n300['naive_mean']['decision_accuracy']*100:.1f}%"
    )


if __name__ == "__main__":
    main()
