"""S09 helpers: hold2 integrity check (overlap, strata, length) and job-file generation.

Why: hold2/hold2u are the final-evaluation sets. They must share no (unordered) pair with
dev, hold1 or each other, otherwise the final score is contaminated. This script only
reads query files (no model, no evaluation of results).

Usage:
  python scripts/s09_hold2_tools.py integrity --out docs/results/hold2_integrity.json
  python scripts/s09_hold2_tools.py jobs
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from ml.graphs import ALL, path

ROOT = Path(__file__).resolve().parents[1]
JOBS = ROOT / "data" / "benchmarks" / "_jobs"
ALT_GRAPHS = ["da_nang", "ha_noi", "ha_noi_big"]
ALT_MODES = {"tpeak": "0.047059", "tinc": "0.04"}


def rel(p: Path) -> str:
    return Path(p).resolve().relative_to(ROOT).as_posix()


def pairs(df: pd.DataFrame) -> set[tuple[int, int]]:
    return {tuple(sorted(t)) for t in zip(df["source"], df["target"])}


def integrity(out: Path) -> dict:
    res = {}
    for g in ALL:
        sets = {}
        for k in ("dev_q", "hold1_q", "hold2_q", "hold2u_q"):
            p = path(g, k)
            if p.exists():
                sets[k] = pd.read_csv(p)
        h2, h2u = sets["hold2_q"], sets["hold2u_q"]
        entry = {
            "n_hold2": len(h2), "n_hold2u": len(h2u),
            "dup_within_hold2": len(h2) - len(pairs(h2)),
            "dup_within_hold2u": len(h2u) - len(pairs(h2u)),
            "self_pairs": int(((h2.source == h2.target).sum()) + ((h2u.source == h2u.target).sum())),
            "overlap": {},
            "buckets_hold2": h2["bucket"].value_counts().to_dict(),
            "buckets_hold2u": h2u["bucket"].value_counts().to_dict(),
            "mean_euclid_km_hold2": round(float(h2.euclidean_m.mean()) / 1000, 3),
            "mean_euclid_km_hold2u": round(float(h2u.euclidean_m.mean()) / 1000, 3),
        }
        for name, a in (("hold2", h2), ("hold2u", h2u)):
            for other, b in sets.items():
                if other in ("hold2_q", "hold2u_q") and other.startswith(name[:5]) and other == f"{name}_q":
                    continue
                entry["overlap"][f"{name}~{other}"] = len(pairs(a) & pairs(b))
        res[g] = entry
    out.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    return res


def jobs() -> None:
    JOBS.mkdir(parents=True, exist_ok=True)
    main = []
    for g in ALL:
        for kind in ("hold2", "hold2u"):
            main.append({"city": g, "queries": rel(path(g, f"{kind}_q")),
                         "out": rel(path(g, f"{kind}_runs")),
                         "algos": "dijkstra,astar,bidir", "repeat": 11})
    alt = []
    for g in ALT_GRAPHS:
        for mode, hs in ALT_MODES.items():
            alt.append({"city": f"{g}_{mode}", "queries": rel(path(g, "hold2_q")),
                        "out": f"data/benchmarks/{g}_{mode}_hold2_runs.csv",
                        "algos": "dijkstra,astar,bidir,alt_stale,alt_fresh", "repeat": 11,
                        "extra": ["--h-scale", hs,
                                  "--landmarks-stale", f"data/processed/{g}_tfree_landmarks.csv",
                                  "--landmarks-fresh", f"data/processed/{g}_{mode}_landmarks.csv"]})
    (JOBS / "S09_main.json").write_text(json.dumps(main, indent=2), encoding="utf-8")
    (JOBS / "S09_alt.json").write_text(json.dumps(alt, indent=2), encoding="utf-8")

    # dev500: first 500 dev queries with query_id % 6 == 0 (drift protocol).
    (ROOT / "data" / "benchmarks" / "_drift").mkdir(parents=True, exist_ok=True)
    drift = []
    for g in ALL:
        dev = pd.read_csv(path(g, "dev_q"))
        sub = dev[dev.query_id % 6 == 0].head(500)
        q = ROOT / "data" / "processed" / f"{g}_dev500_in_hold2_queries.csv"
        sub.to_csv(q, index=False)
        drift.append({"city": g, "queries": rel(q),
                      "out": f"data/benchmarks/_drift/{g}_dev500_in_hold2_window.csv",
                      "algos": "dijkstra,astar,bidir", "repeat": 11, "_n": len(sub)})
    for d in drift:
        d.pop("_n")
    (JOBS / "S09_dev500.json").write_text(json.dumps(drift, indent=2), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("integrity")
    a.add_argument("--out", default="docs/results/hold2_integrity.json")
    sp.add_parser("jobs")
    args = ap.parse_args()
    if args.cmd == "integrity":
        print(json.dumps(integrity(ROOT / args.out), indent=2, ensure_ascii=False))
    else:
        jobs()


if __name__ == "__main__":
    main()
