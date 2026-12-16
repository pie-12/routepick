# S04b — ML dev đầy đủ: LOGO trên 9 đồ thị, chọn biến thể

> Bước 1: đọc `docs/sessions/_COMMON.md` (bắt buộc). Bước 2: làm đúng file này.

- **Loại:** nặng CPU (bọc `heavy`), không đo giờ. **Ước lượng:** 4–8 giờ (huấn luyện chạy nền).
- **Điều kiện đầu vào (thiếu thì BLOCKED):**
  - S04a DONE (có `ml/pooled.py`, `pipeline/features_v2.py`, `pipeline/graph_features.py`, `ml/ablation_v2.py`; báo cáo `S04a_REPORT.md` ghi cách gọi).
  - S03 DONE (9 đồ thị đều có `dev_feat`).
  - Đọc `docs/results/label_quality.md` (S03) để biết đồ thị nào bị đánh dấu NGHI NGỜ.
- **Song song:** S06, S07 (phần viết mã), S12 chạy cùng được; việc nặng tự xếp hàng với khoá.

## File bạn sở hữu

`docs/results/logo_dev.*`, `docs/results/ablation_v2.*`, `docs/results/decision_variant.md`, `docs/figures/logo_net_by_graph.png`, `docs/figures/learning_curve_target_queries.png`, `data/processed/<g>_graphfeat.json` (cho 5 đồ thị mới), `scripts/plot_logo.py`.
Có thể **sửa lỗi** trong `ml/pooled.py` nếu cần, nhưng ghi rõ vào báo cáo và chạy lại test của S04a.

## Việc cần làm

### 1. Đặc trưng cấp đồ thị
- [x] `python pipeline/graph_features.py --graphs all` → có `graphfeat` cho cả 9 đồ thị. Kiểm tra bảng giá trị `g_*` (in vào báo cáo): phải có khác biệt rõ giữa các đồ thị; nếu `g_lbtight` hầu như hằng số thì ghi chú.

### 2. LOGO đầy đủ trên dev
Chạy nền, mỗi lệnh bọc `heavy`. Dùng `ml/pooled.py` đã có.
- [x] **Lưới chính:** `variants V0,V1,V1a,V2` × `families logreg,mlp,histgb,rf`, không cost-sensitive → `docs/results/logo_dev.json/.md`.
- [x] **Cost-sensitive:** lặp lại với `--cost-sensitive` cho `mlp` và `histgb`, mọi biến thể → `docs/results/logo_dev_cs.json/.md`.
- [x] **Chuyển giao `Z0 / F100 / F+`** (N ∈ {100, 300, 1000, 2000}) cho **biến thể được chọn** (bước 3) và họ `mlp` → `docs/results/logo_dev_transfer.json/.md`; vẽ đường cong học: net trung bình theo N → `docs/figures/learning_curve_target_queries.png`.
- [x] **Ablation đầy đủ:** `python ml/ablation_v2.py` cho cả 9 đồ thị → `docs/results/ablation_v2.json/.md` (nay có đủ 16 cột `lm_k`).
- [x] Biểu đồ: net theo đồ thị cho từng biến thể (mô hình gộp so với mô hình trong cùng đồ thị) → `docs/figures/logo_net_by_graph.png`.

### 3. Quy tắc chọn biến thể (đăng ký trước; **áp dụng đúng, không điều chỉnh sau khi thấy số**)

Tiêu chí = **trung bình (9 đồ thị) của net gated 10 km theo `B_dev`** trong LOGO, họ `mlp`, không cost-sensitive trừ khi bước dưới nói khác.
1. Chọn biến thể có tiêu chí cao nhất.
2. Nếu hai biến thể chênh **< 0,005**, chọn biến thể **ít cột hơn**; nếu vẫn hoà, chọn biến thể **không có `g_*`**.
3. **Họ mô hình:** giữ MLP nếu trung bình net của nó nằm trong **0,01** so với họ tốt nhất; còn không thì ghi họ tốt nhất nhưng vẫn triển khai MLP (vì ONNX đã kiểm chứng), kèm ghi chú.
4. **Cost-sensitive:** dùng nếu nó tăng tiêu chí **≥ 0,005** so với bản không dùng, trên cùng biến thể.
5. Ghi quyết định vào `docs/results/decision_variant.md`, **kèm một khối JSON** ở cuối file:
   ```json
   {"variant": "V1a", "family": "mlp", "cost_sensitive": false,
    "criterion_mean_net": 0.0, "n_graphs": 9, "notes": "..."}
   ```
   S08 đọc khối JSON này.
- [x] Nêu thêm (không dùng để chọn): số đồ thị có net > 1 của biến thể được chọn so với mô hình trong cùng đồ thị (V0); chênh lệch trung bình; đồ thị nào thua nhiều nhất.

## Tiêu chí hoàn thành

- [x] `logo_dev.md` có bảng 9 đồ thị × (biến thể, họ) với net, CI, baseline, oracle; kèm cột mô hình trong cùng đồ thị.
- [x] `decision_variant.md` có quyết định và khối JSON; ghi rõ quy tắc nào quyết định.
- [x] Có ablation đầy đủ và các hình.
- [x] `S04b_REPORT.md` có 5 con số nhắn gọn: trung bình net gộp so với trong-đồ-thị, số đồ thị net>1, F100 trung bình, N đích cần để gộp ≈ trong-đồ-thị, biến thể được chọn.

## Gợi ý diễn giải (để báo cáo, không phải kết luận định sẵn)

- Nếu gộp **không** có net>1 ở đồ thị nào: ghi kết quả âm thẳng thắn (điều phối đã dự liệu: cổng G3 — vẫn tiếp tục).
- Nếu `Z0` kém nhiều so với `F100`: nút thắt là chọn baseline, không phải mô hình; nói rõ.
