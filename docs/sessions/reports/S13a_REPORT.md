# S13a — báo cáo

**Trạng thái: DONE**
**Cập nhật lần cuối:** 2026-12-16 18:59 +07:00

## 1. Tóm tắt (3–6 dòng)

Phiên S13a đã hoàn thành việc viết lại và mở rộng các vùng được giao trong `docs/BAO_CAO_RoutePick.md` — gồm toàn bộ phần **Mở đầu**, **Chương 1**, **Chương 2**, **Phụ lục A** và **Phụ lục B** — bằng công cụ `edit` từng đoạn mà không chạm vào `TÓM TẮT`, Chương 3, Chương 4, Kết luận hay Phụ lục C. Nội dung đã phản ánh đầy đủ thiết kế v2 theo `docs/PIPELINE_FREEZE_V2.md` và `ml/freeze_v2.json` (9 vùng đô thị cắt theo bbox với 7 vùng hoạt động trong `ALL`, 4 tập truy vấn `dev/hold1/hold2/hold2u`, khoá đo + canary + phương pháp chẩn đoán lệch phiên, biến thể đóng băng `V2` 23 cột, giao thức LOGO `Z0/F100/F+`, hai mốc `B_dev`/`B_hold` cùng quy tắc headline bảo thủ, cổng tuyến tính `G2_pooled`, dự báo hoà vốn `P1/P2`, thí nghiệm ALT lỗi thời và bộ 8 tệp kiểm thử `pytest`) mà **không chứa bất kỳ số liệu kết quả đánh giá cuối v2 nào**. Đã kiểm định tự động toàn bộ công thức LaTeX với bảng `LATEX` của `scripts/build_vku_report.py` (0 lệnh lạ, 0 lỗi cột bảng) và xuất 59 mục truy vết số liệu vào `docs/results/claims_report_a.json`.

## 2. Số quan trọng

| Chỉ số | Giá trị | Nguồn (file) |
|---|---|---|
| Số vùng đô thị cắt theo bbox khảo sát / hoạt động (`ALL`) | 9 vùng khảo sát (17.204–297.114 đỉnh); 7 vùng hoạt động (24.576–297.114 đỉnh) | `ml/graphs.py`, `docs/results/new_graphs_summary.md`, `data/processed/*_graph.json` |
| Bốn tập truy vấn (`dev`, `hold1`, `hold2`, `hold2u`) | `3.000` (seed `42`), `2.000` (seed `2027`), `2.000` (seed `3031`), `1.000` uniform (seed `3032`) | `docs/PIPELINE_FREEZE_V2.md`, `ml/freeze_v2.json` |
| Biến thể đặc trưng đóng băng v2 | `V2` (`23` cột = `11` `V1_BASE` + `7` `s_*` + `log_euclidean` + `4` `g_*`) | `pipeline/features_v2.py`, `ml/freeze_v2.json` |
| Cổng chi phí đóng băng v2 | `G2` (`G2_pooled`, `7` cột Ridge thuần NumPy, ngưỡng `θ = 1,5779 ms`, chi phí `3,095 µs`) | `docs/results/decision_gate.md`, `ml/freeze_v2.json` |
| Chi phí quyết định đóng băng v2 (Quy tắc D8) | `108,8347 µs/lần gọi` (`42,7827 µs` ONNX đơn dòng + `66,0520 µs` trích đặc trưng lô 300 dòng) | `docs/results/overhead_v2.json`, `ml/freeze_v2.json` |
| Bộ kiểm thử tự động `pytest` | `8` tệp kiểm thử (`21 passed` khi chạy `python -m pytest -q`) | `tests/` |
| Số mục truy vết trong `claims_report_a.json` | `59` mục (định dạng `{"id","value","text","source"}`) | `docs/results/claims_report_a.json` |

## 3. File đã tạo / sửa

- `docs/BAO_CAO_RoutePick.md` — cập nhật Mở đầu (Mục 1–5), Chương 1 (Mục 1.1–1.3, 1.5, 1.7, 1.8), Chương 2 (Mục 2.1–2.9), Phụ lục A và Phụ lục B (chỉ dùng `edit` trong đúng vùng sở hữu).
- `docs/results/claims_report_a.json` — tạo mới danh sách 59 con số thiết kế/dữ liệu/tham số đóng băng xuất hiện trong vùng của S13a kèm nguồn truy vết.
- `docs/sessions/S13a_bao_cao_mo_dau_ch12.md` — đánh dấu hoàn thành toàn bộ danh sách công việc và tiêu chí.
- `docs/sessions/reports/S13a_REPORT.md` — báo cáo tổng kết phiên S13a.

### 3.1. Chi tiết các mục đã sửa trong `docs/BAO_CAO_RoutePick.md`

1. **Mở đầu:**
   - `Mục 1 (Lý do chọn đề tài)`: chuẩn hoá thuật ngữ sang *vùng đô thị cắt theo hộp giới hạn kinh vĩ độ (bbox)*, mở rộng câu hỏi nghiên cứu sang huấn luyện gộp đa vùng.
   - `Mục 2 (Mục tiêu)`: bổ sung 4 mục tiêu v2 (huấn luyện gộp đa vùng với đặc trưng không phụ thuộc quy mô; ALT dưới landmark lỗi thời; dự báo hoà vốn từ mẫu thử pilot; đánh giá đóng băng lần hai trên các vùng mới và tập `hold2`/`hold2u`).
   - `Mục 3 (Đối tượng và phạm vi)`: nêu rõ 9 vùng khảo sát (17.204–297.114 đỉnh) và quy tắc sàng lọc ngưỡng 25.000 đỉnh giữ 7 vùng hoạt động; hai thế hệ holdout (`hold1` và `hold2`/`hold2u`); hai chế độ trọng số thời gian (`tpeak`, `tinc`) chỉ dành cho thí nghiệm ALT.
   - `Mục 4 (Đóng góp)`: viết lại 6 đóng góp phương pháp và hệ thống phản ánh v2 mà **không nêu số kết quả thực nghiệm** (để S13c điền số ở Tóm tắt và Kết luận).
   - `Mục 5 (Bố cục)`: giữ 4 chương và 3 phụ lục, cập nhật mô tả nội dung từng chương theo cấu trúc mới.
2. **Chương 1:**
   - `Mục 1.1 & 1.2`: chuẩn hoá ký hiệu toán học theo bảng `LATEX` của `scripts/build_vku_report.py`, bỏ in đậm tuỳ ý ở đầu đoạn.
   - `Mục 1.3`: thêm đoạn phân tích bài toán chọn thuật toán qua nhiều miền đồ thị đường bộ (cross-domain / cross-graph) và mâu thuẫn giữa tính vô hướng không phụ thuộc quy mô với tín hiệu độ đắt tuyệt đối; đánh dấu `[CẦN TRÍCH DẪN]`.
   - `Mục 1.5`: thêm đoạn giải thích và **chứng minh một dòng** tính nhất quán cũng như tính không vượt quá đường đi ngắn nhất của cận dưới ALT dùng landmark thông thoáng lỗi thời ($h_{stale}(u) - h_{stale}(v) \le w(u, v) \le w'(u, v)$) khi mọi cạnh chỉ tăng trọng số.
   - `Mục 1.7 & 1.8`: giữ cổng khoảng cách cố định 10 km (`G1`) và bổ sung mô tả lý thuyết cổng hồi quy tuyến tính suy ra từ phân tích hoà vốn (`G2`, được chọn theo `decision_gate.md`, cùng biến thể đối chứng `G3` không được chọn); cập nhật đoạn khoảng trống nghiên cứu.
3. **Chương 2:**
   - `Mục 2.1 & 2.2`: tổng quát hoá luồng cổng chi phí và nâng sơ đồ kiến trúc văn bản lên 5 tầng có Tầng 2 kiểm soát đo (khoá đo `lock.ps1` + kiểm định canary đầu–cuối cửa sổ).
   - `Mục 2.3`: giữ/làm rõ trọng số cạnh là `length` cộng dồn từ `pyrosm` (không phải haversine); lập **Bảng 2.1** mới gồm đủ 9 vùng cắt theo bbox, giải thích quy tắc sàng lọc 25.000 đỉnh và 3 vùng Hà Nội lồng nhau (`ha_noi` ⊂ `ha_noi_big` ⊂ `vn_north`); lập **Bảng 2.2** mới cho 4 loại tập truy vấn (`dev`, `hold1`, `hold2`, `hold2u`) cùng hai chế độ `stratified` và `uniform`.
   - `Mục 2.4`: bổ sung cơ chế khoá đo cách ly tiến trình (`.bench_lock` độc quyền, `.heavy_lock` chia sẻ, nguồn AC, `SCHEME_MIN`), kiểm định canary 200 truy vấn (ngưỡng nội phiên 10%, cảnh báo liên phiên 15%), kiểm chứng tương đương `routepick_bench_v2.exe`, và phương pháp chẩn đoán lệch phiên đo (`session_drift.md` ở dạng phương pháp + tập `dev500_in_hold2_window`).
   - `Mục 2.5`: định nghĩa 7 cột chuẩn hoá không phụ thuộc quy mô `s_*`, 4 cột ngữ cảnh đồ thị `g_*` (và 2 cột phụ trợ), lập **Bảng 2.3** so sánh 4 biến thể `V0, V1, V1a, V2`, ghi nhận `V2` (23 cột) là biến thể đóng băng theo `ml/freeze_v2.json` (không nêu số LOGO).
   - `Mục 2.6`: trình bày kiến trúc MLP `64–32` + `StandardScaler`, cơ chế trọng số nhạy chi phí (`cost_sensitive = false` theo `ml/freeze_v2.json`), huấn luyện gộp LOGO 18.000 mẫu nguồn và 3 chế độ chuyển giao `Z0`, `F100`, `F+(N)`.
   - `Mục 2.7`: xoá hoàn toàn câu mâu thuẫn cũ về baseline; định nghĩa tường minh `B_dev` và `B_hold`, công thức headline bảo thủ $\min(net(B_{dev}), net(B_{hold}))$, chi phí quyết định v1 (`51 µs`) và v2 (`108,8347 µs` + `3,095 µs` cổng theo Quy tắc D8), cùng công thức phân tích hoà vốn.
   - `Mục 2.8`: trình bày chi tiết `G0`, `G1` (10 km), `G2` (`G2_pooled`, 7 cột Ridge thuần NumPy, ngưỡng `1,5779 ms`, chi phí `3,095 µs` — cổng đóng băng v2 theo `decision_gate.md`) và `G3` (`2,288 µs` — không đạt quy tắc chấp nhận).
   - `Mục 2.9`: mô tả đầy đủ bộ 8 tệp kiểm thử tự động `pytest` trong `tests/` thay cho câu "chưa có unit test tự động"; nêu kỷ luật đóng băng hai lần (`freeze-v1`, `freeze-v2`) và nguyên tắc chấm `hold2` đúng một lần; trình bày phương pháp dự báo hoà vốn từ mẫu thử (`P1`, `P2` và hai đối chứng) cùng thiết kế thí nghiệm 6 tổ hợp ALT lỗi thời (`tpeak`, `tinc`).
4. **Phụ lục A & Phụ lục B:**
   - `Phụ lục A`: cập nhật cây thư mục kho mã (không đưa `docs/sessions`) và đầy đủ chuỗi lệnh dòng lệnh tái lập thực nghiệm v2 (`build_graph.py`, `graph_features.py`, `generate_queries.py --mode`, `s09_hold2_tools.py`, `run_bench_batch.ps1`, `ml/pooled.py`, `ml/gate.py`, `ml/breakeven.py`, `measure_overhead_v2.py`, `final_eval_v2.py`, `deploy_models_v2.py`, `pytest`).
   - `Phụ lục B`: đánh số chính thức **Bảng B.1** (danh mục đầy đủ 38 cột gốc + 7 cột `s_*` + 6 cột `g_*`) và **Bảng B.2** (ma trận thành phần cột của `V0, V1, V1a, V2` và cổng `G2`).

### 3.2. Bảng ánh xạ đánh số lại bảng / hình trong vùng của S13a

| Vị trí | Số hiệu cũ | Số hiệu mới | Thay đổi và ghi chú |
|---|---|---|---|
| Chương 1 (Mục 1.2) | `Bảng 1.1` | `Bảng 1.1` | Giữ nguyên số hiệu và nội dung. |
| Chương 2 (Mục 2.3) | `Bảng 2.1` (4 đồ thị) | `Bảng 2.1` (9 vùng cắt theo bbox) | Giữ số hiệu `Bảng 2.1`, mở rộng lên 9 vùng kèm trạng thái sàng lọc. |
| Chương 2 (Mục 2.3) | *(chưa có)* | `Bảng 2.2` | Chèn mới bảng tổng hợp 4 loại tập truy vấn (`dev`, `hold1`, `hold2`, `hold2u`). |
| Chương 2 (Mục 2.5) | `Bảng 2.2` (3 nhóm đặc trưng v1) | `Bảng 2.3` (4 biến thể `V0..V2`) | Nội dung 3 nhóm gốc đưa vào đoạn mở đầu Mục 2.5; bảng ở Mục 2.5 đánh số thành `Bảng 2.3`. |
| Phụ lục B | *(bảng không có chú thích)* | `Bảng B.1`, `Bảng B.2` | Thêm chú thích chuẩn `**Bảng B.1.**` và `**Bảng B.2.**` để `build_vku_report.py` tự đưa vào Danh mục bảng. |
| Toàn vùng S13a | *(không có hình)* | *(không có hình)* | Không thay đổi số thứ tự hình nào của báo cáo. |

## 4. Tiêu chí hoàn thành

- [x] Vùng của S13a không còn câu mâu thuẫn về baseline (đã viết lại hoàn toàn ở Mục 2.7 với `B_dev` và `B_hold`), không còn câu sai về haversine (Mục 2.3 ghi rõ trọng số là `length` cộng dồn của `pyrosm`), không còn gọi sai là "đồ thị thành phố" (chuẩn hoá thành *vùng đô thị cắt theo bbox*), không còn từ "định luật" (dùng thống nhất *phân tích hoà vốn*) và không còn câu "chưa có unit test" (đã kiểm chứng bằng script kiểm toán tự động: 0 vi phạm).
- [x] Mọi con số trong vùng của S13a đều có nguồn truy vết trong `docs/results/claims_report_a.json` (59 mục); hoàn toàn không sử dụng số liệu kết quả đánh giá cuối v2; mọi công thức `$...$` / `$$...$$` chỉ dùng lệnh trong bảng `LATEX` của `scripts/build_vku_report.py` (0 lệnh lạ).
- [x] `S13a_REPORT.md` đã liệt kê đầy đủ các mục đã sửa, bảng ánh xạ đánh số lại bảng, danh sách tham chiếu chéo/lưu ý cho S13b–S13c–S15 và vị trí `[CẦN TRÍCH DẪN]`.

## 5. Lệch so với kế hoạch / quyết định đã tự đưa ra

- **Thống nhất cách trình bày "9 vùng khảo sát, 7 vùng hoạt động (`ALL`)":** Đề bài S13a (viết trước khi S02 chạy) nhắc tới "chín vùng đô thị cắt theo bbox", trong khi kết quả thực tế của S02 (`docs/results/new_graphs_summary.md`) và cấu hình đóng băng S08 (`docs/PIPELINE_FREEZE_V2.md`, `ml/freeze_v2.json`) đã loại 2 vùng dưới ngưỡng 25.000 đỉnh (`can_tho` 17.204 đỉnh, `nha_trang` 18.505 đỉnh) theo quy tắc đăng ký trước, giữ 7 vùng trong `ml.graphs.ALL`. Để khớp chính xác cả đề bài S13a lẫn dữ liệu đóng băng cho S10/S13b, Mở đầu (Mục 3) và Chương 2 (Mục 2.3, Bảng 2.1) trình bày đầy đủ cả 9 vùng đã dựng và nêu rõ trạng thái sàng lọc (7 vùng hoạt động trong `ALL`, 2 vùng khảo sát bị loại).
- **Tránh dùng `\frac` có ngoặc nhọn lồng nhau và `\dfrac` trong công thức:** Khi đọc `scripts/build_vku_report.py`, nhóm phát hiện `LATEX` ánh xạ `\dfrac` sang chuỗi rỗng `""` (làm mất dấu chia `/` khi xuất sang DOCX) và biểu thức chính quy `\frac\{([^{}]*)\}\{([^{}]*)\}` không khớp khi tử/mẫu có chỉ số dưới dạng `_{base}`. Do đó, toàn bộ phân số có chỉ số dưới trong Chương 2 được viết bằng dấu `/` tường minh kèm `\big( ... \big)` để hiển thị chính xác tuyệt đối cả trong Markdown lẫn DOCX/PDF.

## 6. Vấn đề cho phiên điều phối (tham chiếu chéo và `[CẦN TRÍCH DẪN]`)

1. **Tham chiếu chéo sang vùng của S13b và S13c:**
   - Đã quét toàn văn `docs/BAO_CAO_RoutePick.md`: hiện tại Chương 3, Chương 4, Kết luận và Phụ lục C **không có** chỗ nào gọi `Bảng 2.1` hay `Bảng 2.2` cũ; Chương 3 chỉ tham chiếu `Mục 2.3` (trọng số và tỉ số $r_{\min}$) và `Mục 2.5` (cận dưới landmark hai chiều), cả hai mục này đều giữ nguyên số hiệu và nội dung tương ứng nên không bị gãy tham chiếu.
   - Khi S13b viết Chương 3 và muốn dẫn chiếu sang Chương 2, sử dụng số hiệu mới: `Bảng 2.1` (9 vùng đô thị cắt theo bbox), `Bảng 2.2` (4 loại tập truy vấn), `Bảng 2.3` (4 biến thể đặc trưng `V0..V2`), `Mục 2.4` (khoá đo, canary, phương pháp chẩn đoán lệch phiên), `Mục 2.7` (`B_dev`, `B_hold`, quy tắc headline và chi phí `108,8347 µs` + `3,095 µs`), `Mục 2.8` (cổng `G2_pooled`), `Mục 2.9` (đóng băng `freeze-v2`, dự báo hoà vốn `P1/P2`, thiết kế ALT lỗi thời).
   - S13b và S13c lưu ý thống nhất diễn đạt về số đồ thị: **9 vùng khảo sát, 7 vùng đạt chuẩn đưa vào `ml.graphs.ALL`** (không viết "9 đồ thị trong hold2" nếu S09/S10 chỉ chấm 7 vùng trong `ml/freeze_v2.json["graphs"]`).
2. **Hai vấn đề vệ sinh văn bản ngoài vùng sửa của S13a (chuyển giao cho S13c / S15):**
   - Ngay trước `## TÀI LIỆU THAM KHẢO` (ngoài vùng sửa của S13a) đang có 7 dòng ký tự rác giao diện (``, ``, ``, ``, ``, `4 minutes ago`, ``) tồn tại sẵn từ bản cũ. S13c khi biên tập Kết luận / Tài liệu tham khảo cần xoá bỏ các dòng này.
   - Cuối tệp `docs/BAO_CAO_RoutePick.md`, thứ tự hiện tại đang là `## PHỤ LỤC A` → `## PHỤ LỤC C` → `## PHỤ LỤC B` (do S13a không được phép động vào `PHỤ LỤC C`). S13c hoặc S15 nên chuyển khối `## PHỤ LỤC B` lên trước `## PHỤ LỤC C` để Danh mục bảng theo đúng thứ tự `Bảng B.1, Bảng B.2, Bảng C.1`.
3. **Danh sách đánh dấu `[CẦN TRÍCH DẪN]` (1 vị trí):**
   - Tại **Chương 1 — Mục 1.3 (`### 1.3. Bài toán chọn thuật toán`, đoạn cuối)**: câu mở đầu đoạn bàn về thách thức dịch chuyển phân phối khi huấn luyện gộp và chuyển giao bộ chọn thuật toán qua nhiều miền đồ thị có quy mô khác nhau đang gắn thẻ `[CẦN TRÍCH DẪN]` cạnh `[2][5][11]`. Phiên điều phối / S15 có thể hoặc bổ sung một tài liệu chuẩn về phân tích không gian bài toán / chuyển giao đa miền trong chọn thuật toán (ví dụ: K. Smith-Miles, J. Lopes, *"Measuring instance difficulty for combinatorial optimization problems,"* Computers & Operations Research, 2012; hoặc với ALT ở Mục 1.5 có thể thêm A. V. Goldberg, C. Harrelson, *"Computing the shortest path: A\* search meets graph theory,"* SODA, 2005), hoặc xoá thẻ `[CẦN TRÍCH DẪN]` nếu xét thấy `[2][5][11]` đã đủ cho phạm vi đồ án.

## 7. Việc người dùng cần làm (nếu có)

- Không có.

## 8. Nếu được gọi tiếp (chỉ khi PARTIAL)

- Không áp dụng (`DONE`).

## 9. Nhật ký

| Ngày giờ | Việc |
|---|---|
| 2026-12-16 12:31 | Đọc `_COMMON.md`, `S13a_bao_cao_mo_dau_ch12.md`, kiểm tra đủ điều kiện đầu vào (`PIPELINE_FREEZE_V2.md`, `ml/freeze_v2.json`, `new_graphs_summary.md`, `label_quality.md`, `decision_gate.md`, `session_drift.md`). |
| 2026-12-16 12:33 | Đọc `scripts/build_vku_report.py`, `scripts/vku_builder.py`, `ml/graphs.py`, `pipeline/features_v2.py`, `pipeline/graph_features.py`, `ml/pooled.py`, `ml/gate.py`, `ml/breakeven.py`, `scripts/run_bench_batch.ps1`, và toàn bộ 9 tệp `data/processed/*_graph.json`. |
| 2026-12-16 18:47 | Kiểm tra lại hiện trạng kho mã sau khi khôi phục phiên (cập nhật thêm `scripts/deploy_models_v2.py` và `tests/test_api_features_v2.py` từ S12), đọc lại `docs/BAO_CAO_RoutePick.md`. |
| 2026-12-16 18:50 | Cập nhật Mở đầu và Chương 1 trong `docs/BAO_CAO_RoutePick.md` bằng `edit`. |
| 2026-12-16 18:53 | Cập nhật Chương 2 (Mục 2.1–2.9, Bảng 2.1–2.3) trong `docs/BAO_CAO_RoutePick.md` bằng `edit`. |
| 2026-12-16 18:55 | Cập nhật Phụ lục A, Phụ lục B (Bảng B.1–B.2) và tạo `docs/results/claims_report_a.json`. |
| 2026-12-16 18:58 | Chạy kiểm toán tự động LaTeX (`0` lệnh ngoài bảng `LATEX`), bảng pipe (`0` lệch cột), từ cấm (`0` vi phạm), chạy `python -m pytest -q` (`21 passed`), hoàn thiện `S13a_REPORT.md` và commit. |
