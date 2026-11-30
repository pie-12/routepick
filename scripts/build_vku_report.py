"""Build the RoutePick report with the VKU layout, including front matter.

Two passes:
  1. build with placeholder page numbers for the list of tables/figures;
  2. read the exported PDF, find the printed page of every caption, rebuild.

The front matter (acknowledgements, abbreviations, list of tables, list of
figures) is a separate Roman-numbered section, so the content still starts at
page 1. It is generated here, not typed by hand, so the caption list always
matches the report.

Usage:
    python scripts/build_vku_report.py
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
BUILDER = ROOT / "scripts" / "vku_builder.py"
SKILL = Path.home() / ".config" / "opencode" / "skills" / "vku-do-an-report"
EXPORT = SKILL / "scripts" / "export_pdf.ps1"

LATEX = {
    r"\times": "×", r"\ge": "≥", r"\le": "≤", r"\in": "∈", r"\to": "→", r"\sum": "Σ",
    r"\min": "min", r"\max": "max", r"\arg\min": "argmin", r"\arg\max": "argmax",
    r"\tau": "τ", r"\phi": "φ", r"\varphi": "φ", r"\rho": "ρ", r"\cdot": "·",
    r"\mid": " | ", r"\Rightarrow": " ⇒ ", r"\iff": " ⇔ ", r"\dots": "…",
    r"\hat a": "â", r"\hat": "", r"\mathbb{1}": "1", r"\left": "", r"\right": "",
    r"\log": "log", r"\dfrac": "", r"\big(": "(", r"\big)": ")", r"\big": "",
    r"\qquad": "   ", r"\bar": "", r"\;": " ", r"\,": " ", r"\ ": " ",
    r"\%": "%", r"\_": "_", r"\&": "&", r"\#": "#",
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
            level = len(m.group(1)) - 1
            out.append("#" * level + " " + latex_to_text(m.group(2)))
            continue
        line = line.replace("`", "")
        line = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"\1", line)
        out.append(latex_to_text(line))
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip() + "\n"


def captions(md: str) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    tables = [(num, latex_to_text(re.sub(r"\*\*", "", title)).strip())
              for num, title in re.findall(r"\*\*Bảng ((?:\d+|[A-Z])\.\d+)\.\*\*\s*([^\n]+)", md)]
    figs = []
    for num, rest in re.findall(r"!\[Hình (\d+\.\d+)\.\s*([^\]]*)\]", md):
        figs.append((num, latex_to_text(rest).strip()))
    return tables, figs


ACK = """# LỜI CẢM ƠN

Trước hết, chúng em xin bày tỏ lòng cảm ơn chân thành tới TS. Đặng Đại Thọ, giảng viên hướng dẫn của đồ án. Những buổi trao đổi với thầy, đặc biệt là các câu hỏi về cách chọn baseline và cách đọc kết quả thực nghiệm, đã giúp chúng em nhận ra một số kết luận ban đầu chưa đúng và làm lại phần thực nghiệm. Phần phân rã hoà vốn ở Chương 3 cũng bắt đầu từ góp ý của thầy về việc phải tách chi phí quyết định ra khỏi thời gian tìm đường.

Chúng em cũng xin cảm ơn quý thầy cô Khoa Khoa học Máy tính đã góp ý cho đề cương và bản thử của đồ án. Các góp ý về độ đo và về việc kiểm chứng trên tập dữ liệu độc lập đã được chúng em đưa vào báo cáo.

Chúng em cảm ơn gia đình và bạn bè đã động viên, tạo điều kiện để chúng em hoàn thành đồ án đúng hạn.

Đồ án còn nhiều thiếu sót, chúng em mong nhận được góp ý của quý thầy cô và các bạn để tiếp tục hoàn thiện.

Đà Nẵng, tháng 11 năm 2026

Nhóm sinh viên thực hiện

Nguyễn Tùng Lâm — Đàm Thanh Phượng
"""

ABBREV = [
    ("A*", "Thuật toán A* (A-star)"),
    ("ALT", "A* với cận dưới landmark (A* with Landmarks)"),
    ("CSR", "Compressed Sparse Row — biểu diễn đồ thị dạng mảng nén"),
    ("CV", "Cross-validation — kiểm chứng chéo"),
    ("MLP", "Multi-layer Perceptron — mạng nơ-ron truyền thẳng"),
    ("ONNX", "Open Neural Network Exchange — định dạng trao đổi mô hình"),
    ("OSM", "OpenStreetMap"),
    ("p95", "Phân vị thứ 95 của phân bố độ trễ"),
    ("SCC", "Strongly Connected Component — thành phần liên thông mạnh"),
    ("TLTK", "Tài liệu tham khảo"),
]


def build_lists(tables, figs, pages: dict[str, str]) -> str:
    lines = ["# DANH MỤC TỪ VIẾT TẮT", "", "| Từ viết tắt | Diễn giải |", "|---|---|"]
    for ab, meaning in ABBREV:
        lines.append(f"| {ab} | {meaning} |")

    def short(text: str, limit: int = 78) -> str:
        return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"

    lines += ["", "# DANH MỤC BẢNG", "", "| Số hiệu | Tên bảng | Trang |", "|---|---|---|"]
    for num, title in tables:
        lines.append(f"| {num} | {short(title)} | {pages.get('Bảng ' + num + '.', '…')} |")

    lines += ["", "# DANH MỤC HÌNH", "", "| Số hiệu | Tên hình | Trang |", "|---|---|---|"]
    for num, title in figs:
        lines.append(f"| {num} | {short(title)} | {pages.get('Hình ' + num + '.', '…')} |")
    return "\n".join(lines) + "\n"


def export(docx: Path, pdf: Path) -> None:
    subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-File", str(EXPORT),
                    "-Docx", str(docx), "-Pdf", str(pdf)], check=True, capture_output=True,
                   env={**os.environ, "PYTHONIOENCODING": "utf-8"})


def page_map(pdf: Path, keys: list[str]) -> dict[str, str]:
    import pymupdf

    doc = pymupdf.open(pdf)
    found = {}
    for key in keys:
        for page in doc:
            text = page.get_text()
            if key in text:
                m = re.search(r"Trang\s+([0-9]+|[IVXLCDMivxlcdm]+)", text)
                found[key] = m.group(1) if m else "?"
                break
    return found


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--content", default=str(DOCS / "BAO_CAO_RoutePick.md"))
    ap.add_argument("--docx", default=str(DOCS / "BAO_CAO_RoutePick_VKU.docx"))
    ap.add_argument("--pdf", default=str(DOCS / "BAO_CAO_RoutePick_VKU.pdf"))
    args = ap.parse_args()

    md = Path(args.content).read_text(encoding="utf-8")
    (DOCS / "_vku_content.md").write_text(convert(md), encoding="utf-8")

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
    (DOCS / "_vku_cover.json").write_text(json.dumps(cover, ensure_ascii=False, indent=2), encoding="utf-8")

    tables, figs = captions(md)
    keys = [f"Bảng {n}." for n, _ in tables] + [f"Hình {n}." for n, _ in figs]

    ack = DOCS / "_vku_ack.md"
    ack.write_text(ACK, encoding="utf-8")
    lists = DOCS / "_vku_lists.md"
    lists.write_text(build_lists(tables, figs, {}), encoding="utf-8")

    for attempt in (1, 2):
        subprocess.run([sys.executable, str(BUILDER),
                        "--content", str(DOCS / "_vku_content.md"),
                        "--cover", str(DOCS / "_vku_cover.json"),
                        "--front", str(ack),
                        "--lists", str(lists),
                        "--out", args.docx], check=True, capture_output=True,
                       env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        export(Path(args.docx), Path(args.pdf))
        pages = page_map(Path(args.pdf), keys)
        missing = [k for k in keys if pages.get(k) in {None, "?"}]
        print(f"pass {attempt}: {len(pages)} captions located, missing {missing}")
        if attempt == 2:
            break
        lists.write_text(build_lists(tables, figs, pages), encoding="utf-8")

    print("wrote", args.docx)
    print("wrote", args.pdf)


if __name__ == "__main__":
    main()
