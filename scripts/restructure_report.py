"""Restructure the report: merge related work into chapter 1, add the missing
implementation/testing section and the objectives table.

The reviewers (Claude, Gemini) both flagged the same structural problem: a
two-page chapter 2 next to a fourteen-page chapter 4. This script rebuilds the
chapter/section order and then shifts every cross-reference (Bảng/Hình/Mục/
Chương) with temp tokens so nothing is shifted twice.

Usage:
    python scripts/restructure_report.py
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "docs" / "BAO_CAO_RoutePick.md"

DEPLOY_SECTION = """### 2.9. Triển khai và kiểm thử hệ thống

Hệ thống gồm bốn thành phần chạy cùng một cài đặt: binary C++17 (benchmark và solve), pipeline Python (đặc trưng, huấn luyện, xuất ONNX), API FastAPI và web React + MapLibre. API gọi binary qua subprocess với đường dẫn tương đối và thư mục làm việc cố định, nhờ đó số liệu trên demo và số liệu dùng để huấn luyện đến từ cùng một mã nguồn.

Kiểm thử được chia làm bốn nhóm.

Đúng đắn của thuật toán. Lệnh verify so khoảng cách của A*, Bidirectional và ALT với Dijkstra trên từng truy vấn: 0 sai lệch trên 20.000 truy vấn (12.000 huấn luyện và 8.000 holdout); ALT được kiểm riêng trên 3.000 truy vấn và cũng khớp hoàn toàn.

Nhất quán giữa huấn luyện và phục vụ. Hai phía dùng chung lớp CityContext để trích đặc trưng nên không có hai cài đặt song song. Mô hình sau khi xuất ONNX được so với bản scikit-learn trên 500 dòng: chênh lệch xác suất lớn nhất 8,2×10⁻⁷ và tỉ lệ trùng nhãn 100%.

Trọng số và tính admissible. Tỉ số length/haversine được kiểm trên toàn bộ cạnh của bốn đồ thị, nhỏ nhất 0,9994; vì vậy heuristic đường chim bay không thể vượt khoảng cách thật quá 0,06%, và verify xác nhận không có sai lệch đường đi.

Giao diện lập trình. Các endpoint /query, /nearest/{city}, /queries/sample/{city}, /queries/{city}/{id}, /benchmark/summary và /history được kiểm bằng tay với ba trường hợp: truy vấn hợp lệ, chỉ số ngoài phạm vi (400) và thành phố chưa dựng đồ thị (503). Mỗi lần dự đoán được ghi vào SQLite để đối chiếu sau.

Phần kiểm thử này còn hạn chế: chưa có unit test tự động, chưa có kiểm thử tải và chưa đo độ trễ end-to-end của API khi có nhiều truy vấn đồng thời.
"""

OBJECTIVES = """**Bảng 4.1.** Đối chiếu mục tiêu ở phần Mở đầu với kết quả thực tế.

| Mục tiêu | Kết quả | Mức đạt |
|---|---|---|
| Bộ benchmark tái lập cho ba thuật toán trên bốn đồ thị | 20.000 truy vấn, 11 lần đo mỗi truy vấn, 0 sai lệch khoảng cách | Đạt |
| Mô hình chọn thuật toán theo từng truy vấn | MLP, holdout 1,089× ở 116k và 1,066× ở 297k; 0,991× và 1,005× ở hai đồ thị nhỏ | Đạt một phần: chỉ có lãi ở hai đồ thị lớn |
| Đánh giá chuyển giao giữa các thành phố | 0,962 / 0,820 / 0,937 / 0,883 ở bốn hướng | Không đạt, và đây là kết quả được báo cáo |
| Cơ chế hạn chế rủi ro khi mô hình sai | Cổng 10 km giữ median −0,4% thay vì −9,5% | Đạt |
| Demo, báo cáo và slide | API + web chạy offline, báo cáo 36 trang, 15 slide | Đạt |

"""


def split_sections(chapter_body: str):
    """Return [(heading, body)] for ### headings inside a chapter body."""
    parts = re.split(r"(?m)^(### .*)$", chapter_body)
    intro, rest = parts[0], parts[1:]
    sections = []
    for i in range(0, len(rest), 2):
        sections.append((rest[i].strip(), rest[i + 1] if i + 1 < len(rest) else ""))
    return intro, sections


def main() -> None:
    text = REPORT.read_text(encoding="utf-8")

    # split into: preamble, MO DAU, chapters, conclusion, refs, appendices
    idx_start = text.index("## MỞ ĐẦU")
    idx_refs = text.index("## TÀI LIỆU THAM KHẢO")
    head, body, tail = text[:idx_start], text[idx_start:idx_refs], text[idx_refs:]

    chapter_re = re.compile(r"(?m)^## CHƯƠNG (\d+)\..*$")
    marks = [(m.start(), m.group(0), int(m.group(1))) for m in chapter_re.finditer(body)]
    intro_block = body[: marks[0][0]]
    chapters = {}
    for i, (pos, title, num) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(body)
        block = body[pos:end]
        first_nl = block.index("\n")
        chapters[num] = (title, block[first_nl + 1:])

    # conclusion sits after the last chapter
    concl_pos = body.index("## KẾT LUẬN")
    chapters[5] = (chapters[5][0], chapters[5][1].split("## KẾT LUẬN")[0])
    conclusion = body[concl_pos:]

    # MO DAU: insert "Đối tượng và phạm vi" after Mục tiêu, renumber the rest
    intro_block = intro_block.replace("### 3. Đóng góp", "### 4. Đóng góp")
    intro_block = intro_block.replace("### 4. Bố cục báo cáo", "### 5. Bố cục báo cáo")
    scope = """### 3. Đối tượng và phạm vi nghiên cứu

Đối tượng nghiên cứu là ba thuật toán tìm đường một nguồn–một đích (Dijkstra, A*, Bidirectional Dijkstra) và bài toán chọn thuật toán theo từng truy vấn trên đồ thị đường bộ. Phạm vi dữ liệu gồm bốn đồ thị OpenStreetMap của Việt Nam, từ 24.576 đến 297.114 đỉnh, với trọng số là chiều dài cạnh; báo cáo chưa xét thời gian đi theo giờ hay theo loại đường. Phạm vi hệ thống gồm benchmark C++17, pipeline đặc trưng và huấn luyện bằng Python, API FastAPI và demo web; ALT chỉ dùng cho thí nghiệm phụ lục. Các thuật toán tiền xử lý nặng như CH, MLD hay CRP và so sánh với engine thương mại nằm ngoài phạm vi.

"""
    intro_block = intro_block.replace("### 4. Đóng góp", scope + "### 4. Đóng góp")

    # ---------- chapter 1: merge related work ----------
    _, c1 = split_sections(chapters[1][1])
    _, c2 = split_sections(chapters[2][1])
    def key(h):
        m = re.match(r"### (\d+)\.(\d+)\.", h)
        return f"{m.group(1)}.{m.group(2)}" if m else h

    c1_map = {key(h): (h, b) for h, b in c1}
    c2_map = {key(h): (h, b) for h, b in c2}

    s11, s12, s13, s14, s15 = c1_map["1.1"], c1_map["1.2"], c1_map["1.3"], c1_map["1.4"], c1_map["1.5"]
    s21, s22, s23, s24, s25 = c2_map["2.1"], c2_map["2.2"], c2_map["2.3"], c2_map["2.4"], c2_map["2.5"]

    def sec(num, title, body):
        return f"### {num}. {title}\n{body.rstrip()}\n\n"

    new_c1 = "## CHƯƠNG 1. TỔNG QUAN VÀ CƠ SỞ LÝ THUYẾT\n\n"
    new_c1 += sec("1.1", "Bài toán tìm đường ngắn nhất", s11[1])
    new_c1 += sec("1.2", "Các thuật toán trong phạm vi", s12[1])
    merged_13 = s13[1].rstrip() + "\n\n" + s21[1].lstrip()
    new_c1 += sec("1.3", "Bài toán chọn thuật toán", merged_13)
    ml_lead = ("Hướng dùng học máy cho bài toán tìm đường được chia làm hai nhánh: chọn thuật toán "
               "trong một portfolio, hoặc thay đổi bên trong thuật toán. Đề tài đi theo nhánh thứ nhất.\n\n")
    new_c1 += sec("1.4", "Học máy cho bài toán tìm đường", ml_lead + s22[1].lstrip())
    new_c1 += sec("1.5", "Engine định tuyến trong công nghiệp", s23[1])
    new_c1 += sec("1.6", "Truy vấn nhóm và điểm hẹn", s24[1])
    new_c1 += sec("1.7", "Chi phí quyết định và cổng gọi mô hình", s14[1])
    new_c1 += sec("1.8", "Khoảng trống", s25[1])

    # ---------- chapter 2: methods, renumbered ----------
    _, c3 = split_sections(chapters[3][1])
    new_c2 = "## CHƯƠNG 2. PHƯƠNG PHÁP\n\n"
    for i, (heading, body_) in enumerate(c3, start=1):
        title = re.sub(r"^\s*\d+\.\s*", "", heading.split(".", 1)[1]).strip()
        new_c2 += sec(f"2.{i}", title, body_)
    new_c2 += DEPLOY_SECTION + "\n"

    # ---------- chapter 3: results, renumbered ----------
    _, c4 = split_sections(chapters[4][1])
    new_c3 = "## CHƯƠNG 3. THỰC NGHIỆM VÀ KẾT QUẢ\n\n"
    for i, (heading, body_) in enumerate(c4, start=1):
        title = re.sub(r"^\s*\d+\.\s*", "", heading.split(".", 1)[1]).strip()
        if i == 11:
            title = "Kiểm thử hệ thống và demo"
        new_c3 += sec(f"3.{i}", title, body_)
    # objectives table at the end of the conclusion is added later

    # ---------- chapter 4: discussion ----------
    _, c5 = split_sections(chapters[5][1])
    new_c4 = "## CHƯƠNG 4. THẢO LUẬN\n\n"
    for i, (heading, body_) in enumerate(c5, start=1):
        title = re.sub(r"^\s*\d+\.\s*", "", heading.split(".", 1)[1]).strip()
        new_c4 += sec(f"4.{i}", title, body_)

    conclusion = conclusion.replace("## KẾT LUẬN", "## KẾT LUẬN", 1)
    conclusion = conclusion.replace("**Bài học phương pháp.**", OBJECTIVES + "**Bài học phương pháp.**", 1)

    new_body = intro_block + new_c1 + new_c2 + new_c3 + new_c4 + conclusion
    new_text = head + new_body + tail

    # ---------- shift every cross-reference with temp tokens ----------
    pairs = [
        ("Chương 5", "§D"), ("Chương 4", "§C"), ("Chương 3", "§B"), ("Chương 2", "§A"),
        ("Bảng 4.", "§b"), ("Bảng 3.", "§a"),
        ("Hình 4.", "§f"),
        ("Mục 4.", "§m"), ("Mục 3.", "§n"),
    ]
    for old, tmp in pairs:
        new_text = new_text.replace(old, tmp)
    restore = {"§A": "Chương 1", "§B": "Chương 2", "§C": "Chương 3", "§D": "Chương 4",
               "§a": "Bảng 2.", "§b": "Bảng 3.", "§f": "Hình 3.",
               "§n": "Mục 2.", "§m": "Mục 3."}
    for tmp, val in restore.items():
        new_text = new_text.replace(tmp, val)

    # the objectives table is Bảng 4.1 (chapter 4) but must not be shifted: restore it
    new_text = new_text.replace("**Bảng 3.1.** Đối chiếu mục tiêu", "**Bảng 4.1.** Đối chiếu mục tiêu")

    REPORT.write_text(new_text, encoding="utf-8")
    print("rewritten; headings now:")
    for line in new_text.splitlines():
        if line.startswith("## ") or line.startswith("### "):
            print(" ", line[:90])


if __name__ == "__main__":
    main()
