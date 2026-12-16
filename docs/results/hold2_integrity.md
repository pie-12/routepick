# Kiểm tra toàn vẹn tập hold2 và hold2u (S09)

Tài liệu này tổng hợp kết quả kiểm tra toàn vẹn dữ liệu `hold2` (2.000 truy vấn phân tầng, seed 3031) và `hold2u` (1.000 truy vấn uniform, seed 3032) trên **7 đồ thị hoạt động** trong `ml.graphs.ALL` đã đóng băng tại `ml/freeze_v2.json` (tag `freeze-v2`; `can_tho` và `nha_trang` đã bị loại từ S02 do dưới 25.000 đỉnh). **Không có bất kỳ đánh giá mô hình nào được thực hiện trên `hold2` trong phiên này.**

## 1. Trùng lặp và cơ cấu truy vấn

Nguồn: `docs/results/hold2_integrity.json` (sinh bởi `scripts/s09_hold2_tools.py integrity`).

- Trong lần sinh đầu tiên, phát hiện **1 cặp trùng** (không phân biệt thứ tự) giữa `hue_hold2_queries.csv` (`query_id=324`, `source=1194, target=18867, bucket=near`) và `hue_dev_queries.csv`. Đã loại cặp này khỏi `hue_hold2_queries.csv` và sinh bù bằng cặp `near` hợp lệ đầu tiên không trùng từ seed phụ `3034` (`source=19201, target=19159, euclidean_m=1022.2`).
- Sau hiệu chỉnh: **0 cặp trùng** nội bộ, **0 cặp tự lặp** (`source == target`), và **0 cặp trùng** (không phân biệt thứ tự) giữa `hold2`, `hold2u`, `dev`, `hold1` trên toàn bộ 7 đồ thị.

| Đồ thị | `hold2` (near / mid / far) | `hold2` TB (km) | `hold2u` (near / mid / far) | `hold2u` TB (km) | Trùng (dev / hold1 / chéo) |
|---|---:|---:|---:|---:|---:|
| `da_nang` | 600 / 800 / 600 | 7,329 | 42 / 525 / 433 | 9,836 | 0 |
| `ha_noi` | 600 / 800 / 600 | 8,260 | 25 / 302 / 673 | 13,843 | 0 |
| `ha_noi_big` | 600 / 800 / 600 | 10,245 | 6 / 151 / 843 | 20,755 | 0 |
| `vn_north` | 196 / 824 / 980 | 22,755 | 3 / 57 / 940 | 39,099 | 0 |
| `hai_phong` | 600 / 800 / 600 | 8,786 | 18 / 265 / 717 | 15,803 | 0 |
| `hue` | 600 / 800 / 600 | 8,903 | 24 / 279 / 697 | 16,068 | 0 |
| `ho_chi_minh` | 600 / 800 / 600 | 8,326 | 19 / 302 / 679 | 13,902 | 0 |

## 2. Kiểm tra đúng đắn (`verify`)

Chạy `benchmark/build/routepick_bench_v2.exe verify` (bọc `heavy`):
- 7 đồ thị × `{hold2, hold2u}` (3 thuật toán `dijkstra,astar,bidir`, tổng 21.000 truy vấn): **`mismatches=0`, `unreachable=0`** trên tất cả 14 tập.
- 3 đồ thị ALT (`da_nang`, `ha_noi`, `ha_noi_big`) × 2 chế độ (`tpeak`, `tinc`) trên `hold2` (5 thuật toán `dijkstra,astar,bidir,alt_stale,alt_fresh`, tổng 12.000 lượt kiểm tra): **`mismatches=0`, `unreachable=0`** trên cả 6 tổ hợp.
- Log: `data/benchmarks/_logs/S09_verify.out`, `data/benchmarks/_logs/S09_verify2.out`.

## 3. Canary từng cửa sổ đo hợp lệ (`valid: true`)

Theo khuyến nghị `CẦN ĐO XEN KẼ` của `docs/results/session_drift.md`, mỗi đồ thị đều có job đo lại 500 truy vấn `dev` (`query_id % 6 == 0`) trong cùng cửa sổ với `hold2` (`data/benchmarks/_drift/<g>_dev500_in_hold2_window.csv`). Tất cả các cửa sổ dùng để lấy dữ liệu cuối đều đạt lệch canary nội phiên (`end vs start`) $\le 10\%$ (`valid: true` trong `data/benchmarks/_manifest.jsonl`):

| Tên phiên | Window ID | Số job | Thời lượng | Canary end vs start (`dijkstra / astar / bidir`) |
|---|---|---:|---:|---|
| `S09_da_nang` | `S09_da_nang_20261216_184627` | 5 | 397,5s | `+1,03% / +0,08% / +3,95%` |
| `S09_hai_phong_r3` | `S09_hai_phong_r3_20261216_190055` | 3 | 123,3s | `+7,24% / +4,87% / +6,98%` |
| `S09_hue_r3` | `S09_hue_r3_20261216_191027` | 3 | 135,1s | `-6,06% / +0,35% / -0,40%` |
| `S09_ha_noi` | `S09_ha_noi_20261216_191348` | 5 | 671,9s | `-3,09% / +3,68% / +0,59%` |
| `S09_ho_chi_minh_r2` | `S09_ho_chi_minh_r2_20261216_193429` | 3 | 440,8s | `-2,59% / -8,66% / -3,00%` |
| `S09_ha_noi_big_main_r3` | `S09_ha_noi_big_main_r3_20261216_211736` | 2 | 257,0s | `+6,75% / +7,39% / +6,65%` |
| `S09_ha_noi_big_u_r3` | `S09_ha_noi_big_u_r3_20261216_213528` | 1 | 294,5s | `+7,63% / -0,04% / +5,46%` |
| `S09_ha_noi_big_tpeak` | `S09_ha_noi_big_tpeak_20261216_231418` | 1 | 299,3s | `-3,42% / -0,86% / +0,80%` |
| `S09_ha_noi_big_tinc` | `S09_ha_noi_big_tinc_20261216_232038` | 1 | 237,5s | `+2,93% / +1,46% / +0,99%` |
| `S09_vn_north_main` | `S09_vn_north_main_20261216_232557` | 2 | 775,2s | `+4,12% / +2,98% / +1,05%` |
| `S09_vn_north_u` | `S09_vn_north_u_20261216_234011` | 1 | 549,0s | `+1,21% / +8,28% / +1,11%` |

## 4. Số dòng file benchmark và file đặc trưng

- **Benchmark CSV (27/27 file `valid: true`, kiểm tra khớp đúng số dòng):**
  - 7 file `data/benchmarks/<g>_hold2_runs.csv`: mỗi file **66.000** dòng dữ liệu (`2000 × 3 × 11`).
  - 7 file `data/benchmarks/<g>_hold2u_runs.csv`: mỗi file **33.000** dòng dữ liệu (`1000 × 3 × 11`).
  - 7 file `data/benchmarks/_drift/<g>_dev500_in_hold2_window.csv`: mỗi file **16.500** dòng dữ liệu (`500 × 3 × 11`).
  - 6 file ALT `data/benchmarks/<g>_<mode>_hold2_runs.csv` (`da_nang`, `ha_noi`, `ha_noi_big` × `tpeak`, `tinc`): mỗi file **110.000** dòng dữ liệu (`2000 × 5 × 11`).
- **Feature CSV v1 (20/20 file):**
  - 7 file `data/processed/<g>_hold2_features.csv`: **2.000 × 54** cột.
  - 7 file `data/processed/<g>_hold2u_features.csv`: **1.000 × 54** cột.
  - 6 file `data/processed/<g>_<mode>_hold2_features.csv`: **2.000 × 58** cột.
  - Ghi chú toàn vẹn cột: cột `euclid_over_lb` có 1 giá trị `NaN` ở `ha_noi_big_hold2_features.csv` và 2 giá trị `NaN` ở `ha_noi_big_tpeak_hold2_features.csv` / `ha_noi_big_tinc_hold2_features.csv` (trường hợp biên cận dưới landmark bằng 0); mọi cột khác không có `NaN`.
