"""Scaling figure + table from the final sweeps (MLP, two coverage modes).

Reads docs/results/hybrid_sweep.json and writes docs/figures/scaling.png plus
docs/results/scaling_summary.md.

Usage:
    python scripts/scaling_figure.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "docs" / "results"
FIG = ROOT / "docs" / "figures"

NAVY = "#1e3a5f"
TERRA = "#a16207"
OLIVE = "#4f6b57"
GREY = "#8a8477"

ORDER = ["Da Nang", "Ha Noi", "Ha Noi extended", "Northern Vietnam"]


def pick(rows, model, threshold):
    for r in rows:
        if r["model"] == model and abs(r["threshold_km"] - threshold) < 1e-9:
            return r
    return None


def main() -> None:
    data = json.loads((RES / "hybrid_sweep.json").read_text(encoding="utf-8"))

    table = ["# Scaling — MLP, hai chế độ phủ\n",
             "| Dataset | Đỉnh | Coverage | Net speedup | Tổng giảm | Median | p95 | Oracle |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for name in ORDER:
        block = data[name]
        for thr, label in ((0.8, "toàn bộ"), (10.0, "chỉ truy vấn > 10 km")):
            r = pick(block["rows"], "mlp", thr)
            if not r:
                continue
            table.append(
                f"| {name} | {block['nodes']:,} | {r['coverage_pct']:.0f}% ({label}) | "
                f"{r['net_speedup']:.3f} | {(1 - 1 / r['net_speedup']) * 100:+.1f}% | "
                f"{r['median_delta_pct']:+.1f}% | {r['p95_delta_pct']:+.1f}% | {r['oracle']:.3f} |")
    text = "\n".join(table) + "\n"
    (RES / "scaling_summary.md").write_text(text, encoding="utf-8")
    print(text)

    nodes = [data[n]["nodes"] for n in ORDER]
    labels = [f"{n.replace(' extended', chr(10) + 'extended')}\n{data[n]['nodes']//1000}k" for n in ORDER]
    full = [pick(data[n]["rows"], "mlp", 0.8) for n in ORDER]
    gated = [pick(data[n]["rows"], "mlp", 10.0) for n in ORDER]

    fig, axes = plt.subplots(1, 2, figsize=(9.8, 3.6))
    x = range(len(ORDER))

    ax = axes[0]
    ax.plot(x, [r["net_speedup"] for r in full], "o-", color=NAVY, label="selector, all queries")
    ax.plot(x, [r["net_speedup"] for r in gated], "s--", color=OLIVE, label="selector, only queries > 10 km")
    ax.plot(x, [r["oracle"] for r in full], "^:", color=TERRA, label="oracle")
    ax.axhline(1.0, color=GREY, linewidth=0.9)
    ax.set_xticks(list(x), labels, fontsize=8)
    ax.set_ylabel("net total-time speedup")
    ax.set_title("Where the selector pays", fontsize=10)
    ax.legend(frameon=False, fontsize=7.5, loc="upper left")

    ax = axes[1]
    width = 0.38
    ax.bar([i - width / 2 for i in x], [r["median_delta_pct"] for r in full], width,
           color=NAVY, label="median, all queries")
    ax.bar([i + width / 2 for i in x], [r["median_delta_pct"] for r in gated], width,
           color=OLIVE, label="median, > 10 km only")
    ax.axhline(0, color=GREY, linewidth=0.9)
    ax.set_xticks(list(x), labels, fontsize=8)
    ax.set_ylabel("median latency change vs best fixed (%)")
    ax.set_title("Cost of deciding: median", fontsize=10)
    ax.legend(frameon=False, fontsize=7.5)

    fig.tight_layout()
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / "scaling.png", dpi=170)
    print(f"Wrote {FIG / 'scaling.png'}")


if __name__ == "__main__":
    main()
