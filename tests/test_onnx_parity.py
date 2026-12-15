"""Tests prediction parity between scikit-learn joblib and exported ONNX model."""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import onnxruntime as ort
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
MODEL_DIR = ROOT / "ml" / "models" / "da_nang"
FEAT_CSV = ROOT / "data" / "processed" / "da_nang_features_3k.csv"


def test_onnx_sklearn_parity() -> None:
    required = [
        MODEL_DIR / "model.joblib",
        MODEL_DIR / "model.onnx",
        MODEL_DIR / "classes.json",
        MODEL_DIR / "features.json",
        FEAT_CSV,
    ]
    missing = [str(p.relative_to(ROOT)) for p in required if not p.exists()]
    if missing:
        pytest.skip(f"Missing model or feature artifacts: {', '.join(missing)}")

    classes = json.loads((MODEL_DIR / "classes.json").read_text(encoding="utf-8"))
    feats = json.loads((MODEL_DIR / "features.json").read_text(encoding="utf-8"))

    df = pd.read_csv(FEAT_CSV).head(200)
    x = df[feats].astype(float).fillna(0.0).to_numpy(dtype=np.float32)

    sk_model = joblib.load(MODEL_DIR / "model.joblib")
    sk_pred = sk_model.predict(df[feats].astype(float).fillna(0.0)).astype(str)

    sess = ort.InferenceSession(str(MODEL_DIR / "model.onnx"), providers=["CPUExecutionProvider"])
    input_name = sess.get_inputs()[0].name
    raw_out = sess.run(None, {input_name: x})[0]

    # skl2onnx may output string labels directly or integer class indices.
    if np.issubdtype(np.asarray(raw_out).dtype, np.integer):
        onnx_pred = np.array([classes[int(i)] for i in raw_out], dtype=str)
    else:
        onnx_pred = np.asarray(raw_out, dtype=str)

    assert np.array_equal(sk_pred, onnx_pred), "ONNX predictions differ from scikit-learn"
