# Tổng hợp các đồ thị mới (S02)

Tài liệu tổng hợp kết quả dựng đồ thị đường bộ từ `data/raw/vietnam-latest.osm.pbf`, sinh landmark ($k=16$), sinh tập truy vấn `dev` (3.000 truy vấn, seed 42) và kiểm tra tính đúng đắn bằng `benchmark/build/routepick_bench.exe verify --limit 1000`.

## 1. Các đồ thị mới (3 đạt chuẩn trong `ml.graphs.NEW`, 2 bị loại)

| Đồ thị | Trạng thái | Bbox cuối (`lon_min,lat_min,lon_max,lat_max`) | Đỉnh | Cạnh có hướng | Bậc ra TB | Giữ lại sau SCC | Cơ cấu `dev_q` (near/mid/far) | Độ dài TB / p50 (km) | `verify` (1000) | Thời gian dựng PBF (s) |
|---|---|---|---:|---:|---:|---:|---|---:|---|---|
| `hai_phong` | Đạt (`NEW`) | `106.50, 20.72, 106.85, 20.98` | 30.513 | 70.777 | 2,320 | 100,0% (30.513 / 30.513) | 900 / 1200 / 900 (30%/40%/30%) | 8,81 / 6,61 | `mismatches=0` | 23,0 |
| `hue` | Đạt (`NEW`, mở rộng 1 lần) | `107.35, 16.23, 107.80, 16.63` | 26.075 | 65.495 | 2,512 | 100,0% (26.075 / 26.075) | 900 / 1200 / 900 (30%/40%/30%) | 9,35 / 6,63 | `mismatches=0` | 18,7 |
| `ho_chi_minh` | Đạt (`NEW`) | `106.60, 10.68, 106.90, 10.92` | 82.451 | 189.995 | 2,304 | 100,0% (82.451 / 82.451) | 900 / 1200 / 900 (30%/40%/30%) | 8,28 / 6,91 | `mismatches=0` | 26,3 |
| `can_tho` | Loại khỏi `NEW` (< 25k) | `105.55, 9.85, 106.00, 10.25` | 17.204 | 42.870 | 2,492 | 100,0% (17.204 / 17.204) | 900 / 1200 / 900 (30%/40%/30%) | 10,29 / 6,53 | `mismatches=0` | 22,8 |
| `nha_trang` | Loại khỏi `NEW` (< 25k) | `109.00, 12.05, 109.40, 12.50` | 18.505 | 44.103 | 2,383 | 100,0% (18.505 / 18.505) | 900 / 1200 / 900 (30%/40%/30%) | 9,04 / 6,16 | `mismatches=0` | 17,3 |

Ghi chú điều chỉnh bbox và loại khỏi `NEW`:
- `hue`: bbox ban đầu `(107.40, 16.28, 107.75, 16.58)` cho 21.871 đỉnh (< 25.000). Sau 1 lần mở rộng +0,05° mỗi phía thành `(107.35, 16.23, 107.80, 16.63)`, đồ thị đạt 26.075 đỉnh và được giữ trong `NEW`.
- `can_tho`: bbox ban đầu `(105.60, 9.90, 105.95, 10.20)` cho 12.713 đỉnh; sau 1 lần mở rộng +0,05° mỗi phía đạt 17.204 đỉnh (vẫn < 25.000). Theo quy tắc tối đa 1 lần chỉnh bbox, đã đánh dấu `"excluded": True` để loại khỏi `ml.graphs.NEW`.
- `nha_trang`: bbox ban đầu `(109.05, 12.10, 109.35, 12.45)` cho 14.343 đỉnh; sau 1 lần mở rộng +0,05° mỗi phía đạt 18.505 đỉnh (vẫn < 25.000). Đã đánh dấu `"excluded": True` để loại khỏi `ml.graphs.NEW`.
- Còn 3 đồ thị mới đạt chuẩn (`hai_phong`, `hue`, `ho_chi_minh`), đáp ứng ngưỡng tối thiểu 3 đồ thị mới.

## 2. Đối chiếu 4 đồ thị cũ (từ `data/processed/*_graph.json`)

| Đồ thị | Bbox (`lon_min,lat_min,lon_max,lat_max`) | Đỉnh | Cạnh có hướng | Bậc ra TB | Cơ cấu `dev_q` (near/mid/far) | Độ dài TB / p50 (km) |
|---|---|---:|---:|---:|---|---:|
| `da_nang` | `107.90, 15.95, 108.35, 16.15` | 24.576 | 64.210 | 2,613 | 900 / 1200 / 900 (30%/40%/30%) | 7,32 / 6,44 |
| `ha_noi` | `105.70, 20.90, 105.95, 21.15` | 50.909 | 124.787 | 2,451 | 900 / 1200 / 900 (30%/40%/30%) | 8,14 / 6,83 |
| `ha_noi_big` | `105.62, 20.82, 106.02, 21.22` | 116.073 | 288.443 | 2,485 | 900 / 1200 / 900 (30%/40%/30%) | 10,13 / 7,02 |
| `vn_north` | `105.40, 20.50, 106.20, 21.30` | 297.114 | 733.879 | 2,470 | 297 / 1222 / 1481 (9,9%/40,7%/49,4%) | 23,62 / 9,94 |

## 3. Kiểm tra registry (`python -m ml.graphs`)

```text
da_nang      11/17  nodes edges graph_json landmarks graphfeat dev_q dev_runs dev_feat hold1_q hold1_runs hold1_feat
ha_noi       11/17  nodes edges graph_json landmarks graphfeat dev_q dev_runs dev_feat hold1_q hold1_runs hold1_feat
ha_noi_big   11/17  nodes edges graph_json landmarks graphfeat dev_q dev_runs dev_feat hold1_q hold1_runs hold1_feat
vn_north     11/17  nodes edges graph_json landmarks graphfeat dev_q dev_runs dev_feat hold1_q hold1_runs hold1_feat
hai_phong     5/17  nodes edges graph_json landmarks dev_q
hue           5/17  nodes edges graph_json landmarks dev_q
ho_chi_minh   5/17  nodes edges graph_json landmarks dev_q
```
