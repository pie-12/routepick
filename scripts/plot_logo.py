"""Figures and the pre-registered variant decision for S04b (pooled LOGO on dev).

Why this file exists: the variant rule in docs/sessions/S04b_ml_chay_day_du.md is
registered before the numbers are seen, so it is applied by code rather than by eye.
`decide` reads the LOGO JSON files written by `ml/pooled.py` and writes
`docs/results/decision_variant.md` (with the JSON block S08 reads). `figures` draws
net-by-graph per variant and the target-query learning curve.

    python scripts/plot_logo.py decide
    python scripts/plot_logo.py figures

Inputs : docs/results/logo_dev.json, logo_dev_cs.json, (figures) logo_dev_transfer.json
Outputs: docs/results/decision_variant.md,
         docs/figures/logo_net_by_graph.png, docs/figures/learning_curve_target_queries.png
"""
from __future__ import annotations

import argparse
import json
import subprocess
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "docs" / "results"
FIG = ROOT / "docs" / "figures"

TIE_VARIANT = 0.005   # rule 2
TIE_FAMILY = 0.01     # rule 3
CS_MIN_GAIN = 0.005   # rule 4
CRIT_FAMILY = "mlp"


def _load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def _git() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        return "unknown"


def _summary(res: dict, variant: str, family: str) -> dict | None:
    cs = bool(res["config"].get("cost_sensitive", False))
    for s in res["summaries"]:
        if s["variant"] == variant and s["family"] == family and bool(s["cost_sensitive"]) == cs:
            return s
    return None


def _rows(res: dict, variant: str, family: str) -> list[dict]:
    cs = bool(res["config"].get("cost_sensitive", False))
    return [r for r in res["rows"]
            if r["variant"] == variant and r["family"] == family and bool(r["cost_sensitive"]) == cs]


def _has_g(res: dict, variant: str) -> bool:
    return variant == "V2"


def decide(main: dict, cs: dict) -> dict:
    variants = main["config"]["variants"]
    crit = {v: _summary(main, v, CRIT_FAMILY)["mean_pooled_net"] for v in variants}
    ncols = {v: _summary(main, v, CRIT_FAMILY)["n_features"] for v in variants}
    trace: list[str] = []

    best_v = max(variants, key=lambda v: crit[v])
    trace.append(f"Quy tắc 1: tiêu chí cao nhất là `{best_v}` ({crit[best_v]:.4f}).")
    near = [v for v in variants if crit[best_v] - crit[v] < TIE_VARIANT]
    chosen = best_v
    deciding_rule = "1"
    if len(near) > 1:
        chosen = min(near, key=lambda v: (ncols[v], _has_g(main, v)))
        trace.append(
            "Quy tắc 2: các biến thể chênh < 0,005 so với biến thể đứng đầu: "
            + ", ".join(f"`{v}` ({crit[v]:.4f}, {ncols[v]} cột)" for v in near)
            + f" → chọn biến thể ít cột nhất `{chosen}`."
        )
        if chosen != best_v:
            deciding_rule = "2"
    else:
        trace.append("Quy tắc 2: không có biến thể nào chênh < 0,005 so với biến thể đứng đầu → không áp dụng.")

    fams = main["config"]["families"]
    fam_mean = {f: _summary(main, chosen, f)["mean_pooled_net"] for f in fams}
    best_f = max(fams, key=lambda f: fam_mean[f])
    gap = fam_mean[best_f] - fam_mean[CRIT_FAMILY]
    family_note = ""
    if gap <= TIE_FAMILY:
        trace.append(
            f"Quy tắc 3: họ tốt nhất trên `{chosen}` là `{best_f}` ({fam_mean[best_f]:.4f}); "
            f"MLP {fam_mean[CRIT_FAMILY]:.4f}, chênh {gap:.4f} ≤ 0,01 → giữ MLP."
        )
    else:
        family_note = (
            f"Họ tốt nhất trên dev là `{best_f}` ({fam_mean[best_f]:.4f}), hơn MLP {gap:.4f} > 0,01; "
            "vẫn triển khai MLP vì đường ONNX đã kiểm chứng (D4)."
        )
        trace.append("Quy tắc 3: " + family_note)

    cs_s = _summary(cs, chosen, CRIT_FAMILY)
    cs_val = cs_s["mean_pooled_net"] if cs_s else None
    use_cs = cs_val is not None and (cs_val - crit[chosen]) >= CS_MIN_GAIN
    if cs_val is None:
        trace.append("Quy tắc 4: thiếu kết quả cost-sensitive cho biến thể này → không dùng.")
    else:
        trace.append(
            f"Quy tắc 4: MLP cost-sensitive trên `{chosen}` = {cs_val:.4f}, không CS = {crit[chosen]:.4f}, "
            f"chênh {cs_val - crit[chosen]:+.4f} → {'dùng' if use_cs else 'không dùng'} cost-sensitive "
            f"(ngưỡng ≥ 0,005)."
        )
    if use_cs:
        deciding_rule += "+4"

    final_crit = cs_val if use_cs else crit[chosen]
    return {
        "variant": chosen,
        "family": CRIT_FAMILY,
        "cost_sensitive": bool(use_cs),
        "criterion_mean_net": round(float(final_crit), 5),
        "n_graphs": int(_summary(main, chosen, CRIT_FAMILY)["n_graphs"]),
        "deciding_rule": deciding_rule,
        "criterion_by_variant": {v: round(float(crit[v]), 5) for v in variants},
        "criterion_cs_by_variant": {
            v: round(float(_summary(cs, v, CRIT_FAMILY)["mean_pooled_net"]), 5)
            for v in variants if _summary(cs, v, CRIT_FAMILY)
        },
        "family_means_on_chosen": {f: round(float(fam_mean[f]), 5) for f in fams},
        "best_family_on_chosen": best_f,
        "family_note": family_note,
        "trace": trace,
    }


def descriptive(main: dict, cs: dict, d: dict) -> dict:
    res = cs if d["cost_sensitive"] else main
    sel = {r["target"]: r for r in _rows(res, d["variant"], d["family"])}
    v0w = {r["target"]: r["within_gated"]["net_speedup"] for r in _rows(main, "V0", "mlp")}
    per = []
    for g, r in sel.items():
        p = r["pooled_gated"]["net_speedup"]
        per.append({
            "graph": g,
            "pooled_net": p,
            "pooled_ci": r["pooled_gated"]["ci"],
            "within_V0_net": v0w[g],
            "within_same_variant_net": r["within_gated"]["net_speedup"],
            "diff_vs_within_V0": p - v0w[g],
            "oracle": r["pooled_gated"]["oracle"],
            "baseline_dev": r["baseline_dev"],
        })
    diffs = [x["diff_vs_within_V0"] for x in per]
    worst = min(per, key=lambda x: x["diff_vs_within_V0"])
    return {
        "per_graph": per,
        "n_pooled_net_gt_1": int(sum(x["pooled_net"] > 1 for x in per)),
        "n_within_V0_net_gt_1": int(sum(x["within_V0_net"] > 1 for x in per)),
        "n_pooled_beats_within_V0": int(sum(d > 0 for d in diffs)),
        "mean_pooled_net": float(np.mean([x["pooled_net"] for x in per])),
        "mean_within_V0_net": float(np.mean([x["within_V0_net"] for x in per])),
        "mean_diff_vs_within_V0": float(np.mean(diffs)),
        "worst_graph": worst["graph"],
        "worst_diff": worst["diff_vs_within_V0"],
    }


def write_decision(d: dict, desc: dict, main: dict) -> None:
    v, f = d["variant"], d["family"]
    L = [
        "# Quyết định biến thể đặc trưng (S04b)\n",
        f"- Nguồn: `docs/results/logo_dev.json`, `docs/results/logo_dev_cs.json` (commit kết quả "
        f"`{main['config']['git_commit'][:10]}`). Sinh bởi `python scripts/plot_logo.py decide` "
        f"lúc {time.strftime('%Y-%m-%d %H:%M')} (commit mã `{_git()[:10]}`).",
        f"- Đồ thị: `{', '.join(main['config']['graphs'])}` ({d['n_graphs']} đồ thị trong `ml.graphs.ALL`; "
        "`can_tho`, `nha_trang` đã bị S02 loại vì < 25.000 đỉnh, nên trung bình lấy trên số đồ thị này thay vì 9).",
        "- Tiêu chí (đăng ký trước): trung bình net gated 10 km theo `B_dev`, LOGO, họ `mlp`, không cost-sensitive.\n",
        "## Tiêu chí theo biến thể\n",
        "| Biến thể | Số cột | Tiêu chí (MLP, không CS) | MLP có CS |",
        "|---|---:|---:|---:|",
    ]
    for var in main["config"]["variants"]:
        s = _summary(main, var, "mlp")
        cs_v = d["criterion_cs_by_variant"].get(var)
        L.append(f"| {var} | {s['n_features']} | {s['mean_pooled_net']:.4f} | "
                 f"{'—' if cs_v is None else f'{cs_v:.4f}'} |")
    L += ["\n## Họ mô hình trên biến thể được chọn (không CS)\n", "| Họ | Mean net gộp |", "|---|---:|"]
    for fam, val in d["family_means_on_chosen"].items():
        L.append(f"| {fam} | {val:.4f} |")
    L += ["\n## Áp dụng quy tắc\n"] + [f"{i}. {t}" for i, t in enumerate(d["trace"], 1)]
    L += [
        f"\n**Quyết định:** `{v}` + `{f}`, cost-sensitive = `{d['cost_sensitive']}`. "
        f"Quy tắc quyết định: **{d['deciding_rule']}**.\n",
        "## Mô tả thêm (không dùng để chọn)\n",
        f"So sánh `{v}` gộp (LOGO) với mô hình trong cùng đồ thị `V0` (5-fold trên dev), MLP, cổng 10 km.\n",
        "| Đồ thị | B_dev | Net gộp | CI 95% | Net trong-đồ-thị V0 | Hiệu | Oracle |",
        "|---|---|---:|---|---:|---:|---:|",
    ]
    for x in desc["per_graph"]:
        L.append(f"| {x['graph']} | {x['baseline_dev']} | {x['pooled_net']:.3f} | "
                 f"[{x['pooled_ci'][0]:.3f}; {x['pooled_ci'][1]:.3f}] | {x['within_V0_net']:.3f} | "
                 f"{x['diff_vs_within_V0']:+.3f} | {x['oracle']:.3f} |")
    n = len(desc["per_graph"])
    L += [
        "",
        f"- Số đồ thị net gộp > 1: **{desc['n_pooled_net_gt_1']}/{n}** "
        f"(trong-đồ-thị V0: {desc['n_within_V0_net_gt_1']}/{n}).",
        f"- Số đồ thị gộp vượt trong-đồ-thị V0: **{desc['n_pooled_beats_within_V0']}/{n}**.",
        f"- Trung bình net gộp {desc['mean_pooled_net']:.4f} so với trong-đồ-thị V0 "
        f"{desc['mean_within_V0_net']:.4f}; chênh trung bình {desc['mean_diff_vs_within_V0']:+.4f}.",
        f"- Thua nhiều nhất: `{desc['worst_graph']}` ({desc['worst_diff']:+.3f}).",
    ]
    if d["family_note"]:
        L.append(f"- Ghi chú họ mô hình: {d['family_note']}")
    block = {
        "variant": v, "family": f, "cost_sensitive": d["cost_sensitive"],
        "criterion_mean_net": d["criterion_mean_net"], "n_graphs": d["n_graphs"],
        "notes": (f"Rule {d['deciding_rule']}; graphs = ml.graphs.ALL ({d['n_graphs']}); "
                  f"best family on dev = {d['best_family_on_chosen']}. " + d["family_note"]).strip(),
    }
    L += ["\n## Khối JSON cho S08\n", "```json", json.dumps(block, ensure_ascii=False, indent=1), "```", ""]
    (RES / "decision_variant.md").write_text("\n".join(L), encoding="utf-8")
    print(json.dumps(block, ensure_ascii=False))


def fig_net_by_graph(main: dict, out: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    graphs = main["config"]["graphs"]
    variants = main["config"]["variants"]
    x = np.arange(len(graphs))
    w = 0.8 / (len(variants) + 1)
    fig, ax = plt.subplots(figsize=(11, 4.8))
    for i, v in enumerate(variants):
        by = {r["target"]: r["pooled_gated"]["net_speedup"] for r in _rows(main, v, "mlp")}
        ax.bar(x + (i - len(variants) / 2) * w, [by[g] for g in graphs], w, label=f"Gộp {v}")
    wv0 = {r["target"]: r["within_gated"]["net_speedup"] for r in _rows(main, "V0", "mlp")}
    ax.bar(x + (len(variants) / 2) * w, [wv0[g] for g in graphs], w, color="k", alpha=0.75,
           label="Trong-đồ-thị V0")
    ax.axhline(1.0, color="red", lw=1, ls="--")
    ax.set_xticks(x)
    ax.set_xticklabels(graphs, rotation=20)
    lo = min(min(r["pooled_gated"]["net_speedup"] for r in main["rows"] if r["family"] == "mlp"), 0.95)
    ax.set_ylim(lo - 0.02, None)
    ax.set_ylabel("Net speedup (cổng 10 km, B_dev)")
    ax.set_title("LOGO trên dev: net theo đồ thị đích (MLP, không cost-sensitive)")
    ax.legend(ncol=5, fontsize=8, loc="upper left")
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print(f"Wrote {out}")


def fig_learning_curve(tr: dict, out: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    s = tr["summary"]
    ns = sorted(int(n) for n in s["mean_F_plus"])
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(ns, [s["mean_F_plus"][str(n)] for n in ns], "o-", label="F+ (gộp + N truy vấn đích)")
    ax.axhline(s["mean_within"], color="k", ls="--", label=f"Trong-đồ-thị ({s['mean_within']:.3f})")
    ax.axhline(s["mean_F100"], color="tab:orange", ls=":", label=f"F100 ({s['mean_F100']:.3f})")
    ax.axhline(s["mean_Z0"], color="tab:red", ls="-.", label=f"Z0 ({s['mean_Z0']:.3f})")
    ax.axhline(1.0, color="grey", lw=0.8)
    ax.set_xscale("log")
    ax.set_xticks(ns)
    ax.set_xticklabels([str(n) for n in ns])
    ax.set_xlabel("N truy vấn đích thêm vào huấn luyện")
    ax.set_ylabel("Net trung bình (cổng 10 km)")
    cfg = tr["config"]
    ax.set_title(f"Đường cong học theo truy vấn đích — {cfg['variant']} + {cfg['family']}")
    ax.legend(fontsize=8)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print(f"Wrote {out}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("decide")
    sub.add_parser("figures")
    a = ap.parse_args()
    m = _load(RES / "logo_dev.json")
    if a.cmd == "decide":
        c = _load(RES / "logo_dev_cs.json")
        d = decide(m, c)
        write_decision(d, descriptive(m, c, d), m)
    else:
        fig_net_by_graph(m, FIG / "logo_net_by_graph.png")
        tp = RES / "logo_dev_transfer.json"
        if tp.exists():
            fig_learning_curve(_load(tp), FIG / "learning_curve_target_queries.png")
        else:
            print(f"skip learning curve: {tp} missing")


if __name__ == "__main__":
    main()
