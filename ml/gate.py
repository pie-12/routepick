"""Learned linear cost-aware gates (G2, G3) vs fixed 10 km gate (G1) on dev.

Why this exists: v1 used a hand-picked 10 km great-circle gate (`G1`) to skip
selector inference when decision overhead (`c = 0.051 ms`) is unlikely to pay
off. Calling a second ONNX model (~30 us) as a gate would defeat the purpose, so
`G2` and `G3` use pure-NumPy Ridge regressions over cheap pre-existing features
(`<= 5 us` per query) derived directly from the break-even inequality:
  - `G2`: predicts `log(T_base)` and invokes the selector iff `T_hat > theta`,
    where `theta = c / (phi_hat * h)` (`theta = +inf` whenever `phi_hat <= 0` or
    `h <= 0`), supporting zero-shot `G2-pooled` and target-CV `G2-own`.
  - `G3`: predicts oracle per-query savings `g(x) = T_base - T_min` and invokes
    the selector iff `g_hat(x) > c`.

Usage:
    python ml/gate.py measure-cost --variant V2 --out docs/results/gate_cost_tmp.json
    python ml/gate.py eval --decision-variant docs/results/decision_variant.md \
        --cost-json docs/results/gate_cost_tmp.json \
        --out docs/results/gate_dev.json \
        --decision-out docs/results/decision_gate.md
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import timeit
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import RidgeCV
from sklearn.model_selection import KFold, StratifiedKFold

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.graphs import ALL, GRAPHS  # noqa: E402
from ml.pooled import (  # noqa: E402
    ALGO_TO_IDX,
    DEFAULT_BOOT_N,
    DEFAULT_BOOT_SEED,
    DEFAULT_COST_MS,
    DEFAULT_GATE_KM,
    DEFAULT_MODEL_SEED,
    DEFAULT_ROWS_PER_GRAPH,
    best_fixed_algo,
    build_pooled_dataset,
    fit_model,
    git_commit_hash,
    load,
    make_model,
    net_gated,
    parse_graphs_arg,
    within_graph_predict,
)
from pipeline.features_v2 import G_MODEL_COLUMNS  # noqa: E402

BASE_GATE_COLUMNS: tuple[str, ...] = (
    "log_euclidean",
    "lb_over_euclid",
    "s_lm1_over_euclid",
)
MAX_GATE_COST_US = 5.0
MIN_MEAN_DIFF_NET = 0.005
ALPHAS_GRID: tuple[float, ...] = tuple(float(x) for x in np.logspace(-3, 4, 29))


def gate_columns(variant: str = "V2") -> list[str]:
    """Return cheap feature columns used by linear gates `G2` and `G3`."""
    cols = list(BASE_GATE_COLUMNS)
    if variant == "V2":
        cols.extend(G_MODEL_COLUMNS)
    return cols


def extract_gate_matrix(df: pd.DataFrame, columns: list[str] | tuple[str, ...]) -> np.ndarray:
    """Extract `(n, d)` float64 matrix for `columns`, deriving `s_lm1_over_euclid` if needed."""
    arrays: list[np.ndarray] = []
    for col in columns:
        if col in df.columns:
            arr = df[col].to_numpy(dtype=np.float64, copy=True)
        elif col == "s_lm1_over_euclid" and "lm_1" in df.columns and "euclidean_m" in df.columns:
            eucl = df["euclidean_m"].to_numpy(dtype=np.float64, copy=True)
            lm1 = df["lm_1"].to_numpy(dtype=np.float64, copy=True)
            with np.errstate(divide="ignore", invalid="ignore"):
                arr = np.where(eucl > 0.0, lm1 / eucl, 0.0)
        elif col == "lb_over_euclid" and "lb_max" in df.columns and "euclidean_m" in df.columns:
            eucl = df["euclidean_m"].to_numpy(dtype=np.float64, copy=True)
            lbm = df["lb_max"].to_numpy(dtype=np.float64, copy=True)
            with np.errstate(divide="ignore", invalid="ignore"):
                arr = np.where(eucl > 0.0, lbm / eucl, 0.0)
        else:
            raise KeyError(f"Missing gate feature column '{col}' in DataFrame")
        arr[~np.isfinite(arr)] = 0.0
        arrays.append(arr)
    return np.column_stack(arrays) if arrays else np.empty((len(df), 0), dtype=np.float64)


def fit_ridge_linear(
    X: np.ndarray,
    y: np.ndarray,
    columns: list[str] | tuple[str, ...],
    alphas: tuple[float, ...] = ALPHAS_GRID,
    cv_folds: int = 5,
    seed: int = DEFAULT_MODEL_SEED,
) -> dict:
    """Fit standardized Ridge regression with internal CV for `alpha` and export JSON params."""
    X_arr = np.asarray(X, dtype=np.float64)
    y_arr = np.asarray(y, dtype=np.float64)
    if X_arr.ndim != 2 or len(X_arr) != len(y_arr):
        raise ValueError(f"Invalid shapes X={X_arr.shape}, y={y_arr.shape}")

    mean = X_arr.mean(axis=0)
    raw_scale = X_arr.std(axis=0, ddof=0)
    scale = np.where(raw_scale > 1e-12, raw_scale, 1.0)
    Z = (X_arr - mean) / scale

    n_splits = min(cv_folds, len(y_arr))
    cv = KFold(n_splits=n_splits, shuffle=True, random_state=seed) if n_splits >= 2 else None
    reg = RidgeCV(alphas=np.asarray(alphas, dtype=np.float64), cv=cv)
    reg.fit(Z, y_arr)

    return {
        "columns": list(columns),
        "coef": [float(v) for v in reg.coef_],
        "intercept": float(reg.intercept_),
        "mean": [float(v) for v in mean],
        "scale": [float(v) for v in scale],
        "alpha": float(reg.alpha_),
    }


def prepare_fast_params(params: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    """Convert JSON dict into contiguous float64 NumPy arrays `(coef, mean, scale, intercept)`."""
    coef = np.asarray(params["coef"], dtype=np.float64)
    mean = np.asarray(params["mean"], dtype=np.float64)
    scale = np.asarray(params["scale"], dtype=np.float64)
    intercept = float(params["intercept"])
    return coef, mean, scale, intercept


def predict_linear(
    coef,
    x: np.ndarray,
    intercept: float = 0.0,
    mean: np.ndarray | None = None,
    scale: np.ndarray | None = None,
) -> float | np.ndarray:
    """Pure-NumPy linear prediction (single dot product after optional standardization).

    Accepts either:
      - `coef` as a JSON parameter dict `{"coef", "intercept", "mean", "scale"}`, or
      - `coef` as a 1D coefficient vector (with optional `intercept`, `mean`, `scale`;
        or `[intercept, *weights]` if `len(coef) == x.shape[-1] + 1`).
    """
    x_arr = np.asarray(x, dtype=np.float64)
    if isinstance(coef, dict):
        w = np.asarray(coef["coef"], dtype=np.float64)
        b = float(coef.get("intercept", 0.0))
        m = coef.get("mean")
        s = coef.get("scale")
        z = (x_arr - np.asarray(m, dtype=np.float64)) / np.asarray(s, dtype=np.float64) if m is not None and s is not None else x_arr
        out = np.dot(z, w) + b
    else:
        w = np.asarray(coef, dtype=np.float64)
        z = (x_arr - np.asarray(mean, dtype=np.float64)) / np.asarray(scale, dtype=np.float64) if mean is not None and scale is not None else x_arr
        if w.ndim == 1 and w.shape[0] == z.shape[-1] + 1 and intercept == 0.0:
            out = np.dot(z, w[1:]) + float(w[0])
        else:
            out = np.dot(z, w) + float(intercept)

    if x_arr.ndim == 1:
        return float(out)
    return np.asarray(out, dtype=np.float64)


def predict_logT(
    coef,
    x: np.ndarray,
    intercept: float = 0.0,
    mean: np.ndarray | None = None,
    scale: np.ndarray | None = None,
) -> float | np.ndarray:
    """Pure-NumPy prediction of `log(T_base)` (`T_base` in ms)."""
    return predict_linear(coef, x, intercept=intercept, mean=mean, scale=scale)


def compute_theta(c_ms: float, phi_hat: float, h_hat: float) -> float:
    """Break-even baseline runtime threshold `theta = c / (phi_hat * h_hat)` in ms.

    Returns `+inf` whenever `phi_hat <= 0` or `h_hat <= 0` (or non-finite), which
    guarantees the gate never invokes the selector model.
    """
    if (
        not np.isfinite(phi_hat)
        or not np.isfinite(h_hat)
        or float(phi_hat) <= 0.0
        or float(h_hat) <= 0.0
    ):
        return float("inf")
    return float(c_ms) / (float(phi_hat) * float(h_hat))


def gate_g2_decide(
    coef,
    x: np.ndarray,
    theta: float,
    *,
    intercept: float = 0.0,
    mean: np.ndarray | None = None,
    scale: np.ndarray | None = None,
) -> bool | np.ndarray:
    """Evaluate `G2` gate (`T_hat_base(x) > theta`) in pure NumPy without ONNX."""
    x_arr = np.asarray(x, dtype=np.float64)
    if not np.isfinite(theta):
        if theta > 0:
            return False if x_arr.ndim == 1 else np.zeros(len(x_arr), dtype=bool)
        return True if x_arr.ndim == 1 else np.ones(len(x_arr), dtype=bool)
    if theta <= 0.0:
        return True if x_arr.ndim == 1 else np.ones(len(x_arr), dtype=bool)

    log_t = predict_logT(coef, x_arr, intercept=intercept, mean=mean, scale=scale)
    t_hat = np.exp(np.clip(log_t, -50.0, 50.0))
    res = t_hat > float(theta)
    return bool(res) if x_arr.ndim == 1 else np.asarray(res, dtype=bool)


def gate_g3_decide(
    coef,
    x: np.ndarray,
    c_ms: float = DEFAULT_COST_MS,
    *,
    intercept: float = 0.0,
    mean: np.ndarray | None = None,
    scale: np.ndarray | None = None,
) -> bool | np.ndarray:
    """Evaluate `G3` gate (`g_hat(x) > c_ms`) in pure NumPy without ONNX."""
    x_arr = np.asarray(x, dtype=np.float64)
    g_hat = predict_linear(coef, x_arr, intercept=intercept, mean=mean, scale=scale)
    res = g_hat > float(c_ms)
    return bool(res) if x_arr.ndim == 1 else np.asarray(res, dtype=bool)


def gate_g2_single_fast(
    x_1d: np.ndarray,
    coef: np.ndarray,
    mean: np.ndarray,
    scale: np.ndarray,
    intercept: float,
    theta: float,
) -> bool:
    """Single-query pure-NumPy G2 decision on pre-unpacked float64 arrays."""
    if not np.isfinite(theta) and theta > 0.0:
        return False
    log_t = float(np.dot((x_1d - mean) / scale, coef) + intercept)
    if log_t > 50.0:
        log_t = 50.0
    elif log_t < -50.0:
        log_t = -50.0
    return bool(np.exp(log_t) > theta)


def gate_g3_single_fast(
    x_1d: np.ndarray,
    coef: np.ndarray,
    mean: np.ndarray,
    scale: np.ndarray,
    intercept: float,
    c_ms: float,
) -> bool:
    """Single-query pure-NumPy G3 decision on pre-unpacked float64 arrays."""
    g_hat = float(np.dot((x_1d - mean) / scale, coef) + intercept)
    return bool(g_hat > c_ms)


def apply_gate(
    X_df: pd.DataFrame,
    km: np.ndarray,
    gate_cfg: dict,
) -> tuple[np.ndarray, float]:
    """Apply a frozen gate configuration dict (`G0`, `G1`, `G2`, or `G3`) to `X_df`.

    Returns `(call_model_mask, gate_cost_ms)` for direct use with `ml.pooled.net_gated`.
    """
    gtype = str(gate_cfg.get("gate", gate_cfg.get("type", "G1")))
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
        theta = theta_rule.get("theta_ms", theta_rule.get("pooled_theta_ms"))
        theta_val = float("inf") if theta is None else float(theta)
        return np.asarray(gate_g2_decide(gate_cfg, X_gate, theta_val), dtype=bool), gate_cost_ms
    if gtype == "G3":
        c_ms = float(gate_cfg.get("theta_rule", {}).get("c_ms", DEFAULT_COST_MS))
        return np.asarray(gate_g3_decide(gate_cfg, X_gate, c_ms=c_ms), dtype=bool), gate_cost_ms
    raise ValueError(f"Unsupported gate type '{gtype}' in gate_cfg")


def measure_gate_cost_us(
    variant: str = "V2",
    n_iter: int = 10_000,
    repeats: int = 7,
    warmup: int = 200,
    seed: int = DEFAULT_MODEL_SEED,
) -> dict:
    """Time single-row pure-NumPy evaluation of `G2` and `G3` (`n_iter=10_000`, in us)."""
    cols = gate_columns(variant)
    d = len(cols)
    rng = np.random.default_rng(seed)
    X_syn = rng.normal(size=(512, d))
    y_logt = rng.normal(loc=0.2, scale=0.6, size=512)
    y_sav = np.maximum(rng.normal(loc=0.05, scale=0.1, size=512), 0.0)

    p_g2 = fit_ridge_linear(X_syn, y_logt, cols, seed=seed)
    p_g3 = fit_ridge_linear(X_syn, y_sav, cols, seed=seed)

    c2, m2, s2, b2 = prepare_fast_params(p_g2)
    c3, m3, s3, b3 = prepare_fast_params(p_g3)
    x_row = np.ascontiguousarray(X_syn[0], dtype=np.float64)
    theta_val = 1.25
    c_ms_val = DEFAULT_COST_MS

    for _ in range(warmup):
        gate_g2_single_fast(x_row, c2, m2, s2, b2, theta_val)
        gate_g3_single_fast(x_row, c3, m3, s3, b3, c_ms_val)

    g2_runs_s = timeit.repeat(
        lambda: gate_g2_single_fast(x_row, c2, m2, s2, b2, theta_val),
        number=n_iter,
        repeat=repeats,
    )
    g3_runs_s = timeit.repeat(
        lambda: gate_g3_single_fast(x_row, c3, m3, s3, b3, c_ms_val),
        number=n_iter,
        repeat=repeats,
    )

    g2_us_runs = [float(t / n_iter * 1e6) for t in g2_runs_s]
    g3_us_runs = [float(t / n_iter * 1e6) for t in g3_runs_s]
    g2_us = float(np.median(g2_us_runs))
    g3_us = float(np.median(g3_us_runs))

    return {
        "variant": variant,
        "n_features": d,
        "columns": cols,
        "n_iter": int(n_iter),
        "repeats": int(repeats),
        "max_allowed_us": MAX_GATE_COST_US,
        "G2_cost_us": g2_us,
        "G2_runs_us": g2_us_runs,
        "G2_eligible": bool(g2_us <= MAX_GATE_COST_US),
        "G3_cost_us": g3_us,
        "G3_runs_us": g3_us_runs,
        "G3_eligible": bool(g3_us <= MAX_GATE_COST_US),
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "git_commit": git_commit_hash(),
    }


def estimate_phi_h(T: np.ndarray, pred: np.ndarray, base: str | None = None) -> tuple[float, float]:
    """Compute `(phi, h)` of raw predictions `pred` relative to fixed `base` on `T`."""
    b_name = best_fixed_algo(T) if base is None else base
    base_vec = T[:, ALGO_TO_IDX[b_name]]
    oracle_vec = T.min(axis=1)
    pred_idx = np.array([ALGO_TO_IDX[str(p)] for p in pred], dtype=int)
    pol_vec = T[np.arange(len(T)), pred_idx]

    b_sum = float(base_vec.sum())
    o_sum = float(oracle_vec.sum())
    p_sum = float(pol_vec.sum())
    if b_sum <= 0.0:
        return 0.0, 0.0
    h = float(1.0 - o_sum / b_sum)
    gap = b_sum - o_sum
    phi = float((b_sum - p_sum) / gap) if gap > 1e-12 else 0.0
    return phi, h


def paired_boot_diff_net(
    base_vec: np.ndarray,
    den_g: np.ndarray,
    den_g1: np.ndarray,
    n_boot: int = DEFAULT_BOOT_N,
    seed: int = DEFAULT_BOOT_SEED,
) -> tuple[float, float, list[float]]:
    """Paired bootstrap (`n_boot=2000, seed=7`) of `net_G - net_G1` across all pooled queries.

    Returns `(point_diff, boot_mean_diff, [ci_lo, ci_hi])`.
    """
    n = len(base_vec)
    point_diff = float(base_vec.sum() / den_g.sum() - base_vec.sum() / den_g1.sum())
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    b_sums = base_vec[idx].sum(axis=1)
    diffs = b_sums / den_g[idx].sum(axis=1) - b_sums / den_g1[idx].sum(axis=1)
    return (
        point_diff,
        float(diffs.mean()),
        [float(np.quantile(diffs, 0.025)), float(np.quantile(diffs, 0.975))],
    )


def paired_boot_macro_diff_net(
    per_graph_vecs: list[tuple[np.ndarray, np.ndarray, np.ndarray]],
    n_boot: int = DEFAULT_BOOT_N,
    seed: int = DEFAULT_BOOT_SEED,
) -> tuple[float, float, list[float]]:
    """Equal-graph-weighted paired bootstrap of mean_g (`net_G(g) - net_G1(g)`)."""
    point_diffs = [
        float(b.sum() / dg.sum() - b.sum() / dg1.sum()) for b, dg, dg1 in per_graph_vecs
    ]
    rng = np.random.default_rng(seed)
    boot_mat = np.zeros((n_boot, len(per_graph_vecs)), dtype=np.float64)
    for j, (b, dg, dg1) in enumerate(per_graph_vecs):
        n = len(b)
        idx = rng.integers(0, n, size=(n_boot, n))
        b_s = b[idx].sum(axis=1)
        boot_mat[:, j] = b_s / dg[idx].sum(axis=1) - b_s / dg1[idx].sum(axis=1)
    macro_diffs = boot_mat.mean(axis=1)
    return (
        float(np.mean(point_diffs)),
        float(macro_diffs.mean()),
        [float(np.quantile(macro_diffs, 0.025)), float(np.quantile(macro_diffs, 0.975))],
    )


def _km_to_tbase_diagnostics(km: np.ndarray, t_base: np.ndarray, theta_vals: dict[str, float]) -> dict:
    """Relate query distance (km) to median `T_base` (ms) via log-linear & binned medians."""
    near_10 = (km >= 9.0) & (km <= 11.0)
    if int(np.sum(near_10)) >= 20:
        med_t_at_10km = float(np.median(t_base[near_10]))
    else:
        near_10_wide = (km >= 8.0) & (km <= 12.0)
        med_t_at_10km = float(np.median(t_base[near_10_wide])) if np.any(near_10_wide) else float(np.median(t_base))

    valid = (km > 0.05) & (t_base > 1e-9)
    log_km = np.log(km[valid])
    log_t = np.log(t_base[valid])
    slope, intercept = np.polyfit(log_km, log_t, 1)

    # Also build 15 quantile bins of km -> (median_km, median_T_base) for monotonic lookup
    quantiles = np.linspace(0.0, 1.0, 16)
    edges = np.quantile(km, quantiles)
    bin_km: list[float] = []
    bin_t: list[float] = []
    for i in range(len(edges) - 1):
        lo, hi = edges[i], edges[i + 1]
        m = (km >= lo) & (km <= hi if i == len(edges) - 2 else km < hi)
        if np.any(m):
            bin_km.append(float(np.median(km[m])))
            bin_t.append(float(np.median(t_base[m])))

    equiv_km: dict[str, float | None] = {}
    for key, th in theta_vals.items():
        if not np.isfinite(th):
            equiv_km[key] = None
        elif slope > 1e-6:
            km_est = float(np.exp((np.log(max(th, 1e-9)) - intercept) / slope))
            equiv_km[key] = round(min(km_est, 9999.0), 3)
        else:
            equiv_km[key] = None

    return {
        "median_T_base_at_10km_ms": med_t_at_10km,
        "log_T_vs_log_km_slope": float(slope),
        "log_T_vs_log_km_intercept": float(intercept),
        "binned_median_km": bin_km,
        "binned_median_T_base_ms": bin_t,
        "equivalent_km_for_theta": equiv_km,
    }


def read_decision_variant(md_path: Path) -> dict:
    """Parse the trailing JSON block from `docs/results/decision_variant.md`."""
    text = md_path.read_text(encoding="utf-8")
    matches = re.findall(r"```json\s*(\{.*?\})\s*```", text, flags=re.DOTALL)
    if not matches:
        raise ValueError(f"No JSON block found in {md_path}")
    return json.loads(matches[-1])


def evaluate_gates_logo(
    graphs: list[str],
    variant: str,
    family: str,
    cost_sensitive: bool,
    g2_cost_us: float,
    g3_cost_us: float,
    gate_km: float = DEFAULT_GATE_KM,
    c_ms: float = DEFAULT_COST_MS,
    rows_per_graph: int = DEFAULT_ROWS_PER_GRAPH,
    folds: int = 5,
    seed: int = DEFAULT_MODEL_SEED,
) -> dict:
    """Run LOGO evaluation comparing `G0`, `G1`, `G2-pooled`, `G2-own`, and `G3` on `dev`."""
    t_start = time.time()
    cols_gate = gate_columns(variant)
    dev_cache = {g: load(g, "dev", variant) for g in graphs}

    # Precompute per-graph within-graph 5-fold OOF predictions and intrinsic (phi_within, h)
    within_preds: dict[str, np.ndarray] = {}
    within_phi_h: dict[str, tuple[float, float]] = {}
    b_dev_map: dict[str, str] = {}
    gate_X_map: dict[str, np.ndarray] = {}
    t_base_map: dict[str, np.ndarray] = {}
    savings_map: dict[str, np.ndarray] = {}

    for g in graphs:
        X_g, y_g, T_g, _ = dev_cache[g]
        b_g = best_fixed_algo(T_g)
        b_dev_map[g] = b_g
        gate_X_map[g] = extract_gate_matrix(X_g, cols_gate)
        tb = T_g[:, ALGO_TO_IDX[b_g]]
        t_base_map[g] = tb
        savings_map[g] = np.maximum(tb - T_g.min(axis=1), 0.0)

        oof_g = within_graph_predict(
            X_g, y_g, T_g, family=family, cost_sensitive=cost_sensitive, split="dev", folds=folds, seed=seed
        )
        within_preds[g] = oof_g
        within_phi_h[g] = estimate_phi_h(T_g, oof_g, base=b_g)

    g2_cost_ms = float(g2_cost_us) / 1000.0
    g3_cost_ms = float(g3_cost_us) / 1000.0

    gate_names = ("G0", "G1", "G2_pooled", "G2_own", "G3")
    pooled_base_all: list[np.ndarray] = []
    pooled_den_all: dict[str, list[np.ndarray]] = {k: [] for k in gate_names}
    per_graph_vecs: dict[str, list[tuple[np.ndarray, np.ndarray, np.ndarray]]] = {
        k: [] for k in gate_names if k != "G1"
    }
    per_graph_rows: list[dict] = []

    for target in graphs:
        sources = [s for s in graphs if s != target]
        X_pool, y_pool, _, sw_pool = build_pooled_dataset(
            sources, dev_cache, rows_per_graph=rows_per_graph, seed=seed
        )
        clf_pool = make_model(family, cost_sensitive=cost_sensitive, seed=seed)
        fit_model(clf_pool, X_pool, y_pool, sample_weight=sw_pool if cost_sensitive else None)

        X_t, y_t, T_t, meta_t = dev_cache[target]
        km_t = meta_t["euclidean_m"].to_numpy(dtype=np.float64) / 1000.0
        b_t = b_dev_map[target]
        base_vec_t = t_base_map[target]
        X_gate_t = gate_X_map[target]

        pred_pool = np.asarray(clf_pool.predict(X_t), dtype=str)
        model_time_t = T_t[np.arange(len(T_t)), np.array([ALGO_TO_IDX[p] for p in pred_pool], dtype=int)]
        phi_logo_true, h_true = estimate_phi_h(T_t, pred_pool, base=b_t)
        phi_within_true, _ = within_phi_h[target]

        # Build pooled Ridge training arrays on source graphs (zero target leakage)
        X_gate_src = np.vstack([gate_X_map[s] for s in sources])
        y_logt_src = np.concatenate([np.log(np.maximum(t_base_map[s], 1e-9)) for s in sources])
        y_sav_src = np.concatenate([savings_map[s] for s in sources])

        ridge_g2 = fit_ridge_linear(X_gate_src, y_logt_src, cols_gate, seed=seed)
        ridge_g3 = fit_ridge_linear(X_gate_src, y_sav_src, cols_gate, seed=seed)

        # G2-pooled: phi_hat and h_hat from mean of remaining graphs (zero-shot)
        phi_hat_pooled = float(np.mean([within_phi_h[s][0] for s in sources]))
        h_hat_pooled = float(np.mean([within_phi_h[s][1] for s in sources]))
        theta_pooled = compute_theta(c_ms, phi_hat_pooled, h_hat_pooled)
        mask_g2_pooled = gate_g2_decide(ridge_g2, X_gate_t, theta_pooled)

        # G2-own: 5-fold CV on target dev estimating (phi_hat, h_hat) and local log(T_base) on tr fold
        skf = StratifiedKFold(n_splits=folds, shuffle=True, random_state=seed)
        mask_g2_own = np.zeros(len(T_t), dtype=bool)
        fold_thetas_own: list[float] = []
        fold_phis_own: list[float] = []
        fold_hs_own: list[float] = []
        for tr, te in skf.split(X_t, y_t):
            b_tr = best_fixed_algo(T_t[tr])
            phi_tr, h_tr = estimate_phi_h(T_t[tr], pred_pool[tr], base=b_tr)
            th_tr = compute_theta(c_ms, phi_tr, h_tr)
            tb_tr = T_t[tr, ALGO_TO_IDX[b_tr]]
            ridge_own_tr = fit_ridge_linear(
                X_gate_t[tr], np.log(np.maximum(tb_tr, 1e-9)), cols_gate, seed=seed
            )
            mask_g2_own[te] = gate_g2_decide(ridge_own_tr, X_gate_t[te], th_tr)
            fold_thetas_own.append(th_tr)
            fold_phis_own.append(phi_tr)
            fold_hs_own.append(h_tr)

        # G3: pooled linear regression predicting oracle savings g(x) = T_base - T_min > c
        mask_g3 = gate_g3_decide(ridge_g3, X_gate_t, c_ms=c_ms)

        mask_g0 = np.ones(len(T_t), dtype=bool)
        mask_g1 = km_t >= float(gate_km)

        masks_and_costs = {
            "G0": (mask_g0, 0.0),
            "G1": (mask_g1, 0.0),
            "G2_pooled": (mask_g2_pooled, g2_cost_ms),
            "G2_own": (mask_g2_own, g2_cost_ms),
            "G3": (mask_g3, g3_cost_ms),
        }

        gate_metrics: dict[str, dict] = {}
        den_vecs_t: dict[str, np.ndarray] = {}
        for gname, (msk, gcost) in masks_and_costs.items():
            gate_metrics[gname] = net_gated(
                T_t,
                pred_pool,
                base=b_t,
                call_model=msk,
                c_ms=c_ms,
                gate_cost_ms=gcost,
            )
            den_vecs_t[gname] = (
                np.where(msk, model_time_t, base_vec_t)
                + np.where(msk, float(c_ms), 0.0)
                + float(gcost)
            )
            pooled_den_all[gname].append(den_vecs_t[gname])

        pooled_base_all.append(base_vec_t)
        for gname in per_graph_vecs:
            per_graph_vecs[gname].append((base_vec_t, den_vecs_t[gname], den_vecs_t["G1"]))

        # Prediction accuracy of log(T_base) Ridge on target
        logt_pred_t = np.asarray(predict_logT(ridge_g2, X_gate_t), dtype=np.float64)
        logt_true_t = np.log(np.maximum(base_vec_t, 1e-9))
        r2_logt = float(
            1.0 - np.sum((logt_true_t - logt_pred_t) ** 2) / max(np.sum((logt_true_t - logt_true_t.mean()) ** 2), 1e-12)
        )

        theta_logo_star = compute_theta(c_ms, phi_logo_true, h_true)
        theta_within_star = compute_theta(c_ms, phi_within_true, h_true)
        finite_own = [x for x in fold_thetas_own if np.isfinite(x)]
        theta_own_rep = float(np.median(finite_own)) if len(finite_own) == len(fold_thetas_own) else float("inf")

        km_diag = _km_to_tbase_diagnostics(
            km_t,
            base_vec_t,
            {
                "theta_G2_pooled": theta_pooled,
                "theta_G2_own": theta_own_rep,
                "theta_true_logo": theta_logo_star,
                "theta_true_within": theta_within_star,
            },
        )

        per_graph_rows.append(
            {
                "graph": target,
                "label": GRAPHS[target]["label"],
                "baseline_dev": b_t,
                "mean_base_ms": float(base_vec_t.mean()),
                "median_base_ms": float(np.median(base_vec_t)),
                "h_true": h_true,
                "phi_logo_ungated": phi_logo_true,
                "phi_within_ungated": phi_within_true,
                "phi_hat_G2_pooled": phi_hat_pooled,
                "h_hat_G2_pooled": h_hat_pooled,
                "theta_G2_pooled_ms": None if not np.isfinite(theta_pooled) else theta_pooled,
                "phi_hat_G2_own_mean": float(np.mean(fold_phis_own)),
                "h_hat_G2_own_mean": float(np.mean(fold_hs_own)),
                "theta_G2_own_median_ms": None if not np.isfinite(theta_own_rep) else theta_own_rep,
                "n_folds_G2_own_inf": int(sum(not np.isfinite(x) for x in fold_thetas_own)),
                "theta_true_logo_ms": None if not np.isfinite(theta_logo_star) else theta_logo_star,
                "theta_true_within_ms": None if not np.isfinite(theta_within_star) else theta_within_star,
                "ridge_logT_r2": r2_logt,
                "ridge_logT_alpha": ridge_g2["alpha"],
                "ridge_savings_alpha": ridge_g3["alpha"],
                "km_diagnostics": km_diag,
                "gates": gate_metrics,
            }
        )
        print(
            f"[GATE {target:12s}] G0={gate_metrics['G0']['net']:.4f} "
            f"G1={gate_metrics['G1']['net']:.4f} "
            f"G2p={gate_metrics['G2_pooled']['net']:.4f} "
            f"G2o={gate_metrics['G2_own']['net']:.4f} "
            f"G3={gate_metrics['G3']['net']:.4f} "
            f"(cov G1={gate_metrics['G1']['coverage_pct']:.1f}% "
            f"G2p={gate_metrics['G2_pooled']['coverage_pct']:.1f}% "
            f"G3={gate_metrics['G3']['coverage_pct']:.1f}%)"
        )

    # Fit global (all-active-graphs) linear gate parameters for deployment/freeze export if selected
    X_gate_all = np.vstack([gate_X_map[g] for g in graphs])
    y_logt_all = np.concatenate([np.log(np.maximum(t_base_map[g], 1e-9)) for g in graphs])
    y_sav_all = np.concatenate([savings_map[g] for g in graphs])
    global_g2_params = fit_ridge_linear(X_gate_all, y_logt_all, cols_gate, seed=seed)
    global_g3_params = fit_ridge_linear(X_gate_all, y_sav_all, cols_gate, seed=seed)
    global_phi_pooled = float(np.mean([within_phi_h[g][0] for g in graphs]))
    global_h_pooled = float(np.mean([within_phi_h[g][1] for g in graphs]))
    global_theta_pooled = compute_theta(c_ms, global_phi_pooled, global_h_pooled)

    base_concat = np.concatenate(pooled_base_all)
    den_concat = {k: np.concatenate(v) for k, v in pooled_den_all.items()}

    comparisons: dict[str, dict] = {}
    for gname in ("G0", "G2_pooled", "G2_own", "G3"):
        p_diff, b_mean, ci = paired_boot_diff_net(
            base_concat, den_concat[gname], den_concat["G1"], n_boot=DEFAULT_BOOT_N, seed=DEFAULT_BOOT_SEED
        )
        m_diff, mb_mean, m_ci = paired_boot_macro_diff_net(
            per_graph_vecs[gname], n_boot=DEFAULT_BOOT_N, seed=DEFAULT_BOOT_SEED
        )
        cost_us = g2_cost_us if gname.startswith("G2") else (g3_cost_us if gname == "G3" else 0.0)
        cost_ok = cost_us <= MAX_GATE_COST_US
        ci_excludes_zero = bool(ci[0] > 0.0)
        mean_ok = bool(p_diff >= MIN_MEAN_DIFF_NET and b_mean >= MIN_MEAN_DIFF_NET)
        macro_ci_excludes_zero = bool(m_ci[0] > 0.0)
        macro_mean_ok = bool(m_diff >= MIN_MEAN_DIFF_NET and mb_mean >= MIN_MEAN_DIFF_NET)
        comparisons[gname] = {
            "gate": gname,
            "gate_cost_us": cost_us,
            "cost_eligible": cost_ok,
            "pooled_all_queries": {
                "net_G": float(base_concat.sum() / den_concat[gname].sum()),
                "net_G1": float(base_concat.sum() / den_concat["G1"].sum()),
                "point_diff_net": p_diff,
                "boot_mean_diff_net": b_mean,
                "ci_95": ci,
                "ci_excludes_zero_positive": ci_excludes_zero,
                "rule_met": bool(cost_ok and ci_excludes_zero and mean_ok),
            },
            "macro_across_graphs": {
                "mean_net_G": float(np.mean([r["gates"][gname]["net"] for r in per_graph_rows])),
                "mean_net_G1": float(np.mean([r["gates"]["G1"]["net"] for r in per_graph_rows])),
                "point_diff_net": m_diff,
                "boot_mean_diff_net": mb_mean,
                "ci_95": m_ci,
                "ci_excludes_zero_positive": macro_ci_excludes_zero,
                "rule_met": bool(cost_ok and macro_ci_excludes_zero and macro_mean_ok),
            },
        }

    # Pre-registered acceptance rule for zero-shot LOGO candidates (G2_pooled and G3):
    # Note: G2_own requires 4/5 of target dev benchmark timings (not zero-shot LOGO),
    # so zero-shot replacement candidates for G1 in freeze_v2 are G2_pooled and G3;
    # we check G2_own separately and record both clearly.
    candidates: list[tuple[float, str]] = []
    for cand in ("G2_pooled", "G3"):
        if comparisons[cand]["pooled_all_queries"]["rule_met"]:
            candidates.append((comparisons[cand]["gate_cost_us"], cand))

    if candidates:
        candidates.sort(key=lambda item: item[0])
        chosen_raw = candidates[0][1]
        chosen_gate = "G2" if chosen_raw.startswith("G2") else "G3"
        chosen_comp = comparisons[chosen_raw]["pooled_all_queries"]
        decision = {
            "gate": chosen_gate,
            "gate_variant": chosen_raw,
            "gate_cost_us": round(comparisons[chosen_raw]["gate_cost_us"], 4),
            "rule_met": True,
            "mean_diff_net": round(chosen_comp["point_diff_net"], 6),
            "ci": [round(chosen_comp["ci_95"][0], 6), round(chosen_comp["ci_95"][1], 6)],
        }
        if chosen_gate == "G2":
            decision.update(
                {
                    "columns": global_g2_params["columns"],
                    "coef": global_g2_params["coef"],
                    "intercept": global_g2_params["intercept"],
                    "mean": global_g2_params["mean"],
                    "scale": global_g2_params["scale"],
                    "theta_rule": {
                        "formula": "c_ms / (phi_hat * h_hat) if (phi_hat > 0 and h_hat > 0) else inf",
                        "c_ms": c_ms,
                        "pooled_phi_hat": global_phi_pooled,
                        "pooled_h_hat": global_h_pooled,
                        "pooled_theta_ms": global_theta_pooled,
                    },
                }
            )
        else:
            decision.update(
                {
                    "columns": global_g3_params["columns"],
                    "coef": global_g3_params["coef"],
                    "intercept": global_g3_params["intercept"],
                    "mean": global_g3_params["mean"],
                    "scale": global_g3_params["scale"],
                    "theta_rule": {"formula": "g_hat_ms > c_ms", "c_ms": c_ms},
                }
            )
    else:
        g2p = comparisons["G2_pooled"]["pooled_all_queries"]
        decision = {
            "gate": "G1",
            "gate_km": float(gate_km),
            "gate_cost_us": 0.0,
            "rule_met": False,
            "mean_diff_net": round(g2p["point_diff_net"], 6),
            "ci": [round(g2p["ci_95"][0], 6), round(g2p["ci_95"][1], 6)],
            "conclusion_vi": "cổng 10 km đã gần tối ưu",
        }

    summary_by_gate: dict[str, dict] = {}
    for gname in gate_names:
        nets = [r["gates"][gname]["net"] for r in per_graph_rows]
        covs = [r["gates"][gname]["coverage_pct"] for r in per_graph_rows]
        summary_by_gate[gname] = {
            "pooled_net_all_queries": float(base_concat.sum() / den_concat[gname].sum()),
            "macro_mean_net": float(np.mean(nets)),
            "n_graphs_net_gt_1": int(sum(x > 1.0 for x in nets)),
            "mean_coverage_pct": float(np.mean(covs)),
        }

    return {
        "experiment": "S07_partA_gate_dev",
        "config": {
            "graphs": list(graphs),
            "n_graphs": len(graphs),
            "n_total_queries": int(len(base_concat)),
            "variant": variant,
            "family": family,
            "cost_sensitive": bool(cost_sensitive),
            "gate_columns": cols_gate,
            "gate_km_G1": float(gate_km),
            "c_ms": float(c_ms),
            "g2_cost_us": float(g2_cost_us),
            "g3_cost_us": float(g3_cost_us),
            "max_gate_cost_us": MAX_GATE_COST_US,
            "min_mean_diff_net": MIN_MEAN_DIFF_NET,
            "boot_n": DEFAULT_BOOT_N,
            "boot_seed": DEFAULT_BOOT_SEED,
            "seed": int(seed),
            "folds": int(folds),
            "git_commit": git_commit_hash(),
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "elapsed_seconds": round(time.time() - t_start, 2),
        },
        "summary_by_gate": summary_by_gate,
        "comparisons_vs_G1": comparisons,
        "global_fitted_gates": {
            "G2": {
                **global_g2_params,
                "pooled_phi_hat": global_phi_pooled,
                "pooled_h_hat": global_h_pooled,
                "pooled_theta_ms": None if not np.isfinite(global_theta_pooled) else global_theta_pooled,
            },
            "G3": global_g3_params,
        },
        "per_graph": per_graph_rows,
        "decision": decision,
    }


def _fmt_ms(val: float | None) -> str:
    if val is None or (isinstance(val, float) and not np.isfinite(val)):
        return "+∞"
    return f"{val:.3f}"


def write_gate_markdown(res: dict, md_path: Path, decision_path: Path) -> None:
    """Write human-readable `gate_dev.md` and `decision_gate.md` (with trailing JSON block)."""
    cfg = res["config"]
    summ = res["summary_by_gate"]
    comps = res["comparisons_vs_G1"]
    dec = res["decision"]

    lines: list[str] = [
        "# Đánh giá cổng chi phí học được trên tập dev (S07 — Phần A)",
        "",
        f"- **Biến thể & mô hình phân loại (LOGO từ S04b):** `{cfg['variant']} + {cfg['family']}`, `cost_sensitive = {cfg['cost_sensitive']}`.",
        f"- **Đồ thị hoạt động (`ml.graphs.ALL`):** `{', '.join(cfg['graphs'])}` ({cfg['n_graphs']} đồ thị, tổng {cfg['n_total_queries']:,} truy vấn `dev`; `can_tho` và `nha_trang` đã loại ở S02 do < 25.000 đỉnh).",
        f"- **Đặc trưng cổng tuyến tính ({len(cfg['gate_columns'])} cột):** `{', '.join(cfg['gate_columns'])}`.",
        f"- **Chi phí tính cổng thuần NumPy (10.000 lần lặp, 1 dòng, trong khoá đo):** `G2 = {cfg['g2_cost_us']:.3f} µs` (≤ 5 µs: {'ĐẠT' if cfg['g2_cost_us'] <= 5.0 else 'LOẠI'}), `G3 = {cfg['g3_cost_us']:.3f} µs` (≤ 5 µs: {'ĐẠT' if cfg['g3_cost_us'] <= 5.0 else 'LOẠI'}).",
        f"- **Commit:** `{cfg['git_commit']}` · Thời gian sinh: `{cfg['created_at']}`.",
        "",
        "## 1. Tổng hợp so sánh các cổng với `G1` (10 km)",
        "",
        "| Cổng | Chi phí cổng (µs) | Net gộp toàn bộ truy vấn | Mean Net (trung bình đồ thị) | Số đồ thị `net > 1` | Độ phủ TB (%) | `net_G - net_G1` (gộp truy vấn) | CI 95% (gộp truy vấn) | `net_G - net_G1` (TB đồ thị) | CI 95% (TB đồ thị) | Thoả quy tắc? |",
        "|---|---:|---:|---:|---:|---:|---:|---|---:|---|---|",
    ]

    for gname, label in (
        ("G0", "`G0` (không cổng)"),
        ("G1", "`G1` (10 km — mốc)"),
        ("G2_pooled", "`G2-pooled` (zero-shot)"),
        ("G2_own", "`G2-own` (CV trên dev đích)*"),
        ("G3", "`G3` (dự đoán tiết kiệm)"),
    ):
        s = summ[gname]
        if gname == "G1":
            lines.append(
                f"| {label} | 0.000 | {s['pooled_net_all_queries']:.4f} | {s['macro_mean_net']:.4f} | "
                f"{s['n_graphs_net_gt_1']}/{cfg['n_graphs']} | {s['mean_coverage_pct']:.1f}% | — | — | — | — | Mốc |"
            )
        else:
            c = comps[gname]
            pa = c["pooled_all_queries"]
            ma = c["macro_across_graphs"]
            tag = "CÓ" if pa["rule_met"] else "KHÔNG"
            if gname == "G2_own":
                tag += " (cần dev đích)"
            lines.append(
                f"| {label} | {c['gate_cost_us']:.3f} | {s['pooled_net_all_queries']:.4f} | {s['macro_mean_net']:.4f} | "
                f"{s['n_graphs_net_gt_1']}/{cfg['n_graphs']} | {s['mean_coverage_pct']:.1f}% | "
                f"{pa['point_diff_net']:+.4f} | [{pa['ci_95'][0]:+.4f}; {pa['ci_95'][1]:+.4f}] | "
                f"{ma['point_diff_net']:+.4f} | [{ma['ci_95'][0]:+.4f}; {ma['ci_95'][1]:+.4f}] | {tag} |"
            )

    lines.extend(
        [
            "",
            "> *Ghi chú:* `G2-own` ước lượng `(φ̂, h)` và `log(T_base)` bằng 5-fold CV ngay trên `dev` của đồ thị đích (tức đòi hỏi đã đo benchmark hàng nghìn truy vấn đích — không áp dụng được cho chuyển giao zero-shot `Z0` hoặc cấu hình cổng đóng băng chung), nên ứng viên thay thế trực tiếp `G1` trong LOGO zero-shot là `G2-pooled` và `G3`.",
            "",
            "## 2. Kết quả chi tiết từng đồ thị (Net speedup & Độ phủ)",
            "",
            "| Đồ thị | `B_dev` | `T̄_base` (ms) | Net `G0` (cov) | Net `G1` (cov) | Net `G2-pooled` (cov) | Net `G2-own` (cov) | Net `G3` (cov) |",
            "|---|---|---:|---:|---:|---:|---:|---:|",
        ]
    )

    for r in res["per_graph"]:
        g = r["gates"]
        lines.append(
            f"| `{r['graph']}` | `{r['baseline_dev']}` | {r['mean_base_ms']:.3f} | "
            f"{g['G0']['net']:.4f} ({g['G0']['coverage_pct']:.1f}%) | "
            f"{g['G1']['net']:.4f} ({g['G1']['coverage_pct']:.1f}%) | "
            f"{g['G2_pooled']['net']:.4f} ({g['G2_pooled']['coverage_pct']:.1f}%) | "
            f"{g['G2_own']['net']:.4f} ({g['G2_own']['coverage_pct']:.1f}%) | "
            f"{g['G3']['net']:.4f} ({g['G3']['coverage_pct']:.1f}%) |"
        )

    lines.extend(
        [
            "",
            "## 3. Phân tích ngưỡng hoà vốn `θ` so với mốc 10 km",
            "",
            "| Đồ thị | `h` thật | `φ` LOGO | `φ` trong-đồ-thị | Trung vị `T_base` tại ~10 km (ms) | `θ*` thật (LOGO, ms) | `θ*` thật (trong-đồ-thị, ms) | `θ` `G2-pooled` (ms) | Km tương đương `θ` `G2-pooled` | Km tương đương `θ*` trong-đồ-thị | `R²` hồi quy `log T_base` |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )

    for r in res["per_graph"]:
        kd = r["km_diagnostics"]
        eq = kd["equivalent_km_for_theta"]
        eq_p = "—" if eq["theta_G2_pooled"] is None else f"{eq['theta_G2_pooled']:.1f} km"
        eq_w = "—" if eq["theta_true_within"] is None else f"{eq['theta_true_within']:.1f} km"
        lines.append(
            f"| `{r['graph']}` | {r['h_true']:.4f} | {r['phi_logo_ungated']:+.3f} | {r['phi_within_ungated']:+.3f} | "
            f"{kd['median_T_base_at_10km_ms']:.3f} | {_fmt_ms(r['theta_true_logo_ms'])} | "
            f"{_fmt_ms(r['theta_true_within_ms'])} | {_fmt_ms(r['theta_G2_pooled_ms'])} | "
            f"{eq_p} | {eq_w} | {r['ridge_logT_r2']:.3f} |"
        )

    lines.extend(
        [
            "",
            "### Giải thích tại sao cổng 10 km gần hoặc xa tối ưu",
            "",
            "- Trên các đồ thị lớn (`ha_noi_big`, `vn_north`, `ho_chi_minh`), thời gian chạy trung vị ở mốc 10 km đạt khoảng 0,5–2,5 ms, cao hơn ngưỡng hoà vốn lý thuyết `θ* = c / (φ·h)` của mô hình có `φ > 0`, nên cả cổng 10 km lẫn cổng học được đều mở cho các truy vấn trung–xa mang lại phần lớn mức tiết kiệm thời gian tuyệt đối.",
            "- Trên các đồ thị nhỏ (`da_nang`, `hai_phong`, `hue`), thời gian chạy cơ sở rất ngắn (`T̄_base ≈ 0,53–0,69 ms`) và bộ phân loại gộp LOGO có `φ ≤ 0` (hoặc rất nhỏ), khiến ngưỡng hoà vốn thực tế `θ* → +∞` (tức tối ưu là không gọi mô hình gộp). Trong bối cảnh zero-shot không biết trước `φ` của đồ thị đích, `G2-pooled` dùng trung bình `(φ̂, ĥ)` của các đồ thị nguồn dương nên đặt `θ` hữu hạn (~1–2 ms), còn cổng 10 km đóng tự nhiên ~55%–70% truy vấn ngắn vốn tốn < 0,5 ms, nhờ đó chặn được đa số chi phí quyết định lãng phí mà không tốn thêm chi phí tính cổng.",
            "",
        ]
    )

    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text("\n".join(lines), encoding="utf-8")

    # Write decision_gate.md
    g2p_pa = comps["G2_pooled"]["pooled_all_queries"]
    g3_pa = comps["G3"]["pooled_all_queries"]
    g2o_pa = comps["G2_own"]["pooled_all_queries"]
    verdict_line = (
        f"**Quyết định:** Chọn **`{dec['gate']}`**."
        if dec["rule_met"]
        else "**Quyết định:** Giữ **`G1` (cổng 10 km)** — **cổng 10 km đã gần tối ưu**."
    )

    dec_lines = [
        "# Quyết định cổng chi phí (S07)",
        "",
        f"- **Nguồn:** `docs/results/gate_dev.json` (commit `{cfg['git_commit']}`, sinh lúc `{cfg['created_at']}`).",
        f"- **Mô hình phân loại cơ sở:** LOGO `{cfg['variant']} + {cfg['family']}`, `cost_sensitive = {cfg['cost_sensitive']}` trên {cfg['n_graphs']} đồ thị hoạt động trong `ml.graphs.ALL` ({cfg['n_total_queries']:,} truy vấn `dev`).",
        f"- **Chi phí cổng đo thực nghiệm (`timeit` 10.000 lần, 1 dòng, trong khoá `bench-start/bench-end S07`):**",
        f"  - `G2` (`predict_logT` + so ngưỡng `θ`): **`{cfg['g2_cost_us']:.3f} µs`** (ngưỡng tối đa 5,0 µs → {'ĐẠT' if cfg['g2_cost_us'] <= 5.0 else 'LOẠI'}).",
        f"  - `G3` (hồi quy mức tiết kiệm `ĝ(x) > c`): **`{cfg['g3_cost_us']:.3f} µs`** (ngưỡng tối đa 5,0 µs → {'ĐẠT' if cfg['g3_cost_us'] <= 5.0 else 'LOẠI'}).",
        "",
        "## Kiểm định quy tắc chấp nhận (đăng ký trước)",
        "",
        "Quy tắc: thay `G1` (10 km) bằng `G2` hoặc `G3` chỉ khi trên toàn bộ truy vấn gộp của các đồ thị `dev`, hiệu `net_G - net_G1` (bootstrap ghép cặp 2.000 lần, `seed = 7`) có **CI 95% không chứa 0** (cận dưới > 0) **và** trung bình **`≥ +0,005`**.",
        "",
        "| Ứng viên | Chi phí cổng (µs) | Net gộp | Net `G1` | Hiệu `net_G - net_G1` | CI 95% (2.000 bootstrap, seed 7) | Hiệu TB theo đồ thị (CI 95%) | Kết luận quy tắc |",
        "|---|---:|---:|---:|---:|---|---|---|",
        f"| `G2-pooled` (zero-shot) | {cfg['g2_cost_us']:.3f} | {g2p_pa['net_G']:.4f} | {g2p_pa['net_G1']:.4f} | {g2p_pa['point_diff_net']:+.4f} | [{g2p_pa['ci_95'][0]:+.4f}; {g2p_pa['ci_95'][1]:+.4f}] | {comps['G2_pooled']['macro_across_graphs']['point_diff_net']:+.4f} [{comps['G2_pooled']['macro_across_graphs']['ci_95'][0]:+.4f}; {comps['G2_pooled']['macro_across_graphs']['ci_95'][1]:+.4f}] | {'ĐẠT' if g2p_pa['rule_met'] else 'KHÔNG ĐẠT'} |",
        f"| `G3` (tiết kiệm tuyến tính) | {cfg['g3_cost_us']:.3f} | {g3_pa['net_G']:.4f} | {g3_pa['net_G1']:.4f} | {g3_pa['point_diff_net']:+.4f} | [{g3_pa['ci_95'][0]:+.4f}; {g3_pa['ci_95'][1]:+.4f}] | {comps['G3']['macro_across_graphs']['point_diff_net']:+.4f} [{comps['G3']['macro_across_graphs']['ci_95'][0]:+.4f}; {comps['G3']['macro_across_graphs']['ci_95'][1]:+.4f}] | {'ĐẠT' if g3_pa['rule_met'] else 'KHÔNG ĐẠT'} |",
        f"| `G2-own` (tham khảo, CV dev đích) | {cfg['g2_cost_us']:.3f} | {g2o_pa['net_G']:.4f} | {g2o_pa['net_G1']:.4f} | {g2o_pa['point_diff_net']:+.4f} | [{g2o_pa['ci_95'][0]:+.4f}; {g2o_pa['ci_95'][1]:+.4f}] | {comps['G2_own']['macro_across_graphs']['point_diff_net']:+.4f} [{comps['G2_own']['macro_across_graphs']['ci_95'][0]:+.4f}; {comps['G2_own']['macro_across_graphs']['ci_95'][1]:+.4f}] | Tham khảo (cần dev đích) |",
        "",
        verdict_line,
        "",
        "## Khối JSON cho S08",
        "",
        "```json",
        json.dumps(dec, indent=2, ensure_ascii=False),
        "```",
        "",
    ]
    decision_path.parent.mkdir(parents=True, exist_ok=True)
    decision_path.write_text("\n".join(dec_lines), encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Learned cost-aware gates (G2, G3) evaluation for RoutePick v2.")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_cost = sub.add_parser("measure-cost", help="Measure single-row NumPy latency (us) of G2 and G3.")
    p_cost.add_argument("--variant", default="V2", help="Feature variant (default: V2).")
    p_cost.add_argument("--n-iter", type=int, default=10_000, help="Iterations per timeit repeat.")
    p_cost.add_argument("--repeats", type=int, default=7, help="Number of timeit repeats (takes median).")
    p_cost.add_argument("--out", required=True, help="Output JSON path for measured gate costs.")

    p_eval = sub.add_parser("eval", help="Compare G0 / G1 / G2 / G3 under LOGO on dev.")
    p_eval.add_argument("--graphs", default="all", help="'all', 'old', or comma-separated graph slugs.")
    p_eval.add_argument(
        "--decision-variant",
        default="docs/results/decision_variant.md",
        help="Path to S04b decision_variant.md containing trailing JSON block.",
    )
    p_eval.add_argument("--cost-json", required=True, help="JSON produced by `measure-cost` inside bench lock.")
    p_eval.add_argument("--out", default="docs/results/gate_dev.json", help="Output JSON path (also writes .md).")
    p_eval.add_argument(
        "--decision-out",
        default="docs/results/decision_gate.md",
        help="Output decision markdown path with trailing JSON block.",
    )
    return p


def main() -> None:
    args = build_parser().parse_args()
    if args.cmd == "measure-cost":
        res = measure_gate_cost_us(variant=args.variant, n_iter=args.n_iter, repeats=args.repeats)
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
        print(
            f"[GATE COST] variant={res['variant']} cols={res['n_features']} "
            f"G2={res['G2_cost_us']:.3f} us (<=5us: {res['G2_eligible']}) "
            f"G3={res['G3_cost_us']:.3f} us (<=5us: {res['G3_eligible']}) -> {out_p}"
        )
        return

    if args.cmd == "eval":
        graphs = parse_graphs_arg(args.graphs)
        dv = read_decision_variant(Path(args.decision_variant))
        cost_info = json.loads(Path(args.cost_json).read_text(encoding="utf-8"))

        res = evaluate_gates_logo(
            graphs=graphs,
            variant=str(dv["variant"]),
            family=str(dv["family"]),
            cost_sensitive=bool(dv["cost_sensitive"]),
            g2_cost_us=float(cost_info["G2_cost_us"]),
            g3_cost_us=float(cost_info["G3_cost_us"]),
        )
        res["gate_cost_measurement"] = cost_info

        out_json = Path(args.out)
        out_md = out_json.with_suffix(".md")
        dec_md = Path(args.decision_out)

        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
        write_gate_markdown(res, out_md, dec_md)
        print(f"[GATE EVAL] decision={res['decision']} -> {out_json}, {out_md}, {dec_md}")


if __name__ == "__main__":
    main()
