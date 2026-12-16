# S04b — báo cáo

**Trạng thái: DONE**
**Cập nhật lần cuối:** 2026-12-16 11:36 +07:00

## 1. Tóm tắt (3–6 dòng)

Đã tính đặc trưng cấp đồ thị (`graphfeat`) và chạy toàn bộ thực nghiệm Leave-One-Graph-Out (LOGO) trên tập `dev` của toàn bộ 7 đồ thị đang hoạt động trong `ml.graphs.ALL` (`da_nang`, `ha_noi`, `ha_noi_big`, `vn_north`, `hai_phong`, `hue`, `ho_chi_minh`; 2 đồ thị `can_tho`, `nha_trang` đã bị S02 loại vì < 25.000 đỉnh, không có đồ thị nào bị đánh dấu NGHI NGỜ ở `label_quality.md`).
Áp dụng đúng quy tắc đăng ký trước bằng mã (`scripts/plot_logo.py decide`), biến thể được chọn là **`V2` (23 cột: đặc trưng không phụ thuộc quy mô + `log_euclidean` + 4 cột `g_*`) + `mlp`, `cost_sensitive = false`** theo **Quy tắc 1** (`criterion_mean_net = 0,99866`, cao hơn `V1a` `0,9820` tới `+0,0167`).
Đã hoàn tất thí nghiệm chuyển giao `Z0 / F100 / F+` ($N \in \{100, 300, 1000, 2000\}$) trên `V2 + mlp`, thí nghiệm cắt bỏ nhóm đặc trưng đầy đủ 38 cột (`ablation_v2`), sinh đủ hai biểu đồ PNG và kiểm tra lại toàn bộ kiểm thử đơn vị (`11 passed`). Tất cả tiêu chí hoàn thành đều đạt.

## 2. Số quan trọng

### 2.1. Năm con số nhắn gọn (yêu cầu cốt lõi của S04b)

| STT | Chỉ số | Giá trị | Nguồn (file) |
|---:|---|---|---|
| 1 | Trung bình net gộp (`V2 + mlp`) so với trong-đồ-thị | **`0,9987` so với `1,0274`** (trong-đồ-thị `V0`, hiệu `-0,0287`; so với trong-đồ-thị `V2` `1,0158`, hiệu `-0,0172`) | `docs/results/logo_dev.json`, `docs/results/decision_variant.md` |
| 2 | Số đồ thị có `net > 1` (gộp `V2 + mlp`) | **`3/7` đồ thị** (`ha_noi_big` 1,111; `vn_north` 1,035; `ho_chi_minh` 1,012 — so với `4/7` của trong-đồ-thị `V0`) | `docs/results/decision_variant.md` |
| 3 | `F100` trung bình (`V2 + mlp`, 100 truy vấn pilot chỉ chọn baseline) | **`0,9976`** (tăng `+0,0226` so với `Z0 = 0,9750`; chọn đúng `B_dev` trên `6/7` đồ thị so với `3/7` của `Z0`) | `docs/results/logo_dev_transfer.json` |
| 4 | Số truy vấn đích `N` cần để gộp `F+(N)` ≈ trong-đồ-thị | **`N = 300`** tiệm cận trong-đồ-thị `V2` trong khoảng `0,0058` (`1,0100` vs `1,0158`); **`N = 2000`** chênh `< 0,005` (`1,0116` vs `1,0158`, vẫn thấp hơn trong-đồ-thị `V0` 38 cột `0,0158`) | `docs/results/logo_dev_transfer.json` |
| 5 | Biến thể & cấu hình được chọn cho `freeze-v2` | **`V2` + `mlp`, `cost_sensitive = false`** (Quy tắc 1; `histgb` đạt `0,9998`, hơn `mlp` `0,0012 ≤ 0,01` nên giữ `mlp`) | `docs/results/decision_variant.md` |

### 2.2. Bảng đặc trưng cấp đồ thị `g_*` (`seed = 7`, 500 cặp cách nhau ≥ 100 m)

| Đồ thị | Trạng thái | Số đỉnh | Số cạnh | `g_log_n` | `g_mean_edge_len` (m) | `g_oneway_share` | `g_deg3plus_share` | `g_diam_m` (km) | `g_lbtight` | Nguồn |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `da_nang` | `ALL` (cũ) | 24.576 | 64.210 | 10,110 | 102,86 | 0,0665 | 0,6910 | 49,41 | 1,1930 | `data/processed/da_nang_graphfeat.json` |
| `ha_noi` | `ALL` (cũ) | 50.909 | 124.787 | 10,838 | 95,19 | 0,0855 | 0,6220 | 38,79 | 1,2235 | `data/processed/ha_noi_graphfeat.json` |
| `ha_noi_big` | `ALL` (cũ) | 116.073 | 288.443 | 11,662 | 100,54 | 0,0506 | 0,6618 | 61,94 | 1,1824 | `data/processed/ha_noi_big_graphfeat.json` |
| `vn_north` | `ALL` (cũ) | 297.114 | 733.879 | 12,602 | 115,09 | 0,0335 | 0,6699 | 122,89 | 1,1609 | `data/processed/vn_north_graphfeat.json` |
| `hai_phong` | `ALL` (mới) | 30.513 | 70.777 | 10,326 | 119,44 | 0,0472 | 0,5978 | 47,36 | 1,2392 | `data/processed/hai_phong_graphfeat.json` |
| `hue` | `ALL` (mới) | 26.075 | 65.495 | 10,169 | 134,92 | 0,0331 | 0,6873 | 66,06 | 1,1757 | `data/processed/hue_graphfeat.json` |
| `ho_chi_minh` | `ALL` (mới) | 82.451 | 189.995 | 11,320 | 81,64 | 0,0794 | 0,5630 | 42,69 | 1,1810 | `data/processed/ho_chi_minh_graphfeat.json` |
| `can_tho` | Loại ở S02 | 17.204 | 42.870 | 9,753 | 282,91 | 0,0568 | 0,6537 | 68,56 | 1,2744 | `data/processed/can_tho_graphfeat.json` |
| `nha_trang` | Loại ở S02 | 18.505 | 44.103 | 9,826 | 115,65 | 0,0579 | 0,6061 | 57,35 | 1,2594 | `data/processed/nha_trang_graphfeat.json` |

- **Nhận xét phân bố `g_*`:** Trên 7 đồ thị đang hoạt động (`ALL`), ba đặc trưng `g_log_n` (`10,110–12,602`, hơn 12 lần quy mô đỉnh), `g_mean_edge_len` (`81,64–134,92 m`, chênh 1,65 lần giữa lõi đô thị dày đặc `ho_chi_minh` và vùng mở rộng `hue`) và `g_oneway_share` (`0,0331–0,0855`, chênh 2,58 lần) phân tách rõ cấu trúc mạng đường. Riêng **`g_lbtight` biến thiên trong dải khá hẹp `[1,1609; 1,2392]`** (trung bình `1,1937`, độ lệch chuẩn `0,0277`, hệ số biến thiên `CV ≈ 2,3%` — cần ghi chú theo mục 1 của S04b); tuy nhiên thứ tự giá trị vẫn phản ánh hợp lý mức độ vòng vèo do chia cắt sông/cảng (`hai_phong` `1,2392`, `ha_noi` `1,2235` cao hơn mạng liên tỉnh `vn_north` `1,1609`).

### 2.3. Tổng hợp LOGO trên 7 đồ thị `dev` (cổng 10 km, `c = 0,051 ms`, theo `B_dev`)

| Biến thể | Số cột | `logreg` (CS=0) | `mlp` (CS=0) | `histgb` (CS=0) | `rf` (CS=0) | `mlp` (CS=1) | `histgb` (CS=1) | Nguồn |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `V0` | 38 | 0,9064 (1/7) | 0,9219 (2/7) | 0,9213 (2/7) | 0,9250 (2/7) | 0,9183 (2/7) | 0,9163 (2/7) | `logo_dev.json`, `logo_dev_cs.json` |
| `V1` | 18 | 0,9838 (1/7) | 0,9760 (2/7) | 0,9847 (3/7) | 0,9768 (2/7) | 0,9654 (2/7) | 0,9755 (3/7) | `logo_dev.json`, `logo_dev_cs.json` |
| `V1a` | 19 | 0,9880 (3/7) | 0,9820 (2/7) | 0,9796 (3/7) | 0,9732 (2/7) | 0,9812 (2/7) | 0,9716 (2/7) | `logo_dev.json`, `logo_dev_cs.json` |
| **`V2`** | **23** | 0,9020 (2/7) | **0,9987 (3/7)** | 0,9998 (3/7) | 0,9597 (2/7) | 0,9970 (3/7) | 0,9958 (3/7) | `logo_dev.json`, `logo_dev_cs.json` |

### 2.4. Diễn giải kết quả thực nghiệm (theo gợi ý mục cuối S04b)

1. **Hiệu lực của chuẩn hoá quy mô và ngữ cảnh đồ thị:** Biến thể `V0` (38 cột gốc chứa mét tuyệt đối) sụp đổ khi chuyển giao giữa các đồ thị khác quy mô (`mean_net = 0,9219` với MLP, thua mô hình trong-đồ-thị `-0,1055`). Loại bỏ quy mô tuyệt đối (`V1`: `0,9760`), bổ sung `log_euclidean` (`V1a`: `0,9820`) và đặc biệt là thêm 4 đặc trưng ngữ cảnh đồ thị `g_*` (`V2`: `0,9987`) thu hẹp hơn 83% khoảng cách so với mô hình trong-đồ-thị `V2` (`1,0158`). Mô hình gộp đạt `net > 1` trên cả 3 đồ thị quy mô lớn có headroom dương (`ha_noi_big` `1,111`, `vn_north` `1,035`, `ho_chi_minh` `1,012`), trong khi trên các đồ thị nhỏ dưới ~50k đỉnh (`da_nang`, `hai_phong`, `hue`, `ha_noi`), ngay cả mô hình trong-đồ-thị cũng khó vượt xa ngưỡng hoà vốn do thời gian chạy trung bình rất ngắn (`0,29–0,56 ms`) so với chi phí quyết định `51 µs`. Đồ thị mà mô hình gộp `V2` thua trong-đồ-thị `V0` nhiều nhất là `ho_chi_minh` (`1,012` so với `1,070`, hiệu `-0,058`).
2. **Nút thắt chuyển giao nằm ở việc chọn thuật toán mặc định (`baseline_hat`) khi cổng đóng:** Khoảng chênh giữa `Z0` (`0,9750`, đoán đúng `B_dev` chỉ `3/7` đồ thị bằng hồi quy log-runtime gộp) và `F100` (`0,9976`, đoán đúng `B_dev` ở `6/7` đồ thị chỉ bằng 100 truy vấn pilot mà **không huấn luyện lại bộ phân loại**) lên tới `+0,0226`. Vì cổng 10 km giữ ~51%–70% truy vấn đi theo thuật toán mặc định, chọn sai thuật toán mặc định ở `Z0` (như chọn `bidir` thay vì `astar` trên `ha_noi_big` làm net tụt từ `1,110` xuống `1,022`, hay chọn `astar` thay vì `bidir` trên `ha_noi` làm net tụt từ `0,987` xuống `0,948`) gây thiệt hại lớn hơn nhiều so với sai số của chính bộ phân loại gộp. Khi thêm truy vấn đích vào huấn luyện (`F+`), `mean_net` vượt `1,000` ngay từ `N = 100` (`1,0030`) và đạt `1,0100` ở `N = 300`.
3. **Ablation 38 cột (`ablation_v2`, đã sửa đủ 16 cột `lm_k`):** Trên cả 7 đồ thị, nhóm `landmark` (22 cột) đơn lẻ luôn vượt xa `geometry` (6 cột) hoặc `graph` (10 cột) đơn lẻ (ví dụ trên `ha_noi_big`: net 10 km `landmark` đạt `1,103` so với `geometry` `1,045` và `graph` `1,054`; trên `ho_chi_minh`: `landmark` `1,042` so với `graph` `0,976`). Tổ hợp `geometry+landmark` (28 cột) hoặc `all` (38 cột) đạt hiệu năng cao nhất trên mọi đồ thị.

## 3. File đã tạo / sửa

- `scripts/plot_logo.py` — Script áp dụng quy tắc chọn biến thể đăng ký trước (`decide`) và sinh hai biểu đồ tổng hợp LOGO & đường cong học chuyển giao (`figures`).
- `docs/results/logo_dev.json`, `docs/results/logo_dev.md` — Kết quả LOGO lưới chính `4 biến thể × 4 họ mô hình` (không cost-sensitive) trên 7 đồ thị `ml.graphs.ALL`.
- `docs/results/logo_dev_cs.json`, `docs/results/logo_dev_cs.md` — Kết quả LOGO cost-sensitive cho `mlp` và `histgb` trên 4 biến thể.
- `docs/results/logo_dev_transfer.json`, `docs/results/logo_dev_transfer.md` — Kết quả chuyển giao `Z0 / F100 / F+(100, 300, 1000, 2000)` cho `V2 + mlp`.
- `docs/results/ablation_v2.json`, `docs/results/ablation_v2.md` — Kết quả cắt bỏ nhóm đặc trưng đầy đủ 38 cột (gồm đủ 16 cột `lm_k`) trên 7 đồ thị.
- `docs/results/decision_variant.md` — Tài liệu quyết định biến thể kèm bảng đối chiếu và khối JSON cuối file cho S08.
- `docs/figures/logo_net_by_graph.png` — Biểu đồ cột so sánh net speedup theo từng đồ thị của `V0, V1, V1a, V2` gộp với trong-đồ-thị `V0`.
- `docs/figures/learning_curve_target_queries.png` — Đường cong học trung bình net theo số truy vấn đích $N \in \{100, 300, 1000, 2000\}$ đối chiếu `Z0`, `F100` và trong-đồ-thị.
- `data/processed/{hai_phong,hue,ho_chi_minh,can_tho,nha_trang}_graphfeat.json` (và cập nhật timestamp cho 4 đồ thị cũ) — Đặc trưng cấp đồ thị trong `data/processed/` (git-ignored).
- `docs/sessions/S04b_ml_chay_day_du.md` — Đánh dấu hoàn thành tất cả các mục công việc và tiêu chí.
- `docs/sessions/reports/S04b_REPORT.md` — Báo cáo tổng kết phiên S04b.

## 4. Tiêu chí hoàn thành

- [x] `logo_dev.md` có bảng toàn bộ đồ thị trong `ml.graphs.ALL` (7 đồ thị) × (biến thể, họ) với net, CI, baseline, oracle; kèm cột mô hình trong cùng đồ thị (`docs/results/logo_dev.md`, 112 dòng chi tiết + 16 dòng tổng hợp).
- [x] `decision_variant.md` có quyết định (`V2` + `mlp`, `cost_sensitive = false`) và khối JSON hợp lệ ở cuối file; ghi rõ quy tắc quyết định là **Quy tắc 1** (`docs/results/decision_variant.md`).
- [x] Có ablation đầy đủ 38 cột (`docs/results/ablation_v2.json`, `docs/results/ablation_v2.md`) và đủ hai hình (`docs/figures/logo_net_by_graph.png`, `docs/figures/learning_curve_target_queries.png`).
- [x] `S04b_REPORT.md` có đủ 5 con số nhắn gọn tại Mục 2.1, bảng `g_*` kèm ghi chú `g_lbtight` tại Mục 2.2, và kiểm thử `pytest` đạt `11 passed`.

## 5. Lệch so với kế hoạch / quyết định đã tự đưa ra

- **Số lượng đồ thị trong `ml.graphs.ALL` là 7 thay vì 9:** Do phiên S02 đã loại `can_tho` (17.204 đỉnh) và `nha_trang` (18.505 đỉnh) khỏi `ml.graphs.NEW` và `ml.graphs.ALL` theo quy tắc ngưỡng 25.000 đỉnh (và S03 chỉ đo `dev_runs`/`dev_feat` cho 3 đồ thị mới đạt chuẩn là `hai_phong`, `hue`, `ho_chi_minh`), mọi lệnh `--graphs all` trong S04b chạy trên đúng **7 đồ thị hoạt động** của registry (`n_graphs = 7` trong khối JSON cho S08). Riêng `graphfeat` vẫn được tính bổ sung cho cả `can_tho` và `nha_trang` trong `data/processed/` để đảm bảo đủ tệp nếu cần tra cứu.
- Không cần sửa bất kỳ dòng mã nào trong `ml/pooled.py` (mã của S04a chạy trơn tru cho toàn bộ lưới `rf`, `cost-sensitive` và `transfer`).

## 6. Vấn đề cho phiên điều phối

- Không có vấn đề chặn. Khối JSON cuối file `docs/results/decision_variant.md` đã sẵn sàng cho **S08 (`freeze-v2`)** và **S07** (nếu S07 đối chiếu biến thể được chọn `V2`).
- Lưu ý cho S08: `n_graphs` trong khối JSON là `7` (khớp với `len(ml.graphs.ALL)` hiện tại).

## 7. Việc người dùng cần làm (nếu có)

- Không có.

## 9. Nhật ký

| Ngày giờ | Việc |
|---|---|
| 2026-12-15 22:56 | Kiểm tra điều kiện đầu vào (S03 DONE, S04a DONE, `label_quality.md` không có đồ thị NGHI NGỜ); viết `scripts/plot_logo.py` và xếp hàng `lock.ps1 heavy-start S04b` sau cửa sổ đo của `S06`. |
| 2026-12-15 23:02–23:49 | Giữ khoá `heavy S04b`; tính `graphfeat`, chạy xong lưới chính `logo_dev` (`4 biến thể × 4 họ`), lưới `logo_dev_cs` (`4 biến thể × 2 họ`) và `ablation_v2` (7 đồ thị, 38 cột); nhả khoá `heavy-end S04b`. |
| 2026-12-16 11:32 | Chạy `python scripts/plot_logo.py decide` → chọn `V2 + mlp, cost_sensitive = false` (Quy tắc 1). |
| 2026-12-16 11:32–11:34 | Bọc khoá `heavy S04b`, chạy `transfer` (`Z0 / F100 / F+` với $N \in \{100, 300, 1000, 2000\}$) cho `V2 + mlp` và sinh hai biểu đồ PNG; nhả khoá `heavy-end S04b`. |
| 2026-12-16 11:35–11:37 | Tính bổ sung `graphfeat` cho `can_tho, nha_trang`, chạy `python -m pytest -q` (`11 passed`), hoàn thiện `S04b_REPORT.md` và commit các tệp thuộc quyền sở hữu của S04b. |
