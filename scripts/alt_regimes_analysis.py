"""Analyze stale vs fresh ALT regimes across 3 graphs x 2 dynamic time-weight modes.

Why: Evaluates whether stale ALT (landmarks computed on free-flow travel time) still
dominates A* and Bidirectional Dijkstra under peak congestion (tpeak) and localized
incidents (tinc), measures headroom recovery in portfolio-3 vs portfolio-5, tests a
5-fold OOF MLP 64-32 selector with and without the 10 km gate (c = 0.051 ms), and
compares fresh landmark recomputation cost against per-1,000-query runtime savings.

Inputs:
    data/processed/<g>_<mode>_dev_features.csv
    data/processed/<g>_tfree_landmarks.csv
    data/processed/<g>_<mode>_landmarks.csv
    docs/results/landmark_recompute_time.json

Outputs:
    docs/results/alt_regimes_dev.json
    docs/results/alt_regimes_dev.md
    docs/figures/alt_regimes.png
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score
from sklearn.model_selection import KFold, StratifiedKFold
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.graphs import GRAPHS

TARGET_GRAPHS = ("da_nang", "ha_noi", "ha_noi_big")
TARGET_MODES = ("tpeak", "tinc")
PORTFOLIO_3 = ("dijkstra", "astar", "bidir")
PORTFOLIO_5 = ("dijkstra", "astar", "bidir", "alt_stale", "alt_fresh")

GATE_KM = 10.0
OVERHEAD_MS = 0.051
SEED = 42
BOOT_N = 2000
BOOT_SEED = 7
FOLDS = 5

NON_FEATURE = {
    "query_id", "source", "target", "bucket", "label", "best_ms", "second_ms", "margin",
    "path_length_m", "detour_ratio", "oracle_speedup",
}


def git_commit() -> str:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        )
        return out.strip()
    except Exception:
        return "unknown"


def feature_columns(df: pd.DataFrame) -> list[str]:
    return [
        c for c in df.columns
        if c not in NON_FEATURE
        and not c.startswith("t_")
        and not c.startswith("nodes_")
        and pd.api.types.is_numeric_dtype(df[c])
    ]


def boot_ci(num: np.ndarray, den: np.ndarray, n_boot: int = BOOT_N, seed: int = BOOT_SEED) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(num), size=(n_boot, len(num)))
    ratios = num[idx].sum(axis=1) / den[idx].sum(axis=1)
    return float(np.quantile(ratios, 0.025)), float(np.quantile(ratios, 0.975))


def compute_landmark_lb(lm_path: Path, sources: np.ndarray, targets: np.ndarray) -> np.ndarray:
    """Directed bidirectional landmark lower bound: max_i max(d(L_i,t)-d(L_i,s), d(s,L_i)-d(t,L_i), 0)."""
    lm = pd.read_csv(lm_path).set_index("node")
    out_cols = [c for c in lm.columns if c.endswith("_out")]
    k = len(out_cols)
    lb_max = np.zeros(len(sources), dtype=float)
    for i in range(k):
        o = lm[f"l{i}_out"].to_numpy(dtype=float)
        inn = lm[f"l{i}_in"].to_numpy(dtype=float)
        cur = np.maximum(np.maximum(o[targets] - o[sources], inn[sources] - inn[targets]), 0.0)
        lb_max = np.maximum(lb_max, cur)
    return lb_max


def evaluate_portfolio(
    df: pd.DataFrame,
    feats: list[str],
    algos: tuple[str, ...],
    seed: int = SEED,
    folds: int = FOLDS,
) -> dict:
    t_map = {a: df[f"t_{a}"].to_numpy(dtype=float) for a in algos}
    mat = np.column_stack([t_map[a] for a in algos])
    totals_ms = {a: float(t_map[a].sum()) for a in algos}
    medians_ms = {a: float(np.median(t_map[a])) for a in algos}
    means_ms = {a: float(np.mean(t_map[a])) for a in algos}

    best_idx_per_q = np.argmin(mat, axis=1)
    y = np.array([algos[i] for i in best_idx_per_q], dtype=str)
    win_pct = {a: float(np.mean(y == a) * 100.0) for a in algos}

    base_name = min(totals_ms, key=totals_ms.get)
    base = t_map[base_name]
    oracle = mat.min(axis=1)

    base_sum = float(base.sum())
    oracle_sum = float(oracle.sum())
    headroom = float(1.0 - oracle_sum / base_sum) if base_sum > 0 else 0.0

    X = df[feats].astype(float).fillna(0.0).to_numpy()
    km = df["euclidean_m"].to_numpy(dtype=float) / 1000.0

    # 5-fold OOF with v1 MLP 64-32
    unique_classes, counts = np.unique(y, return_counts=True)
    if len(unique_classes) == 1:
        oof_pred = np.full(len(y), unique_classes[0], dtype=object)
        cv_mode = "constant_single_class"
    else:
        if int(counts.min()) >= folds:
            splitter = StratifiedKFold(n_splits=folds, shuffle=True, random_state=seed)
            split_iter = splitter.split(X, y)
            cv_mode = "StratifiedKFold"
        else:
            splitter = KFold(n_splits=folds, shuffle=True, random_state=seed)
            split_iter = splitter.split(X)
            cv_mode = "KFold_rare_class_fallback"

        oof_pred = np.empty(len(y), dtype=object)
        for tr, te in split_iter:
            tr_classes = np.unique(y[tr])
            if len(tr_classes) == 1:
                oof_pred[te] = tr_classes[0]
            else:
                model = Pipeline([
                    ("scale", StandardScaler()),
                    ("model", MLPClassifier(
                        hidden_layer_sizes=(64, 32),
                        max_iter=1500,
                        early_stopping=True,
                        random_state=seed,
                    )),
                ])
                model.fit(X[tr], y[tr])
                oof_pred[te] = model.predict(X[te])

    oof_pred = oof_pred.astype(str)
    acc = float(accuracy_score(y, oof_pred))
    algo_to_i = {a: i for i, a in enumerate(algos)}
    model_time = mat[np.arange(len(y)), np.array([algo_to_i[p] for p in oof_pred])]

    def summarize_policy(policy_raw: np.ndarray, cost_vec: np.ndarray) -> dict:
        net_vec = policy_raw + cost_vec
        pol_sum = float(policy_raw.sum())
        net_sum = float(net_vec.sum())
        cost_sum = float(cost_vec.sum())
        net_speedup = float(base_sum / net_sum)
        ci_lo, ci_hi = boot_ci(base, net_vec)
        gap = base_sum - oracle_sum
        phi = float((base_sum - pol_sum) / gap) if gap > 1e-12 else 0.0
        rho = float(cost_sum / base_sum) if base_sum > 0 else 0.0
        return {
            "net_speedup": net_speedup,
            "ci_95": [ci_lo, ci_hi],
            "time_reduction_pct": float((1.0 - net_sum / base_sum) * 100.0),
            "h": headroom,
            "phi": phi,
            "rho": rho,
            "phi_h_minus_rho": float(phi * headroom - rho),
            "raw_policy_total_ms": pol_sum,
            "decision_cost_total_ms": cost_sum,
            "net_total_ms": net_sum,
            "W_T_L": [
                int(np.sum(net_vec < base - 1e-9)),
                int(np.sum(np.abs(net_vec - base) <= 1e-9)),
                int(np.sum(net_vec > base + 1e-9)),
            ],
        }

    # Ungated (G0)
    ungated = summarize_policy(model_time, np.full(len(y), OVERHEAD_MS, dtype=float))

    # Gated 10 km (G1)
    gate_mask = km >= GATE_KM
    gated_raw = np.where(gate_mask, model_time, base)
    gated_cost = np.where(gate_mask, OVERHEAD_MS, 0.0)
    gated = summarize_policy(gated_raw, gated_cost)
    gated["coverage_pct"] = float(gate_mask.mean() * 100.0)

    return {
        "algos": list(algos),
        "n_queries": int(len(df)),
        "total_ms": totals_ms,
        "median_ms": medians_ms,
        "mean_ms": means_ms,
        "win_pct": win_pct,
        "best_fixed": base_name,
        "best_fixed_total_ms": base_sum,
        "oracle_total_ms": oracle_sum,
        "headroom": headroom,
        "headroom_pct": headroom * 100.0,
        "oracle_speedup": float(base_sum / oracle_sum) if oracle_sum > 0 else 1.0,
        "cv_mode": cv_mode,
        "oof_accuracy": acc,
        "predicted_mix": {a: int(np.sum(oof_pred == a)) for a in algos},
        "ungated": ungated,
        "gated_10km": gated,
    }


def make_figure(records: list[dict], out_path: Path) -> None:
    labels = [f"{r['graph']}\n({r['mode']})" for r in records]
    x = np.arange(len(records))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.5, 5.6), gridspec_kw={"width_ratios": [1.45, 1.0]})

    # Panel A: Total runtime (seconds) per algorithm
    algos_order = ["dijkstra", "astar", "bidir", "alt_stale", "alt_fresh"]
    algo_labels = {
        "dijkstra": "Dijkstra",
        "astar": "A*",
        "bidir": "Bidirectional",
        "alt_stale": "ALT (stale)",
        "alt_fresh": "ALT (fresh)",
    }
    colors = {
        "dijkstra": "#64748b",
        "astar": "#2563eb",
        "bidir": "#0ea5e9",
        "alt_stale": "#f59e0b",
        "alt_fresh": "#10b981",
    }
    width = 0.16
    for idx, a in enumerate(algos_order):
        vals_s = [r["portfolio_5"]["total_ms"][a] / 1000.0 for r in records]
        offset = (idx - 2) * width
        ax1.bar(x + offset, vals_s, width=width, label=algo_labels[a], color=colors[a], edgecolor="white", linewidth=0.5)

    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=9)
    ax1.set_ylabel("Tổng thời gian trên 3.000 truy vấn (giây)", fontsize=10)
    ax1.set_title("Tổng thời gian chạy theo đồ thị và chế độ trọng số", fontsize=11, fontweight="bold")
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.legend(frameon=True, fontsize=8.5, ncol=2)

    # Panel B: Headroom portfolio 3 vs portfolio 5
    h3 = [r["portfolio_3"]["headroom_pct"] for r in records]
    h5 = [r["portfolio_5"]["headroom_pct"] for r in records]
    ax2.plot(x, h3, marker="o", linewidth=2.2, markersize=7, color="#2563eb", label="Portfolio 3 (Dijkstra, A*, Bidir)")
    ax2.plot(x, h5, marker="s", linewidth=2.2, markersize=7, color="#d97706", label="Portfolio 5 (+ ALT stale, ALT fresh)")
    ax2.axhline(0.4, color="#94a3b8", linestyle=":", linewidth=1.3, label="Tham chiếu chiều dài 116k (0,4%)")

    for xi, y3, y5 in zip(x, h3, h5):
        ax2.annotate(f"{y3:.1f}%", (xi, y3), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8, color="#1d4ed8")
        ax2.annotate(f"{y5:.1f}%", (xi, y5), textcoords="offset points", xytext=(0, -13), ha="center", fontsize=8, color="#b45309")

    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=9)
    ax2.set_ylabel("Headroom h = 1 − oracle / baseline (%)", fontsize=10)
    ax2.set_title("Headroom: Portfolio 3 vs Portfolio 5", fontsize=11, fontweight="bold")
    ax2.set_ylim(bottom=0, top=max(max(h3), max(h5)) * 1.22 + 2.0)
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    ax2.legend(frameon=True, fontsize=8.5, loc="best")

    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def fmt_ci(ci: list[float]) -> str:
    return f"[{ci[0]:.3f}; {ci[1]:.3f}]"


def render_markdown(payload: dict) -> str:
    recs = payload["combinations"]

    # Build answers to the 4 mandatory questions verbatim at the top
    q1_parts = [
        f"`{r['graph']}_{r['mode']}`: **{r['alt_vs_astar']['stale_total_ratio']:.2f}×**"
        for r in recs
    ]
    q1_min = min(r["alt_vs_astar"]["stale_total_ratio"] for r in recs)
    q1_max = max(r["alt_vs_astar"]["stale_total_ratio"] for r in recs)

    q2_parts = [
        f"`{r['graph']}_{r['mode']}`: **{r['portfolio_5']['headroom_pct']:.2f}%**"
        for r in recs
    ]
    q2_min = min(r["portfolio_5"]["headroom_pct"] for r in recs)
    q2_max = max(r["portfolio_5"]["headroom_pct"] for r in recs)

    q3_gated_parts = [
        f"`{r['graph']}_{r['mode']}` (base={r['portfolio_5']['best_fixed']}): "
        f"gated **{r['portfolio_5']['gated_10km']['net_speedup']:.4f}** {fmt_ci(r['portfolio_5']['gated_10km']['ci_95'])}, "
        f"ungated **{r['portfolio_5']['ungated']['net_speedup']:.4f}** {fmt_ci(r['portfolio_5']['ungated']['ci_95'])}"
        for r in recs
    ]
    n_gt1_gated = sum(1 for r in recs if r["portfolio_5"]["gated_10km"]["net_speedup"] > 1.0)
    n_ci_gt1_gated = sum(1 for r in recs if r["portfolio_5"]["gated_10km"]["ci_95"][0] > 1.0)
    n_gt1_ungated = sum(1 for r in recs if r["portfolio_5"]["ungated"]["net_speedup"] > 1.0)
    n_ci_gt1_ungated = sum(1 for r in recs if r["portfolio_5"]["ungated"]["ci_95"][0] > 1.0)

    q4_parts = []
    for r in recs:
        rc = r["recompute_tradeoff"]
        be_str = f"{rc['breakeven_queries']:,.0f} truy vấn" if rc["breakeven_queries"] is not None else "không hoà vốn (fresh không nhanh hơn)"
        q4_parts.append(
            f"`{r['graph']}_{r['mode']}`: tiết kiệm **{rc['saved_s_per_1k']:.3f} s / 1.000 truy vấn** "
            f"so với chi phí tính lại **{rc['recompute_s']:.3f} s** (hoà vốn sau {be_str})"
        )

    lines: list[str] = []
    lines.append("# Phân tích ALT lỗi thời (stale vs fresh) trên tập dev — S06\n")
    lines.append(f"- Commit: `{payload['git_commit']}` · Seed: `{payload['config']['seed']}` · Bootstrap: `{payload['config']['boot_n']}` lần (seed `{payload['config']['boot_seed']}`) · Cổng: `{payload['config']['gate_km']:.0f} km` · Chi phí quyết định: `{payload['config']['overhead_ms']:.3f} ms`.")
    lines.append("- Nguồn dữ liệu: `data/benchmarks/<g>_<mode>_dev_runs.csv`, `data/processed/<g>_<mode>_dev_features.csv`, `docs/results/landmark_recompute_time.json`.\n")

    lines.append("## Trả lời bốn câu hỏi trọng tâm\n")
    lines.append(
        f"1. **Khi landmark lỗi thời, ALT còn nhanh hơn A* bao nhiêu lần (tổng thời gian) ở từng tổ hợp?**  \n"
        f"   Dao động **{q1_min:.2f}× – {q1_max:.2f}×** theo từng tổ hợp: " + "; ".join(q1_parts) + "."
    )
    lines.append(
        f"2. **Headroom của portfolio 5 là bao nhiêu (so với 0,4% ở chế độ chiều dài, 116k)?**  \n"
        f"   Headroom portfolio 5 nằm trong khoảng **{q2_min:.2f}% – {q2_max:.2f}%** (so với mốc 0,4% ở chế độ chiều dài 116k): "
        + "; ".join(q2_parts) + "."
    )
    lines.append(
        f"3. **Bộ chọn có net > 1 so với baseline mạnh nhất (kể cả ALT) không? CI?**  \n"
        f"   Với cổng 10 km: **{n_gt1_gated}/6** tổ hợp có `net > 1` (**{n_ci_gt1_gated}/6** có cận dưới CI 95% > 1). "
        f"Không cổng: **{n_gt1_ungated}/6** tổ hợp có `net > 1` (**{n_ci_gt1_ungated}/6** có cận dưới CI 95% > 1). Chi tiết: "
        + "; ".join(q3_gated_parts) + "."
    )
    lines.append(
        f"4. **`alt_fresh` có đáng tính lại không (tiết kiệm trên 1.000 truy vấn so với giây tính lại)?**  \n"
        + "; ".join(q4_parts) + ".\n"
    )

    lines.append("## 1. Tổng thời gian, tỉ số ALT/A* và độ chặt landmark\n")
    lines.append(
        "| Đồ thị | Chế độ | Dijkstra (s) | A* (s) | Bidir (s) | ALT stale (s) | ALT fresh (s) | "
        "ALT_stale/A* (tổng / med) | ALT_fresh/A* (tổng / med) | Độ chặt `lb/d` stale | Độ chặt `lb/d` fresh |"
    )
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in recs:
        t = r["portfolio_5"]["total_ms"]
        av = r["alt_vs_astar"]
        tg = r["landmark_tightness"]
        lines.append(
            f"| `{r['graph']}` | `{r['mode']}` | {t['dijkstra']/1000:.3f} | {t['astar']/1000:.3f} | "
            f"{t['bidir']/1000:.3f} | {t['alt_stale']/1000:.3f} | {t['alt_fresh']/1000:.3f} | "
            f"{av['stale_total_ratio']:.2f}× / {av['stale_median_ratio']:.2f}× | "
            f"{av['fresh_total_ratio']:.2f}× / {av['fresh_median_ratio']:.2f}× | "
            f"{tg['stale_median']:.4f} | {tg['fresh_median']:.4f} |"
        )

    lines.append("\n## 2. Tỉ lệ thắng từng thuật toán (% truy vấn, portfolio 5)\n")
    lines.append("| Đồ thị | Chế độ | Dijkstra | A* | Bidir | ALT stale | ALT fresh | Best fixed (P3) | Best fixed (P5) |")
    lines.append("|---|---|---:|---:|---:|---:|---:|---|---|")
    for r in recs:
        w = r["portfolio_5"]["win_pct"]
        lines.append(
            f"| `{r['graph']}` | `{r['mode']}` | {w['dijkstra']:.2f}% | {w['astar']:.2f}% | "
            f"{w['bidir']:.2f}% | {w['alt_stale']:.2f}% | {w['alt_fresh']:.2f}% | "
            f"`{r['portfolio_3']['best_fixed']}` | `{r['portfolio_5']['best_fixed']}` |"
        )

    lines.append("\n## 3. Headroom và bộ chọn MLP 64–32 (5-fold OOF, c = 0,051 ms)\n")
    lines.append("### Portfolio 5 (`dijkstra, astar, bidir, alt_stale, alt_fresh`)\n")
    lines.append(
        "| Đồ thị | Chế độ | Baseline | Headroom h | OOF Acc | Net không cổng (CI 95%) | φ / ρ (G0) | "
        "Net cổng 10 km (CI 95%) | φ / ρ (G1) | Coverage |"
    )
    lines.append("|---|---|---|---:|---:|---|---:|---|---:|---:|")
    for r in recs:
        p5 = r["portfolio_5"]
        g0 = p5["ungated"]
        g1 = p5["gated_10km"]
        lines.append(
            f"| `{r['graph']}` | `{r['mode']}` | `{p5['best_fixed']}` | {p5['headroom_pct']:.2f}% | "
            f"{p5['oof_accuracy']*100:.1f}% | {g0['net_speedup']:.4f} {fmt_ci(g0['ci_95'])} | "
            f"{g0['phi']:.3f} / {g0['rho']:.3f} | {g1['net_speedup']:.4f} {fmt_ci(g1['ci_95'])} | "
            f"{g1['phi']:.3f} / {g1['rho']:.3f} | {g1['coverage_pct']:.1f}% |"
        )

    lines.append("\n### Portfolio 3 (`dijkstra, astar, bidir`) — đối chiếu\n")
    lines.append(
        "| Đồ thị | Chế độ | Baseline | Headroom h | OOF Acc | Net không cổng (CI 95%) | φ / ρ (G0) | "
        "Net cổng 10 km (CI 95%) | φ / ρ (G1) | Coverage |"
    )
    lines.append("|---|---|---|---:|---:|---|---:|---|---:|---:|")
    for r in recs:
        p3 = r["portfolio_3"]
        g0 = p3["ungated"]
        g1 = p3["gated_10km"]
        lines.append(
            f"| `{r['graph']}` | `{r['mode']}` | `{p3['best_fixed']}` | {p3['headroom_pct']:.2f}% | "
            f"{p3['oof_accuracy']*100:.1f}% | {g0['net_speedup']:.4f} {fmt_ci(g0['ci_95'])} | "
            f"{g0['phi']:.3f} / {g0['rho']:.3f} | {g1['net_speedup']:.4f} {fmt_ci(g1['ci_95'])} | "
            f"{g1['phi']:.3f} / {g1['rho']:.3f} | {g1['coverage_pct']:.1f}% |"
        )

    lines.append("\n## 4. Chi phí tính lại landmark (`fresh` vs `stale`)\n")
    lines.append(
        "| Đồ thị | Chế độ | Tính lại landmark (s) | Trung bình `alt_stale` (ms) | Trung bình `alt_fresh` (ms) | "
        "Tiết kiệm / 1.000 truy vấn (s) | Ngưỡng hoà vốn (truy vấn) |"
    )
    lines.append("|---|---|---:|---:|---:|---:|---:|")
    for r in recs:
        rc = r["recompute_tradeoff"]
        be_str = f"{rc['breakeven_queries']:,.0f}" if rc["breakeven_queries"] is not None else "—"
        lines.append(
            f"| `{r['graph']}` | `{r['mode']}` | {rc['recompute_s']:.4f} | "
            f"{rc['mean_stale_ms']:.4f} | {rc['mean_fresh_ms']:.4f} | "
            f"{rc['saved_s_per_1k']:+.4f} | {be_str} |"
        )

    lines.append("\n![So sánh tổng thời gian và headroom ALT regimes](../figures/alt_regimes.png)\n")
    return "\n".join(lines) + "\n"


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Analyze stale vs fresh ALT regimes on dev splits.")
    ap.add_argument("--processed-dir", default="data/processed")
    ap.add_argument("--recompute-json", default="docs/results/landmark_recompute_time.json")
    ap.add_argument("--out-json", default="docs/results/alt_regimes_dev.json")
    ap.add_argument("--out-md", default="docs/results/alt_regimes_dev.md")
    ap.add_argument("--out-fig", default="docs/figures/alt_regimes.png")
    return ap.parse_args()


def main() -> None:
    args = parse_args()
    proc_dir = ROOT / args.processed_dir
    recompute_data = json.loads((ROOT / args.recompute_json).read_text(encoding="utf-8"))
    recompute_secs = recompute_data["recompute_seconds"]

    records: list[dict] = []
    for g in TARGET_GRAPHS:
        for mode in TARGET_MODES:
            feat_path = proc_dir / f"{g}_{mode}_dev_features.csv"
            if not feat_path.exists():
                raise SystemExit(f"Missing feature file: {feat_path}")

            df = pd.read_csv(feat_path)
            feats = feature_columns(df)

            p5 = evaluate_portfolio(df, feats, PORTFOLIO_5)
            p3 = evaluate_portfolio(df, feats, PORTFOLIO_3)

            t_astar = df["t_astar"].to_numpy(dtype=float)
            t_stale = df["t_alt_stale"].to_numpy(dtype=float)
            t_fresh = df["t_alt_fresh"].to_numpy(dtype=float)

            alt_vs_astar = {
                "stale_total_ratio": float(t_astar.sum() / t_stale.sum()),
                "stale_median_ratio": float(np.median(t_astar) / np.median(t_stale)),
                "stale_per_query_median_ratio": float(np.median(t_astar / np.maximum(t_stale, 1e-9))),
                "fresh_total_ratio": float(t_astar.sum() / t_fresh.sum()),
                "fresh_median_ratio": float(np.median(t_astar) / np.median(t_fresh)),
                "fresh_per_query_median_ratio": float(np.median(t_astar / np.maximum(t_fresh, 1e-9))),
            }

            # Landmark tightness lb/d (d = Dijkstra path_length_m in runs, which is seconds in time mode)
            sources = df["source"].to_numpy(dtype=int)
            targets = df["target"].to_numpy(dtype=int)
            d_opt = df["path_length_m"].to_numpy(dtype=float)
            valid_d = d_opt > 0

            lb_stale = compute_landmark_lb(proc_dir / f"{g}_tfree_landmarks.csv", sources, targets)
            lb_fresh = compute_landmark_lb(proc_dir / f"{g}_{mode}_landmarks.csv", sources, targets)
            ratio_stale = lb_stale[valid_d] / d_opt[valid_d]
            ratio_fresh = lb_fresh[valid_d] / d_opt[valid_d]

            landmark_tightness = {
                "n_valid": int(valid_d.sum()),
                "stale_median": float(np.median(ratio_stale)),
                "stale_mean": float(np.mean(ratio_stale)),
                "stale_p10": float(np.quantile(ratio_stale, 0.10)),
                "stale_p90": float(np.quantile(ratio_stale, 0.90)),
                "fresh_median": float(np.median(ratio_fresh)),
                "fresh_mean": float(np.mean(ratio_fresh)),
                "fresh_p10": float(np.quantile(ratio_fresh, 0.10)),
                "fresh_p90": float(np.quantile(ratio_fresh, 0.90)),
            }

            recomp_s = float(recompute_secs[g][mode])
            mean_stale_ms = float(t_stale.mean())
            mean_fresh_ms = float(t_fresh.mean())
            saved_ms_per_q = mean_stale_ms - mean_fresh_ms
            saved_s_per_1k = saved_ms_per_q  # (ms/query * 1000 queries) / 1000 ms/s = ms/query
            breakeven_q = float(recomp_s * 1000.0 / saved_ms_per_q) if saved_ms_per_q > 1e-12 else None

            rec = {
                "graph": g,
                "graph_label": GRAPHS[g].get("label", g) if g in GRAPHS else g,
                "mode": mode,
                "slug": f"{g}_{mode}",
                "n_features": len(feats),
                "features": feats,
                "portfolio_5": p5,
                "portfolio_3": p3,
                "alt_vs_astar": alt_vs_astar,
                "landmark_tightness": landmark_tightness,
                "recompute_tradeoff": {
                    "recompute_s": recomp_s,
                    "mean_stale_ms": mean_stale_ms,
                    "mean_fresh_ms": mean_fresh_ms,
                    "saved_ms_per_query": saved_ms_per_q,
                    "saved_s_per_1k": saved_s_per_1k,
                    "breakeven_queries": breakeven_q,
                },
            }
            records.append(rec)
            print(
                f"[{g:10s} {mode:5s}] ALT_stale/A*={alt_vs_astar['stale_total_ratio']:.2f}x "
                f"ALT_fresh/A*={alt_vs_astar['fresh_total_ratio']:.2f}x "
                f"h5={p5['headroom_pct']:.2f}% h3={p3['headroom_pct']:.2f}% "
                f"net5_g1={p5['gated_10km']['net_speedup']:.4f} "
                f"lb/d={landmark_tightness['stale_median']:.3f}->{landmark_tightness['fresh_median']:.3f}"
            )

    payload = {
        "experiment": "S06_alt_regimes_dev",
        "git_commit": git_commit(),
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "config": {
            "graphs": list(TARGET_GRAPHS),
            "modes": list(TARGET_MODES),
            "portfolio_3": list(PORTFOLIO_3),
            "portfolio_5": list(PORTFOLIO_5),
            "gate_km": GATE_KM,
            "overhead_ms": OVERHEAD_MS,
            "seed": SEED,
            "folds": FOLDS,
            "boot_n": BOOT_N,
            "boot_seed": BOOT_SEED,
        },
        "combinations": records,
    }

    out_json = ROOT / args.out_json
    out_md = ROOT / args.out_md
    out_fig = ROOT / args.out_fig
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)

    out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    out_md.write_text(render_markdown(payload), encoding="utf-8")
    make_figure(records, out_fig)

    print(f"Wrote {out_json.relative_to(ROOT)}")
    print(f"Wrote {out_md.relative_to(ROOT)}")
    print(f"Wrote {out_fig.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
