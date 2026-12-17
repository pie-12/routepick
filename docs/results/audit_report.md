# Báo cáo kiểm toán số liệu và tính nhất quán tài liệu (S15)

- **Thời điểm chạy:** `2026-12-17T04:56:10Z`
- **Commit kiểm toán:** `901e5e2c93adf7de5e3bbf96e76072284ce3cbe4`
- **Lệnh tái lập:** `python scripts/audit_numbers.py --expected-vku-pages 87 --expected-std-pages 85 --expected-slides 16`
- **Tổng số mục số liệu (`claims`) đã đối chiếu:** **224** mục (`claims.json`, `claims_report_a/b/c.json`, `claims_slides.json`)
- **Tổng số vấn đề chưa giải quyết còn lại:** **0**

## 1. Tổng hợp kết quả kiểm toán tự động

| Hạng mục kiểm toán | Tổng kiểm tra | Lỗi còn lại | Kết luận |
|---|---:|---:|---|
| Khớp chuỗi số liệu (dấu phẩy & dấu chấm) trên 4 tài liệu chính | 224 mục | 0 | ĐẠT |
| Khớp chuỗi số liệu tại tài liệu gốc (`primary`) | 224 mục | 0 | ĐẠT |
| Kiểm tra lệch số lân cận / sai ngữ cảnh (số trang, số slide, đỉnh, tỉ lệ thắng) | 4 tài liệu | 0 | ĐẠT |
| Quét chuỗi cấm, thẻ giữ chỗ (`[[SO_TRANG]]`, `[CẦN TRÍCH DẪN]`, v.v.) và lệnh LaTeX | 5 tài liệu | 0 | ĐẠT |
| Tệp hình ảnh, đánh số & tham chiếu chéo Bảng (25) / Hình (12) / TLTK | 13 ảnh + toàn văn | 0 | ĐẠT |

## 2. Bảng các lỗi không nhất quán đã phát hiện và sửa chữa ở S15

| STT | Tài liệu & Vị trí | Vấn đề phát hiện khi kiểm toán | Cách sửa đã thực hiện | Trạng thái |
|---:|---|---|---|---|
| 1 | `docs/BAO_CAO_RoutePick.md:115 (Ch1 Mục 1.3)` | Còn thẻ giữ chỗ `[CẦN TRÍCH DẪN]` và mục tài liệu tham khảo `[16]` (Smith-Miles & Lopes, 2012) chưa được trích dẫn trong nội dung. | Thay `[2][5][11] [CẦN TRÍCH DẪN]` thành `[2][5][11][16]`; xác nhận đủ 16/16 tài liệu tham khảo đều được trích dẫn. | **ĐÃ SỬA** |
| 2 | `docs/BAO_CAO_RoutePick.md:295 (Ch2 Mục 2.8)` | Biểu thức `$θ = +\infty$` dùng lệnh `\infty` không có trong bảng ánh xạ `LATEX` của `build_vku_report.py` và `build_report_docx.py` nên bị xoá trắng khi xuất DOCX/PDF. | Đổi `\infty` thành ký tự Unicode `∞` (`$θ = +∞$`) để hiển thị chính xác trong cả Markdown lẫn DOCX/PDF. | **ĐÃ SỬA** |
| 3 | `docs/BAO_CAO_RoutePick.md (cuối tệp)` | Thứ tự phụ lục là `PHỤ LỤC A → PHỤ LỤC C → PHỤ LỤC B`, làm Danh mục bảng xếp ngược `C.1` trước `B.1, B.2`. | Chuyển toàn bộ khối `## PHỤ LỤC B. DANH SÁCH ĐẶC TRƯNG` lên ngay trước `## PHỤ LỤC C. TRỌNG SỐ THỜI GIAN: THÍ NGHIỆM BỔ SUNG`. | **ĐÃ SỬA** |
| 4 | `docs/BAO_CAO_RoutePick.md (Mục 3.3, Kết luận, Phụ lục B)` | `Hình 3.1`, `Hình 3.2`, `Bảng 4.1`, `Bảng B.1` và `Bảng B.2` có chú thích nhưng chưa có câu dẫn nêu rõ số hiệu trong lời văn. | Bổ sung câu dẫn học thuật ngắn nêu tường minh `Hình 3.1`, `Hình 3.2`, `Bảng 4.1`, `Bảng B.1` và `Bảng B.2` ngay trước mỗi hình/bảng. | **ĐÃ SỬA** |
| 5 | `docs/BAO_CAO_RoutePick.md (Bảng 4.1)` | Còn thẻ giữ chỗ số trang `[[SO_TRANG]]` chờ bản dựng PDF cuối. | Đếm số trang thật bằng `pypdf` (`BAO_CAO_RoutePick_VKU.pdf`: 87 trang, `BAO_CAO_RoutePick.pdf`: 85 trang), thay `[[SO_TRANG]]` bằng `87` và dựng lại cả hai bộ DOCX/PDF. | **ĐÃ SỬA** |
| 6 | `docs/QA_BAO_VE.md:118,132,133` | Còn chuỗi cấm `"định luật"` (trong câu phủ định/cảnh báo) và cụm `"Đồ thị cả thành phố"` trong mục câu không nên nói. | Diễn đạt lại sang `"quy luật phổ quát"`, `"quy luật bất biến về hoà vốn"` và `"Mạng đường trọn vẹn toàn địa giới Hà Nội / TP.HCM"` giữ nguyên ý cảnh báo phản biện và đạt 0 chuỗi cấm. | **ĐÃ SỬA** |
| 7 | `README.md:32,125,126 và toàn văn` | Ghi sai `trọng số haversine` (trọng số cạnh thực là `length` từ `pyrosm`), số trang cũ `31 trang`, số slide cũ `15 slide`, thiếu bảng kết quả v2, thiếu danh sách 9 vùng, thiếu `tests/` và lệnh chạy v2. | Cập nhật trọng số cạnh, bảng v1 đóng băng và v2 bảo thủ cho 7 vùng hoạt động trong 9 vùng khảo sát, `87`/`85` trang, `16 slide`, `tests/`, lệnh chạy v2 (Phụ lục A) và 4 URL demo. | **ĐÃ SỬA** |
| 8 | `README.md:149 và scripts/audit_numbers.py` | Bộ kiểm toán so sánh 68 trang nội dung chính với tổng số trang của cả tệp PDF. | Giữ nguyên README. Đối chiếu riêng dãy số trang Ả Rập bằng pypdf. Mở đầu đến hết Kết luận chiếm trang PDF 9–76, đánh số 1–68 trong bản VKU 87 trang. | **ĐÃ SỬA** |
| 9 | `Báo cáo, Bảng 3.3, 3.6, 3.9 và phần thảo luận` | Một số câu dẫn và chú thích gán phép đo thời gian hoặc kết quả hold2 cho cả chín vùng khảo sát. | Phân biệt 9 đồ thị đã dựng (Bảng 2.1 và 3.1), 4 vùng có hold1 và 7 vùng đo thời gian, chấm hold2 và hold2u. Giữ các dòng ghi lý do loại Cần Thơ và Nha Trang. Đối chiếu với new_graphs_summary.md và RESULTS_FINAL_V2.json. | **ĐÃ SỬA** |
| 10 | `Tóm tắt, Kết luận, Bảng 4.1, README, QA và slide` | Mô tả ngưỡng 25.000 đỉnh cho cả bảy vùng hoạt động mâu thuẫn với Đà Nẵng (24.576 đỉnh). | Nêu rõ ngưỡng chỉ áp dụng cho năm vùng mới. Bốn vùng cũ và ba vùng mới được giữ lại theo ml.graphs.ALL. Dựng lại slide từ scripts/build_slides.py. | **ĐÃ SỬA** |
| 11 | `Báo cáo, câu dẫn Bảng 3.10 và Hình 3.5` | Câu dẫn kết thúc bằng số hiệu hình khiến danh mục VKU trỏ đến trang 42 thay vì chú thích ở trang 43. | Tách câu dẫn Hình 3.5 trên dev khỏi Bảng 3.10 trên hold2, dựng lại và đối chiếu số trang của từng chú thích với danh mục. | **ĐÃ SỬA** |

## 3. Bảng lỗi còn lại (chưa giải quyết)

| STT | Hạng mục | Tài liệu | Chi tiết |
|---:|---|---|---|
| — | *(Không còn lỗi)* | Toàn bộ 5 tài liệu | **0 chỗ lệch số liệu chưa giải quyết; 0 chuỗi cấm hay thẻ giữ chỗ còn sót; 0 tham chiếu bảng/hình/ảnh gãy.** |

## 4. Độ phủ kiểm chứng theo từng tệp `claims`

| Tệp `claims` | Số mục | Có trong `BAO_CAO` | Có trong `SLIDES` | Có trong `QA_BAO_VE` | Có trong `README` | Có trong `VIDEO_KICHBAN` |
|---|---:|---:|---:|---:|---:|---:|
| `docs/results/claims.json` | 76 | 76 | 59 | 56 | 65 | 7 |
| `docs/results/claims_report_a.json` | 59 | 59 | 28 | 31 | 45 | 11 |
| `docs/results/claims_report_b.json` | 40 | 40 | 7 | 11 | 12 | 1 |
| `docs/results/claims_report_c.json` | 16 | 16 | 12 | 12 | 13 | 1 |
| `docs/results/claims_slides.json` | 33 | 22 | 29 | 24 | 25 | 13 |
