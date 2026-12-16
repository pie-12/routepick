"""Measure v2 selector decision overhead (ONNX single-row + v2 features + gate).

Why this exists: before freezing the v2 evaluation configuration (`freeze-v2`),
Rule D8 requires re-measuring the MLP 64-32 ONNX single-row inference cost,
per-query feature extraction cost (`CityContext.features` + `add_v2_columns` on
300 `ha_noi` queries), and the chosen learned gate cost (`G2`/`G3`) once inside
an exclusive measurement lock (`lock.ps1 bench-start/bench-end S08`). If the
newly measured selector cost (`model + features`) deviates by `<= 20%` from the
v1 baseline of `51.0 us`, v2 retains `51.0 us`; if it deviates by `> 20%`, v2
adopts the newly measured cost as `c` for S10.

Usage:
    python scripts/measure_overhead_v2.py
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
import timeit
from pathlib import Path

import numpy as np
import onnxruntime as ort
import pandas as pd
from skl2onnx import convert_sklearn
from skl2onnx.common.data_types import FloatTensorType

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.gate import (  # noqa: E402
    gate_g2_single_fast,
    gate_g3_single_fast,
    prepare_fast_params,
)
from ml.graphs import path  # noqa: E402
from ml.pooled import (  # noqa: E402
    DEFAULT_MODEL_SEED,
    fit_model,
    git_commit_hash,
    load,
    make_model,
)
from pipeline.features import CityContext  # noqa: E402
from pipeline.features_v2 import add_v2_columns, variant_columns  # noqa: E402

V1_REFERENCE_US = 51.0
D8_MAX_REL_DIFF = 0.20


def read_trailing_json(md_path: Path) -> dict:
    """Extract the last fenced ```json {...} ``` block from a decision Markdown file."""
    text = md_path.read_text(encoding="utf-8")
    matches = re.findall(r"```json\s*(\{.*?\})\s*```", text, flags=re.DOTALL)
    if not matches:
        raise ValueError(f"No JSON block found in {md_path}")
    return json.loads(matches[-1])


def run_lock(action: str, session_name: str) -> None:
    """Invoke `scripts/lock.ps1 <action> <session_name>` via PowerShell."""
    cmd = [
        "powershell",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(Path("scripts") / "lock.ps1"),
        action,
        session_name,
    ]
    subprocess.run(cmd, cwd=ROOT, check=True)


def measure_onnx_single_row_us(
    city: str,
    variant: str,
    rounds: int = 7,
    iters_per_round: int = 300,
    warmup: int = 50,
    seed: int = DEFAULT_MODEL_SEED,
) -> dict:
    """Train MLP 64-32 on `dev`, export ONNX (`zipmap=False`), time single-row CPU inference."""
    X_df, y, _, _ = load(city, "dev", variant)
    cols = variant_columns(variant, X_df)
    model = make_model("mlp", cost_sensitive=False, seed=seed)
    fit_model(model, X_df, y)

    onx = convert_sklearn(
        model,
        initial_types=[("input", FloatTensorType([None, len(cols)]))],
        options={id(model): {"zipmap": False}},
    )
    onnx_bytes = onx.SerializeToString()

    sess_opts = ort.SessionOptions()
    sess_opts.intra_op_num_threads = 1
    sess_opts.inter_op_num_threads = 1
    sess = ort.InferenceSession(
        onnx_bytes,
        sess_options=sess_opts,
        providers=["CPUExecutionProvider"],
    )
    input_name = sess.get_inputs()[0].name

    X_f32 = np.ascontiguousarray(X_df[cols].to_numpy(dtype=np.float32))
    x_row = np.ascontiguousarray(X_f32[[0]])

    # Parity check between sklearn and ONNX
    sk_pred = np.asarray(model.predict(X_df), dtype=str)
    ort_probs = np.asarray(sess.run(None, {input_name: X_f32})[1], dtype=np.float64)
    classes = np.asarray(model.classes_, dtype=str)
    ort_pred = classes[ort_probs.argmax(axis=1)]
    agreement = float(np.mean(sk_pred == ort_pred))

    # Single-row warm-up + 7 rounds x 300 iterations
    for _ in range(warmup):
        sess.run(None, {input_name: x_row})

    round_us: list[float] = []
    for _ in range(rounds):
        t0 = time.perf_counter()
        for _ in range(iters_per_round):
            sess.run(None, {input_name: x_row})
        elapsed = time.perf_counter() - t0
        round_us.append(float(elapsed / iters_per_round * 1e6))

    # Auxiliary batch-256 reference (as reported alongside single-row in v1)
    x_batch256 = np.ascontiguousarray(X_f32[:256])
    for _ in range(20):
        sess.run(None, {input_name: x_batch256})
    batch_round_us_per_row: list[float] = []
    for _ in range(rounds):
        t0 = time.perf_counter()
        for _ in range(50):
            sess.run(None, {input_name: x_batch256})
        elapsed = time.perf_counter() - t0
        batch_round_us_per_row.append(float(elapsed / (50 * len(x_batch256)) * 1e6))

    return {
        "city": city,
        "variant": variant,
        "n_features": len(cols),
        "onnx_bytes": len(onnx_bytes),
        "threads": {"intra_op": 1, "inter_op": 1},
        "warmup": int(warmup),
        "rounds": int(rounds),
        "iters_per_round": int(iters_per_round),
        "agreement_onnx_vs_sklearn": agreement,
        "single_row_rounds_us": round_us,
        "single_row_median_us": float(np.median(round_us)),
        "batch256_rounds_us_per_row": batch_round_us_per_row,
        "batch256_median_us_per_row": float(np.median(batch_round_us_per_row)),
    }


def measure_feature_extraction_us(
    city: str,
    variant: str,
    n_queries: int = 300,
    rounds: int = 7,
) -> dict:
    """Time `CityContext.features` (+ `add_v2_columns` for V1/V1a/V2) on `n_queries` of `city`."""
    ctx = CityContext(ROOT / "data" / "processed", city)
    queries_full = pd.read_csv(path(city, "dev_q"))
    queries = queries_full.head(n_queries)
    src = queries["source"].to_numpy(dtype=int)
    dst = queries["target"].to_numpy(dtype=int)

    needs_v2 = variant in ("V1", "V1a", "V2")
    gf = (
        json.loads(path(city, "graphfeat").read_text(encoding="utf-8"))
        if needs_v2
        else {}
    )

    # Warm-up
    for _ in range(3):
        warm_df = ctx.features(src[:16], dst[:16])
        if needs_v2:
            _ = add_v2_columns(warm_df, gf)

    ctx_rounds_us: list[float] = []
    v2_rounds_us: list[float] = []
    total_rounds_us: list[float] = []
    n_eff = len(queries)

    for _ in range(rounds):
        t0 = time.perf_counter()
        raw_df = ctx.features(src, dst)
        t1 = time.perf_counter()
        if needs_v2:
            _ = add_v2_columns(raw_df, gf)
        t2 = time.perf_counter()

        c_us = float((t1 - t0) / n_eff * 1e6)
        v_us = float((t2 - t1) / n_eff * 1e6) if needs_v2 else 0.0
        ctx_rounds_us.append(c_us)
        v2_rounds_us.append(v_us)
        total_rounds_us.append(c_us + v_us)

    # Also record full-3000 amortized cost for diagnostic comparison with v1's 3.0 us
    src_all = queries_full["source"].to_numpy(dtype=int)
    dst_all = queries_full["target"].to_numpy(dtype=int)
    t0 = time.perf_counter()
    raw_all = ctx.features(src_all, dst_all)
    t1 = time.perf_counter()
    if needs_v2:
        _ = add_v2_columns(raw_all, gf)
    t2 = time.perf_counter()
    ctx_3k_us = float((t1 - t0) / len(queries_full) * 1e6)
    v2_3k_us = float((t2 - t1) / len(queries_full) * 1e6) if needs_v2 else 0.0

    return {
        "city": city,
        "variant": variant,
        "needs_add_v2_columns": needs_v2,
        "n_queries": int(n_eff),
        "rounds": int(rounds),
        "ctx_features_rounds_us_per_query": ctx_rounds_us,
        "ctx_features_median_us_per_query": float(np.median(ctx_rounds_us)),
        "add_v2_columns_rounds_us_per_query": v2_rounds_us,
        "add_v2_columns_median_us_per_query": float(np.median(v2_rounds_us)),
        "total_features_rounds_us_per_query": total_rounds_us,
        "total_features_median_us_per_query": float(np.median(total_rounds_us)),
        "diagnostic_full_3000_us_per_query": {
            "ctx_features_us": ctx_3k_us,
            "add_v2_columns_us": v2_3k_us,
            "total_us": ctx_3k_us + v2_3k_us,
        },
    }


def measure_frozen_gate_us(
    city: str,
    variant: str,
    gate_decision: dict,
    n_iter: int = 10_000,
    rounds: int = 7,
    warmup: int = 200,
) -> dict:
    """Measure single-query pure-NumPy cost (us) of the gate chosen in `decision_gate.md`."""
    gtype = str(gate_decision.get("gate", "G1"))
    if gtype not in ("G2", "G3"):
        return {
            "gate": gtype,
            "measured": False,
            "median_us": 0.0,
            "rounds_us": [],
        }

    X_df, _, _, _ = load(city, "dev", variant)
    cols = list(gate_decision["columns"])
    x_row = np.ascontiguousarray(X_df[cols].iloc[0].to_numpy(dtype=np.float64))
    coef, mean, scale, intercept = prepare_fast_params(gate_decision)

    if gtype == "G2":
        theta = float(gate_decision["theta_rule"]["pooled_theta_ms"])
        fn = lambda: gate_g2_single_fast(x_row, coef, mean, scale, intercept, theta)
    else:
        c_ms = float(gate_decision["theta_rule"]["c_ms"])
        fn = lambda: gate_g3_single_fast(x_row, coef, mean, scale, intercept, c_ms)

    for _ in range(warmup):
        fn()

    runs_s = timeit.repeat(fn, number=n_iter, repeat=rounds)
    rounds_us = [float(t / n_iter * 1e6) for t in runs_s]
    return {
        "gate": gtype,
        "gate_variant": gate_decision.get("gate_variant", gtype),
        "measured": True,
        "n_features": len(cols),
        "columns": cols,
        "n_iter": int(n_iter),
        "rounds": int(rounds),
        "warmup": int(warmup),
        "rounds_us": rounds_us,
        "median_us": float(np.median(rounds_us)),
        "s07_reference_us": float(gate_decision.get("gate_cost_us", 0.0)),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Measure v2 ONNX, feature, and gate overhead under bench lock.")
    ap.add_argument("--city", default="ha_noi", help="Reference graph slug (default: ha_noi).")
    ap.add_argument("--n", type=int, default=300, help="Number of queries for feature extraction timing.")
    ap.add_argument("--rounds", type=int, default=7, help="Number of timing rounds (median reported).")
    ap.add_argument("--onnx-iters", type=int, default=300, help="Single-row ONNX calls per round.")
    ap.add_argument("--onnx-warmup", type=int, default=50, help="Single-row ONNX warmup calls.")
    ap.add_argument("--decision-variant", default="docs/results/decision_variant.md")
    ap.add_argument("--decision-gate", default="docs/results/decision_gate.md")
    ap.add_argument("--session", default="S08", help="Session name passed to scripts/lock.ps1.")
    ap.add_argument("--out", default="docs/results/overhead_v2.json")
    args = ap.parse_args()

    dec_var = read_trailing_json(ROOT / args.decision_variant)
    dec_gate = read_trailing_json(ROOT / args.decision_gate)
    variant = str(dec_var["variant"])

    run_lock("bench-start", args.session)
    try:
        onnx_res = measure_onnx_single_row_us(
            city=args.city,
            variant=variant,
            rounds=args.rounds,
            iters_per_round=args.onnx_iters,
            warmup=args.onnx_warmup,
        )
        feat_res = measure_feature_extraction_us(
            city=args.city,
            variant=variant,
            n_queries=args.n,
            rounds=args.rounds,
        )
        gate_res = measure_frozen_gate_us(
            city=args.city,
            variant=variant,
            gate_decision=dec_gate,
            rounds=args.rounds,
        )
    finally:
        run_lock("bench-end", args.session)

    measured_model_and_features_us = float(
        onnx_res["single_row_median_us"] + feat_res["total_features_median_us_per_query"]
    )
    rel_diff_vs_51 = abs(measured_model_and_features_us - V1_REFERENCE_US) / V1_REFERENCE_US
    keep_51 = bool(rel_diff_vs_51 <= D8_MAX_REL_DIFF)
    adopted_model_and_features_us = V1_REFERENCE_US if keep_51 else round(measured_model_and_features_us, 4)
    adopted_gate_us = round(float(gate_res["median_us"]), 4) if gate_res["measured"] else 0.0

    payload = {
        "session": args.session,
        "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "git_commit": git_commit_hash(),
        "city": args.city,
        "variant": variant,
        "onnx": onnx_res,
        "features": feat_res,
        "gate": gate_res,
        "rule_d8": {
            "v1_reference_us": V1_REFERENCE_US,
            "max_relative_deviation": D8_MAX_REL_DIFF,
            "measured_onnx_single_row_us": onnx_res["single_row_median_us"],
            "measured_features_300_us": feat_res["total_features_median_us_per_query"],
            "measured_model_and_features_us": measured_model_and_features_us,
            "signed_diff_us": measured_model_and_features_us - V1_REFERENCE_US,
            "relative_deviation": rel_diff_vs_51,
            "relative_deviation_pct": rel_diff_vs_51 * 100.0,
            "within_20_pct": keep_51,
            "decision": "keep_51_us" if keep_51 else "adopt_measured_us",
            "adopted_model_and_features_us": adopted_model_and_features_us,
            "adopted_gate_us": adopted_gate_us,
        },
    }

    out_path = ROOT / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
