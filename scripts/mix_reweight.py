"""Stratum reweighting of hold2 net speedup across far-query share p in [0%, 60%].

Why this exists: hold1 and hold2 use a stratified 30% near / 40% mid / 30% far
query design so tail queries have low variance, whereas natural traffic mixes
vary by city scale and application. Given per-query baseline and policy+overhead
runtimes on hold2, this module reweights stratum means (`near : mid = 3 : 4`,
`w_far = p`) across `p in {0, 5, 10, 20, 30, 40, 50, 60%}`, interpolates the
minimum far-query share `p*` needed for `net > 1`, compares against the natural
uniform `hold2u` split, and plots `docs/figures/net_vs_far_share.png`.

Usage:
    python scripts/mix_reweight.py \
        --freeze ml/freeze_v2.json \
        --out-fig docs/figures/net_vs_far_share.png
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.gate import apply_gate  # noqa: E402
from ml.graphs import GRAPHS, path  # noqa: E402
from ml.pooled import (  # noqa: E402
    ALGO_TO_IDX,
    best_fixed_algo,
    fit_model,
    load,
    make_model,
    net_gated,
)

BUCKETS: tuple[str, ...] = ("near", "mid", "far")
DEFAULT_P_GRID: tuple[float, ...] = (0.00, 0.05, 0.10, 0.20, 0.30, 0.40, 0.50, 0.60)


def weights_for_far_share(p: float) -> dict[str, float]:
    """Return `{near, mid, far}` weights with `w_far = p` and `near : mid = 3 : 4`."""
    p_val = float(p)
    if p_val < -1e-9 or p_val > 1.0 + 1e-9:
        raise ValueError(f"Far share p must be in [0, 1], got {p_val}")
    rem = max(0.0, 1.0 - p_val)
    return {
        "near": (3.0 / 7.0) * rem,
        "mid": (4.0 / 7.0) * rem,
        "far": p_val,
    }


def compute_stratum_means(
    base_vec: np.ndarray,
    net_policy_vec: np.ndarray,
    buckets: np.ndarray,
) -> dict[str, dict[str, float | int]]:
    """Compute per-stratum query count, mean baseline ms, and mean (policy + cost) ms."""
    b_arr = np.asarray(buckets, dtype=str)
    base_arr = np.asarray(base_vec, dtype=np.float64)
    pol_arr = np.asarray(net_policy_vec, dtype=np.float64)
    if not (len(b_arr) == len(base_arr) == len(pol_arr)):
        raise ValueError("Mismatched vector lengths in compute_stratum_means")

    out: dict[str, dict[str, float | int]] = {}
    for b in BUCKETS:
        m = b_arr == b
        cnt = int(np.sum(m))
        if cnt == 0:
            raise ValueError(f"Empty stratum '{b}' in hold2 cannot be reweighted")
        t_b = float(np.mean(base_arr[m]))
        d_b = float(np.mean(pol_arr[m]))
        out[b] = {
            "count": cnt,
            "mean_base_ms": t_b,
            "mean_policy_plus_cost_ms": d_b,
            "mean_saved_ms": float(t_b - d_b),
            "stratum_net": float(t_b / d_b) if d_b > 0.0 else 1.0,
        }
    return out


def net_at_far_share(stratum_means: dict[str, dict[str, float | int]], p: float) -> float:
    """Evaluate `sum_b w_b * T_base,b / sum_b w_b * (T_policy,b + cost_b)` at far share `p`."""
    w = weights_for_far_share(p)
    num = sum(w[b] * float(stratum_means[b]["mean_base_ms"]) for b in BUCKETS)
    den = sum(w[b] * float(stratum_means[b]["mean_policy_plus_cost_ms"]) for b in BUCKETS)
    return float(num / den) if den > 0.0 else 1.0


def find_p_star(
    p_grid: tuple[float, ...] | list[float],
    nets: list[float],
    stratum_means: dict[str, dict[str, float | int]],
) -> dict[str, float | str | None]:
    """Find minimum far share `p*` (%) where `net(p) > 1` on `[0, max(p_grid)]`.

    Computes both piecewise linear interpolation across `p_grid` and the exact
    analytical root of `sum_b w_b(p) * (T_base,b - D_b) = 0`.
    """
    ps = [float(p) for p in p_grid]
    ns = [float(v) for v in nets]
    p_max = max(ps)

    interp_p: float | None = None
    if ns[0] > 1.0:
        interp_p = ps[0]
    else:
        for i in range(len(ps) - 1):
            y0, y1 = ns[i], ns[i + 1]
            if y0 <= 1.0 < y1:
                frac = (1.0 - y0) / (y1 - y0)
                interp_p = ps[i] + frac * (ps[i + 1] - ps[i])
                break

    # Exact analytical threshold: S(p) = (1-p)*delta_nm + p*delta_far = 0
    d_near = float(stratum_means["near"]["mean_saved_ms"])
    d_mid = float(stratum_means["mid"]["mean_saved_ms"])
    d_far = float(stratum_means["far"]["mean_saved_ms"])
    d_nm = (3.0 / 7.0) * d_near + (4.0 / 7.0) * d_mid

    exact_in_grid: float | None = None
    exact_in_unit: float | None = None
    if d_nm > 0.0:
        exact_in_grid = 0.0
        exact_in_unit = 0.0
    elif d_far > d_nm:
        root = -d_nm / (d_far - d_nm)
        if 0.0 <= root <= 1.0:
            exact_in_unit = float(root)
        if 0.0 <= root <= p_max + 1e-12:
            exact_in_grid = float(min(root, p_max))

    achieved = interp_p is not None
    return {
        "achieved_in_grid": bool(achieved),
        "p_star_pct": round(interp_p * 100.0, 2) if interp_p is not None else None,
        "p_star_text": f"{interp_p * 100.0:.1f}%" if interp_p is not None else "không đạt",
        "p_star_exact_grid_pct": round(exact_in_grid * 100.0, 2) if exact_in_grid is not None else None,
        "p_star_exact_0_100_pct": round(exact_in_unit * 100.0, 2) if exact_in_unit is not None else None,
    }


def evaluate_graph_reweight(
    base_vec: np.ndarray,
    net_policy_vec: np.ndarray,
    buckets: np.ndarray,
    p_grid: tuple[float, ...] = DEFAULT_P_GRID,
) -> dict:
    """Compute full reweighting curve and `p*` summary for one graph and baseline."""
    s_means = compute_stratum_means(base_vec, net_policy_vec, buckets)
    ps = [float(p) for p in p_grid]
    nets = [net_at_far_share(s_means, p) for p in ps]
    p_star = find_p_star(ps, nets, s_means)
    curve = {f"{int(round(p * 100))}": float(val) for p, val in zip(ps, nets)}
    return {
        "p_grid_pct": [int(round(p * 100)) for p in ps],
        "nets": [float(v) for v in nets],
        "net_by_pct": curve,
        "stratum_means": s_means,
        **p_star,
    }


def run_mix_reweight_from_freeze(
    freeze: dict,
    p_grid: tuple[float, ...] = DEFAULT_P_GRID,
) -> dict:
    """Train frozen within-graph models on `dev`, reweight `hold2`, and compare `hold2u`."""
    graphs = list(freeze["graphs"])
    variant = str(freeze["variant"])
    m_cfg = freeze["model"]
    family = str(m_cfg["family"])
    cost_sensitive = bool(m_cfg.get("cost_sensitive", False))
    seed = int(m_cfg.get("seed", 42))
    gate_cfg = freeze["gate"]
    c_ms = float(freeze["overhead_us"]["model_and_features"]) / 1000.0
    boot_seed = int(freeze["seeds"]["bootstrap"])

    rows: list[dict] = []
    for g in graphs:
        X_dev, y_dev, T_dev, _ = load(g, "dev", variant)
        X_h2, _, T_h2, meta_h2 = load(g, "hold2", variant)
        X_hu, _, T_hu, meta_hu = load(g, "hold2u", variant)

        stats_path = path(g, "graph_json")
        n_nodes = (
            int(json.loads(stats_path.read_text(encoding="utf-8"))["nodes"])
            if stats_path.exists()
            else 0
        )

        clf = make_model(family, cost_sensitive=cost_sensitive, seed=seed)
        fit_model(clf, X_dev, y_dev)

        pred_h2 = np.asarray(clf.predict(X_h2), dtype=str)
        pred_hu = np.asarray(clf.predict(X_hu), dtype=str)

        km_h2 = meta_h2["euclidean_m"].to_numpy(dtype=np.float64) / 1000.0
        km_hu = meta_hu["euclidean_m"].to_numpy(dtype=np.float64) / 1000.0
        mask_h2, gcost_ms = apply_gate(X_h2, km_h2, gate_cfg)
        mask_hu, _ = apply_gate(X_hu, km_hu, gate_cfg)

        b_dev = best_fixed_algo(T_dev)
        b_hold2 = best_fixed_algo(T_h2)
        b_hold2u = best_fixed_algo(T_hu)

        # Deployed within-graph policy always executes B_dev when gate is closed
        fb_h2_vec = T_h2[:, ALGO_TO_IDX[b_dev]]
        pred_h2_idx = np.array([ALGO_TO_IDX[p] for p in pred_h2], dtype=int)
        model_h2_vec = T_h2[np.arange(len(T_h2)), pred_h2_idx]
        net_pol_h2_vec = (
            np.where(mask_h2, model_h2_vec, fb_h2_vec)
            + np.where(mask_h2, c_ms, 0.0)
            + gcost_ms
        )

        buckets_h2 = meta_h2["bucket"].astype(str).to_numpy()
        rw_b_dev = evaluate_graph_reweight(
            T_h2[:, ALGO_TO_IDX[b_dev]], net_pol_h2_vec, buckets_h2, p_grid=p_grid
        )
        rw_b_hold = evaluate_graph_reweight(
            T_h2[:, ALGO_TO_IDX[b_hold2]], net_pol_h2_vec, buckets_h2, p_grid=p_grid
        )

        # Conservative curve: min(net_B_dev, net_B_hold) per p (equals rw_b_hold since sum T_B_hold <= sum T_B_dev)
        h2_res_b_dev = net_gated(
            T_h2, pred_h2, base=b_dev, fallback=b_dev,
            call_model=mask_h2, c_ms=c_ms, gate_cost_ms=gcost_ms, seed=boot_seed,
        )
        h2_res_b_hold = net_gated(
            T_h2, pred_h2, base=b_hold2, fallback=b_dev,
            call_model=mask_h2, c_ms=c_ms, gate_cost_ms=gcost_ms, seed=boot_seed,
        )
        headline_base_h2 = b_dev if h2_res_b_dev["net"] <= h2_res_b_hold["net"] else b_hold2
        rw_headline = rw_b_dev if headline_base_h2 == b_dev else rw_b_hold

        # Natural uniform hold2u comparison
        hu_res_b_dev = net_gated(
            T_hu, pred_hu, base=b_dev, fallback=b_dev,
            call_model=mask_hu, c_ms=c_ms, gate_cost_ms=gcost_ms, seed=boot_seed,
        )
        hu_res_b_hold = net_gated(
            T_hu, pred_hu, base=b_hold2u, fallback=b_dev,
            call_model=mask_hu, c_ms=c_ms, gate_cost_ms=gcost_ms, seed=boot_seed,
        )
        hu_headline_net = min(hu_res_b_dev["net"], hu_res_b_hold["net"])
        buckets_hu = meta_hu["bucket"].astype(str).to_numpy()
        p_nat_u = float(np.mean(buckets_hu == "far"))
        reweight_at_p_nat_headline = net_at_far_share(rw_headline["stratum_means"], p_nat_u)
        reweight_at_p_nat_bdev = net_at_far_share(rw_b_dev["stratum_means"], p_nat_u)

        rows.append(
            {
                "graph": g,
                "label": GRAPHS[g]["label"],
                "nodes": n_nodes,
                "b_dev": b_dev,
                "b_hold2": b_hold2,
                "b_hold2u": b_hold2u,
                "headline_base_hold2": headline_base_h2,
                "hold2_unweighted_headline_net": min(h2_res_b_dev["net"], h2_res_b_hold["net"]),
                "hold2_unweighted_b_dev_net": h2_res_b_dev["net"],
                "reweight_headline": rw_headline,
                "reweight_b_dev": rw_b_dev,
                "reweight_b_hold": rw_b_hold,
                "hold2u_natural": {
                    "n_queries": int(len(T_hu)),
                    "near_count": int(np.sum(buckets_hu == "near")),
                    "mid_count": int(np.sum(buckets_hu == "mid")),
                    "far_count": int(np.sum(buckets_hu == "far")),
                    "far_share_pct": float(p_nat_u * 100.0),
                    "net_b_dev": hu_res_b_dev["net"],
                    "net_b_hold": hu_res_b_hold["net"],
                    "net_headline": hu_headline_net,
                    "ci_headline": (
                        hu_res_b_dev["ci"]
                        if hu_res_b_dev["net"] <= hu_res_b_hold["net"]
                        else hu_res_b_hold["ci"]
                    ),
                    "hold2_reweighted_at_natural_far_headline": reweight_at_p_nat_headline,
                    "hold2_reweighted_at_natural_far_b_dev": reweight_at_p_nat_bdev,
                },
            }
        )
    return {
        "p_grid_pct": [int(round(p * 100)) for p in p_grid],
        "near_to_mid_ratio": "3:4",
        "rows": rows,
    }


def plot_net_vs_far_share(reweight_data: dict, out_fig: Path) -> None:
    """Plot `docs/figures/net_vs_far_share.png` (one curve per graph + hold2u natural markers)."""
    rows = sorted(reweight_data["rows"], key=lambda r: r["nodes"])
    xs = [float(x) for x in reweight_data["p_grid_pct"]]

    palette = [
        ("#64748b", "o"),   # da_nang (25k)
        ("#8b5cf6", "^"),   # hue (26k)
        ("#0ea5e9", "v"),   # hai_phong (31k)
        ("#f59e0b", "D"),   # ha_noi (51k)
        ("#10b981", "P"),   # ho_chi_minh (82k)
        ("#dc2626", "s"),   # ha_noi_big (116k)
        ("#1d4ed8", "X"),   # vn_north (297k)
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.6, 5.4), dpi=200)

    for idx, r in enumerate(rows):
        color, marker = palette[idx % len(palette)]
        k_nodes = f"{r['nodes'] / 1000.0:.0f}k" if r["nodes"] else ""
        lbl = f"{r['graph']} ({k_nodes}, p*={r['reweight_headline']['p_star_text']})"
        ys_head = r["reweight_headline"]["nets"]
        ys_bdev = r["reweight_b_dev"]["nets"]

        ax1.plot(
            xs, ys_head, label=lbl, color=color, marker=marker,
            linewidth=2.0, markersize=5.8,
        )
        lbl_bdev = f"{r['graph']} ({k_nodes}, p*={r['reweight_b_dev']['p_star_text']})"
        ax2.plot(
            xs, ys_bdev, label=lbl_bdev, color=color, marker=marker,
            linewidth=2.0, markersize=5.8,
        )

        # Overlay natural hold2u point (clipped horizontally into [0, 96] on secondary annotation if > 60%)
        hu = r["hold2u_natural"]
        p_u = min(float(hu["far_share_pct"]), 95.0)
        if p_u <= 60.0:
            ax1.scatter(
                [p_u], [hu["net_headline"]], color=color, marker="*", s=120,
                edgecolors="#111827", linewidths=0.7, zorder=6,
            )
            ax2.scatter(
                [p_u], [hu["net_b_dev"]], color=color, marker="*", s=120,
                edgecolors="#111827", linewidths=0.7, zorder=6,
            )

    for ax, title in (
        (ax1, "A. Headline bảo thủ min(B_dev, B_hold) theo tỉ lệ truy vấn xa p"),
        (ax2, "B. Theo baseline triển khai B_dev theo tỉ lệ truy vấn xa p"),
    ):
        ax.axhline(1.0, color="#111827", linestyle="--", linewidth=1.3, label="Ngưỡng hoà vốn (net = 1,00)")
        ax.axvline(30.0, color="#94a3b8", linestyle=":", linewidth=1.3, label="Thiết kế phân tầng 30/40/30")
        ax.set_xlim(-2.0, 62.0)
        ax.set_xticks(xs)
        ax.set_xticklabels([f"{int(x)}%" for x in xs])
        ax.set_xlabel("Tỉ lệ truy vấn xa p (≥ 10 km; near:mid cố định 3:4)", fontsize=10)
        ax.set_ylabel("Net speedup (đã trừ chi phí cổng G2 & mô hình)", fontsize=10)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(True, linestyle="--", alpha=0.35)
        ax.legend(fontsize=8.0, loc="upper left", frameon=True)

    fig.suptitle(
        "Ảnh hưởng của cơ cấu khoảng cách truy vấn trên hold2 (★ = điểm hold2u tự nhiên nếu p ≤ 60%)",
        fontsize=11.5,
        fontweight="bold",
        y=1.01,
    )
    fig.tight_layout()
    out_fig.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_fig, bbox_inches="tight")
    plt.close(fig)


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Reweight hold2 strata across far-query share p.")
    ap.add_argument("--freeze", default="ml/freeze_v2.json", help="Path to frozen v2 JSON config.")
    ap.add_argument("--out-fig", default="docs/figures/net_vs_far_share.png", help="Output PNG figure.")
    ap.add_argument("--out-json", default=None, help="Optional standalone JSON output path.")
    return ap.parse_args()


def main() -> None:
    args = parse_args()
    freeze = json.loads((ROOT / args.freeze).read_text(encoding="utf-8"))
    res = run_mix_reweight_from_freeze(freeze)
    out_fig = ROOT / args.out_fig
    plot_net_vs_far_share(res, out_fig)
    print(f"Wrote figure: {out_fig.relative_to(ROOT)}")
    for r in res["rows"]:
        rh = r["reweight_headline"]
        hu = r["hold2u_natural"]
        print(
            f"  {r['graph']:12s} net(p=30%)={rh['net_by_pct']['30']:.4f} "
            f"p*(headline)={rh['p_star_text']:10s} "
            f"p*(B_dev)={r['reweight_b_dev']['p_star_text']:10s} "
            f"hold2u(far={hu['far_share_pct']:.1f}%)={hu['net_headline']:.4f}"
        )
    if args.out_json:
        out_j = ROOT / args.out_json
        out_j.parent.mkdir(parents=True, exist_ok=True)
        out_j.write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote JSON: {out_j.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
