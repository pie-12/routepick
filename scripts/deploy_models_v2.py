"""Train and export the v2 deployed selectors for the web demo.

Why a new file: `scripts/deploy_models.py` serves the frozen v1 pipeline (38 raw
columns, 10 km gate, 51 us). The v2 freeze (`ml/freeze_v2.json`) changed the
feature variant (V2, 23 columns), the gate (G2, pure-NumPy linear) and the
decision cost, so the demo needs a second export that follows the freeze file
exactly instead of constants hard-coded here.

For every graph: MLP 64-32 (StandardScaler, max_iter=1500, early_stopping, seed
42) trained on the graph's own `dev` split only (never hold1/hold2), exported as
joblib + ONNX, plus `deploy.json` carrying the gate, the decision cost and
`best_fixed` = B_dev (algorithm with the smallest total runtime on dev).

Output directory is `ml/models/<graph>_deploy_v2/` (NOT `ml/models/<graph>/`):
the v1 directories are consumed by tests/test_onnx_parity.py and by v1 scripts
with a different `features.json`, and must stay untouched.

Usage:
    python scripts/deploy_models_v2.py
    python scripts/deploy_models_v2.py --graphs da_nang,hue
Inputs : ml/freeze_v2.json, dev feature tables + graphfeat from ml/graphs.py
Outputs: ml/models/<graph>_deploy_v2/{model.joblib,model.onnx,classes.json,
         features.json,deploy.json}
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import joblib
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.graphs import ALL, GRAPHS, path  # noqa: E402
from ml.pooled import best_fixed_algo, fit_model, git_commit_hash, load, make_model  # noqa: E402

MODELS = ROOT / "ml" / "models"
FREEZE = ROOT / "ml" / "freeze_v2.json"
DEPLOY_SUFFIX = "_deploy_v2"
DEFAULT_GRAPHS = ["ha_noi_big", "vn_north", "da_nang", "ha_noi", "ho_chi_minh", "hai_phong", "hue"]


def export_onnx(model, n_features: int, out: Path) -> None:
    from skl2onnx import convert_sklearn
    from skl2onnx.common.data_types import FloatTensorType

    onx = convert_sklearn(
        model,
        initial_types=[("input", FloatTensorType([None, n_features]))],
        options={id(model): {"zipmap": False}},
    )
    out.write_bytes(onx.SerializeToString())


def deploy_one(graph: str, freeze: dict) -> dict:
    variant = freeze["variant"]
    cols = list(freeze["columns"])
    X, y, T, _ = load(graph, "dev", variant)
    X = X[cols]
    mcfg = freeze["model"]
    if mcfg["family"] != "mlp":
        raise SystemExit(f"unsupported family {mcfg['family']}")
    model = make_model("mlp", cost_sensitive=bool(mcfg.get("cost_sensitive", False)), seed=int(mcfg["seed"]))
    fit_model(model, X, y)

    out = MODELS / f"{graph}{DEPLOY_SUFFIX}"
    out.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, out / "model.joblib")
    (out / "features.json").write_text(json.dumps(cols, indent=2), encoding="utf-8")
    classes = [str(c) for c in model.classes_]
    (out / "classes.json").write_text(json.dumps(classes), encoding="utf-8")
    export_onnx(model, len(cols), out / "model.onnx")

    import onnxruntime as ort

    sess = ort.InferenceSession(str(out / "model.onnx"), providers=["CPUExecutionProvider"])
    xs = X.to_numpy(dtype=np.float32)
    proba = np.asarray(sess.run(None, {sess.get_inputs()[0].name: xs})[1], dtype=float)
    onnx_pred = np.asarray(classes)[proba.argmax(axis=1)]
    parity = float((onnx_pred == model.predict(X)).mean())

    gate = freeze["gate"]
    deploy = {
        "city": graph,
        "label": GRAPHS[graph]["label"],
        "model": "mlp",
        "variant": variant,
        "columns": cols,
        "gate_type": gate["type"],
        "gate_km": 10.0,
        "gate_km_note": "v1 gate, informational only: the v2 gate is `gate`",
        "gate": gate,
        "overhead_us": float(freeze["overhead_us"]["model_and_features"]),
        "gate_cost_us": float(freeze["overhead_us"]["gate"]),
        "best_fixed": best_fixed_algo(T),
        "baseline_rule": "B_dev: smallest total runtime on this graph's dev split",
        "n_dev": int(len(X)),
        "onnx_sklearn_parity": parity,
        "freeze_commit": freeze.get("commit"),
        "git_commit": git_commit_hash(),
        "trained_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "graphfeat": str(path(graph, "graphfeat").relative_to(ROOT)).replace("\\", "/"),
    }
    (out / "deploy.json").write_text(json.dumps(deploy, indent=2), encoding="utf-8")
    return deploy


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--graphs", default=",".join(DEFAULT_GRAPHS), help="comma-separated slugs")
    args = p.parse_args()
    freeze = json.loads(FREEZE.read_text(encoding="utf-8"))
    for g in [s.strip() for s in args.graphs.split(",") if s.strip()]:
        if g not in ALL:
            print(f"skip {g}: not in ml.graphs.ALL")
            continue
        d = deploy_one(g, freeze)
        print(f"{g:12s} best_fixed={d['best_fixed']:8s} n_dev={d['n_dev']} "
              f"onnx_parity={d['onnx_sklearn_parity']:.4f} gate={d['gate_type']} "
              f"overhead={d['overhead_us']:.2f}us")


if __name__ == "__main__":
    main()
