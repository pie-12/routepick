"""Render the Markdown report into a submission-ready DOCX.

Handles the subset of Markdown used in docs/BAO_CAO_RoutePick.md: headings,
paragraphs, bold/italic/code spans, bullet and numbered lists, pipe tables,
images (with captions), blockquotes and fenced code blocks. The output has a
cover page, a table-of-contents field, page numbers and A4 margins.

Usage:
    python scripts/build_report_docx.py
"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "BAO_CAO_RoutePick.md"
OUT = ROOT / "docs" / "BAO_CAO_RoutePick.docx"

NAVY = RGBColor(0x1E, 0x3A, 0x5F)
INK = RGBColor(0x1A, 0x1D, 0x23)
MUTED = RGBColor(0x6F, 0x6A, 0x5D)
BODY_FONT = "Times New Roman"
MONO_FONT = "Consolas"


# --------------------------------------------------------------------------- helpers
def set_cell_shading(cell, hex_color: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def add_field(paragraph, instr: str, placeholder: str = "") -> None:
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    run._r.append(fld_begin)

    run = paragraph.add_run()
    instr_el = OxmlElement("w:instrText")
    instr_el.set(qn("xml:space"), "preserve")
    instr_el.text = instr
    run._r.append(instr_el)

    run = paragraph.add_run()
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    run._r.append(fld_sep)

    if placeholder:
        paragraph.add_run(placeholder)

    run = paragraph.add_run()
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_end)


def setup_styles(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = Pt(13)
    normal.font.color.rgb = INK
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
    pf = normal.paragraph_format
    pf.space_after = Pt(6)
    pf.line_spacing = 1.35

    for name, size, color, italic in (
        ("Heading 1", 18, NAVY, False),
        ("Heading 2", 15, NAVY, False),
        ("Heading 3", 13.5, INK, False),
    ):
        st = doc.styles[name]
        st.font.name = BODY_FONT
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.italic = italic
        st.font.color.rgb = color
        st.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
        st.paragraph_format.space_before = Pt(14 if name == "Heading 1" else 10)
        st.paragraph_format.space_after = Pt(6)
        st.paragraph_format.keep_with_next = True


def setup_page(doc: Document) -> None:
    for section in doc.sections:
        section.page_height = Cm(29.7)
        section.page_width = Cm(21.0)
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.2)
        section.left_margin = Cm(3.0)
        section.right_margin = Cm(2.0)

        footer_p = section.footer.paragraphs[0]
        footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = footer_p.add_run("RoutePick · Đồ án Chuyên ngành 2 · ")
        run.font.size = Pt(9)
        run.font.color.rgb = MUTED
        add_field(footer_p, "PAGE")
        footer_p.runs[-1].font.size = Pt(9)


def add_cover(doc: Document) -> None:
    for _ in range(2):
        doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("ĐẠI HỌC ĐÀ NẴNG")
    r.bold = True
    r.font.size = Pt(14)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("TRƯỜNG ĐẠI HỌC CÔNG NGHỆ THÔNG TIN\nVÀ TRUYỀN THÔNG VIỆT–HÀN")
    r.bold = True
    r.font.size = Pt(13)

    doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("BÁO CÁO ĐỒ ÁN CHUYÊN NGÀNH 2")
    r.bold = True
    r.font.size = Pt(20)
    r.font.color.rgb = NAVY

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Xây dựng hệ thống chọn thuật toán tìm đường\ntheo từng truy vấn trên mạng đường Việt Nam")
    r.bold = True
    r.font.size = Pt(16)

    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("RoutePick: Query-Level Algorithm Selection for Shortest Paths\non Vietnamese Road Networks")
    r.italic = True
    r.font.size = Pt(12)
    r.font.color.rgb = MUTED

    for _ in range(2):
        doc.add_paragraph()

    for label, value in (
        ("Sinh viên thực hiện", "Nguyễn Tùng Lâm – 23IT138\nĐàm Thanh Phượng – 23IT219"),
        ("Lớp", "23JIT – Khoa Khoa học Máy tính"),
        ("Giảng viên hướng dẫn", "TS. Đặng Đại Thọ"),
        ("Học kỳ", "1, năm học 2026–2027"),
        ("Ngày hoàn thành", "22/11/2026"),
    ):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(f"{label}: ")
        r.font.size = Pt(12)
        r.bold = True
        r2 = p.add_run(value)
        r2.font.size = Pt(12)

    doc.add_page_break()


def add_toc(doc: Document) -> None:
    p = doc.add_paragraph()
    r = p.add_run("MỤC LỤC")
    r.bold = True
    r.font.size = Pt(16)
    r.font.color.rgb = NAVY
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p = doc.add_paragraph()
    add_field(p, r'TOC \o "1-2" \h \z \u', "Nhấn F9 (hoặc chuột phải → Update Field) để cập nhật mục lục.")
    doc.add_page_break()


# --------------------------------------------------------------------------- inline spans

LATEX_SIMPLE = {
    r"\times": "×", r"\ge": "≥", r"\le": "≤", r"\in": "∈", r"\to": "→",
    r"\sum": "Σ", r"\min": "min", r"\max": "max",
    r"\arg\min": "argmin", r"\arg\max": "argmax",
    r"\tau": "τ", r"\phi": "φ", r"\cdot": "·", r"\mid": " | ",
    r"\hat a": "â", r"\hat": "", r"\mathbb{1}": "1", r"\left": "", r"\right": "",
    r"\log": "log", r"\dfrac": "", r"\big(": "(", r"\big)": ")", r"\big": "",
    r"\Rightarrow": " ⇒ ", r"\Rightarrow": " ⇒ ", r"\dots": "…", r"\text{": "{", r"\;": " ",
    r"\varphi": "φ", r"\rho": "ρ", r"\phi": "φ", r"\iff": " ⇔ ", r"\qquad": "   ",
    r"\bar": "", r"\%": "%",
}

# Windows paths in the appendix must survive the LaTeX stripping.
PATH_WORDS = ("build", "routepick", "benchmark", "scripts", "ml", "api", "pipeline", "data", "docs", "src")


def latex_to_text(text: str) -> str:
    """Turn the small amount of inline LaTeX in the report into readable text."""
    for word in PATH_WORDS:
        text = text.replace("\\" + word, "\x00" + word)
    text = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"\1/\2", text)
    for key, value in LATEX_SIMPLE.items():
        text = text.replace(key, value)
    text = re.sub(r"\\[A-Za-z]+", "", text)
    text = text.replace("$", "").replace("{", "").replace("}", "")
    text = text.replace("\\", " ")
    for word in PATH_WORDS:
        text = text.replace("\x00" + word, "\\" + word)
    return re.sub(r"\s{2,}", " ", text).strip()


SPAN_RE = re.compile(r"(\*\*.+?\*\*|`[^`]+`|(?<![\w*])\*(?!\s)[^*]+?(?<!\s)\*(?![\w*])|\$[^$]+\$)")


def add_rich_text(paragraph, text: str, size: float | None = None, color: RGBColor | None = None) -> None:
    text = text.replace("\\*", "*").replace("\\_", "_")
    text = latex_to_text(text)
    for chunk in SPAN_RE.split(text):
        if not chunk:
            continue
        if chunk.startswith("**") and chunk.endswith("**") and len(chunk) > 4:
            run = paragraph.add_run(chunk[2:-2])
            run.bold = True
        elif chunk.startswith("`") and chunk.endswith("`") and len(chunk) > 2:
            run = paragraph.add_run(chunk[1:-1])
            run.font.name = MONO_FONT
            run.font.size = Pt((size or 13) - 1.5)
        elif chunk.startswith("*") and chunk.endswith("*") and len(chunk) > 2:
            run = paragraph.add_run(chunk[1:-1])
            run.italic = True
        elif chunk.startswith("$") and chunk.endswith("$") and len(chunk) > 2:
            run = paragraph.add_run(chunk[1:-1])
            run.italic = True
        else:
            run = paragraph.add_run(chunk)
        if size:
            run.font.size = Pt(size)
        if color:
            run.font.color.rgb = color


# --------------------------------------------------------------------------- blocks
def add_table(doc: Document, header: list[str], rows: list[list[str]]) -> None:
    table = doc.add_table(rows=1, cols=len(header))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    ncols = len(header)
    body_pt = 10.5 if ncols <= 6 else (9.0 if ncols <= 8 else 8.0)
    table.autofit = True
    hdr = table.rows[0].cells
    for i, text in enumerate(header):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        run = p.add_run(latex_to_text(text.replace("**", "")).strip())
        run.bold = True
        run.font.size = Pt(body_pt)
        set_cell_shading(hdr[i], "E8E3D6")
    # repeat the header when a table breaks across pages
    tr_pr = table.rows[0]._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)

    for row in rows:
        cells = table.add_row().cells
        for i, text in enumerate(row[:ncols]):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            add_rich_text(p, text.strip(), size=body_pt)
    doc.add_paragraph()


def add_image(doc: Document, alt: str, rel_path: str) -> None:
    path = (ROOT / "docs" / rel_path).resolve()
    if not path.exists():
        p = doc.add_paragraph()
        add_rich_text(p, f"[Thiếu hình: {rel_path}]", color=RGBColor(0xA1, 0x62, 0x07))
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(path), width=Cm(15.0))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cap.add_run(alt.replace("Hình ", "Hình ").strip())
    r.italic = True
    r.font.size = Pt(10.5)
    r.font.color.rgb = MUTED


def add_code_block(doc: Document, lines: list[str]) -> None:
    for line in lines:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Cm(0.4)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        run = p.add_run(line if line else " ")
        run.font.name = MONO_FONT
        run.font.size = Pt(8.0)
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(0x2B, 0x31, 0x3A)
    doc.add_paragraph()


# --------------------------------------------------------------------------- main parse
def parse_markdown(md: str) -> Document:
    doc = Document()
    setup_styles(doc)
    setup_page(doc)
    add_cover(doc)
    add_toc(doc)

    lines = md.splitlines()
    i = 0
    first_h1_seen = False

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # fenced code
        if stripped.startswith("```"):
            block = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block.append(lines[i])
                i += 1
            i += 1
            add_code_block(doc, block)
            continue

        # images
        m = re.match(r"!\[(.*?)\]\((.*?)\)", stripped)
        if m:
            add_image(doc, m.group(1), m.group(2))
            i += 1
            continue

        # tables
        if stripped.startswith("|") and i + 1 < len(lines) and set(lines[i + 1].strip()) <= set("|-: "):
            header = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            add_table(doc, header, rows)
            continue

        # headings
        if stripped.startswith("#"):
            level = len(stripped) - len(stripped.lstrip("#"))
            text = stripped[level:].strip()
            if level == 1 and not first_h1_seen:
                # the cover already contains the title
                first_h1_seen = True
                i += 1
                continue
            if text.upper().startswith("CHƯƠNG") or text.upper().startswith("PHỤ LỤC"):
                doc.add_page_break()
                doc.add_heading(text, level=1)
            elif level == 2:
                doc.add_heading(text, level=1)
            elif level == 3:
                doc.add_heading(text, level=2)
            else:
                doc.add_heading(text, level=3)
            i += 1
            continue

        # horizontal rule
        if stripped in ("---", "***", "___"):
            i += 1
            continue

        # blockquote
        if stripped.startswith(">"):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.8)
            p.paragraph_format.right_indent = Cm(0.5)
            add_rich_text(p, stripped.lstrip("> ").strip(), size=11.5, color=MUTED)
            for run in p.runs:
                run.italic = True
            i += 1
            continue

        # bullet list (manual marker: Word list styles share one global counter)
        if re.match(r"^[-*]\s+", stripped):
            while i < len(lines) and re.match(r"^[-*]\s+", lines[i].strip()):
                text = re.sub(r"^[-*]\s+", "", lines[i].strip())
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Cm(0.9)
                p.paragraph_format.first_line_indent = Cm(-0.45)
                p.paragraph_format.space_after = Pt(3)
                add_rich_text(p, "\u2022\u00a0\u00a0" + text)
                i += 1
            continue

        # numbered list (restart at 1 for every list)
        if re.match(r"^\d+\.\s+", stripped):
            n = 0
            while i < len(lines) and re.match(r"^\d+\.\s+", lines[i].strip()):
                n += 1
                text = re.sub(r"^\d+\.\s+", "", lines[i].strip())
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Cm(0.9)
                p.paragraph_format.first_line_indent = Cm(-0.45)
                p.paragraph_format.space_after = Pt(3)
                add_rich_text(p, f"{n}.\u00a0\u00a0" + text)
                i += 1
            continue

        # blank / paragraph
        if not stripped:
            i += 1
            continue

        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        add_rich_text(p, stripped)
        i += 1

    return doc


def main() -> None:
    md = SRC.read_text(encoding="utf-8")
    # The cover page already carries the title and subtitle; drop them from the body.
    lines = md.splitlines()
    out_lines, dropped = [], 0
    for line in lines:
        stripped = line.strip()
        if dropped < 2 and (stripped.startswith("# BÁO CÁO") or stripped.startswith("## RoutePick")):
            dropped += 1
            continue
        out_lines.append(line)
    doc = parse_markdown("\n".join(out_lines))
    doc.save(OUT)
    print(f"Wrote {OUT} ({OUT.stat().st_size/1024:.0f} KB)")


if __name__ == "__main__":
    main()
