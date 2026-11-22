# PIPELINE FREEZE — 23/11/2026

Chốt trước khi sinh tập holdout. Mọi đánh giá sau thời điểm này dùng **đúng** cấu hình dưới đây,
không chỉnh gì thêm.

## Mô hình triển khai

- **MLP 64–32**, chuẩn hoá đặc trưng (StandardScaler), `max_iter=1500`, `early_stopping=True`, seed 42.
- 5-fold stratified để lấy dự đoán ngoài fold khi báo cáo CV; khi triển khai thì fit trên toàn bộ
  tập huấn luyện.
- Export ONNX, `zipmap=False`, chạy bằng onnxruntime CPU.

## Đặc trưng (38 chiều)

- Hình học (6): khoảng cách chim bay, dx, dy, |dx|, |dy|, log khoảng cách.
- Cấu trúc cục bộ (10): bậc nguồn/đích, min/max/ratio, bậc lân cận trung bình, độ dài cạnh trung bình,
  ước lượng số chặng.
- Landmark (22): 16 giá trị `max(d(L,t)−d(L,s), d(s,L)−d(t,L), 0)` **sắp giảm dần**, cộng
  max/mean/std, `lb/euclid`, `euclid/lb`, `lb/mean_edge_len`.

## Quy tắc quyết định (chốt sau phản biện vòng 2 — gated)

- **Cổng theo chi phí truy vấn**: nếu khoảng cách chim bay **≥ 10 km** thì gọi MLP và chạy thuật
  toán nó chọn; nếu **< 10 km** thì chạy luôn thuật toán cố định tốt nhất của dataset, **không gọi
  model** (không trả 51 µs).
- Ngưỡng 10 km cố định cho **mọi** dataset, trùng ranh giới tầng "xa" của thiết kế truy vấn
  (300 gần / 400 trung bình / 900 xa ở bản 3.000). Không tune lại theo từng đồ thị.
- Độ nhạy 5/10/15/20 km ghi ở phụ lục (chỉ trên dữ liệu dev), không dùng để chọn cấu hình.
- Kết quả chính báo **cả** bản gated (triển khai) và bản ungated (gọi model mọi truy vấn) để thấy
  đúng giá của 51 µs.
- Không dùng selective threshold theo xác suất trong kết quả chính.

## Chi phí quyết định

- 3 µs trích đặc trưng + 48,1 µs ONNX (MLP, đo trung vị 7 vòng × 300 lần) = **51 µs/truy vấn**.
- Chế độ batch: 1,8 µs/dòng (256 dòng/lần) — chỉ báo cáo như số tham khảo.

## Baseline và metric

- Baseline = thuật toán cố định có **tổng thời gian nhỏ nhất** trên chính tập đánh giá
  (Bidirectional ở 24k/51k; A* ở 116k/297k).
- Metric chính: **net speedup trên tổng thời gian**, CI bootstrap theo cặp 2.000 lần.
- Metric phụ: median, p95, phần trăm thời gian giảm `1 − 1/speedup`, % headroom oracle.
- Không dùng Wilcoxon; không dùng trung bình tỉ số làm headline.

## Dữ liệu và giao thức

- Train: 3.000 truy vấn/dataset, seed 42.
- **Holdout: 2.000 truy vấn/dataset, seed 2027**, sinh sau khi file này được tạo, đo ở phiên riêng.
- Benchmark: 1 warm-up + 11 lần đo, median, thứ tự thuật toán xoay vòng; C++17, CSR.
- Trọng số cạnh: `length` của pyrosm (cộng dồn theo chuỗi đã gộp); `r_min = length/haversine`
  đo được 0,9994–0,9997; `verify` 0 sai lệch.

## Đánh giá holdout

- Chạy **một lần**, không tune lại sau khi xem kết quả.
- Nếu holdout khác CV quá 0,02 về net speedup, ghi nhận và phân tích nguyên nhân, **không sửa model**.
- Báo net theo từng tầng gần / trung bình / xa cạnh số tổng, và ghi rõ cơ cấu 30/40/30 là do thiết kế.
- Bản gated là cấu hình duy nhất được chấm trên holdout; bản ungated chỉ để đối chiếu chi phí.
