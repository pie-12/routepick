"""Evaluate a trained selector on a feature CSV.

Usage:
    python ml/evaluate.py --model ml/models/model.joblib \
      --features data/processed/ha_noi_features.csv --out docs/figures/eval_ha_noi.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True)
    p.add_argument("--features", required=True)
    p.add_argument("--out", required=True)
    return p.parse_args()


def main() -> None:
    args = parse_args()
    model = joblib.load(args.model)
    df = pd.read_csv(args.features)
    feats = json.loads((Path(args.model).parent / "features.json").read_text(encoding="utf-8"))

    X = df[feats].fillna(0.0)
    y = df["label"].astype(str)
    pred = model.predict(X)

    out = {
        "n": int(len(df)),
        "accuracy": float(accuracy_score(y, pred)),
        "report": classification_report(y, pred, output_dict=True, zero_division=0),
        "confusion_matrix": confusion_matrix(y, pred).tolist(),
    }

    tcols = [c for c in df.columns if c.startswith("t_")]
    if tcols:
        runtime = df[tcols].to_numpy(dtype=float)
        chosen_idx = np.array([tcols.index(f"t_{p}") if f"t_{p}" in tcols else 0 for p in pred])
        chosen = runtime[np.arange(len(df)), chosen_idx]
        best = runtime.min(axis=1)
        dijkstra = df["t_dijkstra"].to_numpy(dtype=float) if "t_dijkstra" in df else best
        out["mean_speedup_vs_dijkstra"] = float(np.mean(dijkstra / chosen))
        out["mean_regret"] = float(np.mean((chosen - best) / np.maximum(best, 1e-9)))

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "report"}, indent=2))


if __name__ == "__main__":
    main()
