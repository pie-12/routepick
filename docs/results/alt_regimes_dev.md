# Phân tích ALT lỗi thời (stale vs fresh) trên tập dev — S06

- Commit: `a8aa2d7` · Seed: `42` · Bootstrap: `2000` lần (seed `7`) · Cổng: `10 km` · Chi phí quyết định: `0.051 ms`.
- Nguồn dữ liệu: `data/benchmarks/<g>_<mode>_dev_runs.csv`, `data/processed/<g>_<mode>_dev_features.csv`, `docs/results/landmark_recompute_time.json`.

## Trả lời bốn câu hỏi trọng tâm

1. **Khi landmark lỗi thời, ALT còn nhanh hơn A* bao nhiêu lần (tổng thời gian) ở từng tổ hợp?**  
   Dao động **1.49× – 6.14×** theo từng tổ hợp: `da_nang_tpeak`: **1.84×**; `da_nang_tinc`: **3.93×**; `ha_noi_tpeak`: **1.93×**; `ha_noi_tinc`: **6.14×**; `ha_noi_big_tpeak`: **1.49×**; `ha_noi_big_tinc`: **4.47×**.
2. **Headroom của portfolio 5 là bao nhiêu (so với 0,4% ở chế độ chiều dài, 116k)?**  
   Headroom portfolio 5 nằm trong khoảng **1.29% – 13.21%** (so với mốc 0,4% ở chế độ chiều dài 116k): `da_nang_tpeak`: **8.18%**; `da_nang_tinc`: **7.53%**; `ha_noi_tpeak`: **1.29%**; `ha_noi_tinc`: **13.21%**; `ha_noi_big_tpeak`: **4.59%**; `ha_noi_big_tinc`: **6.91%**.
3. **Bộ chọn có net > 1 so với baseline mạnh nhất (kể cả ALT) không? CI?**  
   Với cổng 10 km: **0/6** tổ hợp có `net > 1` (**0/6** có cận dưới CI 95% > 1). Không cổng: **0/6** tổ hợp có `net > 1` (**0/6** có cận dưới CI 95% > 1). Chi tiết: `da_nang_tpeak` (base=alt_fresh): gated **0.9726** [0.969; 0.977], ungated **0.9062** [0.901; 0.912]; `da_nang_tinc` (base=alt_fresh): gated **0.9280** [0.914; 0.940], ungated **0.8181** [0.806; 0.829]; `ha_noi_tpeak` (base=alt_fresh): gated **0.9480** [0.946; 0.950], ungated **0.8435** [0.837; 0.850]; `ha_noi_tinc` (base=alt_fresh): gated **0.9162** [0.890; 0.941], ungated **0.8096** [0.787; 0.832]; `ha_noi_big_tpeak` (base=alt_fresh): gated **0.9734** [0.969; 0.976], ungated **0.9200** [0.915; 0.924]; `ha_noi_big_tinc` (base=alt_fresh): gated **0.9587** [0.949; 0.968], ungated **0.9002** [0.889; 0.910].
4. **`alt_fresh` có đáng tính lại không (tiết kiệm trên 1.000 truy vấn so với giây tính lại)?**  
`da_nang_tpeak`: tiết kiệm **0.877 s / 1.000 truy vấn** so với chi phí tính lại **1.445 s** (hoà vốn sau 1,649 truy vấn); `da_nang_tinc`: tiết kiệm **0.140 s / 1.000 truy vấn** so với chi phí tính lại **1.684 s** (hoà vốn sau 12,055 truy vấn); `ha_noi_tpeak`: tiết kiệm **0.884 s / 1.000 truy vấn** so với chi phí tính lại **2.430 s** (hoà vốn sau 2,748 truy vấn); `ha_noi_tinc`: tiết kiệm **0.052 s / 1.000 truy vấn** so với chi phí tính lại **2.992 s** (hoà vốn sau 57,770 truy vấn); `ha_noi_big_tpeak`: tiết kiệm **1.905 s / 1.000 truy vấn** so với chi phí tính lại **7.087 s** (hoà vốn sau 3,721 truy vấn); `ha_noi_big_tinc`: tiết kiệm **0.208 s / 1.000 truy vấn** so với chi phí tính lại **6.988 s** (hoà vốn sau 33,644 truy vấn).

## 1. Tổng thời gian, tỉ số ALT/A* và độ chặt landmark

| Đồ thị | Chế độ | Dijkstra (s) | A* (s) | Bidir (s) | ALT stale (s) | ALT fresh (s) | ALT_stale/A* (tổng / med) | ALT_fresh/A* (tổng / med) | Độ chặt `lb/d` stale | Độ chặt `lb/d` fresh |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `da_nang` | `tpeak` | 4.625 | 7.443 | 2.428 | 4.039 | 1.409 | 1.84× / 2.15× | 5.28× / 5.84× | 0.5224 | 0.7800 |
| `da_nang` | `tinc` | 2.965 | 4.652 | 1.742 | 1.185 | 0.766 | 3.93× / 6.11× | 6.08× / 7.75× | 0.7924 | 0.8504 |
| `ha_noi` | `tpeak` | 5.165 | 6.742 | 2.191 | 3.489 | 0.837 | 1.93× / 2.33× | 8.06× / 7.90× | 0.5390 | 0.8097 |
| `ha_noi` | `tinc` | 4.925 | 5.965 | 2.513 | 0.971 | 0.816 | 6.14× / 7.07× | 7.31× / 7.16× | 0.8498 | 0.8607 |
| `ha_noi_big` | `tpeak` | 10.356 | 11.181 | 3.975 | 7.517 | 1.803 | 1.49× / 2.01× | 6.20× / 5.38× | 0.4977 | 0.7594 |
| `ha_noi_big` | `tinc` | 9.406 | 10.057 | 4.570 | 2.250 | 1.627 | 4.47× / 4.60× | 6.18× / 5.07× | 0.8107 | 0.8342 |

## 2. Tỉ lệ thắng từng thuật toán (% truy vấn, portfolio 5)

| Đồ thị | Chế độ | Dijkstra | A* | Bidir | ALT stale | ALT fresh | Best fixed (P3) | Best fixed (P5) |
|---|---|---:|---:|---:|---:|---:|---|---|
| `da_nang` | `tpeak` | 2.03% | 0.00% | 22.97% | 0.43% | 74.57% | `bidir` | `alt_fresh` |
| `da_nang` | `tinc` | 1.30% | 0.00% | 5.87% | 25.97% | 66.87% | `bidir` | `alt_fresh` |
| `ha_noi` | `tpeak` | 1.57% | 0.00% | 6.80% | 0.10% | 91.53% | `bidir` | `alt_fresh` |
| `ha_noi` | `tinc` | 0.87% | 0.00% | 1.67% | 40.03% | 57.43% | `bidir` | `alt_fresh` |
| `ha_noi_big` | `tpeak` | 1.47% | 0.00% | 11.80% | 0.27% | 86.47% | `bidir` | `alt_fresh` |
| `ha_noi_big` | `tinc` | 0.90% | 0.00% | 2.73% | 25.17% | 71.20% | `bidir` | `alt_fresh` |

## 3. Headroom và bộ chọn MLP 64–32 (5-fold OOF, c = 0,051 ms)

### Portfolio 5 (`dijkstra, astar, bidir, alt_stale, alt_fresh`)

| Đồ thị | Chế độ | Baseline | Headroom h | OOF Acc | Net không cổng (CI 95%) | φ / ρ (G0) | Net cổng 10 km (CI 95%) | φ / ρ (G1) | Coverage |
|---|---|---|---:|---:|---|---:|---|---:|---:|
| `da_nang` | `tpeak` | `alt_fresh` | 8.18% | 74.6% | 0.9062 [0.901; 0.912] | 0.062 / 0.109 | 0.9726 [0.969; 0.977] | 0.054 / 0.033 | 30.0% |
| `da_nang` | `tinc` | `alt_fresh` | 7.53% | 66.9% | 0.8181 [0.806; 0.829] | -0.299 / 0.200 | 0.9280 [0.914; 0.940] | -0.233 / 0.060 | 30.0% |
| `ha_noi` | `tpeak` | `alt_fresh` | 1.29% | 91.5% | 0.8435 [0.837; 0.850] | -0.207 / 0.183 | 0.9480 [0.946; 0.950] | 0.000 / 0.055 | 30.0% |
| `ha_noi` | `tinc` | `alt_fresh` | 13.21% | 58.6% | 0.8096 [0.787; 0.832] | -0.360 / 0.188 | 0.9162 [0.890; 0.941] | -0.267 / 0.056 | 30.0% |
| `ha_noi_big` | `tpeak` | `alt_fresh` | 4.59% | 86.4% | 0.9200 [0.915; 0.924] | -0.047 / 0.085 | 0.9734 [0.969; 0.976] | -0.040 / 0.025 | 30.0% |
| `ha_noi_big` | `tinc` | `alt_fresh` | 6.91% | 70.8% | 0.9002 [0.889; 0.910] | -0.243 / 0.094 | 0.9587 [0.949; 0.968] | -0.215 / 0.028 | 30.0% |

### Portfolio 3 (`dijkstra, astar, bidir`) — đối chiếu

| Đồ thị | Chế độ | Baseline | Headroom h | OOF Acc | Net không cổng (CI 95%) | φ / ρ (G0) | Net cổng 10 km (CI 95%) | φ / ρ (G1) | Coverage |
|---|---|---|---:|---:|---|---:|---|---:|---:|
| `da_nang` | `tpeak` | `bidir` | 3.79% | 88.2% | 0.9417 [0.933; 0.951] | 0.029 / 0.063 | 0.9836 [0.975; 0.993] | 0.059 / 0.019 | 30.0% |
| `da_nang` | `tinc` | `bidir` | 3.38% | 85.8% | 0.9196 [0.915; 0.924] | 0.013 / 0.088 | 0.9766 [0.973; 0.980] | 0.069 / 0.026 | 30.0% |
| `ha_noi` | `tpeak` | `bidir` | 1.59% | 88.4% | 0.9355 [0.931; 0.940] | 0.059 / 0.070 | 0.9808 [0.977; 0.984] | 0.086 / 0.021 | 30.0% |
| `ha_noi` | `tinc` | `bidir` | 1.87% | 87.1% | 0.9447 [0.941; 0.948] | 0.128 / 0.061 | 0.9836 [0.982; 0.986] | 0.086 / 0.018 | 30.0% |
| `ha_noi_big` | `tpeak` | `bidir` | 2.03% | 85.7% | 0.9625 [0.960; 0.964] | -0.025 / 0.038 | 0.9885 [0.988; 0.989] | -0.005 / 0.012 | 30.0% |
| `ha_noi_big` | `tinc` | `bidir` | 1.61% | 86.3% | 0.9690 [0.967; 0.970] | 0.092 / 0.033 | 0.9901 [0.990; 0.990] | 0.000 / 0.010 | 30.0% |

## 4. Chi phí tính lại landmark (`fresh` vs `stale`)

| Đồ thị | Chế độ | Tính lại landmark (s) | Trung bình `alt_stale` (ms) | Trung bình `alt_fresh` (ms) | Tiết kiệm / 1.000 truy vấn (s) | Ngưỡng hoà vốn (truy vấn) |
|---|---|---:|---:|---:|---:|---:|
| `da_nang` | `tpeak` | 1.4453 | 1.3463 | 0.4698 | +0.8765 | 1,649 |
| `da_nang` | `tinc` | 1.6844 | 0.3949 | 0.2552 | +0.1397 | 12,055 |
| `ha_noi` | `tpeak` | 2.4301 | 1.1631 | 0.2789 | +0.8843 | 2,748 |
| `ha_noi` | `tinc` | 2.9916 | 0.3237 | 0.2719 | +0.0518 | 57,770 |
| `ha_noi_big` | `tpeak` | 7.0872 | 2.5057 | 0.6011 | +1.9046 | 3,721 |
| `ha_noi_big` | `tinc` | 6.9877 | 0.7500 | 0.5423 | +0.2077 | 33,644 |

![So sánh tổng thời gian và headroom ALT regimes](../figures/alt_regimes.png)

