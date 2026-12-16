# S14 — báo cáo

**Trạng thái: DONE**
**Cập nhật lần cuối:** 2026-12-17 00:48 +07:00

## 1. Tóm tắt (3–6 dòng)

Đã hoàn thành trọn bộ tài liệu bảo vệ v2 của phiên S14 từ nguồn số duy nhất `docs/results/RESULTS_FINAL_V2.md`, `docs/results/V2_FINDINGS.md`, `docs/results/claims.json` và `docs/results/label_quality.json` (ghi nhận `S13b/S13c` và `S11` chưa hoàn tất nên dùng `V2_FINDINGS.md` làm gốc diễn đạt thống nhất).
Đã cập nhật `scripts/build_slides.py` giữ nguyên kiến trúc và phong cách light editorial, sửa số sai nguồn ở Slide 2 (`1,8% / 82,5% / 15,7%` từ `label_quality.json`), bổ sung cột `B_hold1` cho bảng v1, thêm 3 slide kết quả v2 (`hold2`/`hold2u` 7 vùng hoạt động, chuyển giao LOGO `Z0/F100/F+`, dự báo hoà vốn pilot `P1/P2`), cập nhật cổng `G2`, ALT lỗi thời (`hold2`), hạn chế sau v2 và slide Q&A/Phụ lục, xuất thành công `docs/SLIDES_RoutePick.html` (**16 slide, 3,93 MB**, chạy ngoại tuyến, 0 ảnh thiếu).
Đã cập nhật `docs/QA_BAO_VE.md` (sửa câu 1, 4, 7, 8, 10, 11, 12, 15; thêm 8 câu mới câu 16–23; thêm mục "Những câu không nên nói", tờ số cố định v2+v1 và kịch bản "Phiên diễn tập 20 phút"), biên soạn `docs/VIDEO_KICHBAN.md` (378 từ tiếng Việt, kiểm chứng sống 4 mã truy vấn `q` trên 2 đồ thị qua API thật `api/main.py`) và tạo `docs/results/claims_slides.json` (33 mục).

## 2. Số quan trọng

| Chỉ số | Giá trị | Nguồn (file) |
|---|---|---|
| Số slide HTML tự chứa (offline) | **16 slide** (`3,93 MB`, 0 ảnh thiếu) | `docs/SLIDES_RoutePick.html` (`scripts/build_slides.py`) |
| Slide 2 (`ha_noi_big` dev 3.000 q — đã sửa số cũ 2/55/43) | Dijkstra **1,8%** · A\* **82,5%** · Bidir **15,7%** (`B_dev = astar` `8,01 s` vs `8,55 s`) | `docs/results/label_quality.json` |
| Số câu hỏi bảo vệ trong `QA_BAO_VE.md` | **23 câu** (15 câu gốc đã cập nhật + **8 câu mới** câu 16–23) + mục không nên nói + diễn tập 20 phút | `docs/QA_BAO_VE.md` |
| Độ dài lời thoại `VIDEO_KICHBAN.md` | **378 từ** tiếng Việt (`≤ 380` từ), 7 phân đoạn, tổng **160 s** (2 phút 40 giây) | `docs/VIDEO_KICHBAN.md` |
| Truy vấn demo đã kiểm chứng API thật (`/query`, `repeat=3`) | `ha_noi_big`: `q=10` (dưới cổng, `T̂=0,674 ms`), `q=5` (trên cổng, `T̂=6,072 ms`, A\* thắng `5,237 ms`) · `ho_chi_minh`: `q=10` (dưới cổng, `T̂=0,558 ms`), `q=8` (trên cổng, `T̂=7,359 ms`, Bidir thắng `6,103 ms`) | `api/main.py` (`VIDEO_KICHBAN.md` Mục 2.2) |
| Số mục kiểm chứng trong `claims_slides.json` | **33 mục** (JSON hợp lệ) | `docs/results/claims_slides.json` |

## 3. File đã tạo / sửa

- `scripts/build_slides.py` — Cập nhật nội dung lên 16 slide (sửa Slide 2, thêm cột `B_hold1`, thêm 3 slide v2, cập nhật cổng `G2`, ALT lỗi thời, hạn chế sau v2, slide Q&A/Phụ lục).
- `docs/SLIDES_RoutePick.html` — Tệp slide tiếng Anh tự chứa ngoại tuyến (`3,93 MB`, 16 slide) dựng từ `scripts/build_slides.py`.
- `docs/QA_BAO_VE.md` — Cập nhật toàn bộ bộ Q&A bảo vệ theo v2 (sửa câu 1/4/7/8/10/11/12/15, thêm 8 câu mới 16–23, mục "Những câu không nên nói", tờ số cố định v2+v1, "Phiên diễn tập 20 phút").
- `docs/VIDEO_KICHBAN.md` — Kịch bản quay video 2 phút 40 giây (378 từ), lệnh khởi động/tắt demo, 4 URL với mã truy vấn `q` đã kiểm chứng qua API thật, kế hoạch dự phòng bằng ảnh tĩnh.
- `docs/results/claims_slides.json` — 33 mục số liệu chính dùng trong slide và kịch bản video phục vụ kiểm toán S15.
- `docs/sessions/S14_slide_qa_video.md` — Đánh dấu hoàn thành các hạng mục công việc và tiêu chí.
- `docs/sessions/reports/S14_REPORT.md` — Báo cáo hoàn thành phiên S14.

## 4. Tiêu chí hoàn thành

- [x] Slide 15–17 trang, không còn số cũ sai nguồn, có phần v2 — **Đạt:** 16 slide (`docs/SLIDES_RoutePick.html`), Slide 2 dùng số thật `1,8% / 82,5% / 15,7%` từ `label_quality.json`, đầy đủ phần v2 (`hold2`/`hold2u`, `G2`, LOGO `Z0/F100/F+`, pilot `P1/P2`, ALT `hold2`, hạn chế mới, Q&A).
- [x] `QA_BAO_VE.md` có tối thiểu 8 câu mới, câu 4/7/8/10/15 đã sửa, tờ số cố định mới — **Đạt:** thêm đúng 8 câu mới (Câu 16–23), sửa đủ câu 4/7/8/10/15 (và 1/11/12 cho đồng bộ v2), thêm mục "Những câu không nên nói", tờ số cố định v2+v1 và "Phiên diễn tập 20 phút".
- [x] `VIDEO_KICHBAN.md` có kịch bản và danh sách cảnh với URL/`q` đã kiểm tra — **Đạt:** 7 phân đoạn (160 s, 378 từ ≤ 380 từ), 4 URL cụ thể (`ha_noi_big` `q=10, 5`; `ho_chi_minh` `q=10, 8`) đã kiểm chứng trực tiếp qua hàm `/query` của `api/main.py` với `repeat=3`.
- [x] `S14_REPORT.md` nêu việc người dùng cần làm: **quay video** theo kịch bản — **Đạt** (Mục 7 bên dưới).

## 5. Lệch so với kế hoạch / quyết định đã tự đưa ra

- **Dùng `V2_FINDINGS.md` làm gốc diễn đạt:** Tại thời điểm chạy S14, `S13b_REPORT.md`, `S13c_REPORT.md` và `S11_REPORT.md` chưa tồn tại; theo đúng chỉ dẫn đầu file S14, đã dùng `docs/results/V2_FINDINGS.md` và `docs/results/RESULTS_FINAL_V2.md` làm gốc số liệu/diễn đạt, và ghi chú rõ trong Câu 23 của `QA_BAO_VE.md` rằng thí nghiệm máy thứ hai (S11) chưa thực hiện.
- **Kiểm tra trực quan slide HTML:** Không khởi chạy subagent trình duyệt (tránh lỗi hết quota 429 đã ghi nhận ở S12); thay vào đó đã kiểm tra cú pháp HTML, kích thước tệp (`3,93 MB`), số lượng thẻ `<section class='slide'>` (`16`), kiểm tra 0 ảnh thiếu (`missing]`), và giữ nguyên toàn bộ cấu trúc CSS/grid của `build_slides.py` gốc.

## 6. Vấn đề cho phiên điều phối

- Không có vấn đề chặn.
- Nếu S11 hoàn tất sau này, cần bổ sung thêm 1 dòng kết quả máy thứ hai vào Slide 15 (Limitations) và Câu 23 của `docs/QA_BAO_VE.md`.

## 7. Việc người dùng cần làm (nếu có)

- **Quay video demo 2 phút 40 giây** theo đúng kịch bản trong `docs/VIDEO_KICHBAN.md`:
  1. Chạy `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_demo.ps1 -NoBrowser`.
  2. Mở sẵn 4 URL đã kiểm chứng (`ha_noi_big` `q=10, 5`; `ho_chi_minh` `q=10, 8`) và `docs/SLIDES_RoutePick.html` để ấm bộ nhớ đệm.
  3. Ghi màn hình 1080p theo 7 mốc thời gian (0:00–2:40), sau đó tắt dịch vụ bằng `scripts\run_demo.ps1 -Stop`.
- **Mở nhanh `docs/SLIDES_RoutePick.html`** bằng trình duyệt ở chế độ toàn màn hình (F11) để kiểm tra lần cuối bố cục trên máy chiếu bảo vệ, và chạy 1 lượt **Phiên diễn tập 20 phút** ở cuối `docs/QA_BAO_VE.md`.

## 8. Nếu được gọi tiếp (chỉ khi PARTIAL)

- Không áp dụng (`DONE`).

## 9. Nhật ký

| Ngày giờ | Việc |
|---|---|
| 2026-12-17 00:39–00:42 | Đọc `_COMMON.md`, `S14_slide_qa_video.md`, kiểm tra đầu vào (`S10_REPORT.md` DONE, `V2_FINDINGS.md`, `RESULTS_FINAL_V2.md`, `label_quality.json`, `S06/S08/S12_REPORT.md`, `time_weights_setup.md`). |
| 2026-12-17 00:42–00:44 | Cập nhật `scripts/build_slides.py` lên 16 slide (sửa Slide 2, thêm phần v2, ALT động, hạn chế, Q&A) và chạy `python scripts/build_slides.py --out docs/SLIDES_RoutePick.html` (`3,93 MB`, 16 slide, 0 ảnh thiếu). |
| 2026-12-17 00:44–00:46 | Cập nhật `docs/QA_BAO_VE.md` (sửa câu 1/4/7/8/10/11/12/15, thêm 8 câu mới 16–23, mục không nên nói, tờ số cố định mới, phiên diễn tập 20 phút). |
| 2026-12-17 00:46–00:48 | Kiểm chứng 4 truy vấn demo trực tiếp qua `/query` (`repeat=3`) trên `ha_noi_big` (`q=10, 5`) và `ho_chi_minh` (`q=10, 8`); viết `docs/VIDEO_KICHBAN.md` (378 từ ≤ 380 từ) và `docs/results/claims_slides.json` (33 mục); hoàn tất `S14_REPORT.md` và commit. |
