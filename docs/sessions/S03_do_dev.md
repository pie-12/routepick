# S03 — ĐO tập dev cho các đồ thị mới

> Bước 1: đọc `docs/sessions/_COMMON.md` (bắt buộc). Bước 2: làm đúng file này.

- **Loại:** **đo độc quyền** (qua `run_bench_batch.ps1`). **Ước lượng:** 1–3 giờ đo + 1 giờ hậu xử lý.
- **Điều kiện đầu vào (kiểm tra trước, thiếu thì BLOCKED):**
  - S01 DONE: có `scripts/run_bench_batch.ps1`, `scripts/bench_canary.py`, `docs/results/session_drift.md`.
  - S02 DONE: 5 đồ thị mới có `nodes, edges, landmarks, dev_q` (`python -m ml.graphs`; dùng đúng các slug còn trong `NEW`).
  - Đọc `docs/results/session_drift.md`, mục khuyến nghị. Nếu ghi **"CẦN ĐO XEN KẼ"**: với đồ thị mới chỉ có `dev` nên không áp dụng được ở đây; ghi nhận và áp dụng ở S09.
- **Song song:** chạy cùng lúc với S04a, S05, S12 (viết mã) được. Khoá tự xếp hàng; **bạn có thể mở session này ngay khi S01 và S02 báo DONE**, kể cả khi S06 cũng đang chờ khoá.

## File bạn sở hữu

`data/benchmarks/<g>_dev_runs.csv`, `data/processed/<g>_dev_features.csv` (cho đồ thị mới), `data/benchmarks/_jobs/S03.json`, `scripts/label_quality.py`, `docs/results/label_quality.md`.

## Việc cần làm

### 1. Đo
- [x] Tạo `data/benchmarks/_jobs/S03.json`: mỗi đồ thị mới một job: `city`, `queries` = `path(g,"dev_q")`, `out` = `path(g,"dev_runs")`, `algos` = `dijkstra,astar,bidir`, `repeat` = 11. Dùng **exe v1** (`benchmark/build/routepick_bench.exe`, mặc định của script).
- [x] Chạy: `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_bench_batch.ps1 -Jobs data\benchmarks\_jobs\S03.json -Name S03` (chạy nền, theo dõi log trong `data/benchmarks/_logs/`).
- [x] Đọc `_manifest.jsonl`: mọi job phải có `valid: true`. Job không hợp lệ (canary lệch) → **đo lại** cả cửa sổ. Tối đa 2 lần thử; sau đó BLOCKED kèm số canary.
- [x] Mỗi file `<g>_dev_runs.csv` phải có đúng `3000 × 3 × 11 = 99.000` dòng (kiểm tra). Nếu khác, tìm nguyên nhân.

### 2. Trích đặc trưng (v1, không đo giờ → bọc `heavy`)
- [x] `python pipeline/extract_features.py --city <g> --queries <dev_q> --runs <dev_runs> --out <dev_feat>` cho từng đồ thị mới. Ghi nhãn `label mix` và `best_fixed` (file `.stats.json` đi kèm).

### 3. Chất lượng nhãn cho **tất cả đồ thị**
- [x] `scripts/label_quality.py`: đọc các file `*_runs` có sẵn (dev, hold1 cho đồ thị cũ; dev cho đồ thị mới). Tính, cho từng (đồ thị, tập):
  - CV runtime theo từng cặp (truy vấn, thuật toán) trên 11 lần đo: trung vị, p90, % cặp có CV > 20%;
  - **độ trùng nhãn khi chia đôi**: nhãn từ trung vị các lần chạy chẵn so với lẻ, % trùng;
  - độ chênh best-vs-second: trung vị và % truy vấn có chênh > 10%;
  - cơ cấu nhãn (% từng thuật toán), thuật toán cố định tốt nhất theo tổng thời gian, trung vị thời gian từng thuật toán.
- [x] Ghi `docs/results/label_quality.md` và `.json`. Đây cũng là bảng đối chiếu cũ/mới (bổ sung cho `session_drift.md`).

### 4. Cổng G2
- [x] Đồ thị nào có **độ trùng nhãn khi chia đôi < 85%** → đánh dấu "NGHI NGỜ" trong báo cáo kèm nguyên nhân khả dĩ (bbox quá nhỏ, nhiễu đo, thiếu truy vấn xa). Không tự loại; điều phối sẽ quyết.
- [x] Đồ thị nào có `label mix` bị một thuật toán chiếm >90%: ghi chú (ảnh hưởng tới LOGO).

### 5. Commit
- [x] `scripts/label_quality.py`, `docs/results/label_quality.*`.

## Tiêu chí hoàn thành

- [x] Mỗi đồ thị mới có `dev_runs` đủ dòng và `dev_feat`; manifest `valid: true`.
- [x] `docs/results/label_quality.md` bao phủ cả 9 đồ thị (dev) và 4 hold1.
- [x] `S03_REPORT.md` chứa bảng: đồ thị, đỉnh, cơ cấu nhãn, baseline tốt nhất, độ trùng nhãn, % chênh >10%, độ lệch canary.

## Nếu được gọi tiếp

Nếu phiên đo còn đang chạy hoặc xếp hàng chờ khoá: xem `lock.ps1 status` và log; khi `_manifest.jsonl` có đủ job hợp lệ thì làm bước 2–5.
