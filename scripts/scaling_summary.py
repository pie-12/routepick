"""Consolidate the three graph sizes into one scaling table and figure.

Reads docs/results/policy_<dataset>_3k.json (produced by ml/policy_report.py)
and writes docs/results/scaling_summary.md plus docs/figures/scaling.png.

Usage:
    python scripts/scaling_summary.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "docs" / "results"
FIG = ROOT / "docs" / "figures"

NAVY = "#1e3a5f"
TERRA = "#a16207"
OLIVE = "#4f6b57"
GREY = "#8a8477"

DATASETS = [
    ("da_nang_3k", "Da Nang", 24576),
    ("ha_noi_3k", "Ha Noi", 50909),
    ("ha_noi_big_3k", "Ha Noi extended", 116073),
]


def load(slug: str):
    path = RES / f"policy_{slug}.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return {p["policy"]: p for p in data["policies"]}


def util(block, block_size):
    return np.nan


def fmt(v, digits=3):
    return "—" if v is None else f"{v:.{digits}f}"


def main() -> None:
    rows = []
    for slug, name, nodes in DATASETS:
        pol = load(slug)
        if pol is None:
            print(f"skip {slug}: missing")
            continue
        models = {k: v for k, v in pol.items() if not k.startswith(("always_", "oracle"))}
        best_name = max(models, key=lambda k: models[k]["speedup_total"])
        best = models[best_name]
        base_name = min(("always_dijkstra", "always_astar", "always_bidir"),
                        key=lambda k: pol[k]["total_ms"])
        rows.append({
            "name": name,
            "nodes": nodes,
            "policy": best_name,
            "speedup": best["speedup_total"],
            "ci": best["speedup_total_ci95"],
            "median_delta": best["median_improvement_pct"],
            "p95_ms": best["p95_ms"],
            "base": base_name.replace("always_", ""),
            "base_p95": pol[base_name]["p95_ms"],
            "oracle": pol["oracle"]["speedup_total"],
            "median_ms": best["median_ms"],
            "base_median": pol[base_name]["median_ms"],
        })

    lines = ["# Scaling summary (3,000 queries per dataset)\n",
             "| Graph | Nodes | Best fixed | Policy | Net speedup | 95% CI | Median vs fixed | p95 vs fixed | Oracle | Gap captured |",
             "|---|---:|---|---|---:|---|---:|---:|---:|---:|"]
    for r in rows:
        gap = (r["speedup"] - 1) / (r["oracle"] - 1) * 100 if r["oracle"] > 1 else float("nan")
        lines.append(
            f"| {r['name']} | {r['nodes']:,} | {r['base']} | {r['policy']} | {fmt(r['speedup'])} | "
            f"[{fmt(r['ci'][0])}; {fmt(r['ci'][1])}] | {r['median_delta']:+.1f}% | "
            f"{fmt(r['p95_ms'],2)} vs {fmt(r['base_p95'],2)} ms | {fmt(r['oracle'])} | {gap:.0f}% |"
        )
    text = "\n".join(lines) + "\n"
    (RES / "scaling_summary.md").write_text(text, encoding="utf-8")
    print(text)

    # figure
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.4))
    x = np.arange(len(rows))
    labels = [f"{r['name']}\n{r['nodes']//1000}k nodes" for r in rows]

    ax = axes[0]
    ax.plot(x, [r["speedup"] for r in rows], "o-", color=NAVY, label="selector (net)")
    ax.plot(x, [r["oracle"] for r in rows], "o--", color=TERRA, label="oracle")
    ax.axhline(1.0, color=GREY, linewidth=0.9)
    ax.set_xticks(x, labels, fontsize=8)
    ax.set_ylabel("total-time speedup vs best fixed")
    ax.set_title("Selector value grows with graph size", fontsize=10)
    ax.legend(frameon=False, fontsize=8)

    ax = axes[1]
    width = 0.36
    ax.bar(x - width / 2, [r["median_delta"] for r in rows], width, color=NAVY, label="median latency")
    p95_delta = [(r["base_p95"] - r["p95_ms"]) / r["base_p95"] * 100 for r in rows]
    ax.bar(x + width / 2, p95_delta, width, color=OLIVE, label="p95 latency")
    ax.axhline(0, color=GREY, linewidth=0.9)
    ax.set_xticks(x, labels, fontsize=8)
    ax.set_ylabel("% improvement (positive = faster)")
    ax.set_title("Latency: median and tail", fontsize=10)
    ax.legend(frameon=False, fontsize=8)

    fig.tight_layout()
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / "scaling.png", dpi=170)
    print(f"Wrote {FIG / 'scaling.png'}")


if __name__ == "__main__":
    main()
