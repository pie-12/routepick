"""Shared policy metrics for RoutePick.

A selector is judged by what it costs, not only by how often it is right:
choosing the second-fastest algorithm is usually harmless, choosing Dijkstra on
a query where A* is 3x faster is not. These helpers take the per-query runtimes
and turn predictions into speedup / regret / win-rate numbers.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score

ALGOS = ("dijkstra", "astar", "bidir")


def policy_metrics(y_true, y_pred, runtime: pd.DataFrame) -> dict:
    y_true = np.asarray(y_true, dtype=str)
    y_pred = np.asarray(y_pred, dtype=str)
    idx = {a: i for i, a in enumerate(runtime.columns)}
    pred_idx = np.array([idx[a] for a in y_pred])
    mat = runtime.to_numpy(dtype=float)
    chosen = mat[np.arange(len(y_true)), pred_idx]
    best = mat.min(axis=1)
    best_fixed_idx = int(np.argmin(mat.mean(axis=0)))
    best_fixed = mat[:, best_fixed_idx]

    out = {
        "n": int(len(y_true)),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", labels=list(ALGOS), zero_division=0)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
        "best_fixed": runtime.columns[best_fixed_idx],
        "mean_speedup_vs_best_fixed": float(np.mean(best_fixed / chosen)),
        "mean_regret": float(np.mean((chosen - best) / np.maximum(best, 1e-9))),
        "mean_regret_pct": float(100.0 * np.mean((chosen - best) / np.maximum(best, 1e-9))),
        "win_rate_vs_best_fixed": float(np.mean(chosen < best_fixed)),
        "worst_slowdown_vs_best_fixed": float(np.max(chosen / best_fixed)),
        "oracle_speedup_vs_best_fixed": float(np.mean(best_fixed / best)),
        "predicted_mix": {a: int(np.sum(y_pred == a)) for a in runtime.columns},
    }
    for a in runtime.columns:
        out[f"mean_speedup_vs_{a}"] = float(np.mean(mat[:, idx[a]] / chosen))
    return out


def fixed_baselines(runtime: pd.DataFrame) -> dict:
    mat = runtime.to_numpy(dtype=float)
    best = mat.min(axis=1)
    best_fixed_idx = int(np.argmin(mat.mean(axis=0)))
    out = {}
    for i, a in enumerate(runtime.columns):
        chosen = mat[:, i]
        out[f"always_{a}"] = {
            "mean_speedup_vs_best_fixed": float(np.mean(mat[:, best_fixed_idx] / chosen)),
            "mean_regret": float(np.mean((chosen - best) / np.maximum(best, 1e-9))),
        }
    return out


def bootstrap_ci(values: np.ndarray, n_boot: int = 2000, seed: int = 42, alpha: float = 0.05):
    """Percentile bootstrap CI for the mean of `values`."""
    rng = np.random.default_rng(seed)
    values = np.asarray(values, dtype=float)
    if len(values) == 0:
        return (float("nan"), float("nan"))
    idx = rng.integers(0, len(values), size=(n_boot, len(values)))
    means = values[idx].mean(axis=1)
    return (float(np.quantile(means, alpha / 2)), float(np.quantile(means, 1 - alpha / 2)))
