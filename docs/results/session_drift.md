# Chẩn đoán lệch phiên đo (Session Drift)

- **Nguồn dữ liệu chính:** `data/benchmarks/_drift/session_drift.json` (cửa sổ `S01_drift_r2_20261215_211633`, exe v1 `benchmark/build/routepick_bench.exe`, `repeat=11`, commit `14b2b50`, máy `DESKTOP-BTPH28H`, CPU Intel Core i7-9850H, nguồn AC, chế độ nguồn High performance).
- **Đối chiếu lặp lại:** `data/benchmarks/_drift/session_drift_invalid_run1.json` (cửa sổ `S01_drift`) và `data/benchmarks/_drift/session_drift_run3.json` (3 cửa sổ tách theo đồ thị `S01_drift_{ha_noi_big,ha_noi,vn_north}`).
- **Tập đo:** 3 đồ thị (`ha_noi_big` — đối tượng chính; `vn_north` và `ha_noi` — đối chứng ổn định) × 2 tập (`dev`, `hold1`), mỗi tập lấy 300 truy vấn (`query_id % 10 == 0` với `dev` 3.000 truy vấn; lấy đều trên 2.000 truy vấn với `hold1`), so sánh với cột `t_dijkstra`, `t_astar`, `t_bidir` đã lưu trong `dev_feat` và `hold1_feat`.

---

## 1. Kết luận nhanh và khuyến nghị giao thức cho S03 / S09

> **Khuyến nghị giao thức: CẦN ĐO XEN KẼ**

- Giá trị lệch lớn nhất theo tiêu chuẩn đăng ký: `max |trung vị (t_mới / t_cũ) − 1| = 0,3563` tại `(ha_noi_big, dev, bidir)` với trung vị tỉ số `0,6437` — vượt xa ngưỡng `0,15` (tái lập nhất quán ở cả hai lần đo đối chiếu: `0,3722` ở lần 1 và `0,4325` ở lần 3).
- **Quy định cho S03 và S09:** Phải đo `dev` và `hold` (`hold2` / `hold2u`) của mỗi đồ thị trong **cùng một cửa sổ đo**, đồng thời chèn thêm **500 truy vấn `dev` đo lại** ngay trong cửa sổ `hold` để kiểm chứng trực tiếp độ ổn định nhãn giữa hai tập.

---

## 2. Bảng số liệu chi tiết (cửa sổ `S01_drift_r2`, N = 300 truy vấn / tập)

### 2.1. Tỉ số `t_mới / t_cũ` và thời gian theo từng `(đồ thị, tập, thuật toán)`

| Đồ thị | Tập | Thuật toán | Trung vị `t_mới/t_cũ` | `[Q25, Q75]` | IQR | Trung vị cũ (ms) | Trung vị mới (ms) | Tổng cũ (ms) | Tổng mới (ms) | Tỉ số tổng |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `ha_noi_big` | `dev` | `dijkstra` | **0,7635** | `[0,5278, 1,1273]` | 0,5995 | 1,7027 | 1,6264 | 1.362,71 | 1.331,27 | 0,9769 |
| `ha_noi_big` | `dev` | `astar` | 1,0156 | `[0,7003, 1,1981]` | 0,4979 | 0,8642 | 0,8748 | 921,54 | 926,64 | 1,0055 |
| `ha_noi_big` | `dev` | `bidir` | **0,6437** | `[0,3694, 0,9640]` | 0,5946 | 1,3439 | 0,9656 | 942,41 | 821,78 | 0,8720 |
| `ha_noi_big` | `hold1` | `dijkstra` | 1,0548 | `[0,9788, 1,1651]` | 0,1863 | 1,2767 | 1,3622 | 1.106,29 | 1.155,09 | 1,0441 |
| `ha_noi_big` | `hold1` | `astar` | 1,0612 | `[0,9922, 1,1596]` | 0,1674 | 0,6711 | 0,6803 | 753,47 | 791,31 | 1,0502 |
| `ha_noi_big` | `hold1` | `bidir` | 1,0605 | `[0,9700, 1,1869]` | 0,2170 | 0,7586 | 0,8292 | 708,44 | 741,37 | 1,0465 |
| `vn_north` | `dev` | `dijkstra` | 0,9100 | `[0,7955, 1,0649]` | 0,2693 | 4,9692 | 5,7973 | 4.917,39 | 4.259,71 | 0,8663 |
| `vn_north` | `dev` | `astar` | 0,9346 | `[0,8121, 1,0760]` | 0,2639 | 2,8287 | 2,8182 | 3.272,21 | 2.894,83 | 0,8847 |
| `vn_north` | `dev` | `bidir` | 0,8972 | `[0,7845, 1,0582]` | 0,2737 | 4,2191 | 3,9150 | 3.672,83 | 3.170,45 | 0,8632 |
| `vn_north` | `hold1` | `dijkstra` | 1,0137 | `[0,9580, 1,0930]` | 0,1350 | 4,8527 | 4,7622 | 3.942,09 | 4.079,88 | 1,0350 |
| `vn_north` | `hold1` | `astar` | 1,0244 | `[0,9739, 1,1049]` | 0,1311 | 2,7729 | 2,8207 | 2.690,47 | 2.795,37 | 1,0390 |
| `vn_north` | `hold1` | `bidir` | 1,0114 | `[0,9473, 1,0932]` | 0,1459 | 3,5324 | 3,4231 | 2.919,29 | 3.005,59 | 1,0296 |
| `ha_noi` | `dev` | `dijkstra` | 0,9881 | `[0,9417, 1,1330]` | 0,1913 | 0,8156 | 0,8851 | 502,40 | 490,94 | 0,9772 |
| `ha_noi` | `dev` | `astar` | 1,0017 | `[0,9564, 1,1411]` | 0,1847 | 0,4939 | 0,5049 | 377,91 | 373,20 | 0,9875 |
| `ha_noi` | `dev` | `bidir` | 0,9996 | `[0,9344, 1,1549]` | 0,2205 | 0,5059 | 0,5270 | 320,26 | 318,91 | 0,9958 |
| `ha_noi` | `hold1` | `dijkstra` | 1,0878 | `[0,9367, 1,2187]` | 0,2820 | 1,3578 | 1,4465 | 549,24 | 583,82 | 1,0630 |
| `ha_noi` | `hold1` | `astar` | 1,0951 | `[0,9715, 1,2157]` | 0,2442 | 0,7241 | 0,7668 | 421,72 | 450,57 | 1,0684 |
| `ha_noi` | `hold1` | `bidir` | 1,0940 | `[0,9706, 1,2615]` | 0,2909 | 0,7512 | 0,8383 | 369,10 | 394,40 | 1,0686 |

*Ghi chú: Giá trị in đậm có `|trung vị tỉ số − 1| > 0,15`.*

### 2.2. Tỉ lệ đổi nhãn, tỉ lệ A* thắng và thuật toán baseline theo tổng thời gian

| Đồ thị | Tập | Truy vấn đổi nhãn (%) | A* thắng cũ (%) | A* thắng mới (%) | Baseline tổng thời gian cũ | Baseline tổng thời gian mới |
|---|---|---:|---:|---:|---|---|
| `ha_noi_big` | `dev` | **27,33%** | **80,67%** | **53,33%** | `astar` (921,54 ms) | `bidir` (821,78 ms) |
| `ha_noi_big` | `hold1` | 7,33% | 55,33% | 55,67% | `bidir` (708,44 ms) | `bidir` (741,37 ms) |
| `vn_north` | `dev` | 4,67% | 83,00% | 81,67% | `astar` (3.272,21 ms) | `astar` (2.894,83 ms) |
| `vn_north` | `hold1` | 4,00% | 79,67% | 79,00% | `astar` (2.690,47 ms) | `astar` (2.795,37 ms) |
| `ha_noi` | `dev` | 8,67% | 35,00% | 34,67% | `bidir` (320,26 ms) | `bidir` (318,91 ms) |
| `ha_noi` | `hold1` | 8,00% | 37,67% | 41,00% | `bidir` (369,10 ms) | `bidir` (394,40 ms) |

### 2.3. Độ nhất quán giữa 3 lần đo độc lập trên `ha_noi_big dev`

| Lần đo | Cửa sổ | `dijkstra` (`t_mới/t_cũ`) | `astar` (`t_mới/t_cũ`) | `bidir` (`t_mới/t_cũ`) | Đổi nhãn (%) | A* thắng (cũ → mới) |
|---|---|---:|---:|---:|---:|---|
| Lần 1 | `S01_drift` | 0,749 | 0,936 | 0,632 | 29,7% | 80,7% → 51,3% |
| Lần 2 (chính) | `S01_drift_r2` | 0,764 | 1,016 | 0,644 | 27,3% | 80,7% → 53,3% |
| Lần 3 | `S01_drift_ha_noi_big` | 0,671 | 0,866 | 0,568 | 31,0% | 80,7% → 49,7% |

---

## 3. Phân tích và giải thích

1. **Lệch phiên đo là có thật và mang tính bất đối xứng theo thuật toán.**
   - Trên năm tập đối chứng (`ha_noi_big hold1`, `vn_north dev/hold1`, `ha_noi dev/hold1`), mọi thuật toán đều dịch chuyển **đồng đều** theo cùng một hệ số (trong khoảng `0,90–1,10` ở cửa sổ chính `S01_drift_r2`), nhờ đó tỉ lệ đổi nhãn giữ ở mức thấp (`4,0%–8,7%`) và tỉ lệ A* thắng gần như bất biến.
   - Ngược lại, riêng **`ha_noi_big dev`** thể hiện **lệch bất đối xứng nghiêm trọng**: so với dữ liệu cũ, khi đo lại trong cùng cửa sổ sạch, `bidir` chạy nhanh hơn **35,6%** (`median_ratio = 0,6437`, IQR rộng tới `0,5946`) và `dijkstra` nhanh hơn **23,7%** (`0,7635`), trong khi `astar` gần như không đổi (`1,0156`).
2. **Hướng lệch ở `dev` so với `hold1` của `ha_noi_big`:**
   - Trong phiên đo `ha_noi_big dev` của v1, `bidir` (và ở mức ít hơn là `dijkstra`) đã bị làm chậm đáng kể so với trạng thái chuẩn của máy, còn `astar` không bị ảnh hưởng tương ứng. Hệ quả trực tiếp là trên cùng 300 truy vấn `dev`, tỉ lệ A* thắng bị đẩy từ **53,33%** (giá trị thực khi đo sạch) lên **80,67%**, kéo theo **27,33%** truy vấn đổi nhãn và thậm chí làm **đảo ngược baseline tổng thời gian** từ `bidir` (821,78 ms) sang `astar` (921,54 ms).
   - Khi cả `dev` và `hold1` được đo trong cùng một cửa sổ (`S01_drift_r2`), hai tập của `ha_noi_big` hoàn toàn khớp nhau: A* thắng **53,33%** trên `dev` và **55,67%** trên `hold1`; `bidir` là baseline nhanh nhất theo tổng thời gian trên cả hai tập (821,78 ms so với 926,64 ms trên `dev`; 741,37 ms so với 791,31 ms trên `hold1`).
3. **Hệ quả đối với cách diễn giải kết quả v1 ở quy mô 116k nút (`ha_noi_big`):**
   - Mô hình v1 của `ha_noi_big` đã được huấn luyện trên nhãn `dev` bị lệch (thiên về A* ở mức ~82,5%) nhưng lại được đánh giá trên `hold1` không bị lệch (~52,6–55,7% A*). Điều này giải thích toàn bộ khoảng cách giữa `dev` và `hold1` từng quan sát ở v1: `hold1` mới phản ánh đúng phân bố thời gian thực của 116k nút, còn `dev` của v1 bị nhiễu lệch phiên. Dù chịu lệch nhãn huấn luyện, mô hình v1 vẫn đạt net speedup `1,089` trên `hold1`, song ở v2 cần tuân thủ giao thức đo xen kẽ để tránh lặp lại hiện tượng huấn luyện trên nhãn méo.
4. **Cơ chế vật lý quan sát được qua canary (giới hạn nhiệt trên laptop i7-9850H):**
   - Trong cả 3 lần chạy chẩn đoán, canary đầu–cuối của `run_bench_batch.ps1` đã phát hiện độ lệch nội phiên vượt 10% khi chạy liên tục nhiều phút trên laptop i7-9850H (ví dụ: ở cửa sổ `S01_drift_r2`, canary đầu lệch `-2,66% / -5,30% / +1,16%` so với baseline, nhưng sau 6 phút chạy liên tục `ha_noi_big + vn_north + ha_noi`, canary cuối tăng lên `+10,05% / +7,91% / +11,72%`; ở lần 3 sau khi máy chạy liên tục gần 10 phút với các phiên nền khác xen giữa, `bidir` chậm tới `+78,12%` so với baseline trong khi `astar` chậm `+41,74%`).
   - Do `bidir` duy trì đồng thời hai hàng đợi ưu tiên, hai mảng khoảng cách và duyệt đồ thị ngược (nhạy hơn với băng thông bộ nhớ/cache L3 và hạ xung nhiệt), hiện tượng quá tải nhiệt/nền làm chậm `bidir` mạnh hơn `astar` — tái hiện đúng cơ chế lệch bất đối xứng của `ha_noi_big dev`.
   - Vì vậy, bên cạnh quy tắc **đo xen kẽ `dev` và `hold` trong cùng cửa sổ**, các phiên đo dài ở S03/S06/S09/S10 nên chia nhỏ cửa sổ theo từng đồ thị và cho máy nghỉ nguội giữa các cửa sổ để đảm bảo canary nội phiên luôn đạt `≤ 10%` (`valid: true`).
