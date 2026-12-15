# Thiết lập đồ thị trọng số thời gian và kiểm chứng ALT (S05)

- **Commit:** `14b2b50`
- **Binary kiểm chứng:** `benchmark/build/routepick_bench_v2.exe`
- **Số landmark (`k`):** 16 (hai chiều `out`/`in`, định dạng `%.9f`)
- **Cấu hình sự cố (`tinc`):** 5 vùng tròn bán kính 1.500 m quanh 5 đỉnh ngẫu nhiên (`seed=11`), nhân 3 trọng số `tfree` cho các cạnh có trung điểm nằm trong vùng.
- **Kiểm chứng (`verify`):** 1000 truy vấn đầu của tập `dev_q`, 5 thuật toán (`dijkstra, astar, bidir, alt_stale, alt_fresh`), dung sai `1e-6`.

## 1. Bảng 6 tổ hợp (đồ thị × chế độ)

| Đồ thị | Chế độ | Slug | Số đỉnh | Số cạnh có hướng | `v_max` (km/h) | `v_max` (m/s) | `h-scale` | Tính `stale` `tfree` (s) | Tính lại `fresh` (s) | Kết quả `verify` |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `da_nang` | `tpeak` | `da_nang_tpeak` | 24,576 | 64,210 | 76.5 | 21.25 | `0.047059` | 1.150 | 1.445 | `checked=1000 mismatches=0` |
| `da_nang` | `tinc` | `da_nang_tinc` | 24,576 | 64,210 | 90.0 | 25.00 | `0.04` | 1.150 | 1.684 | `checked=1000 mismatches=0` |
| `ha_noi` | `tpeak` | `ha_noi_tpeak` | 50,909 | 124,787 | 76.5 | 21.25 | `0.047059` | 2.398 | 2.430 | `checked=1000 mismatches=0` |
| `ha_noi` | `tinc` | `ha_noi_tinc` | 50,909 | 124,787 | 90.0 | 25.00 | `0.04` | 2.398 | 2.992 | `checked=1000 mismatches=0` |
| `ha_noi_big` | `tpeak` | `ha_noi_big_tpeak` | 116,073 | 288,443 | 76.5 | 21.25 | `0.047059` | 7.779 | 7.087 | `checked=1000 mismatches=0` |
| `ha_noi_big` | `tinc` | `ha_noi_big_tinc` | 116,073 | 288,443 | 90.0 | 25.00 | `0.04` | 7.779 | 6.988 | `checked=1000 mismatches=0` |

## 2. Kiểm tra khớp đỉnh, tập cạnh và tính đơn điệu trọng số

| Đồ thị | Khớp `nodes.csv` (`id, osm_id, lat, lon`) | Số cạnh lệch so với `length` | `min(w_tpeak / w_tfree)` | `max(w_tpeak / w_tfree)` | Cạnh bị ảnh hưởng bởi `tinc` | `min(w_tinc / w_tfree)` | `max(w_tinc / w_tfree)` |
|---|---|---:|---:|---:|---:|---:|---:|
| `da_nang` | Khớp 100% | 0 | 1.176471 | 2.500000 | 7,541 (11.74%) | 1.000000 | 3.000000 |
| `ha_noi` | Khớp 100% | 0 | 1.176471 | 2.500000 | 4,928 (3.95%) | 1.000000 | 3.000000 |
| `ha_noi_big` | Khớp 100% | 0 | 1.176471 | 2.500000 | 6,575 (2.28%) | 1.000000 | 3.000000 |

## 3. Đối chiếu bộ mới `<g>_tpeak_edges.csv` với bộ cũ `<g>_time_edges.csv`

| Đồ thị | File cũ | File mới | Khớp tập cạnh `(u,v)` | Trùng byte | Độ lệch trọng số tuyệt đối lớn nhất (s) |
|---|---|---|---|---|---:|
| `da_nang` | `data/processed/da_nang_time_edges.csv` | `data/processed/da_nang_tpeak_edges.csv` | Có | Có | 0.000e+00 |
| `ha_noi` | `data/processed/ha_noi_time_edges.csv` | `data/processed/ha_noi_tpeak_edges.csv` | Có | Có | 0.000e+00 |
