# KẾT QUẢ CUỐI — RoutePick (23/11/2026, sau phản biện vòng 2)

File này là **nguồn số liệu duy nhất**. Mọi con số 1,123× / 1,166× / 1,130× của các bản trước
đều đã bị loại. Quy ước: **% là thời gian giảm** (1 − 1/speedup), dương = nhanh hơn.

## 1. Giao thức chốt

- **Một pipeline duy nhất cho mọi quy mô**: MLP 64–32 (chuẩn hoá đặc trưng), export ONNX,
  + luật hybrid: truy vấn ngắn thì dùng luật cố định, không gọi model.
- **Chi phí quyết định đo thật**: ONNX single-row 48,1 µs (MLP), 43,7 µs (RF 400), 31,9 µs (RF 100),
  28,2 µs (RF 50), 29,1 µs (logistic) + 3 µs trích đặc trưng. Dùng **51 µs** cho MLP.
- 3.000 truy vấn/dataset, 11 lần đo, median, thứ tự xoay vòng; 38 đặc trưng; 16 landmark
  hai chiều (cận dưới hợp lệ, `max(lb/d) = 1,0000`).
- Baseline = thuật toán cố định có **tổng thời gian nhỏ nhất** trên chính dataset đó.
- Đánh giá 5-fold, dự đoán ngoài fold; CI bootstrap theo cặp (2.000 lần).

## 2. Bảng chính

| Dataset | Đỉnh | Cố định tốt nhất | Coverage | Net speedup | Tổng giảm | Median | p95 | Oracle | Ăn oracle |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| Đà Nẵng | 24.576 | Bidirectional | 93% | 0,928 | −7,7% | −3,6% | −4,0% | 1,095 | âm |
| Hà Nội | 50.909 | Bidirectional | 94% | 0,973 | −2,8% | −7,2% | −1,9% | 1,108 | âm |
| Hà Nội mở rộng | 116.073 | **A\*** | 94% | **1,107** | **+9,7%** | −9,5% | **+16,4%** | 1,193 | **55%** |
| Bắc Bộ | 297.114 | A\* | 98% | **1,057** | **+5,4%** | −2,7% | **+9,5%** | 1,109 | 52% |

**Chế độ chỉ định tuyến cho truy vấn dài (bỏ qua model khi < 10 km)** — cùng model, cùng dữ liệu:

| Dataset | Coverage | Net speedup | Tổng giảm | Median | p95 |
|---|---:|---:|---:|---:|---:|
| Đà Nẵng | 30% | 0,975 | −2,5% | **+1,2%** | −3,9% |
| Hà Nội | 30% | 1,003 | +0,3% | **+0,2%** | −1,9% |
| Hà Nội mở rộng | 30% | 1,099 | +9,0% | **−0,7%** | +14,6% |
| Bắc Bộ | 49% | 1,056 | +5,3% | **−0,9%** | +9,5% |

Hình: `docs/figures/scaling.png`. Bảng máy đọc: `docs/results/scaling_summary.md`,
`docs/results/hybrid_sweep.json`.

## 3. Bốn kết luận có số

1. **Bộ chọn chỉ có lãi khi truy vấn đủ đắt.** Ở 24k–51k đỉnh (truy vấn ~1 ms), 51 µs chi phí
   quyết định ăn hết phần lợi: net 0,93–0,97. Ở 116k (mean 2,8 ms) net **1,107**; ở 297k
   (mean ~10 ms) net **1,057**.
2. **Không đơn điệu theo số đỉnh, mà theo "headroom × độ đắt truy vấn".** Oracle ở 116k là 1,193
   nhưng ở 297k chỉ 1,109 — vì mạng liên tỉnh dài và A* đã gần tối ưu, ít đất cho việc chọn.
   Bộ chọn ăn 52–55% headroom ở cả hai mốc lớn.
3. **Lợi ích nằm ở đuôi, không ở truy vấn điển hình.** Ở 116k, p95 nhanh hơn **16,4%** trong khi
   median chậm hơn 9,5% — đúng bằng 51 µs chi phí quyết định trên truy vấn ~0,7 ms.
   Chuyển sang chế độ chỉ định tuyến > 10 km: vẫn giữ +9,0% tổng và +14,6% p95, median gần như
   trung tính (−0,7%).
4. **Một pipeline cho mọi quy mô.** MLP tốt hơn RF ở 116k (1,107 vs 1,079) và 297k (1,057 vs 1,027);
   RF nhỉnh hơn ở 24k (0,954 vs 0,928). Không chọn mô hình theo dataset sau khi xem kết quả —
   MLP là mô hình triển khai, RF là đối chứng.

## 4. Vì sao con số cũ sai

| | Cũ | Mới |
|---|---|---|
| Metric | trung bình tỉ số | tổng thời gian + median + p95, quy ước thời gian giảm |
| Baseline | Bidirectional "thắng nhiều truy vấn" | thuật toán có tổng thời gian nhỏ nhất |
| Chi phí suy luận | không trừ | 51 µs đo thật |
| Landmark | `\|d(L,s)−d(L,t)\|` | cận dưới hai chiều, 16 điểm, sắp xếp bất biến hoán vị |
| Mô hình | chọn theo dataset | một pipeline (MLP) cho mọi mốc |

## 5. Kiểm chứng trọng số (admissible)

Trên mọi cạnh của cả bốn đồ thị: `r = length / haversine` có **r_min = 0,9994–0,9997**
(22% số cạnh lệch dưới 0,06%, do `length` của pyrosm tính trên ellipsoid còn heuristic tính trên
cầu R = 6.371 km). `verify` cho **0 sai lệch khoảng cách** trên toàn bộ 12.000 truy vấn.
Khi viết báo cáo phải nêu đúng: trọng số là `length` cộng dồn của pyrosm, r_min, và kết quả verify —
**không** được nói "tính lại bằng haversine".

## 6. Việc còn lại

- [ ] Tập holdout 2.000 truy vấn/dataset, seed khác, đo ở phiên riêng (đóng băng pipeline trước).
- [ ] ALT phụ lục ở 116k (verify 100% khớp rồi mới đo; hộp thời gian).
- [ ] Cập nhật demo: model MLP + ONNX, số trên dashboard lấy từ file kết quả này.
- [ ] Viết lại chương 4 báo cáo + slide theo bảng trên.
- [ ] Xoá AI4Life khỏi mọi tài liệu.
