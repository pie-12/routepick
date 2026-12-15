"""Canary benchmark for detecting timing drift within and across measurement windows.

Why: RoutePick timing runs operate at 0.1-10 ms granularity where thermal throttling,
background services, or power-state changes can shift algorithm rankings mid-window.
Running a fixed 200-query subset of Ha Noi at the start and end of every benchmark
window lets run_bench_batch.ps1 invalidate windows with >10% intra-window drift and
flag >15% drift relative to the saved v1 baseline.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.graphs import path as graph_path

BENCH_DIR = ROOT / "data" / "benchmarks"
CANARY_QUERIES = BENCH_DIR / "_canary_queries.csv"
CANARY_LOG = BENCH_DIR / "_canary_log.csv"
CANARY_BASELINE = BENCH_DIR / "_canary_baseline.json"
DEFAULT_EXE = "benchmark/build/routepick_bench.exe"
ALGOS = ("dijkstra", "astar", "bidir")
QUERY_COLS = ["query_id", "source", "target", "euclidean_m", "bucket"]
LOG_COLS = ["timestamp", "window", "tag", "exe", "dijkstra_ms", "astar_ms", "bidir_ms"]
INTRA_DRIFT_LIMIT = 0.10
BASELINE_WARN_LIMIT = 0.15


def ensure_canary_queries() -> Path:
    BENCH_DIR.mkdir(parents=True, exist_ok=True)
    if CANARY_QUERIES.exists():
        return CANARY_QUERIES
    src = graph_path("ha_noi", "dev_q")
    df = pd.read_csv(src)
    rng = np.random.default_rng(99)
    idx = np.sort(rng.choice(len(df), size=200, replace=False))
    sub = df.iloc[idx][QUERY_COLS]
    sub.to_csv(CANARY_QUERIES, index=False)
    print(f"[canary] created {CANARY_QUERIES.relative_to(ROOT)} ({len(sub)} queries from {src.name})")
    return CANARY_QUERIES


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def git_commit() -> str:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        )
        return out.strip()
    except Exception:
        return "unknown"


def to_rel_str(p: Path) -> str:
    try:
        return str(p.resolve().relative_to(ROOT.resolve())).replace("\\", "/")
    except ValueError:
        return str(p).replace("\\", "/")


def run_canary_bench(exe_arg: str, repeat: int) -> dict[str, float]:
    exe_path = (ROOT / exe_arg) if not Path(exe_arg).is_absolute() else Path(exe_arg)
    if not exe_path.exists():
        raise FileNotFoundError(f"Benchmark executable not found: {exe_arg}")
    exe_rel = to_rel_str(exe_path)
    queries_rel = to_rel_str(CANARY_QUERIES)
    tmp_rel = f"data/benchmarks/_canary_tmp_{os.getpid()}.csv"
    tmp_abs = ROOT / tmp_rel
    cmd = [
        exe_rel,
        "bench",
        "--graph", "data/processed",
        "--city", "ha_noi",
        "--queries", queries_rel,
        "--out", tmp_rel,
        "--repeat", str(repeat),
        "--algos", ",".join(ALGOS),
    ]
    try:
        res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        if res.returncode != 0:
            sys.stderr.write(res.stdout)
            sys.stderr.write(res.stderr)
            raise RuntimeError(f"routepick_bench exited with code {res.returncode}")
        runs = pd.read_csv(tmp_abs)
        per_q = runs.groupby(["query_id", "algorithm"])["runtime_ms"].median().unstack("algorithm")
        medians = {a: float(per_q[a].median()) for a in ALGOS}
        return medians
    finally:
        if tmp_abs.exists():
            tmp_abs.unlink()


def append_log(row: dict[str, object]) -> None:
    exists = CANARY_LOG.exists() and CANARY_LOG.stat().st_size > 0
    with CANARY_LOG.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=LOG_COLS)
        if not exists:
            w.writeheader()
        w.writerow(row)


def find_window_start(window: str) -> dict[str, float] | None:
    if not CANARY_LOG.exists():
        return None
    df = pd.read_csv(CANARY_LOG)
    matches = df[(df["window"] == window) & (df["tag"] == "start")]
    if matches.empty:
        return None
    last = matches.iloc[-1]
    return {a: float(last[f"{a}_ms"]) for a in ALGOS}


def load_baseline() -> dict[str, float] | None:
    if not CANARY_BASELINE.exists():
        return None
    data = json.loads(CANARY_BASELINE.read_text(encoding="utf-8"))
    return {a: float(data["medians_ms"][a]) for a in ALGOS}


def save_baseline(medians: dict[str, float], exe_arg: str, repeat: int, window: str, tag: str, ts: str) -> None:
    exe_path = (ROOT / exe_arg) if not Path(exe_arg).is_absolute() else Path(exe_arg)
    payload = {
        "timestamp": ts,
        "window": window,
        "tag": tag,
        "exe": to_rel_str(exe_path),
        "exe_sha256": sha256_file(exe_path),
        "commit": git_commit(),
        "repeat": repeat,
        "n_queries": 200,
        "seed": 99,
        "medians_ms": {a: round(medians[a], 6) for a in ALGOS},
    }
    CANARY_BASELINE.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"[canary] wrote baseline -> {CANARY_BASELINE.relative_to(ROOT)}")


def rel_drift(curr: float, ref: float) -> float:
    return (curr - ref) / ref if ref > 0 else 0.0


def main() -> int:
    ap = argparse.ArgumentParser(description="Run RoutePick timing canary on 200 Ha Noi queries.")
    ap.add_argument("--exe", default=DEFAULT_EXE, help="Path to routepick_bench executable (relative to repo root).")
    ap.add_argument("--tag", choices=["start", "end"], default="start", help="Window boundary tag.")
    ap.add_argument("--window", default="manual", help="Measurement window identifier.")
    ap.add_argument("--repeat", type=int, default=11, help="Repetitions per query (default: 11).")
    ap.add_argument("--set-baseline", action="store_true", help="Write/overwrite _canary_baseline.json.")
    ap.add_argument("--json-out", default=None, help="Optional path to write structured summary JSON.")
    args = ap.parse_args()

    ensure_canary_queries()
    medians = run_canary_bench(args.exe, args.repeat)
    ts = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")

    exe_path = (ROOT / args.exe) if not Path(args.exe).is_absolute() else Path(args.exe)
    exe_rel = to_rel_str(exe_path)

    append_log({
        "timestamp": ts,
        "window": args.window,
        "tag": args.tag,
        "exe": exe_rel,
        "dijkstra_ms": f"{medians['dijkstra']:.6f}",
        "astar_ms": f"{medians['astar']:.6f}",
        "bidir_ms": f"{medians['bidir']:.6f}",
    })

    print(
        f"[canary] window={args.window} tag={args.tag} "
        + " ".join(f"{a}={medians[a]:.4f}ms" for a in ALGOS)
    )

    if args.set_baseline or not CANARY_BASELINE.exists():
        save_baseline(medians, args.exe, args.repeat, args.window, args.tag, ts)

    baseline = load_baseline()
    baseline_drift: dict[str, float] = {}
    baseline_warn = False
    if baseline is not None:
        parts = []
        for a in ALGOS:
            d = rel_drift(medians[a], baseline[a])
            baseline_drift[a] = round(d, 6)
            parts.append(f"{a}={d * 100:+.2f}%")
            if abs(d) > BASELINE_WARN_LIMIT:
                baseline_warn = True
        print("[canary] vs baseline: " + " ".join(parts))
        if baseline_warn:
            print(
                f"[canary] WARNING: drift vs baseline exceeds {BASELINE_WARN_LIMIT * 100:.0f}%!",
                file=sys.stderr,
            )

    intra_drift: dict[str, float] = {}
    intra_exceeded = False
    if args.tag == "end":
        start_med = find_window_start(args.window)
        if start_med is None:
            print(f"[canary] WARNING: no 'start' record found for window={args.window}", file=sys.stderr)
        else:
            parts = []
            for a in ALGOS:
                d = rel_drift(medians[a], start_med[a])
                intra_drift[a] = round(d, 6)
                parts.append(f"{a}={d * 100:+.2f}%")
                if abs(d) > INTRA_DRIFT_LIMIT:
                    intra_exceeded = True
            print("[canary] end vs start: " + " ".join(parts))
            if intra_exceeded:
                print(
                    f"[canary] ERROR: intra-window drift exceeds {INTRA_DRIFT_LIMIT * 100:.0f}%! Window INVALID.",
                    file=sys.stderr,
                )

    if args.json_out:
        out_p = (ROOT / args.json_out) if not Path(args.json_out).is_absolute() else Path(args.json_out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        summary = {
            "timestamp": ts,
            "window": args.window,
            "tag": args.tag,
            "exe": exe_rel,
            "medians_ms": {a: round(medians[a], 6) for a in ALGOS},
            "drift_vs_baseline": baseline_drift,
            "baseline_warn": baseline_warn,
            "drift_vs_start": intra_drift,
            "valid": not intra_exceeded,
        }
        out_p.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    return 3 if intra_exceeded else 0


if __name__ == "__main__":
    raise SystemExit(main())
