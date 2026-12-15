"""Prepare and analyze cross-session timing drift benchmarks.

Why: On ha_noi_big, v1 dev (3,000 queries) and hold1 (2,000 queries) showed a sharp
shift in A* win rate (82.5% -> 52.6%) and Bidirectional median runtime (1.13 ms ->
0.64 ms), while vn_north stayed stable. Re-measuring 300 queries from each split
inside a single locked window tests whether the discrepancy is real session drift
and determines the measurement protocol for S03 and S09.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.graphs import GRAPHS, path as graph_path

DRIFT_DIR = ROOT / "data" / "benchmarks" / "_drift"
TARGET_GRAPHS = ("ha_noi_big", "vn_north", "ha_noi")
SPLITS = ("dev", "hold1")
ALGOS = ("dijkstra", "astar", "bidir")
SUB_SIZE = 300
DRIFT_THRESHOLD = 0.15


def git_commit() -> str:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        )
        return out.strip()
    except Exception:
        return "unknown"


def select_sub300(df: pd.DataFrame, n: int = SUB_SIZE) -> pd.DataFrame:
    mod10 = df[df["query_id"] % 10 == 0]
    if len(mod10) >= n:
        return mod10.iloc[:n].copy()
    idx = np.linspace(0, len(df) - 1, n, dtype=int)
    return df.iloc[idx].copy()


def cmd_prepare(graphs: list[str], repeat: int) -> int:
    DRIFT_DIR.mkdir(parents=True, exist_ok=True)
    jobs = []
    for g in graphs:
        for split in SPLITS:
            q_path = graph_path(g, f"{split}_q")
            df = pd.read_csv(q_path)
            sub = select_sub300(df, SUB_SIZE)
            sub_path = DRIFT_DIR / f"{g}_{split}_sub300.csv"
            sub.to_csv(sub_path, index=False)
            runs_rel = f"data/benchmarks/_drift/{g}_{split}_runs.csv"
            jobs.append({
                "city": g,
                "queries": f"data/benchmarks/_drift/{g}_{split}_sub300.csv",
                "out": runs_rel,
                "algos": ",".join(ALGOS),
                "repeat": repeat,
            })
            print(f"[drift] prepared {sub_path.relative_to(ROOT)} ({len(sub)}/{len(df)} queries)")
    jobs_path = DRIFT_DIR / "drift_jobs.json"
    jobs_path.write_text(json.dumps(jobs, indent=2) + "\n", encoding="utf-8")
    print(f"[drift] wrote {jobs_path.relative_to(ROOT)} ({len(jobs)} jobs)")
    return 0


def cmd_analyze(graphs: list[str], out_json: Path) -> int:
    records = []
    max_abs_drift = 0.0
    worst_case: dict[str, object] | None = None

    for g in graphs:
        for split in SPLITS:
            runs_path = DRIFT_DIR / f"{g}_{split}_runs.csv"
            feat_path = graph_path(g, f"{split}_feat")
            if not runs_path.exists():
                raise FileNotFoundError(f"Missing measured runs file: {runs_path}")

            runs = pd.read_csv(runs_path)
            new_med = runs.groupby(["query_id", "algorithm"])["runtime_ms"].median().unstack("algorithm")
            feat = pd.read_csv(feat_path)
            merged = feat.merge(new_med, on="query_id", how="inner")
            if len(merged) == 0:
                raise ValueError(f"No matching query_ids between {runs_path} and {feat_path}")

            old_cols = [f"t_{a}" for a in ALGOS]
            old_arr = merged[old_cols].to_numpy(dtype=float)
            new_arr = merged[list(ALGOS)].to_numpy(dtype=float)

            old_winner = np.argmin(old_arr, axis=1)
            new_winner = np.argmin(new_arr, axis=1)
            label_changed_pct = float(np.mean(old_winner != new_winner) * 100.0)

            astar_idx = ALGOS.index("astar")
            astar_old_pct = float(np.mean(old_winner == astar_idx) * 100.0)
            astar_new_pct = float(np.mean(new_winner == astar_idx) * 100.0)

            algo_stats = {}
            for a in ALGOS:
                t_old = merged[f"t_{a}"].to_numpy(dtype=float)
                t_new = merged[a].to_numpy(dtype=float)
                ratio = t_new / t_old
                q25, med, q75 = np.percentile(ratio, [25, 50, 75])
                abs_dev = abs(float(med) - 1.0)
                if abs_dev > max_abs_drift:
                    max_abs_drift = abs_dev
                    worst_case = {"graph": g, "split": split, "algo": a, "median_ratio": round(float(med), 4)}
                algo_stats[a] = {
                    "median_ratio": round(float(med), 4),
                    "q25_ratio": round(float(q25), 4),
                    "q75_ratio": round(float(q75), 4),
                    "iqr_ratio": round(float(q75 - q25), 4),
                    "old_median_ms": round(float(np.median(t_old)), 4),
                    "new_median_ms": round(float(np.median(t_new)), 4),
                    "old_total_ms": round(float(np.sum(t_old)), 2),
                    "new_total_ms": round(float(np.sum(t_new)), 2),
                    "total_ratio": round(float(np.sum(t_new) / np.sum(t_old)), 4),
                }

            records.append({
                "graph": g,
                "label": GRAPHS[g]["label"],
                "split": split,
                "n_queries": int(len(merged)),
                "label_changed_pct": round(label_changed_pct, 2),
                "astar_win_old_pct": round(astar_old_pct, 2),
                "astar_win_new_pct": round(astar_new_pct, 2),
                "algos": algo_stats,
            })

    need_interleaved = max_abs_drift > DRIFT_THRESHOLD
    recommendation = "CẦN ĐO XEN KẼ" if need_interleaved else "ĐO ĐỘC LẬP ĐƯỢC"

    payload = {
        "timestamp": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "commit": git_commit(),
        "graphs": graphs,
        "splits": list(SPLITS),
        "sub_size": SUB_SIZE,
        "threshold": DRIFT_THRESHOLD,
        "max_abs_median_ratio_dev": round(max_abs_drift, 4),
        "worst_case": worst_case,
        "recommendation": recommendation,
        "results": records,
    }
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[drift] wrote {out_json.relative_to(ROOT)}")
    print(f"[drift] max |median_ratio - 1| = {max_abs_drift:.4f} ({worst_case}) -> {recommendation}")

    print("\nSummary (median t_new/t_old [Q25, Q75]):")
    for r in records:
        parts = []
        for a in ALGOS:
            s = r["algos"][a]
            parts.append(f"{a}={s['median_ratio']:.3f} [{s['q25_ratio']:.3f},{s['q75_ratio']:.3f}]")
        print(
            f"  {r['graph']:11s} {r['split']:5s} | "
            + " | ".join(parts)
            + f" | flip={r['label_changed_pct']:5.1f}% | A* {r['astar_win_old_pct']:5.1f}%->{r['astar_win_new_pct']:5.1f}%"
        )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Prepare and analyze RoutePick session drift benchmarks.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_prep = sub.add_parser("prepare", help="Create 300-query subsets and drift_jobs.json.")
    p_prep.add_argument("--graphs", nargs="+", default=list(TARGET_GRAPHS))
    p_prep.add_argument("--repeat", type=int, default=11)

    p_ana = sub.add_parser("analyze", help="Compare newly measured drift runs against stored features.")
    p_ana.add_argument("--graphs", nargs="+", default=list(TARGET_GRAPHS))
    p_ana.add_argument("--out-json", default="data/benchmarks/_drift/session_drift.json")

    args = ap.parse_args()
    if args.cmd == "prepare":
        return cmd_prepare(args.graphs, args.repeat)
    if args.cmd == "analyze":
        out_p = (ROOT / args.out_json) if not Path(args.out_json).is_absolute() else Path(args.out_json)
        return cmd_analyze(args.graphs, out_p)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
