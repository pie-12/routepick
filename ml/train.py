"""Train a per-query algorithm selector.

Usage:
    python ml/train.py --features data/processed/da_nang_features.csv \
      --out-dir ml/models
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


ID_COLS = {"query_id", "source", "target", "label", "bucket", "best_ms"}
RUNTIME_PREFIX = "t_"


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--features", required=True)
    p.add_argument("--out-dir", default="ml/models")
    p.add_argument("--test-size", type=float, default=0.2)
    p.add_argument("--seed", type=int, default=42)
    return p.parse_args()


def feature_columns(df: pd.DataFrame) -> list[str]:
    cols = []
    for c in df.columns:
        if c in ID_COLS or c.startswith(RUNTIME_PREFIX):
            continue
        if pd.api.types.is_numeric_dtype(df[c]):
            cols.append(c)
    return cols


def main() -> None:
    args = parse_args()
    df = pd.read_csv(args.features)
    if "label" not in df.columns:
        raise SystemExit("Missing label column. Run pipeline/extract_features.py first.")

    feats = feature_columns(df)
    if not feats:
        raise SystemExit("No numeric feature columns found.")

    X = df[feats].fillna(0.0)
    y = df["label"].astype(str)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=args.test_size, random_state=args.seed, stratify=y
    )

    models = {
        "logreg": Pipeline([
            ("scale", StandardScaler()),
            ("model", LogisticRegression(max_iter=2000, class_weight="balanced")),
        ]),
        "rf": RandomForestClassifier(
            n_estimators=300, random_state=args.seed, class_weight="balanced", n_jobs=-1
        ),
        "histgb": HistGradientBoostingClassifier(random_state=args.seed),
        "mlp": Pipeline([
            ("scale", StandardScaler()),
            ("model", MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=1000, random_state=args.seed)),
        ]),
    }

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    results = {}
    best_name, best_model, best_f1 = None, None, -1.0

    for name, model in models.items():
        print(f"[train] {name}")
        model.fit(X_train, y_train)
        pred = model.predict(X_test)
        acc = accuracy_score(y_test, pred)
        f1 = f1_score(y_test, pred, average="macro")
        results[name] = {
            "accuracy": float(acc),
            "macro_f1": float(f1),
            "report": classification_report(y_test, pred, output_dict=True, zero_division=0),
        }
        print(f"        acc={acc:.4f} macro_f1={f1:.4f}")
        if f1 > best_f1:
            best_name, best_model, best_f1 = name, model, f1

    joblib.dump(best_model, out_dir / "model.joblib")
    (out_dir / "features.json").write_text(json.dumps(feats, indent=2), encoding="utf-8")
    (out_dir / "metrics.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    (out_dir / "best_model.txt").write_text(best_name, encoding="utf-8")
    print(f"Best: {best_name} (macro_f1={best_f1:.4f}) -> {out_dir}")


if __name__ == "__main__":
    main()
