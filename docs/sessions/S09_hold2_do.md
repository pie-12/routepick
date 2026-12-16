# S09 — Sinh hold2 và ĐO

> Bước 1: đọc `docs/sessions/_COMMON.md` (bắt buộc). Bước 2: làm đúng file này.

- **Loại:** **đo độc quyền**, dài. **Ước lượng:** 3–6 giờ đo (có thể chia hai cửa sổ) + 1 giờ hậu xử lý.
- **Điều kiện đầu vào (thiếu thì BLOCKED):**
  - **Tag `freeze-v2` tồn tại** (`git tag`) và `docs/PIPELINE_FREEZE_V2.md`, `ml/freeze_v2.json` đã commit **trước** bây giờ.
  - S01 DONE, S05 DONE (exe v2), S06 DONE (có `exe_equivalence.md` kết luận ≤5%).
  - Đọc `docs/results/session_drift.md`, mục khuyến nghị: **"CẦN ĐO XEN KẼ"** hay **"ĐO ĐỘC LẬP ĐƯỢC"** (quyết định bước 3).
  - Chưa có file `*_hold2*` nào (nếu có, đây là chạy lại: ghi rõ lý do trong báo cáo).
- **Không song song** với S08. Có thể song song với S12, S13a (không dùng CPU).

## File bạn sở hữu

`data/processed/<g>_hold2_*`, `data/processed/<g>_hold2u_*`, `data/benchmarks/<g>_hold2*_runs.csv`, `data/benchmarks/<g>_<mode>_hold2_runs.csv`, `data/benchmarks/_jobs/S09*.json`, `docs/results/hold2_integrity.md`.

## Việc cần làm

### 1. Sinh truy vấn hold2 (bọc `heavy`)
Cho **cả 9 đồ thị** (theo `ml.graphs.ALL` đã đóng băng trong `freeze_v2.json`):
- [x] `python pipeline/generate_queries.py --city <g> --n 2000 --seed 3031 --out <path(g,"hold2_q")>` (phân tầng 30/40/30).
- [x] `python pipeline/generate_queries.py --city <g> --n 1000 --seed 3032 --mode uniform --out <path(g,"hold2u_q")>`.
- [x] **Kiểm tra toàn vẹn** → `docs/results/hold2_integrity.md`: với mỗi đồ thị, số cặp **trùng** (không phân biệt thứ tự) giữa hold2, hold2u, dev, hold1 (đồ thị cũ) phải là **0** (nếu có trùng rất ít thì loại cặp trùng khỏi hold2 và sinh bù với seed phụ, ghi lại); cơ cấu gần/trung bình/xa; độ dài trung bình.

### 2. Kiểm tra đúng đắn (bọc `heavy`)
- [x] `routepick_bench_v2.exe verify` trên toàn bộ `hold2` và `hold2u` của 9 đồ thị (tổng 27.000 truy vấn): **`mismatches=0`**. Khác 0 → BLOCKED.

### 3. Đo
Dùng **exe v2** (`-Exe benchmark\build\routepick_bench_v2.exe`), 3 thuật toán, `repeat 11`.
- [x] Jobs chính: 9 đồ thị × `{hold2, hold2u}` = 18 job (`out` = `path(g,"hold2_runs")` / `path(g,"hold2u_runs")`).
- [x] Jobs ALT: 3 đồ thị (`da_nang, ha_noi, ha_noi_big`) × 2 chế độ (`tpeak, tinc`) trên **`hold2`** của đồ thị, 5 thuật toán (`dijkstra,astar,bidir,alt_stale,alt_fresh`), `extra` đúng như S06 (`--h-scale`, `--landmarks-stale`, `--landmarks-fresh`), `out` = `data/benchmarks/<g>_<mode>_hold2_runs.csv`.
- [x] **Nếu khuyến nghị là "CẦN ĐO XEN KẼ":** với mỗi đồ thị, đưa vào **cùng cửa sổ** một job đo lại **500 truy vấn dev** (lấy `query_id % 6 == 0` đến đủ 500; `out` = `data/benchmarks/_drift/<g>_dev500_in_hold2_window.csv`). Dữ liệu này cho phép S10 hiệu chỉnh/đối chiếu lệch phiên.
- [x] Nếu tổng thời gian dự kiến > 3 giờ, chia thành nhiều lần gọi `run_bench_batch.ps1` (mỗi lần có canary riêng). Không để một cửa sổ đo vượt ~4 giờ.
- [x] Mọi job phải `valid: true` trong `_manifest.jsonl`; không hợp lệ → đo lại (tối đa 2 lần) rồi BLOCKED.
- [x] Kiểm tra số dòng: `hold2` = `2000×3×11 = 66.000`; `hold2u` = `1000×3×11 = 33.000`; ALT = `2000×5×11 = 110.000`.

### 4. Đặc trưng (bọc `heavy`)
- [x] `python pipeline/extract_features.py --city <g> --queries <hold2_q> --runs <hold2_runs> --out <hold2_feat>` (v1; đặc trưng v2 do S10 thêm bằng `add_v2_columns`); tương tự `hold2u`. Với ALT: dùng ngữ cảnh `<g>_tfree` và `--algos` 5 thuật toán, `out` = `data/processed/<g>_<mode>_hold2_features.csv`.
- [x] **Không** huấn luyện, **không** tính net, **không** xem kết quả đánh giá. Chỉ kiểm tra toàn vẹn.

### 5. Tổng kết
- [x] `hold2_integrity.md`: trùng lặp, cơ cấu, canary (độ lệch từng cửa sổ), số dòng, `verify`.
- [x] Commit `docs/results/hold2_integrity.md`.

## Tiêu chí hoàn thành

- [x] Đủ file `hold2`, `hold2u` (9 đồ thị) và ALT hold2 (6 tổ hợp), đúng số dòng, manifest `valid: true`.
- [x] 0 cặp trùng với dev/hold1; `verify` 0 sai lệch.
- [x] `S09_REPORT.md` xác nhận: **chưa chạy bất kỳ đánh giá mô hình nào trên hold2**.

## Nếu được gọi tiếp

Xem `lock.ps1 status`, log trong `data/benchmarks/_logs/`, `_manifest.jsonl`. Khi đủ job hợp lệ làm bước 4–5.
