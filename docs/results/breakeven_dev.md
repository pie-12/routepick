# Dự báo hoà vốn từ mẫu thử pilot trên tập dev (S07 — Phần B)

- **Cấu hình mô hình thật (trong-đồ-thị 5-fold OOF):** `V2 + mlp`, `cost_sensitive = False`, cổng `G2`.
- **Tập điểm chính `P` (Portfolio 3 thuật toán `dijkstra, astar, bidir`):** **13 điểm** = 7 điểm chiều dài (`ml.graphs.ALL`; 2 đồ thị `can_tho`, `nha_trang` đã loại ở S02) + 6 điểm trọng số thời gian động (`da_nang, ha_noi, ha_noi_big × tpeak, tinc`).
- **Giao thức lấy mẫu pilot:** `N ∈ {50, 100, 300, 1000}`, mỗi điểm lặp `50` lần không hoàn lại từ 3.000 truy vấn `dev` (`seed = 202607`). Hồi quy `φ̂ = a + b·log T̄` của `P1` và hằng trung bình của đối chứng đều loại bỏ toàn bộ điểm cùng đồ thị (leave-one-graph-group-out).
- **Commit:** `9ed3b72fd52e1df91d6fd78becc72236eb6392bb` · Thời gian sinh: `2026-12-16T12:00:20+0700`.

## 1. Tổng hợp MAE và độ chính xác quyết định (`net > 1`) theo `N` (13 điểm chính)

| `N` | MAE `P1` | MAE `P2` | MAE `Đối chứng net=1` | MAE `Đối chứng TB khác` | Acc quyết định `P1` | Acc quyết định `P2` | Acc `Đối chứng net=1` | Acc `Đối chứng TB khác` |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 50 | **0.0215** | 0.1398 | 0.0224 | 0.0293 | **98.8%** (13/13) | 90.9% (12/13) | 76.9% (10/13) | 23.1% (3/13) |
| 100 | **0.0207** | 0.1381 | 0.0224 | 0.0293 | **99.2%** (13/13) | 90.5% (12/13) | 76.9% (10/13) | 23.1% (3/13) |
| 300 | **0.0208** | 0.1348 | 0.0224 | 0.0293 | **100.0%** (13/13) | 96.3% (13/13) | 76.9% (10/13) | 23.1% (3/13) |
| 1000 | **0.0204** | 0.1336 | 0.0224 | 0.0293 | **100.0%** (13/13) | 98.6% (13/13) | 76.9% (10/13) | 23.1% (3/13) |

### Tách riêng 7 điểm chiều dài và 6 điểm chế độ thời gian tại `N = 300`

| Tập con | Số điểm | MAE `P1` | MAE `P2` | MAE `net=1` | MAE `TB khác` | Acc `P1` | Acc `P2` | Acc `net=1` | Acc `TB khác` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 7 điểm chiều dài (`length`) | 7 | 0.0285 | 0.0145 | 0.0339 | 0.0388 | 100.0% | 95.7% | 57.1% | 42.9% |
| 6 điểm thời gian động (`tpeak`/`tinc`, P3) | 6 | 0.0118 | 0.2751 | 0.0089 | 0.0183 | 100.0% | 97.0% | 100.0% | 0.0% |

> **Ghi chú miền đặc trưng của `P2` trên 6 điểm chế độ thời gian:** Bảng đặc trưng S06 của 6 điểm `tpeak`/`tinc` được trích xuất trong ngữ cảnh `tfree` (landmark tính bằng *giây* hành trình tự do, nên `lb_over_euclid ≈ 0,06–0,10 s/m`), trong khi mô hình gộp LOGO của `P2` huấn luyện trên các đồ thị chiều dài (`lb_over_euclid ≈ 1,16–1,24 m/m`). Do lệch đơn vị vật lý giữa giây và mét (cùng với việc `P2` ước lượng hiệu năng của *mô hình gộp* thay vì *mô hình trong-đồ-thị*), `P2` chỉ đóng vai trò mốc tham chiếu zero-shot trên 6 điểm thời gian.

## 2. Thông số thật và sai số dự báo từng điểm tại `N = 300` (50 lần lặp)

| Điểm `(đồ thị × chế độ)` | `B_dev` | `T̄` (ms) | `h` | `φ` (có cổng) | `ρ` | `net_thật` | `net_gộp` | Trung vị `|e|` `P1` | Xác suất đúng `P1` | Trung vị `|e|` `P2` | Xác suất đúng `P2` |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `da_nang` | `bidir` | 0.688 | 0.0866 | +0.014 | 0.0070 | **0.9942** | 0.9857 | 0.0199 | 100% | 0.0097 | 100% |
| `ha_noi` | `bidir` | 1.106 | 0.0972 | +0.124 | 0.0124 | **0.9997** | 0.9880 | 0.0051 | 100% | 0.0121 | 100% |
| `ha_noi_big` | `astar` | 2.670 | 0.1620 | +0.723 | 0.0080 | **1.1226** | 1.1344 | 0.0870 | 100% | 0.0228 | 100% |
| `vn_north` | `astar` | 9.985 | 0.0986 | +0.491 | 0.0040 | **1.0465** | 1.0351 | 0.0396 | 100% | 0.0222 | 94% |
| `hai_phong` | `bidir` | 0.531 | 0.0688 | -0.002 | 0.0118 | **0.9882** | 0.9873 | 0.0257 | 100% | 0.0011 | 100% |
| `hue` | `bidir` | 0.600 | 0.1161 | -0.031 | 0.0135 | **0.9833** | 0.9867 | 0.0163 | 100% | 0.0033 | 100% |
| `ho_chi_minh` | `bidir` | 2.102 | 0.1783 | +0.245 | 0.0109 | **1.0338** | 1.0139 | 0.0042 | 100% | 0.0205 | 76% |
| `da_nang_tpeak` | `bidir` | 0.809 | 0.0379 | +0.000 | 0.0043 | **0.9958** | 0.9921 | 0.0167 | 100% | 0.0048 | 88% |
| `da_nang_tinc` | `bidir` | 0.581 | 0.0338 | +0.000 | 0.0059 | **0.9941** | 0.9909 | 0.0259 | 100% | 0.0047 | 94% |
| `ha_noi_tpeak` | `bidir` | 0.730 | 0.0159 | +0.000 | 0.0107 | **0.9894** | 0.6350 | 0.0135 | 100% | 0.3450 | 100% |
| `ha_noi_tinc` | `bidir` | 0.838 | 0.0187 | +0.000 | 0.0093 | **0.9908** | 0.7004 | 0.0111 | 100% | 0.2871 | 100% |
| `ha_noi_big_tpeak` | `bidir` | 1.325 | 0.0203 | +0.000 | 0.0128 | **0.9874** | 0.4396 | 0.0014 | 100% | 0.5455 | 100% |
| `ha_noi_big_tinc` | `bidir` | 1.523 | 0.0161 | +0.000 | 0.0111 | **0.9890** | 0.5304 | 0.0013 | 100% | 0.4571 | 100% |

## 3. Phân tích phụ: 6 điểm ALT Portfolio 5 thuật toán (`N = 300`, chỉ `P1` và đối chứng)

- Trên 6 điểm Portfolio 5 (`alt_fresh` làm `B_dev` ở cả 6/6 điểm, mọi `net_thật < 1` trong khoảng `0,916–0,973`): ở `N = 300`, `P1` (dùng hồi quy `φ̂` nội bộ giữa các đồ thị P5) đạt `MAE = 0.0248`, độ chính xác quyết định `100.0%` (so với `Đối chứng net=1`: `MAE = 0.0246`, `Acc = 100.0%`; `Đối chứng TB khác`: `MAE = 0.0143`, `Acc = 100.0%`).

## 4. Nhận định giá trị dự báo, điểm sai số lớn nhất và khuyến nghị kích thước `N`

1. **So sánh với hai đối chứng ngây thơ (ở `N = 300`):**
   - `P1` đạt `MAE = 0.0208` và độ chính xác quyết định `100.0%` (so với `Đối chứng net=1`: `MAE = 0.0224`, `Acc = 76.9%`; `Đối chứng TB khác`: `MAE = 0.0293`, `Acc = 23.1%`) → **THẮNG cả hai đối chứng**.
   - `P2` đạt `MAE = 0.1348` và độ chính xác quyết định `96.3%` → **KHÔNG thắng đồng thời cả hai đối chứng** (do độ chệch giữa mô hình gộp zero-shot và mô hình trong-đồ-thị, cộng lệch miền đơn vị giây/mét trên 6 điểm thời gian).
2. **Điểm dự báo sai nhiều nhất (tại `N = 300`):**
   - Với `P1`: `ha_noi_big` (`net_thật = 1.1226`, trung bình `net_hat = 1.0359`, `MAE = 0.0867`). Nguyên nhân chính là `φ` thực tế của điểm này lệch khỏi đường hồi quy tuyến tính `a + b·log T̄`.
   - Với `P2`: `ha_noi_big_tpeak` (`net_thật = 0.9874`, trung bình `net_hat = 0.4393`, `MAE = 0.5480`).
3. **Ngưỡng sai số đủ dùng và kích thước pilot `N` tối thiểu hợp lý:**
   - Trong bài toán chọn thuật toán của RoutePick, các đồ thị có lợi ích thực chất (`ha_noi_big`, `vn_north`, `ho_chi_minh`) đạt `net ≈ 1,03–1,10`, trong khi nhóm âm rõ rệt nằm ở `0,96–0,99` và vùng giáp ranh hoà vốn (`ha_noi` ~ `1,01`) chỉ cách mốc `1,00` khoảng `±0,01`. Do đó, **sai số dự báo `MAE ≤ ±0,02 net`** là ngưỡng thực dụng đủ dùng để phân tách nhóm đáng triển khai (`net ≥ 1,03`) khỏi nhóm lỗ chi phí quyết định (`net ≤ 0,98`), với nhận thức rõ rằng các điểm nằm sát `[0,99; 1,01]` luôn có bất định quyết định.
   - **`N = 300` truy vấn** là kích thước pilot tối thiểu hợp lý: phương sai lấy mẫu của `h_pilot` và `T̄_pilot` giảm mạnh so với `N = 50–100`, chi phí đo benchmark chỉ bằng 10% tập `dev` (300 so với 3.000 truy vấn, mất vài giây C++), trong khi tăng lên `N = 1000` chỉ cải thiện biên rất nhỏ vì phần sai số còn lại bị chi phối bởi sai số cấu trúc của `φ̂` chứ không phải cỡ mẫu pilot.
