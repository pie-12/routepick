# S14 — Slide tiếng Anh, bộ Q&A bảo vệ, kịch bản video

> Bước 1: đọc `docs/sessions/_COMMON.md` (bắt buộc). Bước 2: làm đúng file này.

- **Loại:** viết nội dung + dựng slide bằng script (không dùng CPU đáng kể; `build_slides.py` chạy vài giây). **Ước lượng:** 6–9 giờ.
- **Điều kiện đầu vào (thiếu thì BLOCKED):** S10 DONE (`RESULTS_FINAL_V2.md`, `V2_FINDINGS.md`, `claims.json`). Nên có S13b/S13c (để dùng cùng cách diễn đạt); nếu chưa có, dùng `V2_FINDINGS.md` làm gốc và ghi lại.
- **Song song:** với S13a/b/c, S12 được.

## File bạn sở hữu

`scripts/build_slides.py`, `docs/SLIDES_RoutePick.html`, `docs/QA_BAO_VE.md`, `docs/VIDEO_KICHBAN.md`, `docs/results/claims_slides.json`.

## Việc cần làm

### 1. Slide (15–17 slide, tiếng Anh, tự chứa, chạy offline)
- [x] Đọc `scripts/build_slides.py` (danh sách `SLIDES`, hàm `img()`, font tự host); **giữ nguyên kiến trúc và phong cách** (light editorial). Chỉ sửa nội dung và thêm slide.
- [x] **Sửa slide 2** ("No single algorithm is fastest"): dùng số **thật** từ `label_quality.json` (dev 3.000 truy vấn của `ha_noi_big`: tỉ lệ thắng thật; baseline tốt nhất theo tổng). Số cũ (2/55/43) **sai nguồn**.
- [x] Cập nhật slide kết quả (slide 8–9): giữ bảng v1 đóng băng và thêm cột/ghi chú `B_hold` ở `ha_noi_big`.
- [x] **Thêm 2–3 slide kết quả v2** (đặt sau slide kết quả v1, trước phần ALT hoặc cổng tuỳ mạch kể): (a) kiểm tra trên hold2 và 9 đồ thị (bảng bảo thủ + hold2u); (b) huấn luyện gộp: net `Z0/F100/F+` so với trong-đồ-thị, đường cong theo N; (c) dự báo hoà vốn từ mẫu thử (MAE, độ chính xác quyết định) **nếu** thắng đối chứng, nếu không thì nói đúng điều đó.
- [x] Cập nhật slide ALT: thêm kết quả ALT lỗi thời (hold2) và câu trả lời "sao không dùng ALT".
- [x] Cập nhật slide hạn chế: khớp hạn chế thực tế sau v2 (đối chiếu `S13c_REPORT.md` nếu có).
- [x] Slide chuyển giao: cập nhật theo kết quả gộp (đừng giữ câu "it does not transfer" nếu dữ liệu mới nói khác; và ngược lại).
- [x] Mọi số lấy từ `RESULTS_FINAL_V2.json`/`claims.json`; số mới → `claims_slides.json`.
- [x] Dựng: `python scripts/build_slides.py --out docs/SLIDES_RoutePick.html`; kiểm tra số slide, kích thước file, và mở thử bằng công cụ trình duyệt (nếu có) để xem không vỡ bố cục ở slide mới.
- [x] Slide cuối là Q&A/phụ lục (giữ).

### 2. `docs/QA_BAO_VE.md`
- [x] Giữ cấu trúc cũ (mỗi câu dưới 45 giây, luôn có **một con số**). **Sửa** các câu bị ảnh hưởng:
  - **Câu 4** ("Vì sao baseline không phải Bidirectional?"): trả lời đúng với D6 — baseline chọn trên dev; **ở `ha_noi_big` trên holdout, Bidirectional có tổng nhỏ hơn**, nêu số net với cả hai baseline.
  - **Câu 7** (chuyển giao) và **Câu 8** (có chọn mô hình trên tập đánh giá không): cập nhật theo đóng băng v1 và v2 (hai tag, hai holdout).
  - **Câu 10** (trọng số có admissible không): giữ số 0,9994 và nêu thêm trọng số thời gian đã kiểm bằng `verify` ở 6 tổ hợp.
  - **Câu 15** (trọng số đổi theo giờ cao điểm): thay bằng kết quả ALT lỗi thời.
  - Tờ số cố định (cuối file): thay bằng số v2 bảo thủ + v1.
- [x] **Thêm** tối thiểu 8 câu mới (có đáp án một con số mỗi câu): (1) "Sao hold2 khác holdout v1?"; (2) "Huấn luyện gộp có chuyển giao được không?"; (3) "F100 nghĩa là gì, đáng không?"; (4) "Mẫu thử N truy vấn dự báo được gì?"; (5) "ALT lỗi thời còn dùng được không?"; (6) "Có hơn trên cơ cấu truy vấn tự nhiên (uniform) không?"; (7) "Chín đồ thị có đủ để kết luận đặc trưng cấp đồ thị không?"; (8) "Lệch phiên đo có làm sai kết quả không?" (và nếu S11 xong: "Máy khác cho cùng thứ hạng không?").
- [x] Thêm mục **"Những câu không nên nói"** (ví dụ: "mô hình nhanh hơn ALT", "chuyển giao thành công" nếu không đúng, "luôn có lợi", "định luật hoà vốn").

### 3. `docs/VIDEO_KICHBAN.md`
Agent không quay được video; hãy chuẩn bị đủ để người dùng quay trong một lần:
- [x] Kịch bản 2–3 phút theo mốc thời gian (lời thoại tiếng Việt, ≤ 380 từ), gồm: vấn đề (15 s), kiến trúc (15 s), demo dưới cổng (35 s), demo trên cổng (35 s), kết quả chính một con số (30 s), phát hiện chính về headroom và ALT (20 s), kết luận (10 s).
- [x] **Danh sách chụp màn hình**: lệnh khởi động (`powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_demo.ps1`), URL cụ thể cho từng cảnh (`http://localhost:5173/?demo=1&city=<g>&q=<id>`), **chọn sẵn mã truy vấn** `q` một dưới cổng một trên cổng ở hai đồ thị (kiểm tra bằng API thật khi có thể; ghi `q` đã kiểm tra).
- [x] Kế hoạch dự phòng nếu demo lỗi (ảnh chụp đã có trong `docs/figures/demo_*`).

### 4. Diễn tập
- [x] Thêm vào cuối `QA_BAO_VE.md` mục **"Phiên diễn tập 20 phút"**: thứ tự 10 câu khó nhất, thời gian từng câu, câu hỏi nối tiếp thường gặp.

### 5. Commit
- [x] `scripts/build_slides.py`, `docs/SLIDES_RoutePick.html`, `docs/QA_BAO_VE.md`, `docs/VIDEO_KICHBAN.md`, `docs/results/claims_slides.json`.

## Tiêu chí hoàn thành

- [x] Slide 15–17 trang, không còn số cũ sai nguồn, có phần v2.
- [x] `QA_BAO_VE.md` có tối thiểu 8 câu mới, câu 4/7/8/10/15 đã sửa, tờ số cố định mới.
- [x] `VIDEO_KICHBAN.md` có kịch bản và danh sách cảnh với URL/`q` đã kiểm tra.
- [x] `S14_REPORT.md` nêu việc người dùng cần làm: **quay video** theo kịch bản.
