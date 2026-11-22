# KẾT QUẢ CUỐI — RoutePick (23/11/2026)

Ghi lại bộ số liệu đã chốt sau khi sửa theo phản biện. Dùng file này làm nguồn duy nhất
cho báo cáo/slide; mọi file cũ có số 1,123×/1,166× là số **đã bỏ**.

## 1. Giao thức

- 3 dataset, **cùng một giao thức**: 3.000 truy vấn phân tầng (900 gần / 1.200 trung bình / 900 xa),
  1 warm-up + **11 lần đo** mỗi thuật toán, **median**, thứ tự thuật toán xoay vòng.
- Đặc trưng: 38 chiều (hình học 6, cấu trúc cục bộ 10, landmark 22).
- Landmark: 16 điểm, tính **cả khoảng cách xuôi và ngược**; cận dưới
  `max(d(L,t)−d(L,s), d(s,L)−d(t,L), 0)` — đã kiểm chứng **không bao giờ vượt** khoảng cách thật
  (`max(lb/d) = 1,0000`), độ chặt trung vị 95%.
- Đánh giá: 5-fold stratified, dự đoán ngoài fold; **net** = thời gian chọn + 30 µs
  (trích đặc trưng 3 µs + ONNX ~27 µs).
- Metric chính: **tổng thời gian** trên toàn bộ truy vấn (throughput) và **p95/median**;
  baseline là thuật toán cố định tốt nhất **theo tổng thời gian trên chính tập đó**.

## 2. Kết quả theo quy mô đồ thị

| Dataset | Đỉnh | Thuật toán cố định tốt nhất | Policy triển khai | **Net speedup** | CI 95% | Median | p95 | Oracle | Khai thác oracle |
|---|---:|---|---|---:|---|---:|---:|---:|---:|
| Đà Nẵng | 24.576 | Bidirectional | MLP + hybrid | 0,992 | [0,985; 1,001] | **+6,8%** | 2,12 vs 2,09 ms | 1,095 | âm |
| Hà Nội | 50.909 | Bidirectional | MLP + hybrid | 1,017 | [1,008; 1,026] | **+1,9%** | 3,87 vs 3,84 ms | 1,108 | 16% |
| Hà Nội mở rộng | 116.073 | **A\*** | HistGB (MLP tương đương) | **1,130** | [1,108; 1,152] | −3,2% | **9,70 vs 11,91 ms (−18,6%)** | 1,193 | **67%** |

Biểu đồ: `docs/figures/scaling.png`. Bảng gốc: `docs/results/scaling_summary.md`,
JSON: `docs/results/policy_{da_nang,ha_noi,ha_noi_big}_3k.json`.

## 3. Diễn giải

1. **Lợi ích là hàm của quy mô.** Ở 25k đỉnh bộ chọn *không* có lãi (−0,8%); ở 51k hoà đến +1,7%;
   ở 116k đạt **+13,0% tổng thời gian** và ăn **67% khoảng cách tới oracle**.
2. **Thuật toán cố định tốt nhất tự nó đổi theo quy mô**: Bidirectional ở 25k–51k, A\* ở 116k.
   Đây là bằng chứng trực tiếp cho tiền đề "không có lựa chọn cố định nào đúng mọi nơi".
3. **Đánh đổi median ↔ đuôi.** Ở 116k, median chậm hơn A\* 3,2% nhưng **p95 nhanh hơn 18,6%**
   và tổng thời gian nhanh hơn 13,0%. Ở 25k–51k thì ngược lại: median tốt hơn, tổng gần như không đổi.
4. **Chi phí quyết định là hằng số ~30 µs/lần gọi** (ONNX Runtime overhead chiếm phần lớn,
   gần như không phụ thuộc số cây: RF 50 cây 29 µs, RF 400 cây 46 µs). Khi chạy theo lô,
   chi phí tụt còn **1–9 µs/dòng**, đẩy net speedup lên 1,10 ở 116k. Đây là lý do phải báo cáo
   cả chế độ single-query và batch.
5. **Mô hình nhỏ thắng ở biên**: RF 50 cây ≈ RF 400 cây về chất lượng policy nhưng rẻ hơn ~17 µs;
   ensemble (HGB+MLP+RF) không cải thiện (1,1296 vs 1,1282 — trong nhiễu).

## 4. Vì sao con số cũ sai

| | Cũ | Mới |
|---|---|---|
| Metric | trung bình tỉ số `t_base/t_chosen` | tổng thời gian + median + p95 |
| Baseline | Bidirectional vì "thắng nhiều truy vấn nhất" | thuật toán có tổng thời gian nhỏ nhất trên tập |
| Chi phí suy luận | không trừ | trừ 30 µs/truy vấn (ONNX) |
| Landmark | `|d(L,s)−d(L,t)|` (không hợp lệ trên đồ thị có hướng) | cận dưới hai chiều hợp lệ, 16 điểm |
| Cross-city | `lb_0..lb_7` gắn chỉ số | sắp giảm dần, bất biến hoán vị |

Hệ quả: 1,123×/1,166× → 0,992/1,017 trên hai đồ thị nhỏ, và 1,130× trên đồ thị 116k.
Con số cũ không sai số học, nhưng **không phản ánh chi phí hệ thống** nên không bảo vệ được.

## 5. Mô hình triển khai

- **MLP 64–32** cho cả ba dataset: xuất ONNX được, policy tương đương HistGB ở 116k (1,122 vs 1,128),
  tốt nhất ở 24k/51k khi tính cả chi phí.
- HistGB tốt hơn 0,7% ở 116k nhưng **không xuất được ONNX** với phiên bản skl2onnx hiện tại
  (lỗi `boolean in ints`), nên chỉ dùng làm so sánh offline.
- Latency đo được: ONNX 1 dòng 23–35 µs; batch 256 dòng 0,6–9 µs/dòng.

## 6. Việc còn lại (sau khi chốt số)

- [ ] Đồng bộ model demo + ONNX theo bảng trên, chạy lại API, kiểm tra web.
- [ ] Cập nhật `ml/models/*/metrics.json` → policy JSON cho dashboard demo.
- [ ] Viết lại chương 4 báo cáo theo bộ số này; bỏ mọi câu "12–17%".
- [ ] Thêm hình scaling + bảng 3 quy mô vào slide.
- [ ] Bỏ AI4Life khỏi mọi tài liệu (đã bị loại).
