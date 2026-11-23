"""Convert the RoutePick report to the VKU skill's markdown dialect.

The opencode skill `vku-do-an-report` (C:\\Users\\Admin\\.config\\opencode\\skills)
builds a DOCX with the VKU cover, logo, page frame, TOC field and Roman/Arabic
page numbering. Its parser expects `# ` for chapters, `## ` for sections and has
no support for code fences or LaTeX, so this script rewrites the report:

  - shifts headings up one level (## -> #, ### -> ##)
  - strips the title block (the skill draws its own cover)
  - turns fenced code blocks into bullet lists (a fenced line starting with "#"
    would otherwise be parsed as a chapter heading)
  - converts the few inline LaTeX fragments to plain text
  - moves the appendices before the reference list (VKU order)

Usage:
    python scripts/build_vku_report.py --docx docs/BAO_CAO_RoutePick_VKU.docx
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
SKILL = Path.home() / ".config" / "opencode" / "skills" / "vku-do-an-report"

LATEX = {
    r"\times": "×", r"\ge": "≥", r"\le": "≤", r"\in": "∈", r"\to": "→", r"\sum": "Σ",
    r"\min": "min", r"\max": "max", r"\arg\min": "argmin", r"\arg\max": "argmax",
    r"\tau": "τ", r"\phi": "φ", r"\varphi": "φ", r"\rho": "ρ", r"\cdot": "·",
    r"\mid": " | ", r"\Rightarrow": " ⇒ ", r"\iff": " ⇔ ", r"\dots": "…",
    r"\hat a": "â", r"\hat": "", r"\mathbb{1}": "1", r"\left": "", r"\right": "",
    r"\log": "log", r"\dfrac": "", r"\big(": "(", r"\big)": ")", r"\big": "",
    r"\qquad": "   ", r"\bar": "", r"\;": " ", r"\,": " ", r"\ ": " ",
}


def latex_to_text(text: str) -> str:
    for k, v in LATEX.items():
        text = text.replace(k, v)
    text = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"\1/\2", text)
    text = re.sub(r"\\[A-Za-z]+", "", text)
    text = text.replace("$", "").replace("{", "").replace("}", "")
    return re.sub(r"\s{2,}", " ", text)


def convert(md: str) -> str:
    lines = md.splitlines()
    # drop the title block and the abstract: VKU content starts at MO DAU (= page 1)
    start = next((i for i, l in enumerate(lines) if l.startswith("## MỞ ĐẦU")), 0)
    lines = lines[start:]

    out: list[str] = []
    in_fence = False
    for raw in lines:
        line = raw.rstrip()

        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue

        if in_fence:
            if line.strip():
                out.append("- " + latex_to_text(line.strip().replace("`", "")))
            continue

        if line.strip() in {"---", "***", "___"}:
            continue

        m = re.match(r"^(#{2,4})\s+(.*)$", line)
        if m:
            level = len(m.group(1)) - 1  # ## -> #, ### -> ##, #### -> ###
            out.append("#" * level + " " + latex_to_text(m.group(2)))
            continue

        # italics *x* -> plain, keep bold **x**; markdown backticks -> plain
        line = line.replace("`", "")
        line = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"\1", line)
        out.append(latex_to_text(line))

    text = "\n".join(out)

    # keep the order the skill expects: Ket luan -> Tai lieu tham khao -> Phu luc,
    # so both the references and the appendices get Roman page numbers
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip() + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--content", default=str(DOCS / "BAO_CAO_RoutePick.md"))
    ap.add_argument("--out-content", default=str(DOCS / "_vku_content.md"))
    ap.add_argument("--cover", default=str(DOCS / "_vku_cover.json"))
    ap.add_argument("--docx", default=str(DOCS / "BAO_CAO_RoutePick_VKU.docx"))
    args = ap.parse_args()

    md = Path(args.content).read_text(encoding="utf-8")
    converted = convert(md)
    Path(args.out_content).write_text(converted, encoding="utf-8")

    cover = {
        "school": "TRƯỜNG ĐẠI HỌC CÔNG NGHỆ THÔNG TIN &",
        "school2": "TRUYỀN THÔNG VIỆT - HÀN",
        "faculty": "Khoa Khoa học Máy tính",
        "report_type": ["BÁO CÁO", "ĐỒ ÁN CHUYÊN NGÀNH 2"],
        "course": "NGÀNH: CÔNG NGHỆ THÔNG TIN",
        "title": "XÂY DỰNG HỆ THỐNG CHỌN THUẬT TOÁN TÌM ĐƯỜNG THEO TỪNG TRUY VẤN TRÊN MẠNG ĐƯỜNG VIỆT NAM",
        "subtitle": ["(RoutePick — Dijkstra · A* · Bidirectional; benchmark C++17; mô hình MLP, ONNX)"],
        "students": ["Nguyễn Tùng Lâm – 23IT138", "Đàm Thanh Phượng – 23IT219"],
        "class": "23JIT",
        "major": "Công nghệ thông tin",
        "advisor": "TS. Đặng Đại Thọ",
        "date": "Đà Nẵng, tháng 11 năm 2026",
        "short_title": "ĐỒ ÁN CHUYÊN NGÀNH 2 – ROUTEPICK",
        "footer_left": "Khoa Khoa học Máy tính",
        "logo": str(SKILL / "assets" / "vku-logo-color.png"),
    }
    Path(args.cover).write_text(json.dumps(cover, ensure_ascii=False, indent=2), encoding="utf-8")

    cmd = [sys.executable, str(SKILL / "scripts" / "build_report.py"),
           "--content", args.out_content, "--cover", args.cover, "--out", args.docx]
    print("running:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    print("wrote", args.docx)


if __name__ == "__main__":
    main()
