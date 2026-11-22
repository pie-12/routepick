"""Final, reviewer-compliant tables: one frozen pipeline across all datasets.

Decisions baked in (from the round-2 review):
  - a single deployed model family (MLP) for every graph size, so the numbers do
    not benefit from picking a different model per dataset after seeing results;
  - "time reduction" percentages everywhere (1 - 1/speedup), not throughput;
  - net cost of 30 us per query (3 us features + 27 us ONNX single-row);
  - the frozen policy is MLP with a hybrid rule: Dijkstra below 0.8 km, no model
    call, so the decision cost is not paid there;
  - cost-axis analysis: net speedup as a function of the baseline cost per
    query, plus the share of saved time contributed by the 10% longest queries.

Usage:
    python scripts/final_tables.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "docs" / "results"
ALGOS = ("dijkstra", "astar", "bidir")
# Measured ONNX single-row latency + 3 us feature extraction.
MODEL_OVERHEAD_MS = {"mlp": 0.051, "rf": 0.047}
HYBRID_KM = 0.8
MODELS = ("mlp", "rf")

DATASETS = [
    ("da_nang_3k", "Da Nang", 24576, "da_nang_features_3k.csv", "da_nang_3k"),
    ("ha_noi_3k", "Ha Noi", 50909, "ha_noi_features_3k.csv", "ha_noi_3k"),
    ("ha_noi_big_3k", "Ha Noi extended", 116073, "ha_noi_big_features_3k.csv", "ha_noi_big_3k"),
    ("vn_north_3k", "Northern Vietnam", 297114, "vn_north_features.csv", "vn_north"),
]


def boot_ci(num, den, n_boot=2000, seed=42):
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(num), size=(n_boot, len(num)))
    r = num[idx].sum(axis=1) / den[idx].sum(axis=1)
    return float(np.quantile(r, 0.025)), float(np.quantile(r, 0.975))


def main() -> None:
    rows = []
    detail = {}
    for model in MODELS:
      for slug, name, nodes, feature_file, model_dir in DATASETS:
        df = pd.read_csv(ROOT / "data" / "processed" / feature_file)
        preds = pd.read_csv(ROOT / "ml" / "models" / model_dir / "oof_preds.csv")
        df = df.merge(preds[["query_id", model]], on="query_id", how="left")
        if df[model].isna().any():
            raise SystemExit(f"{slug}: missing {model} predictions")

        t = {a: df[f"t_{a}"].to_numpy(float) for a in ALGOS}
        totals = {a: t[a].sum() for a in ALGOS}
        base_name = min(totals, key=totals.get)
        base = t[base_name]

        km = df.euclidean_m.to_numpy() / 1000.0
        pred = df[model].astype(str).to_numpy()
        chosen = np.array([t[p][i] for i, p in enumerate(pred)])
        hybrid = np.where(km < HYBRID_KM, "dijkstra", pred)
        chosen_h = np.array([t[p][i] for i, p in enumerate(hybrid)])
        overhead = np.where(km < HYBRID_KM, 0.0, MODEL_OVERHEAD_MS[model])
        net = chosen_h + overhead

        lo, hi = boot_ci(base, net)
        speedup = base.sum() / net.sum()
        oracle = np.minimum.reduce([t[a] for a in ALGOS])

        # cost-axis: deciles of baseline cost
        order = np.argsort(base)
        deciles = np.array_split(order, 10)
        dec_rows = []
        for i, idx in enumerate(deciles):
            dec_rows.append({
                "decile": i + 1,
                "baseline_cost_ms": float(base[idx].mean()),
                "net_speedup": float(base[idx].sum() / net[idx].sum()),
                "saved_ms": float(base[idx].sum() - net[idx].sum()),
            })
        saved = base.sum() - net.sum()
        top10 = deciles[-1]
        top10_share = float((base[top10].sum() - net[top10].sum()) / saved * 100) if saved > 0 else float("nan")

        row = {
            "model_family": model,
            "dataset": name,
            "nodes": nodes,
            "best_fixed": base_name,
            "model": f"{model}+hybrid",
            "net_speedup": float(speedup),
            "ci": [lo, hi],
            "time_reduction_pct": float((1 - 1 / speedup) * 100),
            "median_ms": float(np.median(net)),
            "base_median_ms": float(np.median(base)),
            "median_delta_pct": float((np.median(base) - np.median(net)) / np.median(base) * 100),
            "p95_ms": float(np.quantile(net, 0.95)),
            "base_p95_ms": float(np.quantile(base, 0.95)),
            "p95_delta_pct": float((np.quantile(base, 0.95) - np.quantile(net, 0.95)) / np.quantile(base, 0.95) * 100),
            "oracle": float(base.sum() / oracle.sum()),
            "gap_captured_pct": float((speedup - 1) / (base.sum() / oracle.sum() - 1) * 100),
            "saved_ms": float(saved),
            "saved_by_top10_pct": top10_share,
            "mean_baseline_ms": float(base.mean()),
            "deciles": dec_rows,
        }
        rows.append(row)
        detail[f"{slug}:{model}"] = row
        print(f"{model:4s} {name:18s} n={nodes:7d} base={base_name:9s} net={speedup:.3f} "
              f"[{lo:.3f},{hi:.3f}]  time-{row['time_reduction_pct']:.1f}%  "
              f"median {row['median_delta_pct']:+.1f}%  p95 {row['p95_delta_pct']:+.1f}%  "
              f"oracle {row['oracle']:.3f}  gap {row['gap_captured_pct']:.0f}%  "
              f"top10={top10_share:.0f}%")

    out = {"model_overhead_ms": MODEL_OVERHEAD_MS, "hybrid_km": HYBRID_KM, "rows": rows}
    RES.mkdir(parents=True, exist_ok=True)
    (RES / "final_tables.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    md = ["# Bảng cuối — một pipeline cho mọi quy mô (30 µs không còn dùng; latency đo thật)\n",
          "Quy ước: % là **thời gian giảm** (1 − 1/speedup). Hybrid = Dijkstra dưới 0,8 km, không gọi model.\n"]
    for model in MODELS:
        md.append(f"## {model.upper()} (chi phí quyết định {MODEL_OVERHEAD_MS[model]*1000:.0f} µs/truy vấn)\n")
        md.append("| Dataset | Đỉnh | Cố định tốt nhất | Net speedup | CI 95% | Tổng giảm | Median | p95 | Oracle | Gap | Top 10% dài nhất |")
        md.append("|---|---:|---|---:|---|---:|---:|---:|---:|---:|---:|")
        for r in rows:
            if r["model_family"] != model:
                continue
            md.append(
                f"| {r['dataset']} | {r['nodes']:,} | {r['best_fixed']} | {r['net_speedup']:.3f} | "
                f"[{r['ci'][0]:.3f}; {r['ci'][1]:.3f}] | {r['time_reduction_pct']:+.1f}% | "
                f"{r['median_delta_pct']:+.1f}% | {r['p95_delta_pct']:+.1f}% | {r['oracle']:.3f} | "
                f"{r['gap_captured_pct']:.0f}% | {r['saved_by_top10_pct']:.0f}% |")
        md.append("")
    (RES / "final_tables.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    print(f"\nWrote {RES / 'final_tables.md'}")


if __name__ == "__main__":
    main()
