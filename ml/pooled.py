"""Pooled cross-graph training, Leave-One-Graph-Out (LOGO), and transfer modes.

Why this exists: v1 trained an isolated selector per city and showed that raw-
meter models fail to transfer across cities. This module provides the shared v2
evaluation harness (`load`, `net_gated`, `make_model`, `logo`, `transfer_logo`,
`verify_v1_hold1`) used by S04a, S04b, S07, and S10 so that every experiment
computes gated net speedup, paired bootstrap confidence intervals, cost-
sensitive sample weights, and transfer baselines (`Z0`, `F100`, `F+`) with one
consistent implementation.

Usage:
    python ml/pooled.py verify-v1
    python ml/pooled.py logo --graphs old --variants V0,V1,V1a,V2 \
        --families logreg,mlp,histgb --out docs/results/logo_dev_smoke.json
    python ml/pooled.py transfer --graphs old --variant V1a --family mlp \
        --out docs/results/logo_transfer_smoke.json
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import (
    HistGradientBoostingClassifier,
    HistGradientBoostingRegressor,
    RandomForestClassifier,
)
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.graphs import ALL, GRAPHS, OLD, path  # noqa: E402
from pipeline.features_v2 import (  # noqa: E402
    VARIANTS,
    add_v2_columns,
    features_of_v1,
    variant_columns,
)

ALGOS: tuple[str, ...] = ("dijkstra", "astar", "bidir")
ALGO_TO_IDX: dict[str, int] = {a: i for i, a in enumerate(ALGOS)}
SPLITS: tuple[str, ...] = ("dev", "hold1", "hold2", "hold2u")
FAMILIES: tuple[str, ...] = ("logreg", "mlp", "histgb", "rf")

DEFAULT_GATE_KM = 10.0
DEFAULT_COST_MS = 0.051
DEFAULT_BOOT_N = 2000
DEFAULT_BOOT_SEED = 7
DEFAULT_MODEL_SEED = 42
DEFAULT_PILOT_SEED = 5
DEFAULT_ROWS_PER_GRAPH = 3000

V1_HOLD1_TARGETS: dict[str, float] = {
    "da_nang": 0.9914712637547296,
    "ha_noi": 1.0049373232243,
    "ha_noi_big": 1.0887790632290568,
    "vn_north": 1.0660931362123287,
}


def git_commit_hash() -> str:
    try:
        res = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
            timeout=5,
        )
        return res.stdout.strip()
    except Exception:
        return "unknown"


def parse_graphs_arg(raw: str) -> list[str]:
    token = raw.strip()
    if token == "all":
        return list(ALL)
    if token == "old":
        return list(OLD)
    slugs = [s.strip() for s in token.split(",") if s.strip()]
    unknown = [s for s in slugs if s not in GRAPHS]
    if unknown:
        raise ValueError(f"Unknown graph slug(s): {unknown}; valid: {ALL}")
    return slugs


def _derive_buckets(euclidean_m: np.ndarray) -> np.ndarray:
    km = np.asarray(euclidean_m, dtype=float) / 1000.0
    return np.where(km < 2.0, "near", np.where(km < 10.0, "mid", "far"))


def load(
    slug: str,
    split: str,
    variant: str = "V0",
) -> tuple[pd.DataFrame, np.ndarray, np.ndarray, pd.DataFrame]:
    """Load `(X, y, T, meta)` for `slug`, `split` in {dev,hold1,hold2,hold2u}."""
    if split not in SPLITS:
        raise ValueError(f"Invalid split '{split}'; expected one of {SPLITS}")
    if variant not in VARIANTS:
        raise ValueError(f"Invalid variant '{variant}'; expected one of {VARIANTS}")

    feat_path = path(slug, f"{split}_feat")
    if not feat_path.exists():
        raise FileNotFoundError(f"Missing feature table for {slug}/{split}: {feat_path}")

    raw = pd.read_csv(feat_path)
    gf_path = path(slug, "graphfeat")

    if gf_path.exists():
        gf = json.loads(gf_path.read_text(encoding="utf-8"))
        df = add_v2_columns(raw, gf)
        n_replaced = int(df.attrs.get("n_replaced", 0))
        replaced_by_col = dict(df.attrs.get("replaced_by_col", {}))
    elif variant == "V0":
        df = raw.copy(deep=True)
        v0_cols = features_of_v1(df)
        replaced_by_col = {}
        n_replaced = 0
        for c in v0_cols:
            arr = df[c].to_numpy(dtype=float, copy=True)
            bad = ~np.isfinite(arr)
            n_bad = int(np.sum(bad))
            if n_bad > 0:
                arr[bad] = 0.0
                replaced_by_col[c] = n_bad
                n_replaced += n_bad
            df[c] = arr
    else:
        raise FileNotFoundError(
            f"Missing graphfeat for '{slug}' ({gf_path}); run pipeline/graph_features.py first."
        )

    cols = variant_columns(variant, df)
    X = df[cols].astype(float).reset_index(drop=True)
    X.attrs["n_replaced"] = n_replaced
    X.attrs["replaced_by_col"] = replaced_by_col

    y = df["label"].astype(str).to_numpy()
    T = df[[f"t_{a}" for a in ALGOS]].to_numpy(dtype=float)

    meta_dict: dict[str, np.ndarray] = {
        "query_id": df["query_id"].to_numpy() if "query_id" in df.columns else np.arange(len(df)),
        "euclidean_m": df["euclidean_m"].to_numpy(dtype=float),
        "bucket": (
            df["bucket"].astype(str).to_numpy()
            if "bucket" in df.columns
            else _derive_buckets(df["euclidean_m"].to_numpy(dtype=float))
        ),
    }
    for extra in ("source", "target"):
        if extra in df.columns:
            meta_dict[extra] = df[extra].to_numpy()
    meta = pd.DataFrame(meta_dict)
    meta.attrs["n_replaced"] = n_replaced
    meta.attrs["replaced_by_col"] = replaced_by_col

    return X, y, T, meta


def _as_runtime_matrix(T) -> np.ndarray:
    if isinstance(T, pd.DataFrame):
        if all(f"t_{a}" in T.columns for a in ALGOS):
            return T[[f"t_{a}" for a in ALGOS]].to_numpy(dtype=float)
        if all(a in T.columns for a in ALGOS):
            return T[list(ALGOS)].to_numpy(dtype=float)
        raise ValueError(f"DataFrame T missing algorithm columns; got {list(T.columns)}")
    if isinstance(T, dict):
        if all(a in T for a in ALGOS):
            return np.column_stack([np.asarray(T[a], dtype=float) for a in ALGOS])
        if all(f"t_{a}" in T for a in ALGOS):
            return np.column_stack([np.asarray(T[f"t_{a}"], dtype=float) for a in ALGOS])
        raise ValueError(f"Dict T missing algorithm keys; got {list(T)}")
    mat = np.asarray(T, dtype=float)
    if mat.ndim != 2 or mat.shape[1] != len(ALGOS):
        raise ValueError(f"Expected T of shape (n, {len(ALGOS)}), got {mat.shape}")
    return mat


def _pred_runtimes(mat: np.ndarray, pred) -> np.ndarray:
    pred_arr = np.asarray(pred)
    if len(pred_arr) != len(mat):
        raise ValueError(f"pred length {len(pred_arr)} != T length {len(mat)}")
    if np.issubdtype(pred_arr.dtype, np.integer):
        idx = pred_arr.astype(int)
    else:
        idx = np.array([ALGO_TO_IDX[str(p)] for p in pred_arr], dtype=int)
    return mat[np.arange(len(mat)), idx]


def _base_runtimes(mat: np.ndarray, base) -> np.ndarray:
    if isinstance(base, str):
        if base not in ALGO_TO_IDX:
            raise ValueError(f"Unknown baseline algorithm '{base}'; valid: {ALGOS}")
        return mat[:, ALGO_TO_IDX[base]]
    if isinstance(base, (int, np.integer)):
        return mat[:, int(base)]
    vec = np.asarray(base, dtype=float)
    if vec.ndim != 1 or len(vec) != len(mat):
        raise ValueError(f"Expected 1D baseline vector of length {len(mat)}, got {vec.shape}")
    return vec


def best_fixed_algo(T) -> str:
    """Return algorithm name in `ALGOS` with smallest total runtime (`B_dev`)."""
    mat = _as_runtime_matrix(T)
    return ALGOS[int(np.argmin(mat.sum(axis=0)))]


def boot_ci(
    num: np.ndarray,
    den: np.ndarray,
    n_boot: int = DEFAULT_BOOT_N,
    seed: int = DEFAULT_BOOT_SEED,
) -> tuple[float, float]:
    """Paired bootstrap 95% CI of ratio `sum(num) / sum(den)` (v1 formula)."""
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(num), size=(n_boot, len(num)))
    ratios = num[idx].sum(axis=1) / den[idx].sum(axis=1)
    return float(np.quantile(ratios, 0.025)), float(np.quantile(ratios, 0.975))


def net_gated(
    T,
    pred,
    base,
    km=None,
    gate_km: float = DEFAULT_GATE_KM,
    c_ms: float = DEFAULT_COST_MS,
    *,
    fallback=None,
    call_model=None,
    gate_cost_ms: float = 0.0,
    n_boot: int = DEFAULT_BOOT_N,
    seed: int = DEFAULT_BOOT_SEED,
) -> dict:
    """Compute gated net speedup and companion statistics matching `holdout_eval.py`.

    Parameters
    ----------
    T : (n, 3) array-like, DataFrame, or dict
        Per-query runtimes for `("dijkstra", "astar", "bidir")` in ms.
    pred : length-n sequence of str or int
        Model predictions per query.
    base : str, int, or length-n float array
        Reference fixed baseline (`B_dev` or `B_hold`) used in numerator `sum(base)`.
    km : length-n float array-like, optional
        Great-circle query distances in km. Required when `gate_km > 0` and
        `call_model is None`.
    gate_km : float, default 10.0
        Distance gate threshold in km. Set `gate_km=0` for ungated evaluation.
    c_ms : float, default 0.051
        Decision overhead in ms added when the selector model is invoked.
    fallback : str, int, or length-n float array, optional
        Algorithm executed below the gate when true `base` is unknown at
        deployment time (e.g. `baseline_hat` in `Z0`/`F100`/`F+`). Defaults to `base`.
    call_model : length-n boolean array-like, optional
        Explicit gate mask overriding `km >= gate_km` (used by S07 learned gates).
    gate_cost_ms : float, default 0.0
        Extra per-query gate evaluation cost in ms (used by S07 `G2`/`G3`).
    """
    mat = _as_runtime_matrix(T)
    n = len(mat)
    if n == 0:
        raise ValueError("Cannot compute net_gated on empty runtime matrix")

    base_vec = _base_runtimes(mat, base)
    fallback_vec = base_vec if fallback is None else _base_runtimes(mat, fallback)
    model_time = _pred_runtimes(mat, pred)

    if call_model is not None:
        mask = np.asarray(call_model, dtype=bool)
        if mask.shape != (n,):
            raise ValueError(f"call_model shape {mask.shape} != ({n},)")
    elif gate_km <= 0.0:
        mask = np.ones(n, dtype=bool)
    else:
        if km is None:
            raise ValueError("km must be provided when gate_km > 0 and call_model is None")
        km_arr = np.asarray(km, dtype=float)
        if km_arr.shape != (n,):
            raise ValueError(f"km shape {km_arr.shape} != ({n},)")
        mask = km_arr >= float(gate_km)

    gated = np.where(mask, model_time, fallback_vec)
    gated_cost = np.where(mask, float(c_ms), 0.0) + float(gate_cost_ms)
    net_vec = gated + gated_cost
    oracle_vec = mat.min(axis=1)

    base_sum = float(base_vec.sum())
    net_sum = float(net_vec.sum())
    oracle_sum = float(oracle_vec.sum())

    net_sp = float(base_sum / net_sum)
    oracle_sp = float(base_sum / oracle_sum)
    ci_lo, ci_hi = (
        boot_ci(base_vec, net_vec, n_boot=n_boot, seed=seed) if n_boot > 0 else (net_sp, net_sp)
    )

    med_base = float(np.median(base_vec))
    p95_base = float(np.quantile(base_vec, 0.95))
    med_delta = float((med_base - float(np.median(net_vec))) / med_base * 100.0) if med_base > 0 else 0.0
    p95_delta = (
        float((p95_base - float(np.quantile(net_vec, 0.95))) / p95_base * 100.0) if p95_base > 0 else 0.0
    )
    gap_pct = (
        float((net_sp - 1.0) / (oracle_sp - 1.0) * 100.0) if abs(oracle_sp - 1.0) > 1e-12 else 0.0
    )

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
        "time_reduction_pct": float((1.0 - net_sum / base_sum) * 100.0),
        "median_delta_pct": med_delta,
        "p95_delta_pct": p95_delta,
        "W_T_L": wtl,
        "oracle": oracle_sp,
        "headroom": float(1.0 - oracle_sum / base_sum),
        "oracle_gap_captured_pct": gap_pct,
        "coverage": float(mask.mean()),
        "coverage_pct": float(mask.mean() * 100.0),
        "mean_base_ms": float(base_vec.mean()),
        "mean_net_ms": float(net_vec.mean()),
    }


def graph_sample_weight(T) -> np.ndarray:
    """Cost-sensitive query weight `clip((t_second - t_best)/t_best, 0.02, 2.0)` normalized to mean 1."""
    mat = _as_runtime_matrix(T)
    sorted_t = np.sort(mat, axis=1)
    t_best = np.maximum(sorted_t[:, 0], 1e-12)
    t_second = sorted_t[:, 1]
    raw = np.clip((t_second - t_best) / t_best, 0.02, 2.0)
    mean_w = float(raw.mean())
    return raw / mean_w if mean_w > 0.0 else np.ones(len(mat), dtype=float)


def make_model(
    family: str,
    cost_sensitive: bool = False,
    seed: int = DEFAULT_MODEL_SEED,
):
    """Instantiate a candidate classifier matching v1 / v2 frozen hyperparameters."""
    if family == "mlp":
        est = Pipeline(
            [
                ("scale", StandardScaler()),
                (
                    "model",
                    MLPClassifier(
                        hidden_layer_sizes=(64, 32),
                        max_iter=1500,
                        early_stopping=True,
                        random_state=seed,
                    ),
                ),
            ]
        )
    elif family == "logreg":
        est = Pipeline(
            [
                ("scale", StandardScaler()),
                (
                    "model",
                    LogisticRegression(
                        max_iter=5000,
                        class_weight="balanced",
                        C=1.0,
                        random_state=seed,
                    ),
                ),
            ]
        )
    elif family == "histgb":
        est = HistGradientBoostingClassifier(
            max_iter=300,
            learning_rate=0.08,
            max_leaf_nodes=31,
            l2_regularization=1e-3,
            random_state=seed,
        )
    elif family == "rf":
        est = RandomForestClassifier(
            n_estimators=200,
            min_samples_leaf=3,
            class_weight="balanced",
            n_jobs=-1,
            random_state=seed,
        )
    else:
        raise ValueError(f"Unknown model family '{family}'; expected one of {FAMILIES}")

    est._cost_sensitive = bool(cost_sensitive)
    return est


def fit_model(model, X: pd.DataFrame | np.ndarray, y: np.ndarray, sample_weight: np.ndarray | None = None):
    """Fit `model`, routing `sample_weight` through `model__sample_weight` for Pipelines."""
    if sample_weight is None:
        model.fit(X, y)
        return model
    sw = np.asarray(sample_weight, dtype=float)
    if isinstance(model, Pipeline):
        step_name = model.steps[-1][0]
        model.fit(X, y, **{f"{step_name}__sample_weight": sw})
    else:
        model.fit(X, y, sample_weight=sw)
    return model


def _sample_fixed_rows(
    X: pd.DataFrame,
    y: np.ndarray,
    T: np.ndarray,
    n_rows: int = DEFAULT_ROWS_PER_GRAPH,
    seed: int = DEFAULT_MODEL_SEED,
) -> tuple[pd.DataFrame, np.ndarray, np.ndarray, np.ndarray]:
    n = len(X)
    if n == n_rows:
        X_sub = X.reset_index(drop=True)
        y_sub = y.copy()
        T_sub = T.copy()
    elif n < n_rows:
        rng = np.random.default_rng(seed)
        idx = rng.integers(0, n, size=n_rows)
        X_sub = X.iloc[idx].reset_index(drop=True)
        y_sub = y[idx]
        T_sub = T[idx]
    else:
        rng = np.random.default_rng(seed)
        idx = rng.choice(n, size=n_rows, replace=False)
        X_sub = X.iloc[idx].reset_index(drop=True)
        y_sub = y[idx]
        T_sub = T[idx]
    sw_sub = graph_sample_weight(T_sub)
    return X_sub, y_sub, T_sub, sw_sub


def build_pooled_dataset(
    source_graphs: list[str],
    dev_cache: dict[str, tuple[pd.DataFrame, np.ndarray, np.ndarray, pd.DataFrame]],
    rows_per_graph: int = DEFAULT_ROWS_PER_GRAPH,
    seed: int = DEFAULT_MODEL_SEED,
) -> tuple[pd.DataFrame, np.ndarray, np.ndarray, np.ndarray]:
    """Build pooled training dataset with exactly `rows_per_graph` rows per source graph."""
    if not source_graphs:
        raise ValueError("build_pooled_dataset requires at least 1 source graph")
    X_parts: list[pd.DataFrame] = []
    y_parts: list[np.ndarray] = []
    T_parts: list[np.ndarray] = []
    sw_parts: list[np.ndarray] = []

    for i, g in enumerate(source_graphs):
        X_g, y_g, T_g, _ = dev_cache[g]
        X_s, y_s, T_s, sw_s = _sample_fixed_rows(
            X_g, y_g, T_g, n_rows=rows_per_graph, seed=seed + i * 97
        )
        X_parts.append(X_s)
        y_parts.append(y_s)
        T_parts.append(T_s)
        sw_parts.append(sw_s)

    return (
        pd.concat(X_parts, ignore_index=True),
        np.concatenate(y_parts),
        np.vstack(T_parts),
        np.concatenate(sw_parts),
    )


def within_graph_predict(
    X_dev: pd.DataFrame,
    y_dev: np.ndarray,
    T_dev: np.ndarray,
    family: str,
    cost_sensitive: bool = False,
    split: str = "dev",
    X_eval: pd.DataFrame | None = None,
    folds: int = 5,
    seed: int = DEFAULT_MODEL_SEED,
) -> np.ndarray:
    """5-fold Stratified OOF predictions when `split == 'dev'`, or full-dev train -> `X_eval`."""
    sw_all = graph_sample_weight(T_dev) if cost_sensitive else None
    if split == "dev" or X_eval is None:
        skf = StratifiedKFold(n_splits=folds, shuffle=True, random_state=seed)
        oof = np.empty(len(y_dev), dtype=object)
        for tr, te in skf.split(X_dev, y_dev):
            m = make_model(family, cost_sensitive=cost_sensitive, seed=seed)
            sw_tr = None
            if sw_all is not None:
                raw_tr = sw_all[tr]
                sw_tr = raw_tr / float(raw_tr.mean())
            fit_model(m, X_dev.iloc[tr], y_dev[tr], sample_weight=sw_tr)
            oof[te] = m.predict(X_dev.iloc[te])
        return oof.astype(str)

    m = make_model(family, cost_sensitive=cost_sensitive, seed=seed)
    fit_model(m, X_dev, y_dev, sample_weight=sw_all)
    return np.asarray(m.predict(X_eval), dtype=str)


def logo(
    graphs: list[str],
    variants: list[str],
    families: list[str],
    cost_sensitive: bool = False,
    split: str = "dev",
    gate_km: float = DEFAULT_GATE_KM,
    c_ms: float = DEFAULT_COST_MS,
    rows_per_graph: int = DEFAULT_ROWS_PER_GRAPH,
    folds: int = 5,
    seed: int = DEFAULT_MODEL_SEED,
    return_preds: bool = False,
) -> dict:
    """Leave-One-Graph-Out evaluation across `graphs` for each `(variant, family)` pair."""
    if len(graphs) < 2:
        raise ValueError(f"LOGO requires at least 2 graphs, got {graphs}")

    t_start = time.time()
    cells: list[dict] = []
    summaries: list[dict] = []
    sanitized_report: dict[str, int] = {}

    for variant in variants:
        dev_cache: dict[str, tuple[pd.DataFrame, np.ndarray, np.ndarray, pd.DataFrame]] = {}
        eval_cache: dict[str, tuple[pd.DataFrame, np.ndarray, np.ndarray, pd.DataFrame]] = {}
        for g in graphs:
            dev_cache[g] = load(g, "dev", variant)
            sanitized_report[f"{g}:dev:{variant}"] = int(dev_cache[g][0].attrs.get("n_replaced", 0))
            if split == "dev":
                eval_cache[g] = dev_cache[g]
            else:
                eval_cache[g] = load(g, split, variant)
                sanitized_report[f"{g}:{split}:{variant}"] = int(
                    eval_cache[g][0].attrs.get("n_replaced", 0)
                )

        for family in families:
            t_combo = time.time()
            combo_rows: list[dict] = []
            for target in graphs:
                sources = [g for g in graphs if g != target]
                X_pool, y_pool, _, sw_pool = build_pooled_dataset(
                    sources, dev_cache, rows_per_graph=rows_per_graph, seed=seed
                )
                clf_pool = make_model(family, cost_sensitive=cost_sensitive, seed=seed)
                fit_model(
                    clf_pool,
                    X_pool,
                    y_pool,
                    sample_weight=sw_pool if cost_sensitive else None,
                )

                X_dev_t, y_dev_t, T_dev_t, _ = dev_cache[target]
                X_ev_t, y_ev_t, T_ev_t, meta_ev_t = eval_cache[target]
                km_ev = meta_ev_t["euclidean_m"].to_numpy(dtype=float) / 1000.0

                b_dev = best_fixed_algo(T_dev_t)
                b_eval = best_fixed_algo(T_ev_t)

                pred_pool = np.asarray(clf_pool.predict(X_ev_t), dtype=str)
                pred_within = within_graph_predict(
                    X_dev_t,
                    y_dev_t,
                    T_dev_t,
                    family=family,
                    cost_sensitive=cost_sensitive,
                    split=split,
                    X_eval=None if split == "dev" else X_ev_t,
                    folds=folds,
                    seed=seed,
                )

                pool_gated = net_gated(T_ev_t, pred_pool, b_dev, km_ev, gate_km=gate_km, c_ms=c_ms)
                pool_ungated = net_gated(T_ev_t, pred_pool, b_dev, km_ev, gate_km=0.0, c_ms=c_ms)
                within_gated = net_gated(T_ev_t, pred_within, b_dev, km_ev, gate_km=gate_km, c_ms=c_ms)
                within_ungated = net_gated(T_ev_t, pred_within, b_dev, km_ev, gate_km=0.0, c_ms=c_ms)

                row = {
                    "variant": variant,
                    "family": family,
                    "cost_sensitive": bool(cost_sensitive),
                    "target": target,
                    "source_graphs": sources,
                    "n_train_rows": int(len(X_pool)),
                    "n_eval_rows": int(len(X_ev_t)),
                    "n_features": int(X_ev_t.shape[1]),
                    "baseline_dev": b_dev,
                    "baseline_eval": b_eval,
                    "pooled_accuracy": float(np.mean(pred_pool == y_ev_t)),
                    "within_accuracy": float(np.mean(pred_within == y_ev_t)),
                    "pooled_gated": pool_gated,
                    "pooled_ungated": pool_ungated,
                    "within_gated": within_gated,
                    "within_ungated": within_ungated,
                    "diff_net_gated": float(pool_gated["net_speedup"] - within_gated["net_speedup"]),
                }
                if return_preds:
                    row["pred_pooled"] = pred_pool.tolist()
                    row["pred_within"] = pred_within.tolist()
                cells.append(row)
                combo_rows.append(row)

            p_nets = [r["pooled_gated"]["net_speedup"] for r in combo_rows]
            w_nets = [r["within_gated"]["net_speedup"] for r in combo_rows]
            summary = {
                "variant": variant,
                "family": family,
                "cost_sensitive": bool(cost_sensitive),
                "n_graphs": len(combo_rows),
                "n_features": int(combo_rows[0]["n_features"]),
                "mean_pooled_net": float(np.mean(p_nets)),
                "mean_within_net": float(np.mean(w_nets)),
                "mean_diff_net": float(np.mean([p - w for p, w in zip(p_nets, w_nets)])),
                "n_pooled_gt_1": int(sum(x > 1.0 for x in p_nets)),
                "n_within_gt_1": int(sum(x > 1.0 for x in w_nets)),
                "seconds": round(time.time() - t_combo, 2),
            }
            summaries.append(summary)
            print(
                f"[LOGO {variant:3s} {family:6s} cs={int(cost_sensitive)}] "
                f"mean_pooled={summary['mean_pooled_net']:.4f} "
                f"mean_within={summary['mean_within_net']:.4f} "
                f"diff={summary['mean_diff_net']:+.4f} "
                f"net>1={summary['n_pooled_gt_1']}/{summary['n_graphs']} "
                f"({summary['seconds']:.1f}s)"
            )

    return {
        "config": {
            "mode": "logo",
            "graphs": list(graphs),
            "variants": list(variants),
            "families": list(families),
            "cost_sensitive": bool(cost_sensitive),
            "split": split,
            "gate_km": float(gate_km),
            "c_ms": float(c_ms),
            "rows_per_graph": int(rows_per_graph),
            "folds": int(folds),
            "seed": int(seed),
            "boot_n": DEFAULT_BOOT_N,
            "boot_seed": DEFAULT_BOOT_SEED,
            "sanitized_cells": sanitized_report,
            "git_commit": git_commit_hash(),
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "elapsed_seconds": round(time.time() - t_start, 2),
        },
        "summaries": summaries,
        "rows": cells,
    }


def _fit_z0_regressors(
    X_pool: pd.DataFrame,
    T_pool: np.ndarray,
    seed: int = DEFAULT_MODEL_SEED,
) -> dict[str, HistGradientBoostingRegressor]:
    regs: dict[str, HistGradientBoostingRegressor] = {}
    for j, algo in enumerate(ALGOS):
        reg = HistGradientBoostingRegressor(
            max_iter=300,
            learning_rate=0.06,
            max_leaf_nodes=31,
            min_samples_leaf=10,
            random_state=seed,
        )
        reg.fit(X_pool, np.log1p(np.maximum(T_pool[:, j], 0.0)))
        regs[algo] = reg
    return regs


def _predict_z0_baseline(
    regs: dict[str, HistGradientBoostingRegressor],
    X_target: pd.DataFrame,
) -> tuple[str, dict[str, float]]:
    totals = {
        algo: float(np.sum(np.maximum(np.expm1(regs[algo].predict(X_target)), 0.0)))
        for algo in ALGOS
    }
    best = min(ALGOS, key=totals.get)
    return best, totals


def transfer_logo(
    graphs: list[str],
    variant: str,
    family: str = "mlp",
    cost_sensitive: bool = False,
    split: str = "dev",
    fplus_ns: tuple[int, ...] | list[int] = (100, 300, 1000, 2000),
    pilot_seed: int = DEFAULT_PILOT_SEED,
    gate_km: float = DEFAULT_GATE_KM,
    c_ms: float = DEFAULT_COST_MS,
    rows_per_graph: int = DEFAULT_ROWS_PER_GRAPH,
    folds: int = 5,
    seed: int = DEFAULT_MODEL_SEED,
) -> dict:
    """Evaluate transfer modes `Z0`, `F100`, and `F+(N)` across `graphs`."""
    if len(graphs) < 2:
        raise ValueError(f"transfer_logo requires at least 2 graphs, got {graphs}")

    t_start = time.time()
    dev_cache = {g: load(g, "dev", variant) for g in graphs}
    eval_cache = dev_cache if split == "dev" else {g: load(g, split, variant) for g in graphs}

    per_graph: list[dict] = []
    n_list = [int(x) for x in fplus_ns]

    for target in graphs:
        sources = [g for g in graphs if g != target]
        X_pool, y_pool, T_pool, sw_pool = build_pooled_dataset(
            sources, dev_cache, rows_per_graph=rows_per_graph, seed=seed
        )

        clf_pool = make_model(family, cost_sensitive=cost_sensitive, seed=seed)
        fit_model(
            clf_pool,
            X_pool,
            y_pool,
            sample_weight=sw_pool if cost_sensitive else None,
        )

        X_dev_t, y_dev_t, T_dev_t, meta_dev_t = dev_cache[target]
        X_ev_t, y_ev_t, T_ev_t, meta_ev_t = eval_cache[target]
        km_ev_full = meta_ev_t["euclidean_m"].to_numpy(dtype=float) / 1000.0
        b_dev = best_fixed_algo(T_dev_t)

        pred_pool_full = np.asarray(clf_pool.predict(X_ev_t), dtype=str)
        pred_within_full = within_graph_predict(
            X_dev_t,
            y_dev_t,
            T_dev_t,
            family=family,
            cost_sensitive=cost_sensitive,
            split=split,
            X_eval=None if split == "dev" else X_ev_t,
            folds=folds,
            seed=seed,
        )

        # Z0: pooled log-runtime regressors choose baseline_hat without target timings
        regs_z0 = _fit_z0_regressors(X_pool, T_pool, seed=seed)
        b_hat_z0, totals_hat_z0 = _predict_z0_baseline(regs_z0, X_ev_t)
        z0_gated = net_gated(
            T_ev_t,
            pred_pool_full,
            base=b_dev,
            fallback=b_hat_z0,
            km=km_ev_full,
            gate_km=gate_km,
            c_ms=c_ms,
        )
        within_full_gated = net_gated(
            T_ev_t, pred_within_full, base=b_dev, km=km_ev_full, gate_km=gate_km, c_ms=c_ms
        )

        # Deterministic permutation of target dev queries (seed 5)
        perm = np.random.default_rng(pilot_seed).permutation(len(X_dev_t))

        # F100: 100 target dev queries select baseline_hat only; classifier stays pooled
        n_pilot = min(100, len(X_dev_t))
        pilot_idx = perm[:n_pilot]
        b_hat_f100 = best_fixed_algo(T_dev_t[pilot_idx])
        if split == "dev":
            rem_100 = perm[n_pilot:]
            km_rem_100 = meta_dev_t["euclidean_m"].to_numpy(dtype=float)[rem_100] / 1000.0
            f100_gated = net_gated(
                T_dev_t[rem_100],
                pred_pool_full[rem_100],
                base=b_dev,
                fallback=b_hat_f100,
                km=km_rem_100,
                gate_km=gate_km,
                c_ms=c_ms,
            )
            f100_within = net_gated(
                T_dev_t[rem_100],
                pred_within_full[rem_100],
                base=b_dev,
                km=km_rem_100,
                gate_km=gate_km,
                c_ms=c_ms,
            )
        else:
            f100_gated = net_gated(
                T_ev_t,
                pred_pool_full,
                base=b_dev,
                fallback=b_hat_f100,
                km=km_ev_full,
                gate_km=gate_km,
                c_ms=c_ms,
            )
            f100_within = within_full_gated

        # F+: add N target dev queries into pooled training set
        fplus_results: dict[str, dict] = {}
        for n_add in n_list:
            if split == "dev" and n_add >= len(X_dev_t):
                continue
            n_take = min(n_add, len(X_dev_t))
            add_idx = perm[:n_take]
            b_hat_n = best_fixed_algo(T_dev_t[add_idx])

            X_comb = pd.concat([X_pool, X_dev_t.iloc[add_idx]], ignore_index=True)
            y_comb = np.concatenate([y_pool, y_dev_t[add_idx]])
            if cost_sensitive:
                sw_add = graph_sample_weight(T_dev_t[add_idx])
                sw_comb = np.concatenate([sw_pool, sw_add])
            else:
                sw_comb = None

            clf_fp = make_model(family, cost_sensitive=cost_sensitive, seed=seed)
            fit_model(clf_fp, X_comb, y_comb, sample_weight=sw_comb)

            if split == "dev":
                rem_n = perm[n_take:]
                pred_fp = np.asarray(clf_fp.predict(X_dev_t.iloc[rem_n]), dtype=str)
                km_rem_n = meta_dev_t["euclidean_m"].to_numpy(dtype=float)[rem_n] / 1000.0
                fp_gated = net_gated(
                    T_dev_t[rem_n],
                    pred_fp,
                    base=b_dev,
                    fallback=b_hat_n,
                    km=km_rem_n,
                    gate_km=gate_km,
                    c_ms=c_ms,
                )
                fp_within = net_gated(
                    T_dev_t[rem_n],
                    pred_within_full[rem_n],
                    base=b_dev,
                    km=km_rem_n,
                    gate_km=gate_km,
                    c_ms=c_ms,
                )
            else:
                pred_fp = np.asarray(clf_fp.predict(X_ev_t), dtype=str)
                fp_gated = net_gated(
                    T_ev_t,
                    pred_fp,
                    base=b_dev,
                    fallback=b_hat_n,
                    km=km_ev_full,
                    gate_km=gate_km,
                    c_ms=c_ms,
                )
                fp_within = within_full_gated

            fplus_results[str(n_add)] = {
                "n_target_train": int(n_take),
                "baseline_hat": b_hat_n,
                "baseline_match": bool(b_hat_n == b_dev),
                "gated": fp_gated,
                "within_ref_gated": fp_within,
                "diff_vs_within": float(fp_gated["net_speedup"] - fp_within["net_speedup"]),
            }

        per_graph.append(
            {
                "target": target,
                "source_graphs": sources,
                "baseline_dev": b_dev,
                "within_full_gated": within_full_gated,
                "Z0": {
                    "baseline_hat": b_hat_z0,
                    "baseline_match": bool(b_hat_z0 == b_dev),
                    "predicted_totals_ms": totals_hat_z0,
                    "gated": z0_gated,
                    "diff_vs_within": float(
                        z0_gated["net_speedup"] - within_full_gated["net_speedup"]
                    ),
                },
                "F100": {
                    "n_pilot": int(n_pilot),
                    "baseline_hat": b_hat_f100,
                    "baseline_match": bool(b_hat_f100 == b_dev),
                    "gated": f100_gated,
                    "within_ref_gated": f100_within,
                    "diff_vs_within": float(
                        f100_gated["net_speedup"] - f100_within["net_speedup"]
                    ),
                },
                "F_plus": fplus_results,
            }
        )
        print(
            f"[Transfer {target:12s}] B_dev={b_dev:8s} "
            f"Z0={z0_gated['net_speedup']:.3f}({b_hat_z0}) "
            f"F100={f100_gated['net_speedup']:.3f}({b_hat_f100}) "
            + " ".join(
                f"F+{k}={v['gated']['net_speedup']:.3f}" for k, v in fplus_results.items()
            )
            + f" within={within_full_gated['net_speedup']:.3f}"
        )

    mode_summary = {
        "mean_within": float(np.mean([r["within_full_gated"]["net_speedup"] for r in per_graph])),
        "mean_Z0": float(np.mean([r["Z0"]["gated"]["net_speedup"] for r in per_graph])),
        "z0_baseline_accuracy": float(np.mean([r["Z0"]["baseline_match"] for r in per_graph])),
        "mean_F100": float(np.mean([r["F100"]["gated"]["net_speedup"] for r in per_graph])),
        "f100_baseline_accuracy": float(np.mean([r["F100"]["baseline_match"] for r in per_graph])),
        "mean_F_plus": {
            str(n_add): float(
                np.mean(
                    [
                        r["F_plus"][str(n_add)]["gated"]["net_speedup"]
                        for r in per_graph
                        if str(n_add) in r["F_plus"]
                    ]
                )
            )
            for n_add in n_list
            if any(str(n_add) in r["F_plus"] for r in per_graph)
        },
    }

    return {
        "config": {
            "mode": "transfer",
            "graphs": list(graphs),
            "variant": variant,
            "family": family,
            "cost_sensitive": bool(cost_sensitive),
            "split": split,
            "fplus_ns": n_list,
            "pilot_seed": int(pilot_seed),
            "gate_km": float(gate_km),
            "c_ms": float(c_ms),
            "rows_per_graph": int(rows_per_graph),
            "folds": int(folds),
            "seed": int(seed),
            "boot_n": DEFAULT_BOOT_N,
            "boot_seed": DEFAULT_BOOT_SEED,
            "git_commit": git_commit_hash(),
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "elapsed_seconds": round(time.time() - t_start, 2),
        },
        "summary": mode_summary,
        "rows": per_graph,
    }


def verify_v1_hold1(tol: float = 0.002) -> dict:
    """Reproduce frozen v1 holdout numbers on the 4 legacy graphs within `+/-tol`."""
    rows: list[dict] = []
    all_ok = True
    for slug in OLD:
        X_tr, y_tr, T_tr, _ = load(slug, "dev", "V0")
        X_ho, y_ho, T_ho, meta_ho = load(slug, "hold1", "V0")

        model = make_model("mlp", cost_sensitive=False, seed=DEFAULT_MODEL_SEED)
        fit_model(model, X_tr, y_tr)
        pred = np.asarray(model.predict(X_ho), dtype=str)

        b_dev = best_fixed_algo(T_tr)
        km = meta_ho["euclidean_m"].to_numpy(dtype=float) / 1000.0
        gated = net_gated(T_ho, pred, base=b_dev, km=km, gate_km=DEFAULT_GATE_KM, c_ms=DEFAULT_COST_MS)
        ungated = net_gated(T_ho, pred, base=b_dev, km=km, gate_km=0.0, c_ms=DEFAULT_COST_MS)

        expected = V1_HOLD1_TARGETS[slug]
        diff = abs(gated["net_speedup"] - expected)
        ok = diff <= tol
        all_ok = all_ok and ok
        rows.append(
            {
                "slug": slug,
                "label": GRAPHS[slug]["label"],
                "n_train": int(len(X_tr)),
                "n_hold1": int(len(X_ho)),
                "baseline_dev": b_dev,
                "expected_v1_net": expected,
                "reproduced_net": gated["net_speedup"],
                "abs_diff": diff,
                "within_tol": ok,
                "gated": gated,
                "ungated": ungated,
            }
        )
    return {
        "tolerance": tol,
        "all_passed": all_ok,
        "git_commit": git_commit_hash(),
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "rows": rows,
    }


def format_logo_markdown(result: dict, extra_sections: list[str] | None = None) -> str:
    cfg = result["config"]
    lines = [
        f"# Kết quả LOGO trên tập `{cfg['split']}`\n",
        f"- **Đồ thị:** `{', '.join(cfg['graphs'])}` (mỗi đồ thị nguồn đóng góp {cfg['rows_per_graph']:,} hàng)",
        f"- **Biến thể:** `{', '.join(cfg['variants'])}` · **Họ mô hình:** `{', '.join(cfg['families'])}`",
        f"- **Cost-sensitive:** `{cfg['cost_sensitive']}` · **Cổng:** `{cfg['gate_km']} km` · **Chi phí quyết định:** `{cfg['c_ms']} ms`",
        f"- **Seed mô hình:** `{cfg['seed']}` · **Bootstrap CI:** `{cfg['boot_n']}` lần (`seed={cfg['boot_seed']}`) · **Commit:** `{cfg['git_commit'][:10]}`\n",
        "## Tổng hợp theo (biến thể, họ mô hình)\n",
        "| Biến thể | Số cột | Họ mô hình | Cost-sens | Mean Net (gộp) | Mean Net (trong-đồ-thị) | Hiệu (gộp − trong) | Số đồ thị Net>1 (gộp) |",
        "|---|---:|---|---|---:|---:|---:|---:|",
    ]
    for s in result["summaries"]:
        lines.append(
            f"| {s['variant']} | {s['n_features']} | {s['family']} | "
            f"{'có' if s['cost_sensitive'] else 'không'} | "
            f"{s['mean_pooled_net']:.3f} | {s['mean_within_net']:.3f} | "
            f"{s['mean_diff_net']:+.3f} | {s['n_pooled_gt_1']}/{s['n_graphs']} |"
        )

    lines.extend(
        [
            "\n## Chi tiết theo từng đồ thị đích\n",
            "| Biến thể | Họ | Cost-sens | Đồ thị đích | B_dev | Coverage | Net gộp | CI 95% (gộp) | Net trong-đồ-thị | Hiệu | Oracle |",
            "|---|---|---|---|---|---:|---:|---|---:|---:|---:|",
        ]
    )
    for r in result["rows"]:
        pg = r["pooled_gated"]
        wg = r["within_gated"]
        lines.append(
            f"| {r['variant']} | {r['family']} | {'có' if r['cost_sensitive'] else 'không'} | "
            f"{r['target']} | {r['baseline_dev']} | {pg['coverage_pct']:.0f}% | "
            f"{pg['net_speedup']:.3f} | [{pg['ci'][0]:.3f}; {pg['ci'][1]:.3f}] | "
            f"{wg['net_speedup']:.3f} | {r['diff_net_gated']:+.3f} | {pg['oracle']:.3f} |"
        )

    if extra_sections:
        lines.extend(extra_sections)
    return "\n".join(lines) + "\n"


def format_transfer_markdown(result: dict) -> str:
    cfg = result["config"]
    s = result["summary"]
    n_cols = [str(n) for n in cfg["fplus_ns"] if str(n) in s["mean_F_plus"]]
    header_fp = " | ".join(f"F+({n})" for n in n_cols)
    align_fp = " | ".join("---:" for _ in n_cols)

    lines = [
        f"# Kết quả chuyển giao LOGO (`Z0 / F100 / F+`) — `{cfg['variant']}` + `{cfg['family']}`\n",
        f"- **Đồ thị:** `{', '.join(cfg['graphs'])}` · **Tập chấm:** `{cfg['split']}` · **Cost-sensitive:** `{cfg['cost_sensitive']}`",
        f"- **Pilot seed:** `{cfg['pilot_seed']}` · **Model seed:** `{cfg['seed']}` · **Commit:** `{cfg['git_commit'][:10]}`\n",
        f"| Đồ thị đích | B_dev | Z0 (B_hat) | F100 (B_hat) | {header_fp} | Trong-đồ-thị |",
        f"|---|---|---|---| {align_fp} |---:|",
    ]
    for r in result["rows"]:
        fp_cells = " | ".join(
            f"{r['F_plus'][n]['gated']['net_speedup']:.3f}" if n in r["F_plus"] else "—"
            for n in n_cols
        )
        lines.append(
            f"| {r['target']} | {r['baseline_dev']} | "
            f"{r['Z0']['gated']['net_speedup']:.3f} (`{r['Z0']['baseline_hat']}`) | "
            f"{r['F100']['gated']['net_speedup']:.3f} (`{r['F100']['baseline_hat']}`) | "
            f"{fp_cells} | {r['within_full_gated']['net_speedup']:.3f} |"
        )

    fp_mean = " | ".join(f"{s['mean_F_plus'][n]:.3f}" for n in n_cols)
    lines.append(
        f"| **Trung bình** | — | **{s['mean_Z0']:.3f}** | **{s['mean_F100']:.3f}** | "
        f"{fp_mean} | **{s['mean_within']:.3f}** |"
    )
    return "\n".join(lines) + "\n"


def _write_json_and_md(out_json: Path, payload: dict, md_text: str) -> None:
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    out_md = out_json.with_suffix(".md")
    out_md.write_text(md_text, encoding="utf-8")
    print(f"Wrote {out_json} and {out_md}")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Pooled cross-graph training and LOGO evaluation.")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_logo = sub.add_parser("logo", help="Run Leave-One-Graph-Out grid evaluation.")
    p_logo.add_argument("--graphs", required=True, help="'all', 'old', or comma-separated slugs.")
    p_logo.add_argument("--variants", default="V0,V1,V1a,V2", help="Comma-separated variants.")
    p_logo.add_argument("--families", default="logreg,mlp,histgb,rf", help="Comma-separated model families.")
    p_logo.add_argument("--cost-sensitive", action="store_true", help="Enable margin sample_weight.")
    p_logo.add_argument(
        "--also-cost-sensitive",
        action="store_true",
        help="Run both standard and cost-sensitive in one combined report.",
    )
    p_logo.add_argument("--split", default="dev", choices=SPLITS)
    p_logo.add_argument("--gate-km", type=float, default=DEFAULT_GATE_KM)
    p_logo.add_argument("--c-ms", type=float, default=DEFAULT_COST_MS)
    p_logo.add_argument("--rows-per-graph", type=int, default=DEFAULT_ROWS_PER_GRAPH)
    p_logo.add_argument("--folds", type=int, default=5)
    p_logo.add_argument("--seed", type=int, default=DEFAULT_MODEL_SEED)
    p_logo.add_argument(
        "--with-transfer",
        default=None,
        help="Optional '<variant>:<family>' (e.g. 'V1a:mlp') to append Z0/F100/F+ section.",
    )
    p_logo.add_argument("--out", required=True, help="Output JSON path (also writes .md).")

    p_tr = sub.add_parser("transfer", help="Run Z0 / F100 / F+ transfer evaluation.")
    p_tr.add_argument("--graphs", required=True, help="'all', 'old', or comma-separated slugs.")
    p_tr.add_argument("--variant", required=True, choices=VARIANTS)
    p_tr.add_argument("--family", default="mlp", choices=FAMILIES)
    p_tr.add_argument("--cost-sensitive", action="store_true")
    p_tr.add_argument("--split", default="dev", choices=SPLITS)
    p_tr.add_argument("--fplus-n", default="100,300,1000,2000")
    p_tr.add_argument("--pilot-seed", type=int, default=DEFAULT_PILOT_SEED)
    p_tr.add_argument("--gate-km", type=float, default=DEFAULT_GATE_KM)
    p_tr.add_argument("--c-ms", type=float, default=DEFAULT_COST_MS)
    p_tr.add_argument("--seed", type=int, default=DEFAULT_MODEL_SEED)
    p_tr.add_argument("--out", required=True, help="Output JSON path (also writes .md).")

    p_v1 = sub.add_parser("verify-v1", help="Verify hold1 reproduction of frozen v1 results.")
    p_v1.add_argument("--tol", type=float, default=0.002)
    p_v1.add_argument("--out", default=None, help="Optional JSON output path.")

    return p.parse_args()


def main() -> None:
    args = parse_args()

    if args.cmd == "verify-v1":
        rep = verify_v1_hold1(tol=args.tol)
        for r in rep["rows"]:
            status = "PASS" if r["within_tol"] else "FAIL"
            print(
                f"[{status}] {r['slug']:12s} base={r['baseline_dev']:8s} "
                f"v1={r['expected_v1_net']:.4f} got={r['reproduced_net']:.4f} "
                f"diff={r['abs_diff']:.5f}"
            )
        if args.out:
            out_p = Path(args.out)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(rep, indent=2, ensure_ascii=False), encoding="utf-8")
        if not rep["all_passed"]:
            raise SystemExit(1)
        return

    if args.cmd == "transfer":
        graphs = parse_graphs_arg(args.graphs)
        ns = [int(x.strip()) for x in args.fplus_n.split(",") if x.strip()]
        res = transfer_logo(
            graphs=graphs,
            variant=args.variant,
            family=args.family,
            cost_sensitive=args.cost_sensitive,
            split=args.split,
            fplus_ns=ns,
            pilot_seed=args.pilot_seed,
            gate_km=args.gate_km,
            c_ms=args.c_ms,
            seed=args.seed,
        )
        _write_json_and_md(Path(args.out), res, format_transfer_markdown(res))
        return

    if args.cmd == "logo":
        graphs = parse_graphs_arg(args.graphs)
        variants = [v.strip() for v in args.variants.split(",") if v.strip()]
        families = [f.strip() for f in args.families.split(",") if f.strip()]

        res = logo(
            graphs=graphs,
            variants=variants,
            families=families,
            cost_sensitive=args.cost_sensitive,
            split=args.split,
            gate_km=args.gate_km,
            c_ms=args.c_ms,
            rows_per_graph=args.rows_per_graph,
            folds=args.folds,
            seed=args.seed,
        )

        extra_md: list[str] = []
        if args.also_cost_sensitive and not args.cost_sensitive:
            res_cs = logo(
                graphs=graphs,
                variants=variants,
                families=families,
                cost_sensitive=True,
                split=args.split,
                gate_km=args.gate_km,
                c_ms=args.c_ms,
                rows_per_graph=args.rows_per_graph,
                folds=args.folds,
                seed=args.seed,
            )
            res["summaries"].extend(res_cs["summaries"])
            res["rows"].extend(res_cs["rows"])
            res["config"]["also_cost_sensitive"] = True

        if args.with_transfer:
            tr_var, tr_fam = [x.strip() for x in args.with_transfer.split(":", 1)]
            tr_res = transfer_logo(
                graphs=graphs,
                variant=tr_var,
                family=tr_fam,
                cost_sensitive=args.cost_sensitive,
                split=args.split,
                gate_km=args.gate_km,
                c_ms=args.c_ms,
                rows_per_graph=args.rows_per_graph,
                folds=args.folds,
                seed=args.seed,
            )
            res["transfer"] = tr_res
            extra_md.append("\n" + format_transfer_markdown(tr_res).replace("# ", "## ", 1))

        _write_json_and_md(Path(args.out), res, format_logo_markdown(res, extra_md))


if __name__ == "__main__":
    main()
