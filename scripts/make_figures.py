"""Generate the report figures from the current 3,000-query artefacts.

The old version read the 1,000-query files and the previous model directories;
this one takes the features and out-of-fold predictions explicitly so every
figure matches the numbers in the report.

Usage:
    python scripts/make_figures.py --city da_nang \
        --features data/processed/da_nang_features_3k.csv \
        --preds ml/models/da_nang_3k/oof_preds.csv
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
from sklearn.ensemble import RandomForestClassifier

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "docs" / "figures"
ALGOS = ("dijkstra", "astar", "bidir")
LABEL = {"dijkstra": "Dijkstra", "astar": "A*", "bidir": "Bidirectional"}
COLORS = {"dijkstra": "#1e3a5f", "astar": "#a16207", "bidir": "#4f6b57"}
CITY_NAME = {"da_nang": "Da Nang", "ha_noi": "Ha Noi", "ha_noi_big": "Ha Noi extended", "vn_north": "Northern Vietnam"}
plt.rcParams.update({"figure.dpi": 150, "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})


def feature_columns(df: pd.DataFrame) -> list[str]:
    skip = {"query_id", "source", "target", "bucket", "label", "best_ms", "second_ms", "margin",
            "path_length_m", "detour_ratio"}
    return [c for c in df.columns
            if c not in skip and not c.startswith(("t_", "nodes_")) and pd.api.types.is_numeric_dtype(df[c])]


def fig_runtime_box(df: pd.DataFrame, city: str) -> Path:
    buckets = ["near", "mid", "far"]
    fig, ax = plt.subplots(figsize=(6.4, 3.2))
    positions, data, colors = [], [], []
    for i, b in enumerate(buckets):
        sub = df[df.bucket == b]
        for j, a in enumerate(ALGOS):
            positions.append(i * 4 + j)
            data.append(sub[f"t_{a}"].to_numpy())
            colors.append(COLORS[a])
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


def fig_confusion(df: pd.DataFrame, preds: pd.DataFrame, city: str, model: str = "mlp") -> Path | None:
    if model not in preds.columns:
        return None
    merged = df[["query_id", "label"]].merge(preds[["query_id", model]], on="query_id", how="left")
    cm = pd.crosstab(merged.label.astype(str), merged[model].astype(str)).reindex(
        index=list(ALGOS), columns=list(ALGOS), fill_value=0)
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
    ax.set_title(f"Confusion matrix (OOF, MLP) — {CITY_NAME.get(city, city)}")
    fig.tight_layout()
    path = FIG / f"confusion_{city}.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def fig_importance(df: pd.DataFrame, city: str) -> Path:
    feats = feature_columns(df)
    X = df[feats].astype(float).fillna(0.0)
    y = df["label"].astype(str)
    rf = RandomForestClassifier(n_estimators=300, min_samples_leaf=3, class_weight="balanced",
                                n_jobs=-1, random_state=42)
    rf.fit(X, y)
    imp = pd.Series(rf.feature_importances_, index=feats).sort_values(ascending=False).head(12)
    fig, ax = plt.subplots(figsize=(5.0, 3.2))
    ax.barh(imp.index[::-1], imp.to_numpy()[::-1], color="#1e3a5f")
    ax.set_xlabel("importance (random forest)")
    ax.set_title(f"Feature importance — {CITY_NAME.get(city, city)}")
    fig.tight_layout()
    path = FIG / f"importance_{city}.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--city", required=True)
    ap.add_argument("--features", required=True)
    ap.add_argument("--preds", default=None)
    args = ap.parse_args()

    FIG.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(ROOT / args.features)
    made = [fig_runtime_box(df, args.city), fig_label_share(df, args.city), fig_importance(df, args.city)]
    if args.preds:
        preds = pd.read_csv(ROOT / args.preds)
        p = fig_confusion(df, preds, args.city)
        if p:
            made.append(p)
    for p in made:
        print("wrote", p.relative_to(ROOT))


if __name__ == "__main__":
    main()
