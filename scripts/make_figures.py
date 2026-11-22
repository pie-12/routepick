"""Generate the report figures from the artefacts in data/ and docs/results/.

Usage:
    python scripts/make_figures.py --city da_nang
Writes PNGs into docs/figures/.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "docs" / "figures"
ALGOS = ("dijkstra", "astar", "bidir")
LABEL = {"dijkstra": "Dijkstra", "astar": "A*", "bidir": "Bidirectional"}
COLORS = {"dijkstra": "#1e3a5f", "astar": "#a16207", "bidir": "#4f6b57"}
CITY_NAME = {"da_nang": "Da Nang", "ha_noi": "Ha Noi"}
plt.rcParams.update({"figure.dpi": 150, "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})


def fig_runtime_box(df: pd.DataFrame, city: str) -> Path:
    buckets = ["near", "mid", "far"]
    fig, ax = plt.subplots(figsize=(6.4, 3.2))
    positions, data, colors, labels = [], [], [], []
    for i, b in enumerate(buckets):
        sub = df[df.bucket == b]
        for j, a in enumerate(ALGOS):
            positions.append(i * 4 + j)
            data.append(sub[f"t_{a}"].to_numpy())
            colors.append(COLORS[a])
            labels.append(a)
    bp = ax.boxplot(data, positions=positions, widths=0.7, patch_artist=True, showfliers=False,
                    medianprops={"color": "#0b1020", "linewidth": 1.2})
    for patch, c in zip(bp["boxes"], colors):
        patch.set_facecolor(c)
        patch.set_alpha(0.85)
    ax.set_yscale("log")
    ax.set_xticks([i * 4 + 1 for i in range(3)])
    ax.set_xticklabels(["near (<2 km)", "mid (2–10 km)", "far (>10 km)"])
    ax.set_ylabel("runtime (ms, log scale)")
    ax.set_title(f"Runtime by distance bucket — {CITY_NAME.get(city, city)}")
    handles = [plt.Rectangle((0, 0), 1, 1, color=COLORS[a]) for a in ALGOS]
    ax.legend(handles, [LABEL[a] for a in ALGOS], frameon=False, ncols=3, loc="upper left")
    fig.tight_layout()
    path = FIG / f"runtime_by_bucket_{city}.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def fig_label_share(df: pd.DataFrame, city: str) -> Path:
    order = ["near", "mid", "far"]
    share = (df.groupby(["bucket", "label"]).size().unstack(fill_value=0)
             .reindex(order)[list(ALGOS)])
    share = share.div(share.sum(axis=1), axis=0)
    fig, ax = plt.subplots(figsize=(5.2, 3.0))
    bottom = np.zeros(len(share))
    for a in ALGOS:
        ax.bar(share.index, share[a], bottom=bottom, color=COLORS[a], label=LABEL[a], width=0.6)
        bottom += share[a].to_numpy()
    ax.set_ylim(0, 1)
    ax.set_ylabel("share of queries")
    ax.set_xticks(range(3), ["near", "mid", "far"])
    ax.set_title(f"Fastest algorithm by bucket — {CITY_NAME.get(city, city)}")
    ax.legend(frameon=False, ncols=3, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    fig.tight_layout()
    path = FIG / f"label_share_{city}.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def fig_speedup(city: str) -> Path | None:
    metrics_path = ROOT / "ml" / "models" / city / "metrics.json"
    if not metrics_path.exists():
        return None
    m = json.loads(metrics_path.read_text(encoding="utf-8"))
    rows = []
    for a in ALGOS:
        b = m.get("baselines", {}).get(f"always_{a}")
        if b:
            rows.append((f"always {LABEL[a]}", b["mean_speedup_vs_best_fixed"]))
    for name in ("logreg", "rf", "histgb", "mlp", "reg_histgb", "rule_euclidean"):
        if name in m:
            rows.append((name, m[name]["mean_speedup_vs_best_fixed"]))
    oracle = next((v.get("oracle_speedup_vs_best_fixed") for k, v in m.items() if isinstance(v, dict) and v.get("oracle_speedup_vs_best_fixed")), None)

    rows.sort(key=lambda r: r[1])
    fig, ax = plt.subplots(figsize=(6.0, 3.4))
    colors = ["#b9b09c" if not r[0].startswith(("histgb", "rf", "logreg", "mlp", "reg", "rule")) else "#1e3a5f" for r in rows]
    ax.barh([r[0] for r in rows], [r[1] for r in rows], color=colors)
    if oracle:
        ax.axvline(oracle, color="#a16207", linestyle="--", linewidth=1.2, label=f"oracle = {oracle:.3f}×")
        ax.legend(frameon=False, loc="lower right")
    ax.axvline(1.0, color="#c8c0ae", linewidth=0.8)
    ax.set_xlabel("speedup vs the best fixed algorithm")
    ax.set_title(f"Mean speedup by policy — {CITY_NAME.get(city, city)}")
    fig.tight_layout()
    path = FIG / f"speedup_{city}.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def fig_confusion(city: str) -> Path | None:
    proba_path = ROOT / "ml" / "models" / city / "oof_proba.csv"
    if not proba_path.exists():
        return None
    df = pd.read_csv(proba_path)
    pred = df[list(ALGOS)].to_numpy().argmax(axis=1)
    pred = np.array(ALGOS)[pred]
    cm = pd.crosstab(pd.Series(df.label, name="true"), pd.Series(pred, name="pred")).reindex(
        index=list(ALGOS), columns=list(ALGOS), fill_value=0
    )
    fig, ax = plt.subplots(figsize=(3.6, 3.0))
    im = ax.imshow(cm.to_numpy(), cmap="Blues")
    ax.set_xticks(range(3), [LABEL[a] for a in ALGOS], rotation=20, ha="right")
    ax.set_yticks(range(3), [LABEL[a] for a in ALGOS])
    ax.set_xlabel("predicted")
    ax.set_ylabel("actual fastest")
    for i in range(3):
        for j in range(3):
            ax.text(j, i, cm.iat[i, j], ha="center", va="center",
                    color="white" if cm.iat[i, j] > cm.to_numpy().max() * 0.55 else "#0b1020")
    ax.set_title(f"Confusion matrix (OOF) — {CITY_NAME.get(city, city)}")
    fig.tight_layout()
    path = FIG / f"confusion_{city}.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def fig_risk_coverage(city: str) -> Path | None:
    path_csv = ROOT / "docs" / "results" / f"selective_{city}.csv"
    if not path_csv.exists():
        return None
    d = pd.read_csv(path_csv)
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 2.9))
    ax = axes[0]
    ax.plot(d.coverage, d.speedup_vs_fallback_all, color="#1e3a5f", label="all queries")
    ax.plot(d.coverage, d.speedup_vs_fallback_covered, color="#4f6b57", label="decided only")
    ax.set_xlabel("coverage")
    ax.set_ylabel("speedup vs fallback")
    ax.set_title("Coverage vs speedup")
    ax.legend(frameon=False)

    ax = axes[1]
    ax.plot(d.coverage, d.p95_slowdown, color="#a16207", label="p95 slowdown")
    ax.set_xlabel("coverage")
    ax.set_ylabel("slowdown vs fallback (×)")
    ax.set_title("Risk as coverage grows")
    ax.invert_xaxis()
    fig.tight_layout()
    path = FIG / f"risk_coverage_{city}.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def fig_importance(city: str) -> Path | None:
    path_json = ROOT / "ml" / "models" / city / "feature_importance.json"
    if not path_json.exists():
        return None
    imp = json.loads(path_json.read_text(encoding="utf-8"))
    top = dict(list(imp.items())[:12])
    fig, ax = plt.subplots(figsize=(5.0, 3.2))
    ax.barh(list(top.keys())[::-1], list(top.values())[::-1], color="#1e3a5f")
    ax.set_xlabel("importance")
    ax.set_title(f"Feature importance — {CITY_NAME.get(city, city)}")
    fig.tight_layout()
    path = FIG / f"importance_{city}.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--city", default="da_nang")
    args = ap.parse_args()
    FIG.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(ROOT / "data" / "processed" / f"{args.city}_features.csv")
    made = [
        fig_runtime_box(df, args.city),
        fig_label_share(df, args.city),
        fig_speedup(args.city),
        fig_confusion(args.city),
        fig_risk_coverage(args.city),
        fig_importance(args.city),
    ]
    for p in made:
        if p:
            print("wrote", p.relative_to(ROOT))


if __name__ == "__main__":
    main()
