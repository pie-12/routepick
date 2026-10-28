# -*- coding: utf-8 -*-
"""Build the VKU ĐỀ CƯƠNG ĐỒ ÁN CHUYÊN NGÀNH 2 (5-page form).

This follows the official template in
`DACN2-De-cuong-chi-tiet.docx.pdf` (VKU, Khoa Khoa học Máy tính):
  I. Thông tin người thực hiện
  II. Tên đồ án
  III. Mô tả đồ án (3.1, 3.2, 3.3)
  IV. Nội dung thực hiện (4.1, 4.2, 4.3, 4.4)
  V. Kế hoạch thực hiện (bảng tuần)
  Ký tên GVHD + sinh viên

Run:
    python scripts/build_de_cuong_vku.py
"""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "DE_CUONG_RoutePick.docx"


def set_run(run, bold=False, italic=False, size=13, color=None):
    run.font.name = "Times New Roman"
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = RGBColor(*color)


def add_text(p, text, bold=False, italic=False, size=13):
    r = p.add_run(text)
    set_run(r, bold=bold, italic=italic, size=size)
    return r


def para(doc, text="", bold=False, italic=False, size=13, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
         first_indent=1.0, space_before=0, space_after=6, line=1.3):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.first_line_indent = Cm(first_indent)
    p.paragraph_format.line_spacing = line
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    if text:
        add_text(p, text, bold=bold, italic=italic, size=size)
    return p


def heading(doc, text, size=13, space_before=8, space_after=3):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.line_spacing = 1.2
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    add_text(p, text, bold=True, size=size)
    return p


def subheading(doc, text, size=13, space_before=5, space_after=2):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.line_spacing = 1.2
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    add_text(p, text, bold=True, size=size)
    return p


def bullet(doc, text, level=0):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.left_indent = Cm(1.1 + 0.6 * level)
    p.paragraph_format.first_line_indent = Cm(-0.5)
    add_text(p, "-\t" + text, size=13)
    return p


def add_bottom_border(p, sz=6, color="000000"):
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(sz))
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), color)
    pBdr.append(bottom)
    pPr.append(pBdr)


def shade_cell(cell, fill="D9E2F3"):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def set_cell_bottom_border(cell, sz=6, color="000000"):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = tcPr.find(qn("w:tcBorders"))
    if tcBorders is None:
        tcBorders = OxmlElement("w:tcBorders")
        tcPr.append(tcBorders)
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(sz))
    bottom.set(qn("w:space"), "0")
    bottom.set(qn("w:color"), color)
    tcBorders.append(bottom)


def set_cell_margins(cell, top=40, bottom=40, left=80, right=80):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for tag, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        el = OxmlElement(f"w:{tag}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        tcMar.append(el)
    tcPr.append(tcMar)


def cell_text(cell, text, bold=False, size=13, align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    add_text(p, text, bold=bold, size=size)


def no_borders(table):
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "nil")
        borders.append(el)
    tblPr.append(borders)


def build():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(3)
    sec.right_margin = Cm(2)
    sec.top_margin = Cm(2)
    sec.bottom_margin = Cm(2)

    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(13)
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    pf = style.paragraph_format
    pf.line_spacing = 1.3
    pf.space_after = Pt(6)
    pf.space_before = Pt(0)
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    # ------------------------------------------------------------------
    # Header: school / faculty and national motto
    # ------------------------------------------------------------------
    header = doc.add_table(rows=2, cols=3)
    header.alignment = WD_TABLE_ALIGNMENT.CENTER
    header.autofit = False
    no_borders(header)
    header.columns[0].width = Cm(9.2)
    header.columns[1].width = Cm(0.4)
    header.columns[2].width = Cm(6.4)

    left = header.cell(0, 0)
    left.merge(header.cell(1, 0))
    left.width = Cm(9.2)
    cell_text(left, "TRƯỜNG ĐẠI HỌC CÔNG NGHỆ THÔNG TIN\nVÀ TRUYỀN THÔNG VIỆT- HÀN\nKHOA KHOA HỌC MÁY TÍNH",
              bold=True, size=11.0, align=WD_ALIGN_PARAGRAPH.CENTER)
    left.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER

    spacer = header.cell(0, 1)
    spacer.merge(header.cell(1, 1))
    spacer.width = Cm(0.4)

    right = header.cell(0, 2)
    right.merge(header.cell(1, 2))
    right.width = Cm(6.4)
    cell_text(right, "CỘNG HOÀ XÃ HỘI CHỦ NGHĨA VIỆT NAM\nĐộc lập - Tự do - Hạnh phúc",
              bold=True, size=11.0, align=WD_ALIGN_PARAGRAPH.CENTER)
    right.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER

    line = doc.add_paragraph()
    line.paragraph_format.first_line_indent = Cm(0)
    line.paragraph_format.space_before = Pt(0)
    line.paragraph_format.space_after = Pt(4)
    add_bottom_border(line)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(6)
    add_text(p, "Đà Nẵng, ngày 29 tháng 10 năm 2026", italic=True, size=12)

    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    t.paragraph_format.first_line_indent = Cm(0)
    t.paragraph_format.space_before = Pt(2)
    t.paragraph_format.space_after = Pt(8)
    add_text(t, "ĐỀ CƯƠNG ĐỒ ÁN CHUYÊN NGÀNH 2", bold=True, size=16)

    # ------------------------------------------------------------------
    # I. Thông tin người thực hiện
    # ------------------------------------------------------------------
    heading(doc, "I. THÔNG TIN NGƯỜI THỰC HIỆN:", space_before=2)

    info = doc.add_table(rows=3, cols=2)
    info.style = "Table Grid"
    info.alignment = WD_TABLE_ALIGNMENT.CENTER
    info.autofit = False
    info.columns[0].width = Cm(9.5)
    info.columns[1].width = Cm(6.5)

    def fill_info_row(row_idx, left_text, right_text):
        cells = info.rows[row_idx].cells
        for i, text_val in enumerate((left_text, right_text)):
            cells[i].width = Cm(9.5) if i == 0 else Cm(6.5)
            set_cell_margins(cells[i], top=60, bottom=60, left=100, right=100)
            cell_text(cells[i], text_val, size=12.5)
            cells[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER

    fill_info_row(0,
                  "Họ và tên sinh viên: NGUYỄN TÙNG LÂM\nNgành: Công nghệ thông tin (kỹ sư)\nĐiện thoại: 0917947280",
                  "MSSV: 23IT138\nLớp: 23JIT\nEmail: lamnt.23it@vku.udn.vn")
    fill_info_row(1,
                  "Họ và tên sinh viên: ĐÀM THANH PHƯỢNG\nNgành: Công nghệ thông tin (kỹ sư)\nĐiện thoại: 0377510719",
                  "MSSV: 23IT219\nLớp: 23JIT\nEmail: phuongdt.23it@vku.udn.vn")
    gv = info.cell(2, 0).merge(info.cell(2, 1))
    gv.width = Cm(16.0)
    set_cell_margins(gv, top=60, bottom=60, left=100, right=100)
    cell_text(gv, "Giảng viên hướng dẫn: TS. Đặng Đại Thọ", size=12.5)
    gv.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER

    # ------------------------------------------------------------------
    # II. Tên đồ án
    # ------------------------------------------------------------------
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    add_text(p, "II. TÊN ĐỒ ÁN: ", bold=True, size=13)
    add_text(p, "XÂY DỰNG NỀN TẢNG ROUTEPICK: CHỌN THUẬT TOÁN TÌM ĐƯỜNG "
                "THEO TỪNG TRUY VẤN TRÊN BẢN ĐỒ VIỆT NAM", bold=True, size=13)

    # ------------------------------------------------------------------
    # III. Mô tả đồ án
    # ------------------------------------------------------------------
    heading(doc, "III. MÔ TẢ ĐỒ ÁN:", space_before=6)

    subheading(doc, "3.1. Tổng quan")
    para(doc, "Trong các hệ thống định tuyến, cùng một mạng đường nhưng không có thuật toán nào "
              "nhanh nhất cho mọi truy vấn. Dijkstra ổn định nhưng duyệt không gian tìm kiếm rộng; "
              "A* giảm số đỉnh cần mở rộng khi heuristic sát với khoảng cách thực; Bidirectional "
              "Dijkstra tìm từ hai phía và thường hiệu quả với một số truy vấn có khoảng cách trung bình. "
              "Các thư viện định tuyến phổ biến như OSRM, GraphHopper hay pgRouting thường chọn một "
              "thuật toán hoặc một cấu hình tiền xử lý cố định cho toàn hệ thống, bỏ qua sự khác biệt "
              "theo từng truy vấn.")
    para(doc, "Đề tài xây dựng nền tảng RoutePick, gồm ba thành phần: bộ benchmark ba thuật toán "
              "Dijkstra, A* và Bidirectional Dijkstra trên mạng đường OpenStreetMap của Đà Nẵng và "
              "Hà Nội; một mô hình học máy nhẹ chọn thuật toán nhanh nhất cho từng cặp điểm đi–đến; "
              "và một web demo hiển thị thời gian chạy, đường đi và lựa chọn của mô hình. Đề tài cũng "
              "kiểm tra khả năng chuyển giao Đà Nẵng sang Hà Nội và bổ sung cơ chế selective prediction: "
              "khi mô hình không đủ tự tin, hệ thống từ chối quyết định và quay về Dijkstra.")
    para(doc, "Phạm vi của đề tài gồm ba thuật toán, hai thành phố, khoảng 1.000 truy vấn mỗi thành phố, "
              "đồ thị tĩnh từ OpenStreetMap và mô hình học máy nhẹ chạy trên máy tính cá nhân. Đề tài "
              "không thực hiện cập nhật giao thông thời gian thực, không xây dựng ứng dụng dẫn đường "
              "hoàn chỉnh cho người dùng cuối và không dùng mô hình ngôn ngữ lớn.")

    subheading(doc, "3.2. Mục tiêu dự kiến đạt được")
    for text in [
        "Cài đặt và kiểm chứng ba thuật toán Dijkstra, A* và Bidirectional Dijkstra trên cùng một biểu diễn đồ thị.",
        "Xây dựng pipeline tải, làm sạch và chuyển đổi mạng đường OpenStreetMap của Đà Nẵng và Hà Nội thành đồ thị có trọng số.",
        "Sinh bộ truy vấn phân tầng theo khoảng cách, đo thời gian chạy và lưu kết quả benchmark có thể tái lập.",
        "Trích xuất đặc trưng của đồ thị và truy vấn, huấn luyện mô hình phân loại để chọn thuật toán nhanh nhất.",
        "Đánh giá mô hình trong cùng thành phố và kiểm tra khả năng chuyển giao Đà Nẵng sang Hà Nội.",
        "Bổ sung cơ chế selective prediction với ngưỡng tin cậy và fallback Dijkstra, phân tích đánh đổi giữa coverage và regret.",
        "Xây dựng API, cơ sở dữ liệu benchmark và web demo cho phép chọn hai điểm trên bản đồ và chạy ba thuật toán.",
        "Hoàn thiện báo cáo đồ án, slide tiếng Anh và video demo.",
    ]:
        bullet(doc, text)

    subheading(doc, "3.3. Kết quả đề tài")
    for text in [
        "Mã nguồn đầy đủ trên Git, có README hướng dẫn cài đặt, chạy và tái lập thí nghiệm.",
        "Bộ dữ liệu benchmark gồm graph, truy vấn và thời gian chạy của ba thuật toán trên Đà Nẵng và Hà Nội.",
        "Mô hình chọn thuật toán đã huấn luyện, kèm danh sách đặc trưng và bảng metric.",
        "API FastAPI và web demo hiển thị đường đi, thời gian chạy, thuật toán được chọn và độ tin cậy.",
        "Phân tích cross-city và đường cong risk–coverage cho cơ chế selective prediction.",
        "Báo cáo đồ án tối thiểu 20 trang, slide tiếng Anh và video demo.",
    ]:
        bullet(doc, text)

    # ------------------------------------------------------------------
    # IV. Nội dung thực hiện
    # ------------------------------------------------------------------
    heading(doc, "IV. NỘI DUNG THỰC HIỆN ĐỒ ÁN:", space_before=6)

    subheading(doc, "4.1. Nghiên cứu lý thuyết, khảo sát và phân tích")
    subheading(doc, "4.1.1. Nghiên cứu công nghệ", space_before=2)
    for text in [
        "Nghiên cứu bài toán tìm đường ngắn nhất trên đồ thị có trọng số không âm và độ phức tạp của Dijkstra, A*, Bidirectional Dijkstra.",
        "Nghiên cứu lý thuyết algorithm selection, sự khác nhau giữa per-instance và per-query, các metric top-1 accuracy, speedup, regret và selective prediction.",
        "Nghiên cứu dữ liệu OpenStreetMap, cách dùng OSMnx/Geofabrik, tiền xử lý đồ thị, thành phần liên thông mạnh và trọng số đường.",
        "Nghiên cứu công cụ: Python, C++17, scikit-learn, FastAPI, SQLite, React, Vite và MapLibre.",
        "Nghiên cứu phương pháp đo runtime ổn định: warm-up, lặp 3–5 lần, median, cùng một máy và ghi lại độ lệch.",
    ]:
        bullet(doc, text)

    subheading(doc, "4.1.2. Khảo sát các sản phẩm và giải pháp liên quan", space_before=2)
    for text in [
        "Khảo sát OSRM, GraphHopper và pgRouting: các engine này dùng thuật toán hoặc cấu hình tiền xử lý cố định, không chọn thuật toán theo từng truy vấn bằng học máy.",
        "Khảo sát SATzilla và ASlib: các hệ thống algorithm selection tiêu biểu cho bài toán per-instance, chủ yếu ở miền SAT/CSP/QBF.",
        "Khảo sát xAI-for-SPP: benchmark thuật toán shortest path và dùng SHAP + học máy để chọn thuật toán theo cả đồ thị; đây là công trình gần nhất nhưng khác mức per-query.",
        "Khảo sát MAPFAST: học máy chọn thuật toán cho Multi-Agent Path Finding; cùng ý tưởng nhưng khác bài toán và đặc trưng.",
        "Kết luận: chưa tìm thấy đúng combo per-query + cross-city + selective fallback trên mạng đường Việt Nam; đề tài không tuyên bố “chưa từng có” mà tập trung vào phần khác biệt này.",
    ]:
        bullet(doc, text)

    subheading(doc, "4.1.3. Phân tích yêu cầu chức năng, yêu cầu AI và phạm vi", space_before=2)
    for text in [
        "Tác nhân: lập trình viên xây dựng engine định tuyến và sinh viên/nhà nghiên cứu muốn so sánh thuật toán; không phải người dùng cuối.",
        "Yêu cầu chức năng: tải graph, sinh truy vấn, chạy ba thuật toán, đo benchmark, huấn luyện mô hình, dự đoán, demo web và xuất báo cáo.",
        "Yêu cầu phi chức năng: tái lập với cùng seed, khoảng cách ba thuật toán khớp nhau, demo phản hồi trong vài giây, chạy cục bộ và không lộ khóa API.",
        "Dữ liệu: OpenStreetMap của Đà Nẵng và Hà Nội; 1.000 truy vấn mỗi thành phố; trọng số là chiều dài hoặc thời gian đi; graph tĩnh.",
        "Ngoài phạm vi: giao thông thời gian thực, ứng dụng dẫn đường cho người dùng cuối, ALT/Contraction Hierarchies, tối ưu đa mục tiêu và mô hình ngôn ngữ lớn.",
    ]:
        bullet(doc, text)

    subheading(doc, "4.2. Thiết kế kiến trúc hệ thống")
    for text in [
        "Kiến trúc bốn tầng: tầng dữ liệu (OSM, graph, truy vấn), tầng benchmark (C++), tầng học máy (feature, model) và tầng ứng dụng (API, web).",
        "Luồng xử lý: OSM → graph → truy vấn → benchmark C++ → CSV/Parquet → trích xuất đặc trưng → huấn luyện mô hình → FastAPI → web demo.",
        "Cơ sở dữ liệu SQLite gồm các bảng graph, query, run, feature và prediction; dữ liệu thô lưu GraphML/CSV, dữ liệu tổng hợp lưu Parquet.",
        "API gồm các endpoint health, graph, query, predict, benchmark summary và danh sách truy vấn mẫu.",
        "Kiến trúc modular monolith, không dùng microservices; tách phần tính toán nặng khỏi giao diện để dễ kiểm thử và thay thế.",
        "Thiết kế mô hình: phân loại ba lớp, feature đồ thị và truy vấn, baseline Dijkstra/A*/Bidirectional/rule-based/oracle, selective prediction với ngưỡng tin cậy.",
    ]:
        bullet(doc, text)

    subheading(doc, "4.3. Xây dựng hệ thống")
    for text in [
        "Xây dựng pipeline dữ liệu: tải OSM, lấy thành phần liên thông mạnh lớn nhất, gán trọng số, lưu GraphML và sinh truy vấn phân tầng.",
        "Cài đặt benchmark C++ cho ba thuật toán, ghi runtime, số đỉnh mở rộng và độ dài đường đi; kiểm tra chéo khoảng cách giữa ba thuật toán.",
        "Xây dựng bộ trích xuất đặc trưng: số đỉnh/cạnh, mật độ, bậc, clustering, khoảng cách Euclidean, bậc của source/target và tỉ lệ khoảng cách.",
        "Huấn luyện và so sánh Logistic Regression, Random Forest, HistGradientBoosting và MLP; đánh giá 5-fold trong thành phố và cross-city.",
        "Xây dựng API FastAPI, cơ sở dữ liệu SQLite và giao diện React + MapLibre để chọn điểm, chạy thuật toán và hiển thị kết quả.",
        "Đóng gói repo, viết README, script cài đặt, script chạy benchmark và nhật ký thí nghiệm.",
    ]:
        bullet(doc, text)

    subheading(doc, "4.4. Kiểm thử, đánh giá và viết báo cáo")
    for text in [
        "Kiểm thử tính đúng: khoảng cách của A* và Bidirectional phải khớp Dijkstra trên toàn bộ truy vấn.",
        "Kiểm thử hiệu năng: warm-up, 3–5 lần đo, median, kiểm tra hệ số biến thiên và ghi lại cấu hình máy.",
        "Đánh giá mô hình: top-1 accuracy, mean speedup, regret, coverage, worst-case slowdown và inference overhead; so sánh với năm baseline.",
        "Đánh giá cross-city và selective prediction: train Đà Nẵng → test Hà Nội; vẽ risk–coverage và phân tích lỗi theo nhóm khoảng cách.",
        "Kiểm thử demo: chọn điểm, chạy ba thuật toán, hiển thị model choice/fallback; đo thời gian phản hồi và kiểm tra trên máy yếu.",
        "Hoàn thiện báo cáo tối thiểu 20 trang, slide tiếng Anh, video demo và mã nguồn bàn giao.",
    ]:
        bullet(doc, text)

    # ------------------------------------------------------------------
    # V. Kế hoạch thực hiện
    # ------------------------------------------------------------------
    heading(doc, "V. KẾ HOẠCH THỰC HIỆN:", space_before=6)
    plan = doc.add_table(rows=1, cols=3)
    plan.style = "Table Grid"
    plan.alignment = WD_TABLE_ALIGNMENT.CENTER
    plan.autofit = False
    widths = [Cm(4.2), Cm(8.0), Cm(3.8)]
    headers = ["Thời gian", "Nội dung công việc", "Người phụ trách"]
    for i, h in enumerate(headers):
        c = plan.rows[0].cells[i]
        c.width = widths[i]
        set_cell_margins(c, top=60, bottom=60, left=80, right=80)
        cell_text(c, h, bold=True, size=12.5, align=WD_ALIGN_PARAGRAPH.CENTER)

    plan_rows = [
        ("Tuần 1\n(29/10–02/11)", [
            ("Chốt đề tài; khảo sát tài liệu; tải graph Đà Nẵng.", "Nguyễn Tùng Lâm"),
            ("Cài đặt, kiểm chứng ba thuật toán; chuẩn bị pipeline dữ liệu.", "Đàm Thanh Phượng"),
        ]),
        ("Tuần 2\n(03/11–09/11)", [
            ("Sinh 1.000 truy vấn; chạy benchmark; kiểm tra chất lượng dữ liệu.", "Nguyễn Tùng Lâm"),
            ("Trích xuất đặc trưng; chuẩn bị bảng dữ liệu huấn luyện.", "Đàm Thanh Phượng"),
        ]),
        ("Tuần 3\n(10/11–16/11)", [
            ("Huấn luyện mô hình; đánh giá 5-fold; selective prediction.", "Nguyễn Tùng Lâm"),
            ("Đánh giá cross-city; phân tích lỗi; viết bảng metric.", "Đàm Thanh Phượng"),
        ]),
        ("Tuần 4\n(17/11–23/11)", [
            ("Xây dựng API, SQLite; tích hợp mô hình.", "Nguyễn Tùng Lâm"),
            ("Xây dựng web demo; kiểm thử end-to-end; bản thảo báo cáo.", "Đàm Thanh Phượng"),
        ]),
        ("Tuần 5\n(24/11–30/11)", [
            ("Hoàn thiện báo cáo, slide tiếng Anh, video demo.", "Nguyễn Tùng Lâm"),
            ("Kiểm thử cuối, đóng gói repo và nộp sản phẩm.", "Đàm Thanh Phượng"),
        ]),
    ]

    for week, tasks in plan_rows:
        start = len(plan.rows)
        for task, person in tasks:
            cells = plan.add_row().cells
            for i, val in enumerate(("", task, person)):
                cells[i].width = widths[i]
                set_cell_margins(cells[i], top=60, bottom=60, left=80, right=80)
                if i == 1:
                    cell_text(cells[i], val, size=12.5, align=WD_ALIGN_PARAGRAPH.LEFT)
                elif i == 2:
                    cell_text(cells[i], val, size=12.5, align=WD_ALIGN_PARAGRAPH.LEFT)
        merged = plan.cell(start, 0)
        if len(tasks) > 1:
            merged = merged.merge(plan.cell(start + len(tasks) - 1, 0))
        merged.width = widths[0]
        cell_text(merged, week, bold=True, size=12.5, align=WD_ALIGN_PARAGRAPH.CENTER)
        merged.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER

    for row in plan.rows:
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
    plan.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))

    # ------------------------------------------------------------------
    # Signatures
    # ------------------------------------------------------------------
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    sign = doc.add_table(rows=1, cols=2)
    sign.alignment = WD_TABLE_ALIGNMENT.CENTER
    sign.autofit = False
    no_borders(sign)
    sign.columns[0].width = Cm(8.0)
    sign.columns[1].width = Cm(8.0)

    def signature_cell(cell, label, sub, names):
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_after = Pt(0)
        add_text(p, label, bold=True, size=12)
        p = cell.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_after = Pt(0)
        add_text(p, sub, italic=True, size=11)
        for _ in range(2):
            cell.add_paragraph()
        p = cell.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_after = Pt(0)
        add_text(p, names, size=12)

    signature_cell(sign.cell(0, 0), "Giảng viên hướng dẫn", "(ký và ghi rõ họ tên)", "TS. Đặng Đại Thọ")
    signature_cell(sign.cell(0, 1), "Nhóm sinh viên thực hiện", "(ký và ghi rõ họ tên)", "Nguyễn Tùng Lâm        Đàm Thanh Phượng")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT))
    print(f"Saved: {OUT}")


if __name__ == "__main__":
    build()
