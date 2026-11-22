"""Train and export the deployed selector for the web demo.

The demo must serve exactly the frozen pipeline: MLP 64-32 + ONNX, gated at
10 km (below the gate the API runs the best fixed algorithm and never calls the
model), with the decision cost measured at 51 us.

Usage:
    python scripts/deploy_models.py
"""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "ml" / "models"
DATA = ROOT / "data" / "processed"

CITIES = [
    ("da_nang", "da_nang_features_3k.csv"),
    ("ha_noi", "ha_noi_features_3k.csv"),
]

ALGOS = ("dijkstra", "astar", "bidir")
GATE_KM = 10.0
OVERHEAD_US = 51.0


def feature_columns(df: pd.DataFrame) -> list[str]:
    skip = {"query_id", "source", "target", "bucket", "label", "best_ms", "second_ms", "margin",
            "path_length_m", "detour_ratio"}
    return [c for c in df.columns
            if c not in skip and not c.startswith(("t_", "nodes_")) and pd.api.types.is_numeric_dtype(df[c])]


def main() -> None:
    for city, features_file in CITIES:
        df = pd.read_csv(DATA / features_file)
        feats = feature_columns(df)
        X = df[feats].astype(float).fillna(0.0)
        y = df["label"].astype(str)

        model = Pipeline([("s", StandardScaler()),
                          ("m", MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=1500,
                                              early_stopping=True, random_state=42))])
        model.fit(X, y)

        out = MODELS / city
        out.mkdir(parents=True, exist_ok=True)
        joblib.dump(model, out / "model.joblib")
        (out / "features.json").write_text(json.dumps(feats, indent=2), encoding="utf-8")
        (out / "classes.json").write_text(json.dumps(list(model.classes_)), encoding="utf-8")

        onnx_path = out / "model.onnx"
        try:
            from skl2onnx import convert_sklearn
            from skl2onnx.common.data_types import FloatTensorType

            onx = convert_sklearn(model, initial_types=[("input", FloatTensorType([None, len(feats)]))],
                                  options={id(model): {"zipmap": False}})
            onnx_path.write_bytes(onx.SerializeToString())
            print(f"{city}: MLP trained, ONNX exported ({len(feats)} features)")
        except Exception as exc:
            print(f"{city}: MLP trained, ONNX export failed ({type(exc).__name__}) - API will use joblib")

        totals = {a: float(df[f"t_{a}"].sum()) for a in ALGOS}
        best_fixed = min(totals, key=totals.get)
        (out / "deploy.json").write_text(
            json.dumps({
                "city": city,
                "model": "mlp",
                "gate_km": GATE_KM,
                "overhead_us": OVERHEAD_US,
                "best_fixed": best_fixed,
                "gate_reason": "below the gate the best fixed algorithm runs and the model is not called",
            }, indent=2),
            encoding="utf-8",
        )
        print(f"  gate {GATE_KM} km, best fixed = {best_fixed}, overhead {OVERHEAD_US} us")


if __name__ == "__main__":
    main()
