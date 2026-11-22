"""Compare selection policies on the metrics a systems reviewer expects.

Why this exists: the first evaluation report chose "best fixed" by total runtime
but reported speedup as the arithmetic mean of per-query ratios. Those two
conventions disagree (A* wins the median, Bidirectional wins the sum, and the
ratio mean explodes on sub-millisecond queries), and neither included the cost of
running the selector. This script reports, for every policy:

  total_ms            sum of per-query latency over the query set
  speedup_total       baseline_total / policy_total   (+ paired bootstrap CI)
  geomean_speedup     exp(mean(log(base_i / policy_i)))
  mean_ratio_speedup  the old number, kept for continuity
  median_ms / p95_ms  interactive latency
  net variants        add feature extraction + inference cost per query
  wins/ties/losses    per-query comparison with the baseline

Usage:
    python ml/policy_report.py --features data/processed/da_nang_features.csv \
        --preds ml/models/da_nang/oof_preds.csv --overhead-us 43 \
        --out docs/results/policy_da_nang.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

ALGOS = ("dijkstra", "astar", "bidir")

# Rough per-model inference cost (µs), measured separately with ONNX Runtime.
MODEL_OVERHEAD_US = {
    "logreg": 8.0,
    "rf": 40.0,
    "histgb": 22.0,
    "mlp": 15.0,
    "reg_histgb": 65.0,
    "rule_euclidean": 0.0,
}


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--features", required=True)
    p.add_argument("--preds", required=True, help="CSV: query_id + one prediction column per model")
    p.add_argument("--overhead-us", type=float, default=43.0,
                   help="fallback inference cost when a model is not in MODEL_OVERHEAD_US")
    p.add_argument("--hybrid-km", type=float, default=0.8,
                   help="below this Euclidean distance use Dijkstra without calling the model")
    p.add_argument("--boot", type=int, default=2000)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", required=True)
    return p.parse_args()


def paired_bootstrap_ci(num: np.ndarray, den: np.ndarray, n_boot: int, seed: int):
    """CI for sum(num)/sum(den) by resampling queries."""
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(num), size=(n_boot, len(num)))
    ratios = num[idx].sum(axis=1) / den[idx].sum(axis=1)
    return float(np.quantile(ratios, 0.025)), float(np.quantile(ratios, 0.975))


def evaluate(name: str, chosen_ms: np.ndarray, overhead_ms: np.ndarray, base_ms: np.ndarray,
             astar_ms: np.ndarray, boot: int, seed: int) -> dict:
    net = chosen_ms + overhead_ms
    return {
        "policy": name,
        "total_ms": float(net.sum()),
        "speedup_total": float(base_ms.sum() / net.sum()),
        "speedup_total_ci95": list(paired_bootstrap_ci(base_ms, net, boot, seed)),
        "speedup_vs_astar_total": float(astar_ms.sum() / net.sum()),
        "geomean_speedup": float(np.exp(np.mean(np.log(base_ms / net)))),
        "mean_ratio_speedup": float(np.mean(base_ms / net)),
        "median_ms": float(np.median(net)),
        "p95_ms": float(np.quantile(net, 0.95)),
        "median_improvement_pct": float(100.0 * (np.median(base_ms) - np.median(net)) / np.median(base_ms)),
        "wins": int(np.sum(net < base_ms - 1e-9)),
        "ties": int(np.sum(np.abs(net - base_ms) <= 1e-9)),
        "losses": int(np.sum(net > base_ms + 1e-9)),
        "mean_delta_ms": float(np.mean(net - base_ms)),
        "p95_delta_ms": float(np.quantile(net - base_ms, 0.95)),
        "mean_overhead_ms": float(np.mean(overhead_ms)),
    }


def main() -> None:
    args = parse_args()
    df = pd.read_csv(args.features)
    preds = pd.read_csv(args.preds)
    df = df.merge(preds, on="query_id", how="left", suffixes=("", "_pred"))
    if df.isna().any().any():
        raise SystemExit("preds file does not cover all query ids")

    t = {a: df[f"t_{a}"].to_numpy(dtype=float) for a in ALGOS}
    euclid_km = df["euclidean_m"].to_numpy() / 1000.0
    n = len(df)
    zeros = np.zeros(n)

    totals = {a: float(t[a].sum()) for a in ALGOS}
    best_fixed = min(totals, key=totals.get)
    fastest_median = min(ALGOS, key=lambda a: float(np.median(t[a])))
    base = t[best_fixed]

    rows = []
    for a in ALGOS:
        rows.append(evaluate(f"always_{a}", t[a], zeros, base, t["astar"], args.boot, args.seed))
    best = np.minimum.reduce([t[a] for a in ALGOS])
    rows.append(evaluate("oracle", best, zeros, base, t["astar"], args.boot, args.seed))

    model_cols = [c for c in preds.columns if c not in ("query_id", "label")]
    for col in model_cols:
        pred = df[col].astype(str).to_numpy()
        overhead = MODEL_OVERHEAD_US.get(col, args.overhead_us) / 1000.0
        chosen = np.array([t[p][i] for i, p in enumerate(pred)])
        rows.append(evaluate(col, chosen, np.full(n, overhead), base, t["astar"], args.boot, args.seed))

        hybrid_pred = np.where(euclid_km < args.hybrid_km, "dijkstra", pred)
        hybrid_chosen = np.array([t[p][i] for i, p in enumerate(hybrid_pred)])
        hybrid_overhead = np.where(euclid_km < args.hybrid_km, 0.0, overhead)
        rows.append(evaluate(f"{col}+hybrid", hybrid_chosen, hybrid_overhead, base, t["astar"],
                             args.boot, args.seed))

    out = {
        "n": int(n),
        "best_fixed_by_total_time": best_fixed,
        "fastest_by_median": fastest_median,
        "totals_ms": totals,
        "hybrid_km": args.hybrid_km,
        "model_overhead_us": MODEL_OVERHEAD_US,
        "policies": rows,
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"n={n}  best fixed by total time: {best_fixed}  |  fastest by median: {fastest_median}")
    print(f"total ms: " + ", ".join(f"{a}={totals[a]:.0f}" for a in ALGOS))
    print()
    print(f"{'policy':22s} {'total ms':>9s} {'spd_total':>9s} {'CI95':>16s} {'geo':>6s} {'med ms':>7s} {'p95 ms':>7s} {'W/T/L':>12s}")
    for r in sorted(rows, key=lambda r: -r["speedup_total"]):
        lo, hi = r["speedup_total_ci95"]
        print(f"{r['policy']:22s} {r['total_ms']:9.1f} {r['speedup_total']:9.3f} "
              f"[{lo:6.3f},{hi:6.3f}] {r['geomean_speedup']:6.3f} {r['median_ms']:7.3f} {r['p95_ms']:7.3f} "
              f"{r['wins']:4d}/{r['ties']:3d}/{r['losses']:4d}")
    print(f"\nWrote {args.out}")


if __name__ == "__main__":
    main()
