# S10 — Đánh giá cuối (đúng một lần)

> Bước 1: đọc `docs/sessions/_COMMON.md` (bắt buộc). Bước 2: làm đúng file này.

- **Loại:** phân tích, nặng CPU vừa (bọc `heavy`), không đo giờ. **Ước lượng:** 6–10 giờ.
- **Điều kiện đầu vào (thiếu thì BLOCKED):**
  - S09 DONE (hold2/hold2u 9 đồ thị + ALT hold2; `hold2_integrity.md` xác nhận chưa đánh giá).
  - `ml/freeze_v2.json`, tag `freeze-v2`.
  - `S04a_REPORT.md`, `S07_REPORT.md` (cách gọi `ml/pooled.py`, `ml/gate.py`, `ml/breakeven.py`).
- **Quy tắc vàng (D13):** **không chỉnh bất cứ thứ gì sau khi xem kết quả hold2.** Mọi cấu hình đọc từ `ml/freeze_v2.json`. Nếu phát hiện lỗi mã khiến kết quả sai, sửa lỗi, **chạy lại toàn bộ**, và ghi trong báo cáo: lỗi gì, ảnh hưởng gì, số cũ so số mới. Không được "thử cấu hình khác".

## File bạn sở hữu (tạo mới)

`scripts/final_eval_v2.py`, `scripts/mix_reweight.py`, `docs/results/RESULTS_FINAL_V2.md`, `docs/results/RESULTS_FINAL_V2.json`, `docs/results/V2_FINDINGS.md`, `docs/results/claims.json`, `docs/figures/net_vs_far_share.png`, `docs/figures/transfer_hold2.png`, `docs/figures/alt_regimes_hold2.png`.

## Việc cần làm

`scripts/final_eval_v2.py` chạy **một lệnh**, tất định (cố định seed), ghi JSON + Markdown. Các phần:

### 1. Kiểm tra tái hiện v1 (trước khi chấm gì mới)
- [x] Chạy lại pipeline v1 (`V0`, MLP trong-đồ-thị huấn luyện trên dev, cổng 10 km, 51 µs) trên **hold1** của 4 đồ thị cũ: phải ra **0,991 / 1,005 / 1,089 / 1,066 (±0,002)**. Đưa kết quả vào cột "v1" của mọi bảng.

### 2. Kết quả chính trên hold2 (3 thuật toán)
Với **mô hình triển khai** (theo `freeze_v2.json`) và cổng (theo `freeze_v2.json`):
- [x] **Mô hình trong cùng đồ thị:** huấn luyện trên dev của đồ thị, chấm hold2 (2.000 phân tầng) **và** hold2u (1.000 uniform). Cho từng đồ thị báo `net` với **cả hai baseline** `B_dev` và `B_hold` (D6) và số thấp hơn làm headline; kèm CI, median, p95, W/T/L, oracle, coverage.
- [x] Bảng "bảo thủ nhất" cho 9 đồ thị và danh sách đồ thị có net>1 (CI dưới > 1).
- [x] **Đối chiếu v1 ↔ hold2 cho 4 đồ thị cũ** (bảng song song). Với `ha_noi_big` nêu rõ baseline A* so với Bidirectional.

### 3. Chuyển giao / huấn luyện gộp (LOGO)
Cho từng đồ thị trong 9: huấn luyện gộp trên dev của 8 đồ thị khác (biến thể theo freeze) → chấm hold2 và hold2u:
- [x] `Z0`, `F100` (headline chuyển giao), `F+` với N ∈ {300, 1000, 3000} (seed theo freeze; chấm trên toàn bộ hold2 vì mẫu thêm lấy từ **dev** của đích, không từ hold2).
- [x] So với **mô hình trong cùng đồ thị** (mục 2). Cột: net, hiệu `net_gộp − net_trong`, CI.
- [x] Số đồ thị có net>1 theo từng chế độ; net trung bình; đường cong học theo N (`docs/figures/transfer_hold2.png`).
- [x] Đối chiếu với kết quả v1: chuyển giao một đồ thị nguồn cho net 0,82–0,96.

### 4. Cơ cấu truy vấn
- [x] `scripts/mix_reweight.py`: với mô hình ở mục 2, tính `net` khi gán lại trọng số các tầng near/mid/far của hold2 theo tỉ lệ xa `p ∈ {0, 5, 10, 20, 30, 40, 50, 60%}` (near:mid giữ theo tỉ lệ 3:4). Công thức: net = Σ_b w_b·T_base,b / Σ_b w_b·(T_policy,b + cost_b) với trung bình theo tầng. Vẽ `docs/figures/net_vs_far_share.png` (mỗi đồ thị một đường).
- [x] Báo `p*` = tỉ lệ xa tối thiểu để net>1 cho từng đồ thị (nội suy; "không đạt" nếu không bao giờ).
- [x] Đưa **net trên hold2u** (tự nhiên) làm so sánh độc lập với cơ cấu thiết kế.

### 5. Cổng
- [x] Theo `freeze_v2.json` chỉ đánh giá cổng đã chọn **và** `G0`, `G1` (đối chứng). Không đánh giá thêm biến thể khác. Báo coverage, median, p95, chi phí cổng đã trừ.

### 6. Dự báo hoà vốn (P1, P2) trên hold2
- [x] Với N ∈ {50, 100, 300, 1000}, lặp 50 lần lấy pilot từ **dev** của từng điểm (đồ thị): dự báo `net` theo P1, P2 (như S07, các hệ số hồi quy huấn luyện trên **dev của các điểm khác**), rồi so với **net thật đo trên hold2** của điểm đó (mô hình trong cùng đồ thị cho P1; mô hình gộp zero-shot cho P2). Báo MAE, độ chính xác quyết định `net>1`, và hai đối chứng (hằng 1; hằng trung bình các điểm khác).
- [x] Có thêm 6 điểm chế độ ALT nếu dữ liệu đủ (mục 7), ghi riêng.

### 7. ALT lỗi thời (hold2)
- [x] Với 3 đồ thị × 2 chế độ (portfolio 5 thuật toán, đặc trưng ngữ cảnh `tfree`): tổng thời gian từng thuật toán, tốc độ ALT_stale/A* và ALT_fresh/A*, headroom portfolio 3 và 5, net của bộ chọn (huấn luyện trên dev ALT của (đồ thị, chế độ), chấm hold2 ALT) so với baseline mạnh nhất của portfolio 5 (cả hai baseline). Hình `docs/figures/alt_regimes_hold2.png`.

### 8. Lệch phiên (nếu có)
- [x] Nếu S09 có đo xen kẽ `dev500_in_hold2_window`: so trung vị với giá trị dev gốc cùng truy vấn, báo độ lệch từng thuật toán và (nếu >5%) báo cáo thêm kết quả **đã hiệu chỉnh** bằng hệ số lệch (ghi rõ đây là phân tích phụ).

### 9. Xuất kết quả
- [x] `docs/results/RESULTS_FINAL_V2.md/.json`: **nguồn số duy nhất** cho báo cáo; mỗi bảng có nguồn và lệnh sinh.
- [x] `docs/results/V2_FINDINGS.md` (1 trang, tiếng Việt): trả lời thẳng từng điểm yếu 1–5 bằng số liệu, mỗi điểm có nhãn **ĐẠT / MỘT PHẦN / KHÔNG ĐẠT**:
  1. ML mỏng: huấn luyện gộp có hơn/ngang mô hình trong đồ thị? F100 và F+ cần bao nhiêu truy vấn?
  2. ALT: lỗi thời có đổi bức tranh không?
  3. Hoà vốn: dự báo từ pilot có thắng đối chứng không?
  4. Phạm vi: kết luận có giữ trên hold2/uniform, nhiều đồ thị hơn, cơ cấu khác không? Baseline ở 116k nay là bao nhiêu?
  5. Cổng: giữ 10 km hay đổi?
- [x] `docs/results/claims.json`: mảng các số chính sẽ xuất hiện trong báo cáo/slide: `{"id": "net_ha_noi_big_hold2", "value": 1.05, "text": "1,05", "source": "RESULTS_FINAL_V2.json:path.to.value"}`. Tối thiểu 40 mục (headline từng đồ thị, trung bình LOGO, F100, p*, MAE P1/P2, ALT stale/fresh, chi phí cổng, v.v.). S15 dùng file này để kiểm toán.
- [x] Commit các file bạn sở hữu.

## Tiêu chí hoàn thành

- [x] Tái hiện v1 trong ±0,002 (mục 1).
- [x] Mọi bảng ở mục 2–7 có trong `RESULTS_FINAL_V2.md`; kể cả kết quả âm.
- [x] `V2_FINDINGS.md` có nhãn ĐẠT/MỘT PHẦN/KHÔNG ĐẠT cho 5 điểm yếu, có số.
- [x] `claims.json` ≥ 40 mục.
- [x] `S10_REPORT.md` liệt kê: headline v2 bảo thủ nhất từng đồ thị, và **mọi điểm mâu thuẫn với v1**.

## Báo cáo cho điều phối (bắt buộc ghi rõ)

- Đồ thị nào net ≤ 1 và đồ thị nào > 1 (CI).
- Huấn luyện gộp: net trung bình `Z0`, `F100`, `F+(300)`, so với trong-đồ-thị.
- Chuyển giao còn "không chuyển giao được" hay đã khác?
- ALT lỗi thời: ALT còn thắng không?
- Dự báo hoà vốn: MAE tại N=300 và độ chính xác quyết định.
