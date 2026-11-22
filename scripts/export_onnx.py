"""Export the selector to ONNX and measure single-query inference latency.

sklearn's `predict_proba` has a large per-call overhead for a single row
(tree ensembles dispatch per tree), which matters when the search itself takes
about a millisecond. Exporting to ONNX and running with onnxruntime shows what
the same model costs in a serving path.

Usage:
    python scripts/export_onnx.py --city da_nang
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def latency_us(fn, n=500, warm=50) -> float:
    for _ in range(warm):
        fn()
    import time
    t0 = time.perf_counter()
    for _ in range(n):
        fn()
    return (time.perf_counter() - t0) / n * 1e6


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--city", default="da_nang")
    ap.add_argument("--n", type=int, default=500)
    args = ap.parse_args()

    model_dir = ROOT / "ml" / "models" / args.city
    model = joblib.load(model_dir / "model.joblib")
    feats = json.loads((model_dir / "features.json").read_text(encoding="utf-8"))
    df = pd.read_csv(ROOT / "data" / "processed" / f"{args.city}_features.csv")
    X = df[feats].astype(np.float32).fillna(0.0).to_numpy()
    row = X[[0]]

    try:
        from skl2onnx import convert_sklearn
        from skl2onnx.common.data_types import FloatTensorType
        import onnxruntime as ort
    except ImportError:
        sys.exit("install skl2onnx and onnxruntime")

    onnx_path = model_dir / "model.onnx"
    if not onnx_path.exists():
        onx = convert_sklearn(model, initial_types=[("input", FloatTensorType([None, len(feats)]))],
                              options={id(model): {"zipmap": False}})
        onnx_path.write_bytes(onx.SerializeToString())
    (model_dir / "classes.json").write_text(json.dumps(list(model.classes_)), encoding="utf-8")

    sess = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    input_name = sess.get_inputs()[0].name

    def onnx_predict(r):
        return sess.run(None, {input_name: r.astype(np.float32)})[1]

    sk_us = latency_us(lambda: model.predict_proba(row), n=args.n)
    ort_us = latency_us(lambda: onnx_predict(row), n=args.n)

    # Agreement check on the whole file.
    sk_pred = model.predict(X)
    ort_pred = np.asarray(model.classes_)[np.asarray(onnx_predict(X)).argmax(axis=1)]
    agree = float(np.mean(sk_pred == ort_pred))

    overhead = json.loads((ROOT / "docs" / "results" / f"overhead_{args.city}.json").read_text(encoding="utf-8")) \
        if (ROOT / "docs" / "results" / f"overhead_{args.city}.json").exists() else {}
    median_search = overhead.get("median_search_ms")

    out = {
        "city": args.city,
        "model": (model_dir / "best_model.txt").read_text(encoding="utf-8").strip(),
        "n_features": len(feats),
        "sklearn_single_row_us": sk_us,
        "onnx_single_row_us": ort_us,
        "speedup_x": sk_us / ort_us if ort_us else None,
        "agreement_onnx_vs_sklearn": agree,
        "median_search_ms": median_search,
        "onnx_overhead_pct_of_search": (100.0 * ort_us / 1000.0 / median_search) if median_search else None,
        "sklearn_overhead_pct_of_search": (100.0 * sk_us / 1000.0 / median_search) if median_search else None,
    }
    print(json.dumps(out, indent=2))
    (ROOT / "docs" / "results" / f"onnx_latency_{args.city}.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("wrote", f"docs/results/onnx_latency_{args.city}.json")


if __name__ == "__main__":
    main()
