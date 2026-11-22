"""One-shot evaluation of the frozen pipeline on the independent holdout sets.

The pipeline was frozen in docs/PIPELINE_FREEZE.md before the holdout queries
were generated:

  model   MLP 64-32, 38 features, ONNX
  gate    model is called only when the great-circle distance is >= 10 km;
          below that the dataset's best fixed algorithm runs instead
  cost    51 us per model call (3 us features + 48.1 us ONNX)
  base    best fixed algorithm chosen on the TRAINING split (no holdout leakage)

This script trains the frozen model on each training split, predicts the
holdout once, and reports net speedup, per-bucket numbers and the ungated
control row. It must not be used to tune anything.

Usage:
    python scripts/holdout_eval.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "docs" / "results"
ALGOS = ("dijkstra", "astar", "bidir")
GATE_KM = 10.0
OVERHEAD_MS = 0.051

DATASETS = [
    ("Da Nang", "da_nang_features_3k.csv", "da_nang_holdout_features.csv"),
    ("Ha Noi", "ha_noi_features_3k.csv", "ha_noi_holdout_features.csv"),
    ("Ha Noi extended", "ha_noi_big_features_3k.csv", "ha_noi_big_holdout_features.csv"),
    ("Northern Vietnam", "vn_north_features.csv", "vn_north_holdout_features.csv"),
]


def features_of(df: pd.DataFrame) -> list[str]:
    skip = {"query_id", "source", "target", "bucket", "label", "best_ms", "second_ms", "margin",
            "path_length_m", "detour_ratio"}
    return [c for c in df.columns
            if c not in skip and not c.startswith(("t_", "nodes_")) and pd.api.types.is_numeric_dtype(df[c])]


def boot_ci(num, den, n_boot=2000, seed=7):
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(num), size=(n_boot, len(num)))
    r = num[idx].sum(axis=1) / den[idx].sum(axis=1)
    return float(np.quantile(r, 0.025)), float(np.quantile(r, 0.975))


def main() -> None:
    rows = []
    for name, train_file, hold_file in DATASETS:
        train = pd.read_csv(ROOT / "data" / "processed" / train_file)
        hold = pd.read_csv(ROOT / "data" / "processed" / hold_file)

        feats = features_of(train)
        model = Pipeline([("s", StandardScaler()),
                          ("m", MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=1500,
                                              early_stopping=True, random_state=42))])
        model.fit(train[feats].astype(float).fillna(0.0), train["label"].astype(str))

        t = {a: hold[f"t_{a}"].to_numpy(float) for a in ALGOS}

        # Baseline is fixed on the TRAINING split, then evaluated on holdout.
        train_totals = {a: train[f"t_{a}"].sum() for a in ALGOS}
        base_name = min(train_totals, key=train_totals.get)
        base = t[base_name]

        pred = model.predict(hold[feats].astype(float).fillna(0.0))
        km = hold.euclidean_m.to_numpy() / 1000.0
        model_time = np.array([t[p][i] for i, p in enumerate(pred)])

        gated = np.where(km >= GATE_KM, model_time, base)
        gated_cost = np.where(km >= GATE_KM, OVERHEAD_MS, 0.0)
        net_gated = gated + gated_cost
        net_ungated = model_time + OVERHEAD_MS
        oracle = np.minimum.reduce([t[a] for a in ALGOS])

        def summarise(net):
            return {
                "net_speedup": float(base.sum() / net.sum()),
                "ci": list(boot_ci(base, net)),
                "time_reduction_pct": float((1 - net.sum() / base.sum()) * 100),
                "median_delta_pct": float((np.median(base) - np.median(net)) / np.median(base) * 100),
                "p95_delta_pct": float((np.quantile(base, 0.95) - np.quantile(net, 0.95)) / np.quantile(base, 0.95) * 100),
                "W_T_L": [int(np.sum(net < base - 1e-9)), int(np.sum(np.abs(net - base) <= 1e-9)), int(np.sum(net > base + 1e-9))],
            }

        g = summarise(net_gated)
        u = summarise(net_ungated)

        bucket_rows = {}
        for b, lo, hi in (("near", 0, 2), ("mid", 2, 10), ("far", 10, 1e9)):
            m = (km >= lo) & (km < hi)
            if m.sum() == 0:
                continue
            bucket_rows[b] = {
                "n": int(m.sum()),
                "net_speedup": float(base[m].sum() / net_gated[m].sum()),
                "time_reduction_pct": float((1 - net_gated[m].sum() / base[m].sum()) * 100),
                "median_delta_pct": float((np.median(base[m]) - np.median(net_gated[m])) / np.median(base[m]) * 100),
            }

        row = {
            "dataset": name,
            "n": int(len(hold)),
            "baseline": base_name,
            "gate_km": GATE_KM,
            "gated": g,
            "ungated": u,
            "oracle": float(base.sum() / oracle.sum()),
            "oracle_gap_captured_pct": float((g["net_speedup"] - 1) / (base.sum() / oracle.sum() - 1) * 100),
            "buckets": bucket_rows,
            "coverage_pct": float((km >= GATE_KM).mean() * 100),
        }
        rows.append(row)
        print(f"{name:18s} n={row['n']} base={base_name:9s} gate>={GATE_KM:.0f}km "
              f"cov={row['coverage_pct']:.0f}%  gated={g['net_speedup']:.3f} "
              f"[{g['ci'][0]:.3f},{g['ci'][1]:.3f}]  ungated={u['net_speedup']:.3f}  "
              f"median {g['median_delta_pct']:+.1f}%  p95 {g['p95_delta_pct']:+.1f}%  "
              f"oracle {row['oracle']:.3f}")

    out = {"gate_km": GATE_KM, "overhead_ms": OVERHEAD_MS, "rows": rows}
    (RES / "holdout_results.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    md = ["# Holdout (một lần, cấu hình đóng băng: MLP + cổng 10 km, 51 µs)\n",
          "| Dataset | n | Baseline | Coverage | Net speedup | CI 95% | Tổng giảm | Median | p95 | Oracle | Gap |",
          "|---|---:|---|---:|---:|---|---:|---:|---:|---:|---:|"]
    for r in rows:
        g = r["gated"]
        md.append(f"| {r['dataset']} | {r['n']} | {r['baseline']} | {r['coverage_pct']:.0f}% | "
                  f"{g['net_speedup']:.3f} | [{g['ci'][0]:.3f}; {g['ci'][1]:.3f}] | "
                  f"{g['time_reduction_pct']:+.1f}% | {g['median_delta_pct']:+.1f}% | "
                  f"{g['p95_delta_pct']:+.1f}% | {r['oracle']:.3f} | {r['oracle_gap_captured_pct']:.0f}% |")
    md.append("\n## Theo tầng khoảng cách (bản gated)\n")
    md.append("| Dataset | Tầng | n | Net speedup | Tổng giảm | Median |")
    md.append("|---|---|---:|---:|---:|---:|")
    for r in rows:
        for b, v in r["buckets"].items():
            md.append(f"| {r['dataset']} | {b} | {v['n']} | {v['net_speedup']:.3f} | "
                      f"{v['time_reduction_pct']:+.1f}% | {v['median_delta_pct']:+.1f}% |")
    (RES / "holdout_results.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n" + "\n".join(md))
    print(f"\nWrote {RES / 'holdout_results.md'}")


if __name__ == "__main__":
    main()
