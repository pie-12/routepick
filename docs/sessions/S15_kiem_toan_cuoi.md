# S15 — Kiểm toán cuối, dựng bản nộp, đóng gói

> Bước 1: đọc `docs/sessions/_COMMON.md` (bắt buộc). Bước 2: làm đúng file này.

- **Loại:** dựng tài liệu và kiểm tra (một số bước nặng: bọc `heavy`). **Chạy một mình, cuối cùng.** **Ước lượng:** 4–6 giờ.
- **Điều kiện đầu vào (thiếu thì BLOCKED):** S10, S12, S13a, S13b, S13c, S14 đều DONE (đọc các `*_REPORT.md`). S11 DONE hoặc được người dùng xác nhận bỏ qua. Không còn session nào đang đo hoặc đang sửa `docs/BAO_CAO_RoutePick.md` (`lock.ps1 status`, `git status`).
- **Quy tắc:** bạn **được phép sửa** mọi file tài liệu để **sửa lỗi nhất quán** (số liệu, số bảng, tham chiếu chéo, chính tả). Bạn **không** được đổi kết quả, kết luận hay quyết định; phát hiện vấn đề thực chất thì ghi vào báo cáo và BLOCKED nếu nó phá kết luận.

## File bạn sở hữu

`scripts/audit_numbers.py`, `docs/results/audit_report.md`, `docs/results/MANIFEST.md`, `README.md`, `docs/BAO_CAO_RoutePick.*` (bản dựng), `docs/BAO_CAO_RoutePick_VKU.*` (bản dựng), `docs/_vku_*` (do dựng sinh ra), tag `final-v2`.

## Việc cần làm

### 1. Kiểm toán số liệu
- [x] `scripts/audit_numbers.py`: đọc `docs/results/claims.json`, `claims_report_*.json`, `claims_slides.json`. Với mỗi mục, tìm `text` (cả dạng dấu phẩy thập phân Việt `1,089` và dạng chấm `1.089`) trong: `docs/BAO_CAO_RoutePick.md`, `docs/SLIDES_RoutePick.html`, `docs/QA_BAO_VE.md`, `README.md`. Mục nào **thiếu** hoặc **có số lân cận lệch** (cùng ngữ cảnh khác giá trị) thì ghi lại.
- [x] Kiểm tra thêm bằng `Select-String`/regex: không còn `4 minutes ago`, `AI4Life`, "định luật", "Đồ thị thành phố"/"đồ thị của thành phố" không chính xác, "haversine" khi nói về trọng số, "38 trang" không khớp số trang thật, `[[Bảng ?]]`, `[CẦN TRÍCH DẪN]`, `[[SO_TRANG]]`.
- [x] Kiểm tra mọi `![Hình ...](figures/<file>)` trỏ tới file có tồn tại; mọi tham chiếu "Bảng x.y"/"Hình x.y" trỏ tới bảng/hình có thật và đánh số liên tục.
- [x] Sửa các lỗi nhất quán tìm được (quy tắc đầu file). `docs/results/audit_report.md`: bảng lỗi đã sửa và lỗi còn lại.

### 2. Dựng bản nộp
- [x] Mở và tuân theo skill **`vku-do-an-report`** (công cụ `skill`, id `vku-do-an-report`) cùng `scripts/build_vku_report.py`, `scripts/vku_builder.py`, `scripts/build_report_docx.py`. Dựng cả: bản thường (`docs/BAO_CAO_RoutePick.docx/.pdf`) và bản VKU (`docs/BAO_CAO_RoutePick_VKU.docx/.pdf`). Bọc `heavy`; dựng PDF có thể cần Word/PowerShell COM — làm theo hướng dẫn của skill.
- [x] **Đếm số trang thật** của hai PDF bằng `pypdf`. Thay `[[SO_TRANG]]` (Bảng 4.1) bằng số trang của bản nộp chính (bản VKU) và dựng lại. Cập nhật mọi chỗ nhắc số trang trong `README.md`, `docs/results/MANIFEST.md`.
- [x] Mở PDF và kiểm tra bằng `pypdf`: không còn `minutes ago`, không còn `[[`, có mục lục; số bảng/hình khớp danh mục.
- [x] Kiểm tra mục lục và danh mục bảng/hình của bản VKU được sinh tự động đúng.

### 3. README
- [x] `README.md`: cập nhật bảng kết quả (v1 đóng băng và v2 bảo thủ), danh sách 9 đồ thị, cấu trúc thư mục (thêm `tests/`, `docs/sessions` không cần), hướng dẫn chạy v2 (rút từ Phụ lục A), trạng thái (video chờ người dùng quay), liên kết các tài liệu chính.

### 4. Kiểm tra repo từ đầu
- [x] `python -m pytest -q` xanh.
- [x] Kiểm tra nhanh tái lập trên một đồ thị nhỏ (`da_nang`): `verify` 200 truy vấn bằng exe v1 và v2; `python -m ml.graphs` đủ file; `python scripts/final_eval_v2.py --help` chạy được.
- [x] Rà `git status`: không còn file lạ chưa theo dõi ngoài `data/`; không có file >50 MB bị đưa vào git (`git ls-files | ForEach-Object { (Get-Item $_).Length } | Sort -desc | select -first 5`).

### 5. Đóng gói
- [x] `docs/results/MANIFEST.md`: commit hash, SHA256 của exe v1/v2, của PBF, của `ml/freeze_v2.json`, tag `freeze-v1`, `freeze-v2`, `final-v2`; phiên bản Python/thư viện; danh sách file nộp và kích thước.
- [ ] Commit đường dẫn cụ thể; `git tag final-v2`.
- [ ] Sao lưu: tạo `D:\Work\Uni\backup_routepick_<yyyymmdd>.zip` gồm: file được git theo dõi (`git archive HEAD`), `docs/BAO_CAO_RoutePick_VKU.pdf/.docx`, `docs/BAO_CAO_RoutePick.pdf/.docx`, `docs/SLIDES_RoutePick.html`, `ml/models/**/*.onnx` của các đồ thị được triển khai, `docs/results/**`. **Loại** `data/raw`, `data/processed`, `data/benchmarks`, `web/node_modules`. Ghi kích thước.

## Tiêu chí hoàn thành

- [x] `audit_report.md`: 0 chỗ lệch số liệu chưa giải quyết; 0 chuỗi cấm còn sót.
- [x] Hai bộ DOCX/PDF mới, số trang thật đã điền, PDF không còn dòng rác.
- [ ] `pytest` xanh; tag `final-v2`; file sao lưu tồn tại.
- [ ] `S15_REPORT.md` liệt kê file nộp (đường dẫn + số trang) và những việc người dùng còn phải làm (quay video, in ấn, nộp).
