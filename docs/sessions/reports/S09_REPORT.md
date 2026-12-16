# S09 — báo cáo

**Trạng thái: DONE**
**Cập nhật lần cuối:** 2026-12-16 23:55 +07:00

## 1. Tóm tắt (3–6 dòng)

Đã hoàn thành toàn bộ phiên **S09**: sinh truy vấn `hold2` (2.000, phân tầng 30/40/30, seed 3031) và `hold2u` (1.000, uniform, seed 3032) cho cả 7 đồ thị hoạt động trong `ml.graphs.ALL`, xử lý 1 cặp trùng ở `hue` để đạt 0 cặp trùng với `dev`/`hold1`, kiểm tra `routepick_bench_v2.exe verify` đạt `mismatches=0` trên toàn bộ tập truy vấn và 6 tổ hợp ALT. Đã đo đủ **27/27 job** benchmark (`valid: true` trong `_manifest.jsonl`, kèm `dev500` xen kẽ theo khuyến nghị `session_drift.md`) đúng số dòng, và trích xuất đủ **20/20 file đặc trưng v1** (`hold2`, `hold2u`, ALT). **Xác nhận: chưa chạy bất kỳ đánh giá mô hình nào trên `hold2`.**

## 2. Số quan trọng

| Chỉ số | Giá trị | Nguồn (file) |
|---|---|---|
| Số đồ thị hoạt động (`ml.graphs.ALL`) | 7 (`da_nang`, `ha_noi`, `ha_noi_big`, `vn_north`, `hai_phong`, `hue`, `ho_chi_minh`) | `ml/freeze_v2.json` |
| Cặp trùng sau hiệu chỉnh (`hue` `query_id=324` thay bằng seed 3034) | 0 trên cả 7 đồ thị | `docs/results/hold2_integrity.json` |
| Kết quả `verify` (`hold2`, `hold2u`, 6 tổ hợp ALT) | `mismatches=0`, `unreachable=0` | `data/benchmarks/_logs/S09_verify.out`, `S09_verify2.out` |
| Số job benchmark `valid=True` | 27 / 27 (đủ số dòng: 66k / 33k / 16.5k / 110k) | `data/benchmarks/_manifest.jsonl` |
| Số file đặc trưng v1 đã trích xuất | 20 / 20 (14 file `hold2`/`hold2u` 54 cột, 6 file ALT 58 cột) | `docs/results/hold2_integrity.md` |

## 3. File đã tạo / sửa

- `scripts/s09_hold2_tools.py` — Script kiểm tra toàn vẹn trùng lặp/cơ cấu `hold2` và sinh file job `S09*.json`.
- `docs/results/hold2_integrity.json` — Số liệu kiểm tra toàn vẹn dạng JSON.
- `docs/results/hold2_integrity.md` — Báo cáo toàn vẹn `hold2`/`hold2u` (trùng lặp, cơ cấu, `verify`, canary từng cửa sổ, số dòng).
- `data/processed/<g>_hold2_queries.csv`, `data/processed/<g>_hold2u_queries.csv`, `data/processed/<g>_dev500_in_hold2_queries.csv` — Truy vấn cho 7 đồ thị (git-ignored).
- `data/benchmarks/_jobs/S09_*.json` — Cấu hình job đo cho `run_bench_batch.ps1`.
- `data/benchmarks/*_hold2*_runs.csv`, `data/benchmarks/_drift/*_dev500_in_hold2_window.csv` — 27 file kết quả đo benchmark hợp lệ (git-ignored).
- `data/processed/*_hold2*_features.csv` — 20 file đặc trưng v1 cho S10 (git-ignored).
- `docs/sessions/S09_hold2_do.md` — Đánh dấu hoàn thành các đầu việc.

## 4. Tiêu chí hoàn thành

- [x] Đủ file `hold2`, `hold2u` (7 đồ thị hoạt động) và ALT hold2 (6 tổ hợp), đúng số dòng, manifest `valid: true` — **Đạt** (27/27 job hợp lệ, kiểm tra khớp 66.000 / 33.000 / 16.500 / 110.000 dòng).
- [x] 0 cặp trùng với dev/hold1; `verify` 0 sai lệch — **Đạt** (`docs/results/hold2_integrity.json`, `S09_verify*.out`).
- [x] `S09_REPORT.md` xác nhận: **chưa chạy bất kỳ đánh giá mô hình nào trên hold2** — **Đạt**.

## 5. Lệch so với kế hoạch / quyết định đã tự đưa ra

- Chạy trên **7 đồ thị** trong `ml.graphs.ALL` (thay vì 9 như mô tả chung trong file session) do S02 đã loại `can_tho` và `nha_trang` và `ml/freeze_v2.json` chỉ đóng băng 7 đồ thị này.
- Tách cửa sổ đo theo từng đồ thị (`S09_w_<g>.json`), và tách riêng các cửa sổ của `ha_noi_big` (`main`, `u`, `tpeak`, `tinc`) và `vn_north` (`main`, `u`) để giữ thời lượng mỗi cửa sổ ngắn và đảm bảo canary nội phiên $\le 10\%$.

## 6. Vấn đề cho phiên điều phối

- Không còn vấn đề chặn. Lưu ý nhỏ cho S10: cột `euclid_over_lb` có 1 `NaN` ở `ha_noi_big_hold2_features.csv` và 2 `NaN` ở `ha_noi_big_{tpeak,tinc}_hold2_features.csv` (trường hợp biên cận dưới landmark bằng 0).

## 7. Việc người dùng cần làm (nếu có)

- Không có. Có thể chuyển sang S10 (đánh giá cuối).

## 9. Nhật ký

| Ngày giờ | Việc |
|---|---|
| 2026-12-16 12:30–12:43 | Kiểm tra điều kiện đầu vào; sinh `hold2` và `hold2u` cho 7 đồ thị; sửa 1 cặp trùng ở `hue`; chạy `verify` đạt `mismatches=0` cho toàn bộ truy vấn và ALT. |
| 2026-12-16 18:46–20:47 | Đo hợp lệ `da_nang`, `hai_phong`, `hue`, `ha_noi`, `ho_chi_minh` (19 job). |
| 2026-12-16 20:47–22:10 | Đo hợp lệ `ha_noi_big_main` và `ha_noi_big_u`; tạm dừng `BLOCKED` tại `ha_noi_big_tpeak` do tải CPU nền. |
| 2026-12-16 23:14–23:55 | Người dùng tắt ứng dụng nền; chạy lại 4 cửa sổ cuối (`ha_noi_big_tpeak`, `ha_noi_big_tinc`, `vn_north_main`, `vn_north_u`) đạt `valid=True` ngay lần đầu; trích xuất đủ 20 file đặc trưng v1; viết `hold2_integrity.md` và hoàn tất `S09_REPORT.md`. |
