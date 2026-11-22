"""Train and cross-validate the RoutePick per-query algorithm selector.

The label is the algorithm with the lowest median measured runtime for a query.
All four candidate models are evaluated with 5-fold stratified CV; policy
metrics (speedup, regret, win rate) are computed from out-of-fold predictions
so they are comparable to the fixed baselines.

Usage:
    python ml/train.py --features data/processed/da_nang_features.csv \
        --out-dir ml/models/da_nang
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import StratifiedKFold
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent))
from policy import ALGOS, fixed_baselines, policy_metrics  # noqa: E402

# Columns that must never be model inputs: identifiers, labels, and anything
# derived from the timed runs (that would leak the answer).
NON_FEATURE = {
    "query_id", "source", "target", "bucket", "label", "best_ms", "second_ms", "margin",
    "path_length_m", "detour_ratio", "oracle_speedup",
}


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--features", required=True)
    p.add_argument("--out-dir", default="ml/models")
    p.add_argument("--folds", type=int, default=5)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--skip-mlp", action="store_true", help="MLP is the slowest model, skip on tight schedules")
    return p.parse_args()


def feature_columns(df: pd.DataFrame) -> list[str]:
    cols = []
    for c in df.columns:
        if c in NON_FEATURE or c.startswith("t_") or c.startswith("nodes_"):
            continue
        if pd.api.types.is_numeric_dtype(df[c]):
            cols.append(c)
    return cols


class RuntimeRegressor:
    """Cost-sensitive alternative: predict log runtime per algorithm, pick argmin.

    Classification optimises "which algorithm is fastest", but what we actually
    pay is the chosen runtime. A small regressor per algorithm optimises that
    cost directly and is often better when the second-best choice is nearly free.
    """

    def __init__(self, seed: int):
        self.seed = seed
        self.models = {
            a: HistGradientBoostingRegressor(
                max_iter=300, learning_rate=0.06, max_leaf_nodes=31, min_samples_leaf=10, random_state=seed
            )
            for a in ALGOS
        }

    def fit(self, X, runtime: pd.DataFrame):
        for a, m in self.models.items():
            m.fit(X, np.log1p(runtime[a].to_numpy(dtype=float)))
        return self

    def predict(self, X):
        # Predictions are on the log1p scale; argmin is unchanged by the inverse.
        preds = np.stack([m.predict(X) for m in self.models.values()], axis=1)
        return np.array(ALGOS)[preds.argmin(axis=1)]


def make_models(seed: int, skip_mlp: bool) -> dict:
    models = {
        "logreg": Pipeline(
            [
                ("scale", StandardScaler()),
                ("model", LogisticRegression(max_iter=5000, class_weight="balanced", C=1.0, random_state=seed)),
            ]
        ),
        "rf": RandomForestClassifier(
            n_estimators=400, min_samples_leaf=3, class_weight="balanced", n_jobs=-1, random_state=seed
        ),
        "histgb": HistGradientBoostingClassifier(
            max_iter=300, learning_rate=0.08, max_leaf_nodes=31, l2_regularization=1e-3, random_state=seed
        ),
    }
    if not skip_mlp:
        models["mlp"] = Pipeline(
            [
                ("scale", StandardScaler()),
                ("model", MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=1500, early_stopping=True,
                                        random_state=seed)),
            ]
        )
    models["reg_histgb"] = RuntimeRegressor(seed)
    return models


def rule_baseline(runtime: pd.DataFrame, euclidean: np.ndarray, train_idx: np.ndarray, n_grid: int = 60) -> float:
    """Tune one Euclidean-distance threshold: far -> A*, near -> bidirectional."""
    best_t, best_cost = np.inf, np.inf
    candidates = np.quantile(euclidean[train_idx], np.linspace(0.05, 0.95, n_grid))
    for t in candidates:
        pred = np.where(euclidean > t, "astar", "bidir")
        cost = np.mean([runtime.iloc[i][pred[i]] for i in train_idx])
        if cost < best_cost:
            best_cost, best_t = cost, t
    return float(best_t)


def main() -> None:
    args = parse_args()
    df = pd.read_csv(args.features)
    if "label" not in df.columns:
        raise SystemExit("Missing label column; run pipeline/extract_features.py first.")

    feats = feature_columns(df)
    if not feats:
        raise SystemExit("No numeric feature columns found.")
    runtime = df[[f"t_{a}" for a in ALGOS]].copy()
    runtime.columns = list(ALGOS)
    X = df[feats].astype(float).fillna(0.0)
    y = df["label"].astype(str).to_numpy()

    print(f"rows={len(df):,} features={len(feats)} label mix={pd.Series(y).value_counts().to_dict()}")
    print("features:", ", ".join(feats))

    skf = StratifiedKFold(n_splits=args.folds, shuffle=True, random_state=args.seed)
    models = make_models(args.seed, args.skip_mlp)
    results: dict[str, dict] = {}
    oof_preds: dict[str, np.ndarray] = {}

    for name, model in models.items():
        t0 = time.time()
        oof = np.empty(len(y), dtype=object)
        fold_rows = []
        for fold, (tr, te) in enumerate(skf.split(X, y)):
            if isinstance(model, RuntimeRegressor):
                model.fit(X.iloc[tr], runtime.iloc[tr])
            else:
                model.fit(X.iloc[tr], y[tr])
            pred = model.predict(X.iloc[te])
            oof[te] = pred
            fold_rows.append(
                {
                    "fold": fold,
                    "accuracy": float(accuracy_score(y[te], pred)),
                    "macro_f1": float(f1_score(y[te], pred, average="macro", labels=list(ALGOS), zero_division=0)),
                }
            )
        oof_preds[name] = oof.astype(str)
        metrics = policy_metrics(y, oof.astype(str), runtime)
        metrics["fold_accuracy"] = [r["accuracy"] for r in fold_rows]
        metrics["fold_macro_f1"] = [r["macro_f1"] for r in fold_rows]
        metrics["seconds"] = round(time.time() - t0, 1)
        metrics["classification_report"] = classification_report(
            y, oof.astype(str), labels=list(ALGOS), output_dict=True, zero_division=0
        )
        results[name] = metrics
        print(
            f"[{name:7s}] acc={metrics['accuracy']:.4f} macroF1={metrics['macro_f1']:.4f} "
            f"speedup_vs_best_fixed={metrics['mean_speedup_vs_best_fixed']:.3f} "
            f"regret={metrics['mean_regret']:.3f} win={metrics['win_rate_vs_best_fixed']:.2%} "
            f"({metrics['seconds']}s)"
        )

    # Rule-based baseline is evaluated on out-of-fold predictions as well.
    rule_pred = np.empty(len(y), dtype=object)
    for tr, te in skf.split(X, y):
        thr = rule_baseline(runtime, df["euclidean_m"].to_numpy(), tr)
        rule_pred[te] = np.where(df["euclidean_m"].to_numpy()[te] > thr, "astar", "bidir")
    results["rule_euclidean"] = policy_metrics(y, rule_pred.astype(str), runtime)
    print(f"[rule   ] speedup_vs_best_fixed={results['rule_euclidean']['mean_speedup_vs_best_fixed']:.3f}")

    baselines = fixed_baselines(runtime)
    results["baselines"] = baselines

    # Best *servable* model by the metric that actually matters (mean speedup on
    # out-of-fold queries); macro F1 only breaks ties. The regressor portfolio
    # has no predict_proba, so it is reported but never deployed.
    best_name = max(
        (k for k in models if hasattr(models[k], "predict_proba")),
        key=lambda k: (results[k]["mean_speedup_vs_best_fixed"], results[k]["macro_f1"]),
    )
    best_model = make_models(args.seed, args.skip_mlp)[best_name]
    best_model.fit(X, y)
    print(f"best model: {best_name}")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_model, out_dir / "model.joblib")

    # Out-of-fold probabilities for the deployed model. Within-city selective
    # curves must use these (the fitted model saw all rows), otherwise coverage
    # and regret look better than they are.
    oof_proba = np.zeros((len(y), len(ALGOS)))
    for tr, te in skf.split(X, y):
        m = make_models(args.seed, args.skip_mlp)[best_name]
        m.fit(X.iloc[tr], y[tr])
        proba = m.predict_proba(X.iloc[te])
        for j, c in enumerate(m.classes_):
            oof_proba[te, list(ALGOS).index(c)] = proba[:, j]
    oof_df = pd.DataFrame(oof_proba, columns=list(ALGOS))
    oof_df.insert(0, "query_id", df["query_id"].to_numpy())
    oof_df["label"] = y
    oof_df.to_csv(out_dir / "oof_proba.csv", index=False)

    # Every model's out-of-fold predictions, for cost-aware policy comparison.
    preds_df = pd.DataFrame({"query_id": df["query_id"].to_numpy(), "label": y})
    for name, pred in oof_preds.items():
        preds_df[name] = pred
    preds_df.to_csv(out_dir / "oof_preds.csv", index=False)
    (out_dir / "features.json").write_text(json.dumps(feats, indent=2), encoding="utf-8")
    (out_dir / "metrics.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    (out_dir / "best_model.txt").write_text(best_name, encoding="utf-8")
    (out_dir / "train_config.json").write_text(
        json.dumps(
            {
                "features_file": args.features,
                "n_rows": int(len(df)),
                "folds": args.folds,
                "seed": args.seed,
                "label_mix": {k: int(v) for k, v in pd.Series(y).value_counts().items()},
                "trained_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    # Feature importance for the report (RF impurity + permutation on a holdout).
    importances = {}
    if best_name == "rf":
        importances = dict(zip(feats, best_model.feature_importances_.tolist()))
    elif hasattr(best_model, "named_steps") and "model" in best_model.named_steps:
        est = best_model.named_steps["model"]
        if hasattr(est, "coef_"):
            coef = np.abs(est.coef_).mean(axis=0)
            importances = dict(zip(feats, coef.tolist()))
    if not importances:
        n = len(df)
        idx = np.random.default_rng(args.seed).permutation(n)
        hold = idx[: max(50, n // 5)]
        perm = permutation_importance(
            best_model, X.iloc[hold], y[hold], n_repeats=8, random_state=args.seed, scoring="f1_macro"
        )
        importances = dict(zip(feats, perm.importances_mean.tolist()))
    (out_dir / "feature_importance.json").write_text(
        json.dumps(dict(sorted(importances.items(), key=lambda kv: -abs(kv[1]))), indent=2), encoding="utf-8"
    )
    print(f"Wrote model + metrics -> {out_dir}")


if __name__ == "__main__":
    main()
