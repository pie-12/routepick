# Đánh giá cổng chi phí học được trên tập dev (S07 — Phần A)

- **Biến thể & mô hình phân loại (LOGO từ S04b):** `V2 + mlp`, `cost_sensitive = False`.
- **Đồ thị hoạt động (`ml.graphs.ALL`):** `da_nang, ha_noi, ha_noi_big, vn_north, hai_phong, hue, ho_chi_minh` (7 đồ thị, tổng 21,000 truy vấn `dev`; `can_tho` và `nha_trang` đã loại ở S02 do < 25.000 đỉnh).
- **Đặc trưng cổng tuyến tính (7 cột):** `log_euclidean, lb_over_euclid, s_lm1_over_euclid, g_log_n, g_lbtight, g_oneway_share, g_mean_edge_len`.
- **Chi phí tính cổng thuần NumPy (10.000 lần lặp, 1 dòng, trong khoá đo):** `G2 = 2.953 µs` (≤ 5 µs: ĐẠT), `G3 = 2.288 µs` (≤ 5 µs: ĐẠT).
- **Commit:** `9ed3b72fd52e1df91d6fd78becc72236eb6392bb` · Thời gian sinh: `2026-12-16T11:59:33+0700`.

## 1. Tổng hợp so sánh các cổng với `G1` (10 km)

| Cổng | Chi phí cổng (µs) | Net gộp toàn bộ truy vấn | Mean Net (trung bình đồ thị) | Số đồ thị `net > 1` | Độ phủ TB (%) | `net_G - net_G1` (gộp truy vấn) | CI 95% (gộp truy vấn) | `net_G - net_G1` (TB đồ thị) | CI 95% (TB đồ thị) | Thoả quy tắc? |
|---|---:|---:|---:|---:|---:|---:|---|---:|---|---|
| `G0` (không cổng) | 0.000 | 1.0192 | 0.9674 | 3/7 | 100.0% | -0.0108 | [-0.0123; -0.0092] | -0.0313 | [-0.0331; -0.0294] | KHÔNG |
| `G1` (10 km — mốc) | 0.000 | 1.0300 | 0.9987 | 3/7 | 32.8% | — | — | — | — | Mốc |
| `G2-pooled` (zero-shot) | 2.953 | 1.0369 | 1.0158 | 3/7 | 26.2% | +0.0069 | [+0.0056; +0.0084] | +0.0172 | [+0.0151; +0.0193] | CÓ |
| `G2-own` (CV trên dev đích)* | 2.953 | 1.0382 | 1.0226 | 3/7 | 27.4% | +0.0082 | [+0.0067; +0.0099] | +0.0239 | [+0.0217; +0.0263] | CÓ (cần dev đích) |
| `G3` (dự đoán tiết kiệm) | 2.288 | 1.0257 | 0.9858 | 3/7 | 72.1% | -0.0044 | [-0.0059; -0.0028] | -0.0128 | [-0.0144; -0.0112] | KHÔNG |

> *Ghi chú:* `G2-own` ước lượng `(φ̂, h)` và `log(T_base)` bằng 5-fold CV ngay trên `dev` của đồ thị đích (tức đòi hỏi đã đo benchmark hàng nghìn truy vấn đích — không áp dụng được cho chuyển giao zero-shot `Z0` hoặc cấu hình cổng đóng băng chung), nên ứng viên thay thế trực tiếp `G1` trong LOGO zero-shot là `G2-pooled` và `G3`.

## 2. Kết quả chi tiết từng đồ thị (Net speedup & Độ phủ)

| Đồ thị | `B_dev` | `T̄_base` (ms) | Net `G0` (cov) | Net `G1` (cov) | Net `G2-pooled` (cov) | Net `G2-own` (cov) | Net `G3` (cov) |
|---|---|---:|---:|---:|---:|---:|---:|
| `da_nang` | `bidir` | 0.688 | 0.8893 (100.0%) | 0.9385 (30.0%) | 0.9833 (4.4%) | 0.9957 (0.0%) | 0.9187 (55.0%) |
| `ha_noi` | `bidir` | 1.106 | 0.9587 (100.0%) | 0.9866 (30.0%) | 0.9830 (32.2%) | 0.9973 (0.0%) | 0.9695 (67.3%) |
| `ha_noi_big` | `astar` | 2.670 | 1.1092 (100.0%) | 1.1110 (30.0%) | 1.1340 (30.1%) | 1.1261 (65.6%) | 1.1146 (92.0%) |
| `vn_north` | `astar` | 9.985 | 1.0339 (100.0%) | 1.0350 (49.4%) | 1.0360 (56.8%) | 1.0346 (82.6%) | 1.0337 (99.8%) |
| `hai_phong` | `bidir` | 0.531 | 0.8511 (100.0%) | 0.9323 (30.0%) | 0.9866 (7.2%) | 0.9945 (0.0%) | 0.9075 (46.1%) |
| `hue` | `bidir` | 0.600 | 0.9191 (100.0%) | 0.9754 (30.0%) | 0.9791 (19.4%) | 0.9951 (0.0%) | 0.9433 (67.3%) |
| `ho_chi_minh` | `bidir` | 2.102 | 1.0105 (100.0%) | 1.0118 (30.0%) | 1.0090 (33.2%) | 1.0148 (43.3%) | 1.0136 (77.3%) |

## 3. Phân tích ngưỡng hoà vốn `θ` so với mốc 10 km

| Đồ thị | `h` thật | `φ` LOGO | `φ` trong-đồ-thị | Trung vị `T_base` tại ~10 km (ms) | `θ*` thật (LOGO, ms) | `θ*` thật (trong-đồ-thị, ms) | `θ` `G2-pooled` (ms) | Km tương đương `θ` `G2-pooled` | Km tương đương `θ*` trong-đồ-thị | `R²` hồi quy `log T_base` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `da_nang` | 0.0866 | -0.582 | +0.069 | 0.998 | +∞ | 8.594 | 1.345 | 14.2 km | 58.0 km | 0.900 |
| `ha_noi` | 0.0972 | +0.032 | +0.307 | 1.068 | 16.585 | 1.709 | 1.563 | 13.3 km | 14.3 km | 0.826 |
| `ha_noi_big` | 0.1620 | +0.726 | +0.726 | 1.416 | 0.434 | 0.433 | 2.303 | 13.3 km | 3.5 km | 0.858 |
| `vn_north` | 0.0986 | +0.385 | +0.490 | 1.728 | 1.345 | 1.055 | 1.761 | 5.7 km | 3.4 km | 0.705 |
| `hai_phong` | 0.0688 | -1.147 | -0.022 | 0.503 | +∞ | +∞ | 1.253 | 22.4 km | — | 0.871 |
| `hue` | 0.1161 | -0.027 | +0.069 | 0.595 | +∞ | 6.325 | 1.404 | 23.1 km | 82.8 km | 0.828 |
| `ho_chi_minh` | 0.1783 | +0.195 | +0.322 | 2.110 | 1.470 | 0.888 | 1.780 | 9.1 km | 5.3 km | 0.905 |

### Giải thích tại sao cổng 10 km gần hoặc xa tối ưu

- Trên các đồ thị lớn (`ha_noi_big`, `vn_north`, `ho_chi_minh`), thời gian chạy trung vị ở mốc 10 km đạt khoảng 0,5–2,5 ms, cao hơn ngưỡng hoà vốn lý thuyết `θ* = c / (φ·h)` của mô hình có `φ > 0`, nên cả cổng 10 km lẫn cổng học được đều mở cho các truy vấn trung–xa mang lại phần lớn mức tiết kiệm thời gian tuyệt đối.
- Trên các đồ thị nhỏ (`da_nang`, `hai_phong`, `hue`), thời gian chạy cơ sở rất ngắn (`T̄_base ≈ 0,53–0,69 ms`) và bộ phân loại gộp LOGO có `φ ≤ 0` (hoặc rất nhỏ), khiến ngưỡng hoà vốn thực tế `θ* → +∞` (tức tối ưu là không gọi mô hình gộp). Trong bối cảnh zero-shot không biết trước `φ` của đồ thị đích, `G2-pooled` dùng trung bình `(φ̂, ĥ)` của các đồ thị nguồn dương nên đặt `θ` hữu hạn (~1–2 ms), còn cổng 10 km đóng tự nhiên ~55%–70% truy vấn ngắn vốn tốn < 0,5 ms, nhờ đó chặn được đa số chi phí quyết định lãng phí mà không tốn thêm chi phí tính cổng.
