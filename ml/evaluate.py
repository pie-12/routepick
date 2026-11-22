"""Cross-city / held-out evaluation for a trained RoutePick selector.

Usage:
    python ml/evaluate.py --model ml/models/da_nang \
        --features data/processed/ha_noi_features.csv \
        --out docs/results/cross_city_danang_to_hanoi.json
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
from policy import ALGOS, bootstrap_ci, fixed_baselines, policy_metrics  # noqa: E402


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True, help="model directory (contains model.joblib + features.json)")
    p.add_argument("--features", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--label", default=None, help="optional name for this evaluation split")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    model_dir = Path(args.model)
    model = joblib.load(model_dir / "model.joblib")
    feats = json.loads((model_dir / "features.json").read_text(encoding="utf-8"))

    df = pd.read_csv(args.features)
    missing = [f for f in feats if f not in df.columns]
    if missing:
        sys.exit(f"feature file is missing columns: {missing}")
    X = df[feats].astype(float).fillna(0.0)
    y = df["label"].astype(str).to_numpy()
    runtime = df[[f"t_{a}" for a in ALGOS]].copy()
    runtime.columns = list(ALGOS)

    pred = np.asarray(model.predict(X), dtype=str)
    metrics = policy_metrics(y, pred, runtime)

    # Bootstrap CI for the headline speedup and regret.
    chosen = runtime.to_numpy()[np.arange(len(y)), [list(ALGOS).index(p) for p in pred]]
    best = runtime.to_numpy().min(axis=1)
    best_fixed = runtime[metrics["best_fixed"]].to_numpy()
    speed = best_fixed / chosen
    regret = (chosen - best) / np.maximum(best, 1e-9)
    lo, hi = bootstrap_ci(speed)
    metrics["speedup_ci95"] = [lo, hi]
    rlo, rhi = bootstrap_ci(regret)
    metrics["regret_ci95"] = [rlo, rhi]

    per_bucket = {}
    if "bucket" in df.columns:
        for b, sub in df.groupby("bucket"):
            m = policy_metrics(sub["label"].astype(str), pred[sub.index.to_numpy()], runtime.loc[sub.index])
            per_bucket[b] = {k: m[k] for k in ("accuracy", "mean_speedup_vs_best_fixed", "mean_regret")}
    metrics["per_bucket"] = per_bucket
    metrics["baselines"] = fixed_baselines(runtime)
    metrics["model_dir"] = str(model_dir)
    metrics["features_file"] = args.features
    metrics["label"] = args.label or Path(args.features).stem
    metrics["true_mix"] = {a: int(np.sum(y == a)) for a in ALGOS}
    metrics["confusion"] = pd.crosstab(pd.Series(y, name="true"), pd.Series(pred, name="pred")).to_dict()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"split: {metrics['label']}  n={len(df)}")
    print(f"  accuracy        {metrics['accuracy']:.4f}")
    print(f"  macro F1        {metrics['macro_f1']:.4f}")
    print(f"  speedup vs {metrics['best_fixed']:8s} {metrics['mean_speedup_vs_best_fixed']:.4f} "
          f"[{lo:.4f}, {hi:.4f}]")
    print(f"  mean regret     {metrics['mean_regret_pct']:.2f}%")
    print(f"  win rate        {metrics['win_rate_vs_best_fixed']:.2%}")
    print(f"  predicted mix   {metrics['predicted_mix']}")
    if per_bucket:
        print("  per bucket      " + ", ".join(f"{b}: acc={v['accuracy']:.3f} sp={v['mean_speedup_vs_best_fixed']:.3f}"
                                                for b, v in per_bucket.items()))
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
