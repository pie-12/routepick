# -*- coding: utf-8 -*-
"""
build_report.py — Tạo báo cáo/đồ án chuẩn VKU từ Markdown + JSON.

Cách dùng:
    python build_report.py --content report-content.md --cover cover-info.json --out BAO_CAO.docx

Quy ước Markdown:
    # Heading 1      -> chương / mở đầu / kết luận (tự sang trang)
    ## Heading 2     -> mục 1.1, 2.1...
    ### Heading 3
    - bullet         -> bullet cấp 1
      - bullet       -> bullet cấp 2
    **đậm**
    | bảng | ... |
    |---|---|
    ![Caption](path/to/image.png)
    [PAGEBREAK]
    # TÀI LIỆU THAM KHẢO  -> bắt đầu section La Mã + danh mục tham khảo
"""

import argparse
import json
import os
import re
from pathlib import Path

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn, nsdecls
from docx.oxml import OxmlElement, parse_xml

SKILL_DIR = Path(__file__).resolve().parent.parent
DEFAULT_LOGO = SKILL_DIR / "assets" / "vku-logo-color.png"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def set_run(run, bold=False, italic=False, size=13, color=None):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = RGBColor(*color)


def add_rich_runs(p, text, size=13, bold=False, italic=False):
    """Hỗ trợ **đậm** trong một đoạn."""
    parts = re.split(r"(\*\*.*?\*\*)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) >= 4:
            r = p.add_run(part[2:-2])
            set_run(r, bold=True, size=size, italic=italic)
        else:
            r = p.add_run(part)
            set_run(r, bold=bold, size=size, italic=italic)
    return p


def para(doc, text="", bold=False, italic=False, size=13, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
         first_indent=1.0, space_before=0, space_after=6, line=1.3):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.first_line_indent = Cm(first_indent)
    p.paragraph_format.line_spacing = line
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    add_rich_runs(p, text, size=size, bold=bold, italic=italic)
    return p


def heading(doc, text, level=1):
    p = doc.add_heading(text, level=level)
    if level == 1:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    return p


def bullet(doc, text, level=0):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.left_indent = Cm(0.75 + 0.75 * level)
    p.paragraph_format.first_line_indent = Cm(-0.5)
    mark = "•" if level == 0 else "◦"
    r = p.add_run(mark + " ")
    set_run(r, size=13)
    add_rich_runs(p, text, size=13)
    return p


def numbered(doc, number, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.left_indent = Cm(0.75)
    p.paragraph_format.first_line_indent = Cm(-0.5)
    r = p.add_run(f"{number}. ")
    set_run(r, size=13)
    add_rich_runs(p, text, size=13)
    return p


def add_table(doc, headers, rows, font_size=11):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True

    # Keep each row on one page and repeat the header row on page breaks.
    # Without this, a table can split a row in half and the next page loses
    # the header, which is a common formatting defect in long reports.
    for row in table.rows:
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
    table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))

    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(2)
        add_rich_runs(p, h, size=font_size, bold=True)
        tcPr = hdr[i]._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:fill"), "D9E2F3")
        tcPr.append(shd)
    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_after = Pt(2)
            add_rich_runs(p, str(val), size=font_size)

    # Rows added above also need cantSplit; otherwise Word can split a data
    # row across pages even though the header row was protected.
    for row in table.rows:
        trPr = row._tr.get_or_add_trPr()
        if trPr.find(qn("w:cantSplit")) is None:
            trPr.append(OxmlElement("w:cantSplit"))

    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return table


def add_image(doc, caption, path, content_dir, width_cm=14.0):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    img_path = Path(path)
    if not img_path.is_absolute():
        img_path = (content_dir / img_path).resolve()
    if img_path.exists():
        try:
            p.add_run().add_picture(str(img_path), width=Cm(width_cm))
        except Exception:
            r = p.add_run(f"[KHÔNG CHÈN ĐƯỢC HÌNH: {path}]")
            set_run(r, italic=True, size=11, color=(192, 0, 0))
    else:
        r = p.add_run(f"[THIẾU HÌNH: {path}]")
        set_run(r, italic=True, size=11, color=(192, 0, 0))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.first_line_indent = Cm(0)
    cap.paragraph_format.space_after = Pt(8)
    r = cap.add_run(caption)
    set_run(r, italic=True, size=11)
    return p


# ---------------------------------------------------------------------------
# Markdown parser
# ---------------------------------------------------------------------------

IMG_RE = re.compile(r"^!\[(.*?)\]\((.*?)\)\s*$")


def is_special(s):
    return (
        not s
        or s.startswith("# ")
        or s.startswith("## ")
        or s.startswith("### ")
        or s == "[PAGEBREAK]"
        or s.startswith("![")
        or s.startswith("|")
        or s.startswith("- ")
        or s.startswith("* ")
        or re.match(r"^\[\d+\]", s)
        or re.match(r"^\d+\.\s+", s)
    )


def parse_blocks(text):
    lines = text.splitlines()
    blocks = []
    in_refs = False
    i = 0
    while i < len(lines):
        raw = lines[i].rstrip()
        s = raw.strip()
        if not s:
            i += 1
            continue
        if s == "[PAGEBREAK]":
            blocks.append(("pagebreak", None))
            i += 1
            continue
        if s.startswith("# "):
            title = s[2:].strip()
            in_refs = "TÀI LIỆU THAM KHẢO" in title.upper()
            blocks.append(("h1", title))
            i += 1
            continue
        if s.startswith("## "):
            blocks.append(("h2", s[3:].strip()))
            i += 1
            continue
        if s.startswith("### "):
            blocks.append(("h3", s[4:].strip()))
            i += 1
            continue
        if in_refs and re.match(r"^\[\d+\]", s):
            blocks.append(("ref", s))
            i += 1
            continue
        m = IMG_RE.match(s)
        if m:
            blocks.append(("image", (m.group(1).strip(), m.group(2).strip())))
            i += 1
            continue
        if s.startswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i].strip())
                i += 1
            blocks.append(("table", table_lines))
            continue
        if s.startswith("- ") or s.startswith("* "):
            items = []
            while i < len(lines):
                t = lines[i]
                ts = t.strip()
                if not (ts.startswith("- ") or ts.startswith("* ")):
                    break
                indent = len(t) - len(t.lstrip(" "))
                items.append((indent // 2, ts[2:].strip()))
                i += 1
            blocks.append(("bullets", items))
            continue
        m = re.match(r"^(\d+)\.\s+(.*)$", s)
        if m:
            items = []
            while i < len(lines):
                t = lines[i].strip()
                mm = re.match(r"^(\d+)\.\s+(.*)$", t)
                if not mm:
                    break
                items.append((mm.group(1), mm.group(2)))
                i += 1
            blocks.append(("numbered", items))
            continue
        # paragraph
        parts = [s]
        i += 1
        while i < len(lines):
            t = lines[i].strip()
            if is_special(t):
                break
            parts.append(t)
            i += 1
        blocks.append(("p", " ".join(parts)))
    return blocks


def parse_table(lines):
    rows = []
    for line in lines:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c != ""):
            continue
        rows.append(cells)
    if not rows:
        return [], []
    return rows[0], rows[1:]


# ---------------------------------------------------------------------------
# DOCX helpers: sections, page numbers, header/footer
# ---------------------------------------------------------------------------

def setup_section(section):
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(3)
    section.right_margin = Cm(2)
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.header_distance = Cm(1.0)
    section.footer_distance = Cm(1.0)


def set_page_numbering(section, fmt, start=1):
    for el in section._sectPr.findall(qn("w:pgNumType")):
        section._sectPr.remove(el)
    pg = OxmlElement("w:pgNumType")
    pg.set(qn("w:fmt"), fmt)
    if start is not None:
        pg.set(qn("w:start"), str(start))
    section._sectPr.append(pg)


def add_page_field(paragraph):
    run = paragraph.add_run()
    fld1 = OxmlElement("w:fldChar")
    fld1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld2 = OxmlElement("w:fldChar")
    fld2.set(qn("w:fldCharType"), "end")
    run._r.append(fld1)
    run._r.append(instr)
    run._r.append(fld2)


def add_bottom_border(paragraph):
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "4")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "808080")
    pBdr.append(bottom)
    pPr.append(pBdr)


def make_footer(footer, left_text):
    for p in list(footer.paragraphs):
        p._element.getparent().remove(p._element)
    table = footer.add_table(rows=1, cols=2, width=Cm(16))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.columns[0].width = Cm(8)
    table.columns[1].width = Cm(8)
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "nil")
        borders.append(el)
    tblPr.append(borders)
    c0, c1 = table.cell(0, 0), table.cell(0, 1)
    p0 = c0.paragraphs[0]
    p0.text = ""
    p0.paragraph_format.first_line_indent = Cm(0)
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(0)
    r = p0.add_run(left_text)
    set_run(r, italic=True, size=9, color=(89, 89, 89))
    p1 = c1.paragraphs[0]
    p1.text = ""
    p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p1.paragraph_format.first_line_indent = Cm(0)
    p1.paragraph_format.space_before = Pt(0)
    p1.paragraph_format.space_after = Pt(0)
    r = p1.add_run("Trang ")
    set_run(r, size=9)
    add_page_field(p1)


def add_toc_field(paragraph):
    run = paragraph.add_run()
    fld1 = OxmlElement("w:fldChar")
    fld1.set(qn("w:fldCharType"), "begin")
    fld1.set(qn("w:dirty"), "true")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = ' TOC \\o "1-2" \\h \\z \\u '
    fld2 = OxmlElement("w:fldChar")
    fld2.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t")
    t.text = "Nhấn chuột phải và chọn Update Field để cập nhật mục lục."
    fld3 = OxmlElement("w:fldChar")
    fld3.set(qn("w:fldCharType"), "end")
    run._r.append(fld1)
    run._r.append(instr)
    run._r.append(fld2)
    run._r.append(t)
    run._r.append(fld3)


# ---------------------------------------------------------------------------
# Cover
# ---------------------------------------------------------------------------

def resolve_logo(value, cover_path):
    if not value:
        return DEFAULT_LOGO
    p = Path(value)
    candidates = []
    if p.is_absolute():
        candidates.append(p)
    candidates += [cover_path.parent / p, Path.cwd() / p, SKILL_DIR / p,
                   SKILL_DIR / "assets" / p.name, DEFAULT_LOGO]
    for c in candidates:
        if c.exists():
            return c
    return DEFAULT_LOGO


def build_cover(doc, cover, cover_path):
    school = cover.get("school", "TRƯỜNG ĐẠI HỌC CÔNG NGHỆ THÔNG TIN &")
    school2 = cover.get("school2", "TRUYỀN THÔNG VIỆT - HÀN")
    faculty = cover.get("faculty", "Khoa Khoa Học Máy Tính")
    report_type = cover.get("report_type", ["ĐỀ CƯƠNG", "ĐỒ ÁN MÔN HỌC"])
    if isinstance(report_type, str):
        report_type = [report_type]
    course = cover.get("course", "")
    title = cover.get("title", "TÊN ĐỀ TÀI")
    subtitle = cover.get("subtitle", [])
    if isinstance(subtitle, str):
        subtitle = [subtitle]
    students = cover.get("students", [])
    class_name = cover.get("class", "")
    major = cover.get("major", "")
    advisor = cover.get("advisor", "")
    date_text = cover.get("date", "")
    logo = resolve_logo(cover.get("logo"), cover_path)

    # Page border chỉ cho trang bìa
    pgBorders = parse_xml(
        '<w:pgBorders %s w:display="firstPage">'
        '<w:top w:val="twistedLines1" w:sz="18" w:space="1" w:color="auto"/>'
        '<w:left w:val="twistedLines1" w:sz="18" w:space="4" w:color="auto"/>'
        '<w:bottom w:val="twistedLines1" w:sz="18" w:space="1" w:color="auto"/>'
        '<w:right w:val="twistedLines1" w:sz="18" w:space="4" w:color="auto"/>'
        '</w:pgBorders>' % nsdecls("w")
    )
    doc.sections[0]._sectPr.append(pgBorders)

    def cpara(text, size=16, bold=False, space_before=0, space_after=0):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_before = Pt(space_before)
        p.paragraph_format.space_after = Pt(space_after)
        r = p.add_run(text)
        set_run(r, bold=bold, size=size)
        return p

    cpara(school, size=16, space_before=10)
    cpara(school2, size=16)
    cpara(faculty, size=18, bold=True, space_before=4)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)
    try:
        p.add_run().add_picture(str(logo), width=Cm(4.2))
    except Exception:
        r = p.add_run("[THIẾU LOGO]")
        set_run(r, italic=True, size=10, color=(192, 0, 0))

    for line in report_type:
        cpara(line, size=32, bold=True, space_before=18 if line == report_type[0] else 0)
    if course:
        cpara(course, size=16, bold=True, space_before=6)
    cpara("TÊN ĐỀ TÀI", size=24, bold=True, space_before=22)
    cpara(title, size=18, bold=True, space_before=6)
    for line in subtitle:
        cpara(line, size=11, bold=True)

    info_rows = [("Sinh viên:", "\n".join(students))]
    if class_name:
        info_rows.append(("Lớp:", class_name))
    if major:
        info_rows.append(("Ngành:", major))
    if advisor:
        info_rows.append(("Giảng viên hướng dẫn:", advisor))

    info_tbl = doc.add_table(rows=0, cols=2)
    info_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    info_tbl.autofit = False
    info_tbl.columns[0].width = Cm(6.4)
    info_tbl.columns[1].width = Cm(9.2)
    for idx, (label, value) in enumerate(info_rows):
        cells = info_tbl.add_row().cells
        cells[0].width = Cm(6.4)
        cells[1].width = Cm(9.2)
        p0 = cells[0].paragraphs[0]
        p0.text = ""
        p0.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p0.paragraph_format.first_line_indent = Cm(0)
        p0.paragraph_format.space_before = Pt(24 if idx == 0 else 0)
        p0.paragraph_format.space_after = Pt(0)
        p0.paragraph_format.line_spacing = 1.15
        r = p0.add_run(label)
        set_run(r, bold=False, size=16)
        p1 = cells[1].paragraphs[0]
        p1.text = ""
        p1.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p1.paragraph_format.first_line_indent = Cm(0)
        p1.paragraph_format.space_before = Pt(24 if idx == 0 else 0)
        p1.paragraph_format.space_after = Pt(0)
        p1.paragraph_format.line_spacing = 1.15
        for j, line in enumerate(str(value).split("\n")):
            if j:
                p1.add_run().add_break()
            r = p1.add_run(line)
            set_run(r, bold=True, size=16)

    for _ in range(3):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.add_run("")
    if date_text:
        cpara(date_text, size=16, bold=True, space_before=30)


# ---------------------------------------------------------------------------
# Fonts
# ---------------------------------------------------------------------------

def force_tnr_rpr(rPr):
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rFonts.set(qn(attr), "Times New Roman")
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rFonts.get(qn(attr)) is not None:
            del rFonts.attrib[qn(attr)]


def fix_all_fonts(doc):
    styles_el = doc.styles.element
    dd = styles_el.find(qn("w:docDefaults"))
    if dd is not None:
        rpd = dd.find(qn("w:rPrDefault"))
        if rpd is not None:
            rPr = rpd.find(qn("w:rPr"))
            if rPr is None:
                rPr = OxmlElement("w:rPr")
                rpd.append(rPr)
            force_tnr_rpr(rPr)
    for st in doc.styles:
        try:
            rPr = st._element.find(qn("w:rPr"))
            if rPr is None:
                rPr = OxmlElement("w:rPr")
                st._element.insert(0, rPr)
            force_tnr_rpr(rPr)
        except Exception:
            pass
    for r in doc.element.body.iter(qn("w:r")):
        rPr = r.find(qn("w:rPr"))
        if rPr is None:
            rPr = OxmlElement("w:rPr")
            r.insert(0, rPr)
        force_tnr_rpr(rPr)
    for s in doc.sections:
        for hf in (s.header, s.footer, s.first_page_header, s.first_page_footer,
                   s.even_page_header, s.even_page_footer):
            try:
                for r in hf._element.iter(qn("w:r")):
                    rPr = r.find(qn("w:rPr"))
                    if rPr is None:
                        rPr = OxmlElement("w:rPr")
                        r.insert(0, rPr)
                    force_tnr_rpr(rPr)
            except Exception:
                pass
    # theme fonts
    for rel in doc.part.rels.values():
        if "theme" in rel.reltype:
            try:
                part = rel.target_part
                xml = part.blob.decode("utf-8")
                xml = xml.replace('typeface="Calibri"', 'typeface="Times New Roman"')
                xml = xml.replace('typeface="Cambria"', 'typeface="Times New Roman"')
                part._blob = xml.encode("utf-8")
            except Exception:
                pass


# ---------------------------------------------------------------------------
# Main builder
# ---------------------------------------------------------------------------

def build(content_path, cover_path, out_path, add_toc=True, front_path=None, lists_path=None):
    content_path = Path(content_path).resolve()
    cover_path = Path(cover_path).resolve()
    out_path = Path(out_path).resolve()
    cover = json.loads(cover_path.read_text(encoding="utf-8"))
    text = content_path.read_text(encoding="utf-8")
    blocks = parse_blocks(text)

    doc = Document()
    sec = doc.sections[0]
    setup_section(sec)
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(13)
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    pf = style.paragraph_format
    pf.line_spacing = 1.3
    pf.space_after = Pt(6)
    pf.space_before = Pt(0)
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    for name, size in [("Heading 1", 16), ("Heading 2", 13), ("Heading 3", 13)]:
        st = doc.styles[name]
        st.font.name = "Times New Roman"
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = RGBColor(0, 0, 0)
        st._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        p = st.paragraph_format
        p.line_spacing = 1.3
        p.space_before = Pt(12 if name == "Heading 1" else 6)
        p.space_after = Pt(6)
        p.first_line_indent = Cm(0)
        p.keep_with_next = True

    for name, size in [("TOC 1", 13), ("TOC 2", 13), ("TOC 3", 12),
                       ("Header", 9), ("Footer", 9), ("Caption", 12),
                       ("Table Grid", 13), ("List Paragraph", 13)]:
        try:
            st = doc.styles[name]
            st.font.name = "Times New Roman"
            st.font.size = Pt(size)
            st._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        except Exception:
            pass

    build_cover(doc, cover, cover_path)

    def render_front(path, first_section=False):
        sec = doc.add_section(WD_SECTION.NEW_PAGE)
        setup_section(sec)
        set_page_numbering(sec, "lowerRoman", 1 if first_section else None)
        sec.header.is_linked_to_previous = False
        sec.footer.is_linked_to_previous = False
        make_footer(sec.footer, cover.get("footer_left", "Khoa Khoa học Máy tính"))
        first = True
        for kind, value in parse_blocks(Path(path).read_text(encoding="utf-8")):
            if kind == "h1":
                if not first:
                    doc.add_page_break()
                first = False
                heading(doc, value, 1)
            elif kind == "h2":
                heading(doc, value, 2)
            elif kind == "p":
                para(doc, value)
            elif kind == "bullets":
                for level, item in value:
                    bullet(doc, item, min(level, 2))
            elif kind == "table":
                headers, rows = parse_table(value)
                if headers:
                    add_table(doc, headers, rows, font_size=11)
            elif kind == "pagebreak":
                doc.add_page_break()

    # Front matter before the TOC: acknowledgements
    if front_path:
        render_front(front_path, first_section=True)

    # TOC section
    if add_toc:
        toc_sec = doc.add_section(WD_SECTION.NEW_PAGE)
        setup_section(toc_sec)
        # when front matter exists the TOC continues the Roman sequence
        set_page_numbering(toc_sec, "lowerRoman", None if front_path else 1)
        toc_sec.header.is_linked_to_previous = False
        toc_sec.footer.is_linked_to_previous = False
        make_footer(toc_sec.footer, "Mục lục")
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(12)
        r = p.add_run("MỤC LỤC")
        set_run(r, bold=True, size=16)
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.15
        add_toc_field(p)

    # Lists of abbreviations/tables/figures come after the TOC
    if lists_path:
        render_front(lists_path, first_section=not front_path)

    # Content section
    content_sec = doc.add_section(WD_SECTION.NEW_PAGE)
    setup_section(content_sec)
    set_page_numbering(content_sec, "decimal", 1)
    short_title = cover.get("short_title") or cover.get("title", "BÁO CÁO")
    content_sec.header.is_linked_to_previous = False
    hp = content_sec.header.paragraphs[0]
    hp.text = ""
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hp.paragraph_format.first_line_indent = Cm(0)
    r = hp.add_run(short_title)
    set_run(r, italic=True, size=9, color=(89, 89, 89))
    add_bottom_border(hp)
    content_sec.footer.is_linked_to_previous = False
    make_footer(content_sec.footer, cover.get("footer_left", "Khoa Khoa Học Máy Tính"))

    first_h1 = True
    in_references = False
    ref_sec = None

    for kind, value in blocks:
        if kind == "h1":
            title = value
            if "TÀI LIỆU THAM KHẢO" in title.upper():
                ref_sec = doc.add_section(WD_SECTION.NEW_PAGE)
                setup_section(ref_sec)
                set_page_numbering(ref_sec, "lowerRoman", 1)
                heading(doc, title, 1)
                in_references = True
                continue
            if not first_h1:
                doc.add_page_break()
            first_h1 = False
            in_references = False
            heading(doc, title, 1)
        elif kind == "h2":
            heading(doc, value, 2)
        elif kind == "h3":
            heading(doc, value, 3)
        elif kind == "p":
            if in_references and re.match(r"^\[\d+\]", value):
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.line_spacing = 1.3
                p.paragraph_format.space_after = Pt(3)
                p.paragraph_format.left_indent = Cm(0.75)
                p.paragraph_format.first_line_indent = Cm(-0.75)
                add_rich_runs(p, value, size=13)
            else:
                para(doc, value)
        elif kind == "ref":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.3
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.left_indent = Cm(0.75)
            p.paragraph_format.first_line_indent = Cm(-0.75)
            add_rich_runs(p, value, size=13)
        elif kind == "bullets":
            for level, item in value:
                bullet(doc, item, min(level, 2))
        elif kind == "numbered":
            for num, item in value:
                numbered(doc, num, item)
        elif kind == "table":
            headers, rows = parse_table(value)
            if headers:
                add_table(doc, headers, rows)
        elif kind == "image":
            caption, path = value
            add_image(doc, caption, path, content_path.parent)
        elif kind == "pagebreak":
            doc.add_page_break()

    # Chỉ giữ page border ở bìa
    for s in doc.sections[1:]:
        for el in s._sectPr.findall(qn("w:pgBorders")):
            s._sectPr.remove(el)

    fix_all_fonts(doc)

    doc.core_properties.title = cover.get("title", "Báo cáo")
    doc.core_properties.author = "; ".join(cover.get("students", []))
    doc.core_properties.subject = cover.get("short_title", "")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    print(f"Đã tạo: {out_path}")
    print(f"- Blocks: {len(blocks)}")
    print(f"- Sections: {len(doc.sections)}")
    print("- Bước tiếp theo: chạy export_pdf.ps1 để update mục lục và xuất PDF.")


def main():
    ap = argparse.ArgumentParser(description="Tạo báo cáo/đồ án chuẩn VKU")
    ap.add_argument("--content", required=True, help="File Markdown nội dung")
    ap.add_argument("--cover", required=True, help="File JSON thông tin bìa")
    ap.add_argument("--out", required=True, help="File DOCX đầu ra")
    ap.add_argument("--no-toc", action="store_true", help="Không chèn mục lục")
    ap.add_argument("--front", default=None, help="Markdown trước mục lục (lời cảm ơn)")
    ap.add_argument("--lists", default=None, help="Markdown sau mục lục (danh mục viết tắt/bảng/hình)")
    args = ap.parse_args()
    build(args.content, args.cover, args.out, add_toc=not args.no_toc,
          front_path=args.front, lists_path=args.lists)


if __name__ == "__main__":
    main()
