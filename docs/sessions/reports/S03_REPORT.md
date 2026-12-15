# S03 — báo cáo

**Trạng thái: DONE**
**Cập nhật lần cuối:** 2026-12-15 22:36 +07:00

## 1. Tóm tắt (3–6 dòng)

Đã đo tập `dev` (3.000 truy vấn × 3 thuật toán × 11 lần lặp = 99.000 dòng/đồ thị) bằng `routepick_bench.exe` v1 qua `scripts/run_bench_batch.ps1` cho toàn bộ 3 đồ thị mới còn lại trong `ml.graphs.NEW` (`hai_phong`, `hue`, `ho_chi_minh`) trong cửa sổ `S03_20261215_222738` với `valid: true` (độ lệch canary cuối-so-với-đầu `-9,82% / -3,48% / -3,87%`). Đã trích đặc trưng `dev_feat` và `.stats.json` cho cả 3 đồ thị mới. Đã viết và chạy `scripts/label_quality.py` trên tất cả 11 tập dữ liệu hiện có (7 `dev` + 4 `hold1`); toàn bộ các tập đều đạt ngưỡng Cổng G2 (độ trùng nhãn chia đôi 92,30%–98,07% ≥ 85%, không có thuật toán nào chiếm >90% nhãn).

## 2. Số quan trọng

| Đồ thị (tập) | Đỉnh | Cơ cấu nhãn (D / A* / B) % | Baseline tốt nhất | Độ trùng nhãn chia đôi | % chênh >10% | Độ lệch canary (cuối vs đầu) | Nguồn |
|---|---:|---|---|---:|---:|---|---|
| `hai_phong` (`dev`) | 30.513 | 23,7 / 17,1 / 59,2 | `bidir` | 98,07% | 82,2% | D -9,82% / A* -3,48% / B -3,87% | `docs/results/label_quality.json`, `_manifest.jsonl` |
| `hue` (`dev`) | 26.075 | 20,4 / 26,9 / 52,7 | `bidir` | 97,10% | 77,7% | D -9,82% / A* -3,48% / B -3,87% | `docs/results/label_quality.json`, `_manifest.jsonl` |
| `ho_chi_minh` (`dev`) | 82.451 | 10,7 / 53,4 / 35,8 | `bidir` | 95,87% | 77,4% | D -9,82% / A* -3,48% / B -3,87% | `docs/results/label_quality.json`, `_manifest.jsonl` |
| `da_nang` (`dev` / `hold1`) | 24.576 | 13,3/31,7/55,0 · 14,5/34,4/51,1 | `bidir` / `bidir` | 95,83% / 94,40% | 75,6% / 74,5% | — (v1) | `docs/results/label_quality.json` |
| `ha_noi` (`dev` / `hold1`) | 50.909 | 15,0/39,3/45,7 · 14,8/38,5/46,6 | `bidir` / `bidir` | 93,93% / 94,00% | 74,8% / 75,5% | — (v1) | `docs/results/label_quality.json` |
| `ha_noi_big` (`dev` / `hold1`) | 116.073 | 1,8/82,5/15,7 · 16,6/52,6/30,8 | `astar` / `bidir` | 96,07% / 94,80% | 89,0% / 70,6% | — (v1) | `docs/results/label_quality.json` |
| `vn_north` (`dev` / `hold1`) | 297.114 | 3,9/82,1/14,1 · 2,8/82,5/14,8 | `astar` / `astar` | 92,30% / 96,25% | 78,4% / 79,3% | — (v1) | `docs/results/label_quality.json` |

## 3. File đã tạo / sửa

- `data/benchmarks/_jobs/S03.json` — cấu hình 3 job đo `dev` cho `hai_phong`, `hue`, `ho_chi_minh` (không commit git).
- `data/benchmarks/{hai_phong,hue,ho_chi_minh}_dev_runs.csv` — 99.000 dòng đo thô mỗi đồ thị (không commit git).
- `data/processed/{hai_phong,hue,ho_chi_minh}_dev_features.csv` và `.stats.json` — bảng đặc trưng và thống kê nhãn (không commit git).
- `scripts/label_quality.py` — script đánh giá chất lượng nhãn, CV runtime, độ trùng nhãn chia đôi, độ chênh best-vs-second và Cổng G2.
- `docs/results/label_quality.md`, `docs/results/label_quality.json` — báo cáo chất lượng nhãn cho 11 tập (7 `dev`, 4 `hold1`).
- `docs/sessions/S03_do_dev.md` — đánh dấu hoàn thành các mục kiểm tra.
- `docs/sessions/reports/S03_REPORT.md` — báo cáo session S03.

## 4. Tiêu chí hoàn thành

- [x] Mỗi đồ thị mới có `dev_runs` đủ dòng (`99.000` dòng/file) và `dev_feat` (`3.000 × 54`); manifest `_manifest.jsonl` có `valid: true` cho cả 3 job.
- [x] `docs/results/label_quality.md` bao phủ toàn bộ 7 đồ thị đang hoạt động trong `ml.graphs.ALL` (`dev`) và 4 `hold1` (tổng 11 tập).
- [x] `S03_REPORT.md` chứa đầy đủ bảng: đồ thị, đỉnh, cơ cấu nhãn, baseline tốt nhất, độ trùng nhãn, % chênh >10%, độ lệch canary.

## 5. Lệch so với kế hoạch / quyết định đã tự đưa ra

- S02 đã loại `can_tho` và `nha_trang` khỏi `ml.graphs.NEW` (do < 25.000 đỉnh), nên S03 đo và phân tích đúng 3 đồ thị mới còn lại trong `ml.graphs.NEW` (`hai_phong`, `hue`, `ho_chi_minh`), tổng cộng 7 đồ thị `dev` + 4 `hold1` trong `label_quality.md` thay vì 9 đồ thị `dev`.
- Theo ghi nhận từ `docs/results/session_drift.md` (khuyến nghị **"CẦN ĐO XEN KẼ"**): do đồ thị mới tại S03 chỉ có tập `dev`, giao thức đo xen kẽ `dev` + `hold` và chèn 500 truy vấn `dev` đo lại sẽ được áp dụng tại **S09**.

## 6. Vấn đề cho phiên điều phối

- Không có đồ thị nào bị gắn cờ "NGHI NGỜ" ở Cổng G2 (độ trùng nhãn chia đôi của 3 đồ thị mới đạt 95,87%–98,07%, cao hơn cả nhóm cũ 92,30%–96,07%).
- Các session sau (`S04a`, `S04b`, `S05`, `S06`) có thể sử dụng ngay `dev_runs` và `dev_feat` của `hai_phong`, `hue`, `ho_chi_minh`.

## 7. Việc người dùng cần làm (nếu có)

- Không có.

## 8. Nhật ký

| Ngày giờ | Việc |
|---|---|
| 2026-12-15 22:27 | Tạo `data/benchmarks/_jobs/S03.json` cho `hai_phong`, `hue`, `ho_chi_minh` và khởi chạy `run_bench_batch.ps1`. |
| 2026-12-15 22:28–22:35 | Viết `scripts/label_quality.py` trong lúc phiên đo chạy nền; phiên đo hoàn tất với `valid: true` (`canary end vs start` trong ngưỡng ±10%). |
| 2026-12-15 22:35 | Kiểm tra 99.000 dòng/file `dev_runs.csv`; chạy `pipeline/extract_features.py` dưới khoá `heavy` cho 3 đồ thị mới. |
| 2026-12-15 22:36 | Chạy `scripts/label_quality.py`, hoàn thiện `S03_do_dev.md`, `S03_REPORT.md` và commit kết quả. |
