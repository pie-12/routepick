"""Selective prediction: abstain when the selector is not confident.

The policy: if max predicted probability >= tau, run the predicted algorithm;
otherwise fall back to Dijkstra (the safe, predictable choice). We sweep tau and
report the coverage / regret / worst-case trade-off instead of hiding it.

Usage:
    python ml/selective.py --model ml/models/da_nang \
        --features data/processed/da_nang_features.csv \
        --out docs/results/selective_da_nang.csv
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from policy import ALGOS  # noqa: E402


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True, help="model directory")
    p.add_argument("--features", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--fallback", default="dijkstra", choices=list(ALGOS))
    p.add_argument("--taus", default="0.40:0.995:0.01", help="start:stop:step")
    p.add_argument(
        "--proba-file",
        default=None,
        help="optional out-of-fold probabilities (query_id + one column per algorithm); "
        "use this for honest within-city curves",
    )
    return p.parse_args()


def main() -> None:
    args = parse_args()
    model_dir = Path(args.model)
    model = joblib.load(model_dir / "model.joblib")
    feats = json.loads((model_dir / "features.json").read_text(encoding="utf-8"))
    df = pd.read_csv(args.features)

    X = df[feats].astype(float).fillna(0.0)
    if args.proba_file:
        proba_df = pd.read_csv(args.proba_file)
        merged = df[["query_id"]].merge(proba_df, on="query_id", how="left")
        if merged[list(ALGOS)].isna().any().any():
            sys.exit("proba-file does not cover every query_id in the feature file")
        proba = merged[list(ALGOS)].to_numpy(dtype=float)
        classes = np.array(ALGOS)
    else:
        proba = model.predict_proba(X)
        classes = np.asarray(model.classes_)
    pred = classes[proba.argmax(axis=1)]
    conf = proba.max(axis=1)

    runtime = df[[f"t_{a}" for a in ALGOS]].to_numpy(dtype=float)
    t_pred = runtime[np.arange(len(df)), [list(ALGOS).index(p) for p in pred]]
    t_fallback = runtime[:, list(ALGOS).index(args.fallback)]
    best = runtime.min(axis=1)
    y = df["label"].astype(str).to_numpy()

    start, stop, step = (float(x) for x in args.taus.split(":"))
    rows = []
    for tau in np.arange(start, stop, step):
        decide = conf >= tau
        chosen = np.where(decide, t_pred, t_fallback)
        cov = float(decide.mean())
        extra_ms = chosen - t_fallback
        rows.append(
            {
                "tau": round(float(tau), 3),
                "coverage": cov,
                "selective_accuracy": float((pred[decide] == y[decide]).mean()) if decide.any() else 0.0,
                "speedup_vs_fallback_all": float(np.mean(t_fallback / chosen)),
                "speedup_vs_fallback_covered": (
                    float(np.mean(t_fallback[decide] / t_pred[decide])) if decide.any() else 1.0
                ),
                "mean_regret": float(np.mean((chosen - best) / np.maximum(best, 1e-9))),
                "mean_chosen_ms": float(np.mean(chosen)),
                "total_saved_s": float(np.sum(t_fallback - chosen) / 1000.0),
                "mean_extra_ms": float(np.mean(extra_ms)),
                "p95_extra_ms": float(np.quantile(extra_ms, 0.95)),
                "worst_extra_ms": float(np.max(extra_ms)),
                "worst_slowdown": float(np.max(chosen / t_fallback)),
                "p95_slowdown": float(np.quantile(chosen / t_fallback, 0.95)),
                "worst_decided_slowdown": (
                    float(np.max(t_pred[decide] / t_fallback[decide])) if decide.any() else 1.0
                ),
            }
        )
    out = pd.DataFrame(rows)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(out_path, index=False)

    # Pick two operating points worth quoting in the report.
    def pick(mask):
        sub = out[mask]
        if len(sub) == 0:
            return None
        return sub.iloc[int(sub["speedup_vs_fallback_all"].to_numpy().argmax())].to_dict()

    summary = {
        "model": str(model_dir),
        "features": args.features,
        "fallback": args.fallback,
        "argmax_speedup_vs_fallback": float(np.mean(t_fallback / t_pred)),
        "argmax_regret": float(np.mean((t_pred - best) / np.maximum(best, 1e-9))),
        "best_speedup_coverage_ge_0.8": pick(out["coverage"] >= 0.8),
        "best_speedup_p95_extra_le_0.2ms": pick(out["p95_extra_ms"] <= 0.2),
        "best_speedup_p95_slowdown_le_1.15": pick(out["p95_slowdown"] <= 1.15),
        "max_coverage": float(out["coverage"].max()),
    }
    out_path.with_suffix(".json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    print(out.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    print(json.dumps({k: v for k, v in summary.items() if not isinstance(v, dict)}, indent=2))
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
