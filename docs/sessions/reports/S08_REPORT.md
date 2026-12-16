# S08 — báo cáo

**Trạng thái: DONE**
**Cập nhật lần cuối:** 2026-12-16 12:18 +07:00

## 1. Tóm tắt (3–6 dòng)

Session S08 đã kiểm tra đầy đủ các điều kiện đầu vào (`decision_variant.md`, `S06_REPORT.md`, `decision_gate.md`, và xác nhận **chưa có hold2** trong toàn bộ thư mục `data/`), đo lại chi phí quyết định của cấu hình được chọn trong cửa sổ khoá đo độc quyền `lock.ps1 bench-start/bench-end S08`, đóng băng toàn bộ cấu hình máy đọc (`ml/freeze_v2.json`) và tài liệu người đọc (`docs/PIPELINE_FREEZE_V2.md`), rồi commit và gắn thẻ Git **`freeze-v2`** (`37d81617e304127268440a211aa27265f79bb280`).
**Quyết định đóng băng cuối cùng cho S10 và S12:**
- **Biến thể đặc trưng:** **`V2`** (23 cột: 11 cột cục bộ/landmark vô hướng gốc + 7 cột `s_*` + `log_euclidean` + 4 cột ngữ cảnh đồ thị `g_*`).
- **Họ mô hình:** **`mlp`** (`StandardScaler` + `MLPClassifier(64, 32)`, `max_iter=1500`, `early_stopping=True`, `seed=42`, **`cost_sensitive = false`**, xuất ONNX `zipmap=False`).
- **Cổng chi phí:** **`G2`** (`G2_pooled` — hồi quy tuyến tính Ridge thuần NumPy dự đoán $\log T_{\text{base}}$, mở cổng khi $\widehat{T}_{\text{base}} > \theta = 1{,}577884\text{ ms}$).
- **Chi phí quyết định (áp dụng Quy tắc D8):** **`model_and_features = 108,8347 µs/lần gọi mô hình`** (`42,7827 µs` ONNX một dòng + `66,0520 µs` trích đặc trưng `CityContext.features` + `add_v2_columns` trên lô 300 truy vấn `ha_noi`; lệch `+113,40% > 20%` so với `51,0 µs` nên đổi sang số đo mới) và **`gate = 3,095 µs/truy vấn`**.
- **Xác nhận tính nguyên vẹn trước đánh giá cuối:** **Chưa có hold2** (`Get-ChildItem data -Recurse -Filter "*hold2*"` trả về rỗng cả trước và sau khi gắn thẻ `freeze-v2`).

## 2. Số quan trọng

| Chỉ số | Giá trị | Nguồn (file) |
|---|---|---|
| Biến thể đặc trưng đóng băng | **`V2`** (`23` cột; LOGO `dev` = `0,99866`, Quy tắc 1) | `docs/results/decision_variant.md`, `ml/freeze_v2.json` |
| Họ mô hình & trọng số chi phí | **`mlp` 64–32**, `StandardScaler`, `cost_sensitive = false`, `seed = 42` | `docs/results/decision_variant.md`, `ml/freeze_v2.json` |
| Cổng chi phí đóng băng | **`G2` (`G2_pooled`)**, 7 cột, $\theta = 1{,}577884\text{ ms}$ (`net_G2 − net_G1 = +0,0069`, CI `[+0,0056; +0,0084]`) | `docs/results/decision_gate.md`, `ml/freeze_v2.json` |
| Độ trễ ONNX một dòng (`V2`, 23 cột, CPU đơn luồng) | **`42,7827 µs`** (trung vị 7 vòng × 300 lần, khớp sklearn `100,0%`; batch 256: `0,6833 µs/dòng`) | `docs/results/overhead_v2.json` |
| Trích đặc trưng trên 300 truy vấn `ha_noi` | **`66,0520 µs/truy vấn`** (`30,3137 µs` `CityContext.features` + `33,4620 µs` `add_v2_columns`; tham khảo trên 3.000 truy vấn: `8,8637 µs/truy vấn`) | `docs/results/overhead_v2.json` |
| Tổng chi phí `model_and_features` & Quy tắc D8 | **`108,8347 µs`** (lệch `+57,8347 µs` = **`+113,40% > 20%`** so với `51,0 µs` → **áp dụng số đo mới làm `c` cho S10**) | `docs/results/overhead_v2.json`, `ml/freeze_v2.json` |
| Chi phí phép cổng `G2` thuần NumPy | **`3,0950 µs/truy vấn`** (trung vị 7 vòng × 10.000 lần, đạt `≤ 5,0 µs`; tham chiếu S07: `2,9532 µs`) | `docs/results/overhead_v2.json`, `ml/freeze_v2.json` |
| Tập đồ thị đóng băng `ml.graphs.ALL` | **7 đồ thị**: `da_nang, ha_noi, ha_noi_big, vn_north, hai_phong, hue, ho_chi_minh` (`can_tho`, `nha_trang` đã loại ở S02 do `< 25k` đỉnh) | `ml/graphs.py`, `ml/freeze_v2.json` |
| Commit & thẻ Git đóng băng | Tag **`freeze-v2`** → commit `37d81617e304127268440a211aa27265f79bb280` | `git tag -l`, `git rev-parse freeze-v2` |
| Kiểm tra tệp `*hold2*` trong `data/` | **`0` tệp** (**chưa có hold2**) | `Get-ChildItem data -Recurse -Filter "*hold2*"` |

## 3. File đã tạo / sửa

- `scripts/measure_overhead_v2.py` — Script đo độ trễ ONNX một dòng (7 vòng × 300 lần sau 50 warm-up, CPU đơn luồng), thời gian trích đặc trưng `CityContext.features` + `add_v2_columns` trên 300 truy vấn `ha_noi`, và độ trễ phép cổng `G2` thuần NumPy, tự bọc khoá `lock.ps1 bench-start/bench-end S08` trong `try/finally` và áp dụng Quy tắc D8.
- `docs/results/overhead_v2.json` — Kết quả chi tiết từng vòng đo, thông số chẩn đoán lô 3.000 dòng và kết luận Quy tắc D8.
- `ml/freeze_v2.json` — Cấu hình đóng băng v2 dạng máy đọc (biến thể `V2`, 23 cột, `mlp`, hệ số đầy đủ của cổng `G2`, `overhead_us`, `baselines`, `seeds`, `transfer`, `breakeven`, `alt`, danh sách 7 đồ thị `ALL` và bảng mã băm SHA256).
- `docs/PIPELINE_FREEZE_V2.md` — Tài liệu đóng băng v2 dạng người đọc bằng tiếng Việt học thuật (đầy đủ 11 mục theo khuôn `PIPELINE_FREEZE.md` và yêu cầu S08, ghi đậm chi phí quyết định mới theo D8, danh sách kết quả bắt buộc báo cáo kể cả âm theo D14, và cam kết trung thực D13).
- `docs/sessions/S08_freeze_v2.md` — Đánh dấu hoàn thành tất cả các mục công việc và tiêu chí.
- `docs/sessions/reports/S08_REPORT.md` — Báo cáo tổng kết phiên S08.

## 4. Tiêu chí hoàn thành

- [x] Tag `freeze-v2` tồn tại; `PIPELINE_FREEZE_V2.md` và `ml/freeze_v2.json` được commit **trước** mọi file hold2 — đã commit tại `37d81617e304127268440a211aa27265f79bb280`, gắn thẻ `freeze-v2` ngay sau commit, và kiểm chứng `Get-ChildItem data -Recurse -Filter "*hold2*"` trả về 0 tệp.
- [x] Chi phí quyết định đã đo và quy tắc D8 đã áp dụng — đo trong khoá độc quyền `bench-start/bench-end S08` khi CPU nền `< 12%` liên tục 30 giây (`docs/results/overhead_v2.json`); do tổng `108,8347 µs` lệch `+113,40% > 20%` so với `51,0 µs`, đã áp dụng `108,8347 µs` làm `overhead_us.model_and_features` và ghi đậm trong `docs/PIPELINE_FREEZE_V2.md`.
- [x] `S08_REPORT.md` nêu quyết định cuối: biến thể (`V2`), họ mô hình (`mlp`, `cost_sensitive = false`), cổng (`G2`), chi phí (`model_and_features = 108,8347 µs`, `gate = 3,095 µs`), và xác nhận **"chưa có hold2"** — trình bày tại Mục 1 và Mục 2 của báo cáo này.

## 5. Lệch so với kế hoạch / quyết định đã tự đưa ra

- **Danh sách `graphs` trong `ml/freeze_v2.json` gồm 7 đồ thị thay vì 9:** Kế thừa trực tiếp từ S02, S03, S04b và S07, `ml.graphs.ALL` hiện có đúng 7 đồ thị đạt ngưỡng $\ge 25.000$ đỉnh (`da_nang`, `ha_noi`, `ha_noi_big`, `vn_north`, `hai_phong`, `hue`, `ho_chi_minh`); hai đồ thị `can_tho` (17.204 đỉnh) và `nha_trang` (18.505 đỉnh) đã bị S02 loại bằng cờ `excluded = True` và không có `dev_runs`/`dev_feat`. Trong `docs/PIPELINE_FREEZE_V2.md` vẫn lập bảng đầy đủ cả 9 slug kèm bbox cuối cùng và trạng thái loại/giữ để minh bạch toàn bộ quy trình.
- **Tương thích khoá cấu hình cổng trong `ml/freeze_v2.json`:** Trường `freeze["gate"]` ghi đồng thời `"type": "G2"` (theo mẫu JSON của S08) và `"gate": "G2"` kèm `"gate_cost_us": 3.095` và toàn bộ hệ số từ `decision_gate.md`. Đã kiểm chứng trực tiếp bằng Python rằng cả `ml.gate.apply_gate(X, km, freeze["gate"])`, `ml.breakeven.compute_gate_mask_for_df(X, km, freeze["gate"])` và `ml.gate.prepare_fast_params(freeze["gate"])` đều đọc mượt mà và trả kết quả trùng khớp 100% (`pytest -q` đạt `17 passed`).
- **Quy ước mã băm `sha256.columns`:** Tính SHA256 (chữ hoa, khớp định dạng `Get-FileHash`) trên chuỗi UTF-8 nối 23 tên cột `V2` bằng dấu phẩy `","`, ghi rõ quy ước tại Mục 11 của `docs/PIPELINE_FREEZE_V2.md`.

## 6. Vấn đề cho phiên điều phối

- **Giải thích vật lý việc Quy tắc D8 kích hoạt (`51,0 µs` → `108,8347 µs`) cho S10 và S13:**
  - Bản thân độ trễ suy luận ONNX một dòng của `V2` (23 cột) **nhanh hơn** v1 (38 cột): **`42,78 µs`** so với `48,1 µs` (`-11,1%`).
  - Tuy nhiên, ở v1 con số `3,0 µs` trích đặc trưng được kế thừa từ thí nghiệm E6 (trước khi có 16 landmark) rồi giữ cố định, trong khi phép đo v2 theo đúng chỉ dẫn S08 đo trực tiếp `(CityContext.features + add_v2_columns) / 300` trên lô 300 truy vấn `ha_noi` (`30,31 + 33,46 = 66,05 µs/truy vấn`), bao gồm chi phí cố định khởi tạo và sao chép `pandas.DataFrame` (~`18 ms`/lần gọi; trên lô 3.000 dòng chi phí phân bổ giảm còn `8,86 µs/truy vấn`, chi phí toán học cận biên mỗi dòng chỉ ~`2,76 µs`).
  - Việc giữ nguyên con số `108,8347 µs` theo đúng Quy tắc D8 đặt ra một phép thử **nghiêm ngặt và bảo thủ hơn gấp đôi** cho S10: mọi đồ thị đạt `net > 1` ở S10 đều vượt qua cả chi phí trích đặc trưng DataFrame Python chưa tối ưu lẫn ONNX cộng chi phí cổng `3,095 µs`. Riêng bước kiểm tra tái hiện v1 trên `hold1` (S10 Mục 1) vẫn dùng `51,0 µs` theo cấu hình v1.
- **Lưu ý cho S09:** S09 sinh và đo `hold2`/`hold2u` cho danh sách đồ thị đóng băng trong `ml/freeze_v2.json["graphs"]` (`ml.graphs.ALL`, gồm **7 đồ thị**).

## 7. Việc người dùng cần làm (nếu có)

- Không có. Phiên S09 có thể bắt đầu ngay bây giờ vì tag `freeze-v2` đã tồn tại và khoá đo hiện rảnh (`BENCH LOCK : none`, `HEAVY LOCK : none`).

## 8. Nếu được gọi tiếp (chỉ khi PARTIAL)

- Không áp dụng (`DONE`).

## 9. Nhật ký

| Ngày giờ | Việc |
|---|---|
| 2026-12-16 12:06 | Đọc `_COMMON.md`, `S08_freeze_v2.md`, kiểm tra điều kiện đầu vào (`decision_variant.md`, `S06_REPORT.md`, `decision_gate.md`, `PIPELINE_FREEZE.md`) và xác nhận 0 tệp `*hold2*` trong `data/`. |
| 2026-12-16 12:10 | Viết `scripts/measure_overhead_v2.py` (tự gọi `lock.ps1 bench-start/bench-end S08` trong `try/finally`). |
| 2026-12-16 12:11 | Đo trong khoá `bench-start/bench-end S08` khi CPU rảnh: ONNX 1 dòng `42,7827 µs`, đặc trưng 300 dòng `66,0520 µs`, tổng `108,8347 µs` (`+113,40% > 20%` → áp dụng D8), cổng `G2` `3,0950 µs`; ghi `docs/results/overhead_v2.json`. |
| 2026-12-16 12:13–12:15 | Tính SHA256 bằng `Get-FileHash`, sinh `ml/freeze_v2.json` và biên soạn `docs/PIPELINE_FREEZE_V2.md`. |
| 2026-12-16 12:17 | Kiểm chứng tích hợp `ml/freeze_v2.json` với `ml.gate` & `ml.breakeven`, chạy `python -m pytest -q` (`17 passed`), xác nhận lại 0 tệp `*hold2*`. |
| 2026-12-16 12:18 | Commit 4 tệp đóng băng (`37d81617e304127268440a211aa27265f79bb280`), gắn thẻ `git tag freeze-v2`, cập nhật `S08_freeze_v2.md` và hoàn thiện `S08_REPORT.md`. |
