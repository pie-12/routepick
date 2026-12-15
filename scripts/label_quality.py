"""Evaluate benchmark label stability, runtime noise, and G2 gate criteria across graphs.

Why: RoutePick's selector trains on per-query fastest-algorithm labels derived from
median runtimes over 11 repeats. High measurement noise (CV), narrow margins between
the top two algorithms, or low split-half label agreement (<85%) can destabilize
training and transfer evaluation (LOGO). This script audits all available dev and
hold1 runs files, flags G2 gate warnings, and writes JSON + Markdown reports.

Usage:
    python scripts/label_quality.py
    python scripts/label_quality.py --json-out docs/results/label_quality.json --md-out docs/results/label_quality.md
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

from ml.graphs import ALL, GRAPHS, NEW, OLD, exists, path  # noqa: E402

ALGOS = ("dijkstra", "astar", "bidir")
SPLITS = (("dev", "dev_runs"), ("hold1", "hold1_runs"))


def get_git_commit() -> str:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=ROOT,
            text=True,
            stderr=subprocess.DEVNULL,
        )
        return out.strip()
    except Exception:
        return "unknown"


def get_node_count(slug: str) -> int | None:
    gjson = path(slug, "graph_json")
    if gjson.exists():
        try:
            data = json.loads(gjson.read_text(encoding="utf-8"))
            for key in ("n_nodes", "nodes", "num_nodes"):
                if key in data and isinstance(data[key], int):
                    return int(data[key])
        except Exception:
            pass
    nodes_csv = path(slug, "nodes")
    if nodes_csv.exists():
        with nodes_csv.open("r", encoding="utf-8") as f:
            return max(0, sum(1 for _ in f) - 1)
    return None


def analyze_runs(slug: str, split: str, runs_path: Path) -> dict:
    df = pd.read_csv(runs_path)
    df = df[df["algorithm"].isin(ALGOS)].copy()

    # 1. Per (query_id, algorithm) CV across repeats (sample std, ddof=1)
    grp = df.groupby(["query_id", "algorithm"])["runtime_ms"]
    means = grp.mean()
    stds = grp.std(ddof=1)
    cv = (stds / means.replace(0, np.nan)).dropna()

    cv_median_pct = float(cv.median() * 100.0)
    cv_p90_pct = float(np.percentile(cv, 90) * 100.0)
    cv_gt_20_pct = float((cv > 0.20).mean() * 100.0)

    # 2. Full-run median runtime per (query_id, algorithm)
    med = grp.median().unstack("algorithm")
    med = med[[a for a in ALGOS if a in med.columns]].dropna()
    n_queries = int(len(med))

    labels = med.idxmin(axis=1)
    label_counts = labels.value_counts()
    label_mix_pct = {a: round(float(label_counts.get(a, 0) / n_queries * 100.0), 2) for a in ALGOS}

    total_ms = {a: float(med[a].sum()) for a in ALGOS if a in med.columns}
    median_ms = {a: float(med[a].median()) for a in ALGOS if a in med.columns}
    best_fixed = min(total_ms, key=lambda a: total_ms[a])
    oracle_total_ms = float(med.min(axis=1).sum())
    headroom_pct = float((1.0 - oracle_total_ms / total_ms[best_fixed]) * 100.0)

    # 3. Best-vs-second margin: (second - best) / best (matches pipeline/extract_features.py)
    sorted_vals = np.sort(med.to_numpy(), axis=1)
    best_arr = sorted_vals[:, 0]
    second_arr = sorted_vals[:, 1]
    margin = (second_arr - best_arr) / np.where(best_arr > 0, best_arr, np.nan)
    margin = margin[~np.isnan(margin)]
    margin_median_pct = float(np.median(margin) * 100.0)
    margin_gt_10_pct = float((margin > 0.10).mean() * 100.0)

    # 4. Split-half label agreement: even runs (0,2,4,6,8,10) vs odd runs (1,3,5,7,9)
    even_med = df[df["run"] % 2 == 0].groupby(["query_id", "algorithm"])["runtime_ms"].median().unstack("algorithm")
    odd_med = df[df["run"] % 2 == 1].groupby(["query_id", "algorithm"])["runtime_ms"].median().unstack("algorithm")
    common_idx = even_med.dropna().index.intersection(odd_med.dropna().index)
    even_labels = even_med.loc[common_idx, list(ALGOS)].idxmin(axis=1)
    odd_labels = odd_med.loc[common_idx, list(ALGOS)].idxmin(axis=1)
    split_half_agreement_pct = float((even_labels == odd_labels).mean() * 100.0)

    # 5. G2 Gate checks
    suspect_low_agreement = split_half_agreement_pct < 85.0
    dominant_algo = max(label_mix_pct, key=lambda a: label_mix_pct[a])
    dominant_pct = label_mix_pct[dominant_algo]
    dominant_gt_90 = dominant_pct > 90.0

    notes = []
    if suspect_low_agreement:
        notes.append(
            f"NGHI NGỜ (độ trùng nhãn {split_half_agreement_pct:.2f}% < 85%): "
            "có thể do biên thời gian best-vs-second hẹp, nhiễu đo trên máy hoặc bbox nhỏ khiến truy vấn ngắn chiếm ưu thế."
        )
    if dominant_gt_90:
        notes.append(
            f"Nhãn lệch >90% ({dominant_algo} = {dominant_pct:.2f}%): "
            "ảnh hưởng tới đánh giá chuyển giao LOGO (ít tín hiệu phân biệt thuật toán)."
        )

    return {
        "graph": slug,
        "group": "old" if slug in OLD else "new",
        "label": GRAPHS[slug]["label"],
        "split": split,
        "runs_file": str(runs_path.relative_to(ROOT)).replace("\\", "/"),
        "n_nodes": get_node_count(slug),
        "n_queries": n_queries,
        "n_rows": int(len(df)),
        "repeats": int(df["run"].nunique()),
        "cv_median_pct": round(cv_median_pct, 2),
        "cv_p90_pct": round(cv_p90_pct, 2),
        "cv_gt_20_pct": round(cv_gt_20_pct, 2),
        "split_half_agreement_pct": round(split_half_agreement_pct, 2),
        "margin_median_pct": round(margin_median_pct, 2),
        "margin_gt_10_pct": round(margin_gt_10_pct, 2),
        "label_mix_pct": label_mix_pct,
        "best_fixed": best_fixed,
        "total_ms": {a: round(v, 2) for a, v in total_ms.items()},
        "median_ms": {a: round(v, 4) for a, v in median_ms.items()},
        "oracle_total_ms": round(oracle_total_ms, 2),
        "headroom_pct": round(headroom_pct, 2),
        "g2_suspect": suspect_low_agreement,
        "g2_dominant_gt_90": dominant_gt_90,
        "g2_notes": notes,
    }


def render_markdown(results: list[dict], meta: dict) -> str:
    lines = [
        "# Đánh giá chất lượng nhãn và nhiễu đo (Label Quality & G2 Gate)",
        "",
        f"- **Thời điểm tạo:** {meta['generated_at']}",
        f"- **Commit:** `{meta['commit']}`",
        f"- **Số lượng tập đã kiểm tra:** {len(results)} ({sum(1 for r in results if r['split'] == 'dev')} `dev`, {sum(1 for r in results if r['split'] == 'hold1')} `hold1`)",
        "- **Định nghĩa:** CV tính theo `(std(ddof=1) / mean)` trên 11 lần lặp; độ trùng nhãn chia đôi so sánh nhãn từ trung vị các lần chạy chẵn (`0,2,4,6,8,10`) với lẻ (`1,3,5,7,9`); độ chênh best-vs-second = `(second_ms - best_ms) / best_ms`.",
        "",
        "## 1. Bảng tổng hợp toàn bộ đồ thị (đối chiếu cũ / mới)",
        "",
        "| Đồ thị | Nhóm | Tập | Đỉnh | Truy vấn | Cơ cấu nhãn (D / A* / B) % | Baseline tốt nhất | Trung vị (ms) D / A* / B | CV trung vị / p90 / >20% | Trùng nhãn chia đôi | Chênh >10% (trung vị) | Cổng G2 |",
        "|---|---|---|---:|---:|---|---|---|---:|---:|---:|---|",
    ]

    for r in results:
        lm = r["label_mix_pct"]
        mix_str = f"{lm['dijkstra']:.1f} / {lm['astar']:.1f} / {lm['bidir']:.1f}"
        mm = r["median_ms"]
        med_str = f"{mm['dijkstra']:.3f} / {mm['astar']:.3f} / {mm['bidir']:.3f}"
        cv_str = f"{r['cv_median_pct']:.1f}% / {r['cv_p90_pct']:.1f}% / {r['cv_gt_20_pct']:.1f}%"
        agree_str = f"**{r['split_half_agreement_pct']:.2f}%**" if r["g2_suspect"] else f"{r['split_half_agreement_pct']:.2f}%"
        margin_str = f"{r['margin_gt_10_pct']:.1f}% ({r['margin_median_pct']:.1f}%)"
        flags = []
        if r["g2_suspect"]:
            flags.append("NGHI NGỜ (<85%)")
        if r["g2_dominant_gt_90"]:
            flags.append("Lệch >90%")
        g2_str = "; ".join(flags) if flags else "ĐẠT"
        nodes_str = f"{r['n_nodes']:,}" if r["n_nodes"] is not None else "N/A"
        lines.append(
            f"| `{r['graph']}` | {r['group']} | `{r['split']}` | {nodes_str} | {r['n_queries']:,} | "
            f"{mix_str} | `{r['best_fixed']}` | {med_str} | {cv_str} | {agree_str} | {margin_str} | {g2_str} |"
        )

    lines.extend([
        "",
        "## 2. Kết quả kiểm tra Cổng G2",
        "",
    ])

    flagged = [r for r in results if r["g2_suspect"] or r["g2_dominant_gt_90"]]
    if not flagged:
        lines.append("- Tất cả các tập đều đạt ngưỡng Cổng G2: độ trùng nhãn chia đôi $\\ge 85\\%$ và không có thuật toán nào chiếm $> 90\\%$ nhãn.")
    else:
        for r in flagged:
            lines.append(f"- **`{r['graph']}` (`{r['split']}`):** " + " ".join(r["g2_notes"]))

    lines.extend([
        "",
        "## 3. So sánh nhóm đồ thị cũ và mới (`dev`)",
        "",
        "| Nhóm | Số đồ thị | Trung bình CV trung vị | Trung bình trùng nhãn chia đôi | Trung bình chênh >10% | Trung bình headroom |",
        "|---|---:|---:|---:|---:|---:|",
    ])

    for grp_name in ("old", "new"):
        sub = [r for r in results if r["split"] == "dev" and r["group"] == grp_name]
        if not sub:
            continue
        avg_cv = sum(r["cv_median_pct"] for r in sub) / len(sub)
        avg_agree = sum(r["split_half_agreement_pct"] for r in sub) / len(sub)
        avg_m10 = sum(r["margin_gt_10_pct"] for r in sub) / len(sub)
        avg_hr = sum(r["headroom_pct"] for r in sub) / len(sub)
        lines.append(
            f"| `{grp_name}` | {len(sub)} | {avg_cv:.2f}% | {avg_agree:.2f}% | {avg_m10:.2f}% | {avg_hr:.2f}% |"
        )

    lines.append("")
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Audit label quality across all available benchmark runs.")
    p.add_argument("--json-out", default="docs/results/label_quality.json")
    p.add_argument("--md-out", default="docs/results/label_quality.md")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    results: list[dict] = []
    for slug in ALL:
        for split, kind in SPLITS:
            if exists(slug, kind):
                runs_path = path(slug, kind)
                print(f"[label_quality] analyzing {slug} ({split}) -> {runs_path.name}")
                results.append(analyze_runs(slug, split, runs_path))

    meta = {
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "commit": get_git_commit(),
        "algos": list(ALGOS),
        "graphs_old": OLD,
        "graphs_new": NEW,
        "cv_ddof": 1,
        "margin_formula": "(second_ms - best_ms) / best_ms",
        "g2_agreement_threshold_pct": 85.0,
        "g2_dominant_threshold_pct": 90.0,
    }
    payload = {"meta": meta, "results": results}

    json_out = ROOT / args.json_out
    md_out = ROOT / args.md_out
    json_out.parent.mkdir(parents=True, exist_ok=True)
    md_out.parent.mkdir(parents=True, exist_ok=True)

    json_out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    md_out.write_text(render_markdown(results, meta), encoding="utf-8")
    print(f"[label_quality] wrote {len(results)} records -> {args.json_out}, {args.md_out}")


if __name__ == "__main__":
    main()
