# S05 — báo cáo

**Trạng thái: DONE**
**Cập nhật lần cuối:** 2026-12-15 21:33 +07:00

## 1. Tóm tắt (3–6 dòng)

Session S05 đã hoàn thành mở rộng CLI C++ lên `benchmark/build/routepick_bench_v2.exe` với hai thuật toán `alt_stale` và `alt_fresh` (giữ nguyên mã `dijkstra`, `astar`, `bidirectional_dijkstra`, `alt` và tuyệt đối không chạm vào `routepick_bench.exe` v1). Đã dựng đầy đủ 9 đồ thị trọng số thời gian cho 3 vùng đô thị (`da_nang`, `ha_noi`, `ha_noi_big`) × 3 chế độ (`tfree`, `tpeak`, `tinc`), kiểm tra khớp 100% tập đỉnh/cạnh và tính đơn điệu trọng số (`w_tpeak >= w_tfree`, `w_tinc >= w_tfree`), tính 9 bảng landmark hai chiều (`k = 16`) kèm thời gian tính lại, và kiểm chứng `verify` trên 1.000 truy vấn đầu của `dev_q` đạt `mismatches=0` ở cả 6 tổ hợp `(đồ thị × {tpeak, tinc})`. Đồng thời đã mở rộng `pipeline/extract_features.py` nhận `--algos` (mặc định trùng byte 100% với file hiện có) và đóng gói toàn bộ quy trình tái lập idempotent trong `scripts/time_weights_experiment.ps1`.

## 2. Số quan trọng

| Chỉ số | Giá trị | Nguồn (file) |
|---|---|---|
| SHA256 `routepick_bench.exe` (v1, trước = sau) | `F412E2A244498170D9AF41315EBFAADB23359C023B7CA81A6097763C1146E936` | `benchmark/build/routepick_bench.exe` |
| SHA256 `routepick_bench_v2.exe` (v2) | `626EDC6D6C1B7897E267C9B783E4A89ABD43DBADD689FA836951E3916EC9A887` | `benchmark/build/routepick_bench_v2.exe` |
| Đối chiếu `verify` v1 vs v2 (500 truy vấn `ha_noi`) | Cả hai: `verify: checked=500 mismatches=0 unreachable=0` | Kiểm chứng trực tiếp v1 & v2 |
| `da_nang` (`n`, `m`, cạnh `tinc` bị nhân 3) | `24,576` đỉnh · `64,210` cạnh · `7,541` cạnh (`11.74%`) | `data/processed/da_nang_tinc_zones.json` |
| `ha_noi` (`n`, `m`, cạnh `tinc` bị nhân 3) | `50,909` đỉnh · `124,787` cạnh · `4,928` cạnh (`3.95%`) | `data/processed/ha_noi_tinc_zones.json` |
| `ha_noi_big` (`n`, `m`, cạnh `tinc` bị nhân 3) | `116,073` đỉnh · `288,443` cạnh · `6,575` cạnh (`2.28%`) | `data/processed/ha_noi_big_tinc_zones.json` |
| Khớp bộ cũ `<g>_time_edges.csv` vs `<g>_tpeak_edges.csv` | Trùng byte 100%, `max_abs_weight_diff = 0.0 s` (`da_nang`, `ha_noi`) | `docs/results/landmark_recompute_time.json` |
| Thời gian tính landmark `da_nang` (`tfree` / `tpeak` / `tinc`) | `1.150 s` / `1.445 s` / `1.684 s` | `docs/results/landmark_recompute_time.json` |
| Thời gian tính landmark `ha_noi` (`tfree` / `tpeak` / `tinc`) | `2.398 s` / `2.430 s` / `2.992 s` | `docs/results/landmark_recompute_time.json` |
| Thời gian tính landmark `ha_noi_big` (`tfree` / `tpeak` / `tinc`) | `7.780 s` / `7.087 s` / `6.988 s` | `docs/results/landmark_recompute_time.json` |
| Kết quả `verify` 6 tổ hợp × 1.000 truy vấn (5 thuật toán) | `checked=1000 mismatches=0 unreachable=0` ở cả 6 tổ hợp | `docs/results/time_weights_setup.md` |
| Kiểm tra `extract_features.py` mặc định trên `da_nang` | Trùng byte 100% (`SHA256 = 7435FCC72644237099FBACC054B8F91931E8A734286F198B7D8B66DB74614FE8`) | `data/processed/da_nang_features_3k.csv` |

### Cú pháp gọi `routepick_bench_v2.exe` và `extract_features.py` cho S06 dùng thẳng

Hằng số `--h-scale` đã lưu tại `data/processed/<g>_<mode>_hscale.txt`:
- Chế độ `tpeak` (`v_max = 76.5 km/h = 21.25 m/s`): `--h-scale 0.047059`
- Chế độ `tinc` (`v_max = 90.0 km/h = 25.00 m/s`): `--h-scale 0.04`
- Chế độ `tfree` (`v_max = 90.0 km/h = 25.00 m/s`): `--h-scale 0.04`

#### A. Gọi trực tiếp CLI `routepick_bench_v2.exe bench` (6 tổ hợp, `repeat = 11`)

```powershell
# 1. da_nang_tpeak
benchmark\build\routepick_bench_v2.exe bench --graph data/processed --city da_nang_tpeak --queries data/processed/da_nang_queries_3k.csv --out data/benchmarks/da_nang_tpeak_dev_runs.csv --repeat 11 --algos dijkstra,astar,bidir,alt_stale,alt_fresh --h-scale 0.047059 --landmarks-stale data/processed/da_nang_tfree_landmarks.csv --landmarks-fresh data/processed/da_nang_tpeak_landmarks.csv

# 2. da_nang_tinc
benchmark\build\routepick_bench_v2.exe bench --graph data/processed --city da_nang_tinc --queries data/processed/da_nang_queries_3k.csv --out data/benchmarks/da_nang_tinc_dev_runs.csv --repeat 11 --algos dijkstra,astar,bidir,alt_stale,alt_fresh --h-scale 0.04 --landmarks-stale data/processed/da_nang_tfree_landmarks.csv --landmarks-fresh data/processed/da_nang_tinc_landmarks.csv

# 3. ha_noi_tpeak
benchmark\build\routepick_bench_v2.exe bench --graph data/processed --city ha_noi_tpeak --queries data/processed/ha_noi_queries_3k.csv --out data/benchmarks/ha_noi_tpeak_dev_runs.csv --repeat 11 --algos dijkstra,astar,bidir,alt_stale,alt_fresh --h-scale 0.047059 --landmarks-stale data/processed/ha_noi_tfree_landmarks.csv --landmarks-fresh data/processed/ha_noi_tpeak_landmarks.csv

# 4. ha_noi_tinc
benchmark\build\routepick_bench_v2.exe bench --graph data/processed --city ha_noi_tinc --queries data/processed/ha_noi_queries_3k.csv --out data/benchmarks/ha_noi_tinc_dev_runs.csv --repeat 11 --algos dijkstra,astar,bidir,alt_stale,alt_fresh --h-scale 0.04 --landmarks-stale data/processed/ha_noi_tfree_landmarks.csv --landmarks-fresh data/processed/ha_noi_tinc_landmarks.csv

# 5. ha_noi_big_tpeak
benchmark\build\routepick_bench_v2.exe bench --graph data/processed --city ha_noi_big_tpeak --queries data/processed/ha_noi_big_queries_3k.csv --out data/benchmarks/ha_noi_big_tpeak_dev_runs.csv --repeat 11 --algos dijkstra,astar,bidir,alt_stale,alt_fresh --h-scale 0.047059 --landmarks-stale data/processed/ha_noi_big_tfree_landmarks.csv --landmarks-fresh data/processed/ha_noi_big_tpeak_landmarks.csv

# 6. ha_noi_big_tinc
benchmark\build\routepick_bench_v2.exe bench --graph data/processed --city ha_noi_big_tinc --queries data/processed/ha_noi_big_queries_3k.csv --out data/benchmarks/ha_noi_big_tinc_dev_runs.csv --repeat 11 --algos dijkstra,astar,bidir,alt_stale,alt_fresh --h-scale 0.04 --landmarks-stale data/processed/ha_noi_big_tfree_landmarks.csv --landmarks-fresh data/processed/ha_noi_big_tinc_landmarks.csv
```

#### B. Tham số `extra` tương ứng trong job JSON của `scripts\run_bench_batch.ps1 -Exe benchmark\build\routepick_bench_v2.exe`

- Với `<mode> = tpeak`:
  `"algos": "dijkstra,astar,bidir,alt_stale,alt_fresh"`,
  `"extra": ["--h-scale", "0.047059", "--landmarks-stale", "data/processed/<g>_tfree_landmarks.csv", "--landmarks-fresh", "data/processed/<g>_tpeak_landmarks.csv"]`
- Với `<mode> = tinc`:
  `"algos": "dijkstra,astar,bidir,alt_stale,alt_fresh"`,
  `"extra": ["--h-scale", "0.04", "--landmarks-stale", "data/processed/<g>_tfree_landmarks.csv", "--landmarks-fresh", "data/processed/<g>_tinc_landmarks.csv"]`

#### C. Trích đặc trưng 5 thuật toán ở S06 Mục 3 (ngữ cảnh `<g>_tfree` dùng sẵn landmark `stale`)

```powershell
python pipeline/extract_features.py --graph-dir data/processed --city <g>_tfree --queries <path(g,"dev_q")> --runs data/benchmarks/<g>_<mode>_dev_runs.csv --algos dijkstra,astar,bidir,alt_stale,alt_fresh --out data/processed/<g>_<mode>_dev_features.csv
```

## 3. File đã tạo / sửa

- `benchmark/src/main.cpp` — mở rộng `parse_algos`, `cmd_bench`, `cmd_verify` hỗ trợ `--landmarks-stale` (`alt_stale`) và `--landmarks-fresh` (`alt_fresh`) song song với `--landmarks` (`alt`); tăng độ chính xác xuất CSV ở `cmd_landmarks` lên `%.9f` để tránh sai số làm tròn vượt ngưỡng `1e-6` trên trọng số thời gian (giây); không sửa `graph.*` hay `algorithms.*`.
- `benchmark/build/routepick_bench_v2.exe` — binary v2 đã biên dịch qua `scripts\build_bench.ps1 -Out benchmark/build/routepick_bench_v2.exe` (git-ignored).
- `pipeline/perturb_weights.py` — sinh đồ thị sự cố `<g>_tinc` từ `<g>_tfree` bằng cách nhân 3 trọng số cho các cạnh có trung điểm nằm trong 5 vùng tròn bán kính 1.500 m quanh 5 đỉnh ngẫu nhiên (`seed = 11`), xuất `<g>_tinc_{nodes.csv,edges.csv,graph.json,zones.json}` và kiểm tra `w_tinc >= w_tfree`.
- `pipeline/extract_features.py` — bổ sung `--algos` (mặc định `dijkstra,astar,bidir` không đổi hành vi và trùng byte 100% trên `da_nang`), dùng `.str.removeprefix("t_")` thay cho `.str.replace("t_", "")` để không làm hỏng tên nhãn `alt_stale` / `alt_fresh`.
- `scripts/time_weights_experiment.ps1` — script tái lập idempotent cho toàn bộ mục 2–4, tự bọc khoá `heavy`, hỗ trợ `-Force`.
- `docs/results/landmark_recompute_time.json` — thời gian tính landmark `stale`/`fresh` kèm cấu hình thí nghiệm, kết quả kiểm tra đơn điệu, đối chiếu bộ `*_time` cũ và kết quả `verify` 6 tổ hợp.
- `docs/results/time_weights_setup.md` — bảng tổng hợp 6 tổ hợp, kiểm tra khớp đỉnh/cạnh/đơn điệu và đối chiếu bộ dữ liệu thời gian cũ.
- `data/processed/<g>_{tfree,tpeak,tinc}_{nodes.csv,edges.csv,graph.json,hscale.txt,landmarks.csv}` và `data/processed/<g>_tinc_zones.json` cho `g ∈ {da_nang, ha_noi, ha_noi_big}` (git-ignored).
- `docs/sessions/S05_alt_code.md` — đánh dấu hoàn thành các hạng mục.
- `docs/sessions/reports/S05_REPORT.md` — báo cáo hoàn thành session S05.

## 4. Tiêu chí hoàn thành

- [x] `routepick_bench.exe` (v1) không đổi (`SHA256 = F412E2A244498170D9AF41315EBFAADB23359C023B7CA81A6097763C1146E936` trước và sau khi build v2).
- [x] `routepick_bench_v2.exe` có `alt_stale`, `alt_fresh`; `verify` **0 sai lệch ở cả 6 tổ hợp** (`checked=1000 mismatches=0 unreachable=0` trên 1.000 truy vấn đầu của `dev_q` với cả 5 thuật toán).
- [x] Id đỉnh và tập cạnh khớp 100% (`0` cạnh lệch trên cả 3 đồ thị); đơn điệu trọng số được kiểm tra (`min(w_tpeak/w_tfree) = 1.176471 >= 1`, `min(w_tinc/w_tfree) = 1.000000 >= 1`); hai file cũ `da_nang_time_edges.csv` và `ha_noi_time_edges.csv` được giữ nguyên và trùng byte 100% với bộ `*_tpeak_edges.csv` mới.
- [x] Có đủ landmark `stale` (3 file `*_tfree_landmarks.csv`) và `fresh` (6 file `*_{tpeak,tinc}_landmarks.csv`) với `k = 16`, cùng thời gian tính lại lưu trong `docs/results/landmark_recompute_time.json`.
- [x] `S05_REPORT.md` nêu đầy đủ cú pháp gọi `bench` v2 với `--landmarks-stale/--landmarks-fresh/--h-scale` và lệnh `extract_features.py --algos` cho từng chế độ để S06 dùng thẳng.

## 5. Lệch so với kế hoạch / quyết định đã tự đưa ra

- Trong `cmd_landmarks` của `benchmark/src/main.cpp` (chỉ áp dụng cho `routepick_bench_v2.exe`), định dạng số thực khi ghi CSV landmark được nâng từ `%.3f` lên `%.9f`. Lý do: trọng số thời gian tính bằng giây có phần thập phân vô hạn tuần hoàn (ví dụ chia cho `21.25` hoặc `8.333...` m/s); làm tròn `%.3f` gây sai số tới `±5e-4` s mỗi đầu mút, có thể làm hiệu `d(L,t) - d(L,v)` vượt quá đường đi ngắn nhất thật tới `1e-3` s (lớn hơn dung sai `1e-6` của `verify`). Định dạng `%.9f` giữ nguyên định dạng cột CSV (tương thích hoàn toàn với `load_landmarks` và `pandas.read_csv`) đồng thời triệt tiêu sai số làm tròn xuống dưới `1e-9` s.
- Trong `pipeline/extract_features.py`, đổi `.str.replace("t_", "", regex=False)` sang `.str.removeprefix("t_")` khi suy ra cột `label` từ `t_<algo>`. Lý do: chuỗi `"t_alt_stale"` chứa hai cụm `"t_"` (ở tiền tố `"t_"` và cuối `"alt_"`), nếu giữ `.replace("t_", "")` sẽ tạo nhãn sai `"alstale"` thay vì `"alt_stale"`. Trên 3 thuật toán mặc định, kết quả vẫn trùng byte 100%.

## 6. Vấn đề cho phiên điều phối

- Không có. S06 có thể bắt đầu ngay khi S01 hoàn tất.

## 7. Việc người dùng cần làm (nếu có)

- Không có.

## 8. Nhật ký

| Ngày giờ | Việc |
|---|---|
| 2026-12-15 21:01 | Đọc `_COMMON.md`, `S05_alt_code.md`, `S06_do_alt_dev.md`, kiểm tra mã nguồn C++/Python và ghi SHA256 ban đầu của `routepick_bench.exe`. |
| 2026-12-15 21:06 | Mở rộng `benchmark/src/main.cpp` thêm `--landmarks-stale`, `--landmarks-fresh`, `alt_stale`, `alt_fresh`; viết `pipeline/perturb_weights.py`; thêm `--algos` vào `pipeline/extract_features.py`; viết `scripts/time_weights_experiment.ps1`. |
| 2026-12-15 21:10 | Chạy `scripts/time_weights_experiment.ps1` (chờ khoá `bench` của S01 nhả ra, nhận `heavy-start S05`, build `routepick_bench_v2.exe`, dựng 9 đồ thị thời gian, kiểm tra khớp đỉnh/cạnh/đơn điệu, tính 9 bảng landmark `k=16`, chạy `verify` đạt `mismatches=0` cho cả 6 tổ hợp). |
| 2026-12-15 21:22 | Xuất `docs/results/landmark_recompute_time.json` và `docs/results/time_weights_setup.md` chuẩn UTF-8. |
| 2026-12-15 21:31 | Đối chiếu `verify` v1 vs v2 trên 500 truy vấn `ha_noi` (khớp hoàn toàn), kiểm tra trùng byte 100% `extract_features.py` mặc định trên `da_nang`, smoke-test `extract_features.py` 5 thuật toán, chạy `python -m pytest -q` (`11 passed`), kiểm tra chạy lặp idempotent `scripts/time_weights_experiment.ps1` và xác nhận SHA256 `routepick_bench.exe` không đổi. |
| 2026-12-15 21:33 | Cập nhật `S05_alt_code.md`, tạo `S05_REPORT.md` và commit các đường dẫn sở hữu. |
