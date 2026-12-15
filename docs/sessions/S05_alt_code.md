# S05 — Mã ALT lỗi thời, đồ thị trọng số thời gian

> Bước 1: đọc `docs/sessions/_COMMON.md` (bắt buộc). Bước 2: làm đúng file này.

- **Loại:** viết mã C++/Python + dựng đồ thị (bọc `heavy`), **không đo giờ**. **Ước lượng:** 6–10 giờ.
- **Điều kiện đầu vào:** exe v1, PBF, `ml/graphs.py`. Không cần S01–S04.
- **Phụ thuộc:** S06 dùng mọi thứ của bạn. Song song được với S00, S01, S02, S04a.

## File bạn sở hữu

`benchmark/src/main.cpp` (và `graph.*`, `algorithms.*` nếu cần), `benchmark/build/routepick_bench_v2.exe`, `pipeline/perturb_weights.py`, `scripts/time_weights_experiment.ps1`, `pipeline/extract_features.py` (**chỉ thêm** `--algos`, mặc định không đổi), `data/processed/<g>_{tfree,tpeak,tinc}_*`.
**Tuyệt đối không ghi đè `benchmark/build/routepick_bench.exe`** (exe v1). S01 đang dùng nó để đo.

## Bối cảnh

Báo cáo (Phụ lục C) ghi: "ALT dưới trọng số thời gian chưa được đo" và thí nghiệm trọng số thời gian không có script tái lập. Mục tiêu: đo ALT khi landmark **lỗi thời** (tính trên đường thông thoáng, dùng khi giao thông đã đổi) và so với landmark **tính lại**.

Điều kiện hợp lệ: nếu mọi trọng số cạnh ở chế độ mới `≥` trọng số `time_free` cùng cạnh thì khoảng cách landmark của `time_free` vẫn là cận dưới hợp lệ và nhất quán (consistent) cho chế độ mới.

## Việc cần làm

### 1. Mở rộng C++ (exe v2)
- [x] `bench` và `verify` nhận thêm `--landmarks-stale <csv>` và `--landmarks-fresh <csv>`; thêm hai thuật toán `alt_stale`, `alt_fresh` (dùng hàm `alt()` hiện có, chỉ khác bảng landmark). Giữ nguyên `--landmarks` (tên `alt`) để tương thích.
- [x] `parse_algos` nhận cả hai con trỏ `Landmarks`; `--algos` (đã có) chấp nhận tên mới. Không đổi mã Dijkstra, A*, Bidirectional.
- [x] `verify`: so **mọi** ALT được bật với Dijkstra (dung sai 1e-6); in `mismatches=`.
- [x] Build: `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build_bench.ps1 -Out benchmark/build/routepick_bench_v2.exe` (bọc `heavy`). Kiểm tra bằng băm rằng `routepick_bench.exe` **không đổi** (ghi SHA256 trước và sau).
- [x] Kiểm tra nhanh v2 ≈ v1 về đúng đắn: `verify` trên 500 truy vấn `ha_noi` bằng **cả hai** exe cho cùng kết quả. (Đối chiếu **thời gian** v1/v2 làm ở S06, vì cần cửa sổ đo.)

### 2. Đồ thị trọng số thời gian
Cho `g ∈ {da_nang, ha_noi, ha_noi_big}` với bbox lấy từ registry:
- [x] Dựng `<g>_tfree` (`--weight-mode time_free`) và `<g>_tpeak` (`--weight-mode time_peak`), cùng PBF và bbox với đồ thị chiều dài. (Các bộ `da_nang_time`, `ha_noi_time` cũ là `time_peak`; dựng lại theo tên mới để thống nhất, **không xoá** bộ cũ. So sánh nội dung `edges.csv` bộ mới `tpeak` với bộ cũ, ghi kết quả.)
- [x] **Kiểm tra id đỉnh khớp:** `<g>_tfree_nodes.csv` giống `<g>_nodes.csv` (cùng `id`, `osm_id`, `lat`, `lon`); tập cạnh `(u,v)` của `tfree`, `tpeak` bằng tập cạnh của đồ thị chiều dài. Nếu **lệch** → BLOCKED (không thể dùng cùng truy vấn). Ghi số cạnh lệch (nếu có) và nguyên nhân.
- [x] **Kiểm tra đơn điệu:** với mọi cạnh, `w_tpeak ≥ w_tfree` (cột `length_m` trong file time là **giây**). Nếu có cạnh vi phạm → BLOCKED.
- [x] `pipeline/perturb_weights.py`: từ `<g>_tfree`, tạo `<g>_tinc` = sao chép nodes/graph.json, edges với trọng số `tfree` nhân 3 cho các cạnh có **trung điểm** nằm trong 5 vùng bán kính 1,5 km quanh 5 đỉnh ngẫu nhiên (seed 11). Ghi danh sách vùng vào `<g>_tinc_zones.json`. Kiểm tra `w_tinc ≥ w_tfree`.
- [x] Hằng số heuristic A* (`--h-scale = 1/v_max` m/s): `tfree` và `tinc`: `v_max = 90 km/h = 25 m/s` → `0.04`; `tpeak`: `v_max = 76,5 km/h = 21,25 m/s` → `0.047059`. Ghi vào `data/processed/<g>_<mode>_hscale.txt` và vào báo cáo.

### 3. Landmark
- [x] `stale` = tính trên **`<g>_tfree`**: `routepick_bench_v2.exe landmarks --graph data/processed --city <g>_tfree --k 16 --out data/processed/<g>_tfree_landmarks.csv`.
- [x] `fresh`: tính trên `<g>_tpeak` → `<g>_tpeak_landmarks.csv`; trên `<g>_tinc` → `<g>_tinc_landmarks.csv`. **Đo thời gian tính** (giây) cho từng đồ thị và ghi vào `docs/results/landmark_recompute_time.json`.

### 4. Kiểm chứng đúng đắn
- [x] Với mỗi (đồ thị ∈ 3) × (chế độ ∈ {tpeak, tinc}): `verify` bằng exe v2 với 5 thuật toán (`dijkstra, astar, bidir, alt_stale, alt_fresh`), 1.000 truy vấn đầu của `dev_q` (cùng cặp nguồn–đích với chế độ chiều dài), kèm `--h-scale` đúng. **`mismatches=0`** ở cả 6 tổ hợp. Nếu khác 0 → BLOCKED (gần như chắc chắn là lỗi admissibility/consistency; ghi truy vấn đầu tiên bị lỗi).

### 5. `extract_features.py`
- [x] Thêm `--algos` (mặc định `dijkstra,astar,bidir`, **hành vi mặc định không đổi**). Với danh sách dài hơn, tạo thêm cột `t_<algo>`, `nodes_<algo>`; nhãn = argmin trên danh sách đã cho. Kiểm tra: chạy mặc định trên `da_nang` cho kết quả **trùng byte** với file hiện có (hoặc ghi rõ khác biệt do ngẫu nhiên nếu có).

### 6. Tái lập
- [x] `scripts/time_weights_experiment.ps1`: toàn bộ chuỗi lệnh ở mục 2–4, **idempotent** (bỏ qua bước đã có file kết quả, có tuỳ chọn `-Force`), tự bọc `heavy`. Phần *đo* không nằm trong script này (S06 làm).
- [x] Ghi `docs/results/time_weights_setup.md`: bảng 6 tổ hợp (đồ thị × chế độ) với số đỉnh, số cạnh, `v_max`, `h-scale`, thời gian tính lại landmark, kết quả `verify`.
- [x] Commit: `benchmark/src`, `pipeline/perturb_weights.py`, `pipeline/extract_features.py`, `scripts/time_weights_experiment.ps1`, `docs/results/time_weights_setup.md`, `docs/results/landmark_recompute_time.json`.

## Tiêu chí hoàn thành

- [x] `routepick_bench.exe` (v1) không đổi (SHA256 trước = sau).
- [x] `routepick_bench_v2.exe` có `alt_stale`, `alt_fresh`; `verify` **0 sai lệch ở cả 6 tổ hợp**.
- [x] Id đỉnh và tập cạnh khớp; đơn điệu trọng số được kiểm tra.
- [x] Có đủ landmark `stale` (3) và `fresh` (6) cùng thời gian tính lại.
- [x] `S05_REPORT.md` nêu cú pháp gọi `bench` v2 với `--landmarks-stale/--landmarks-fresh/--h-scale` cho từng chế độ, để S06 dùng thẳng.
