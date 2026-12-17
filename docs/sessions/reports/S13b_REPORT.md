# S13b — báo cáo

**Trạng thái: DONE**
**Cập nhật lần cuối:** 2026-12-17 10:33 +07:00

## 1. Tóm tắt (3–6 dòng)

Phiên S13b đã hoàn thành việc viết lại toàn bộ **Chương 3 (`## CHƯƠNG 3. THỰC NGHIỆM VÀ KẾT QUẢ`, Mục 3.1–3.12)** trong `docs/BAO_CAO_RoutePick.md` bằng công cụ `edit` từng đoạn mà không chạm vào bất kỳ vùng nào ngoài Chương 3. Chương 3 mới tích hợp đầy đủ giao thức khoá đo + canary, kiểm chứng `65.000` lượt truy vấn–chế độ 0 sai lệch, độ ổn định nhãn và chẩn đoán lệch phiên đo (`session_drift.md` + `dev500_in_hold2_window`), bảng runtime/nhãn viết lại hoàn toàn từ dữ liệu `dev` 3.000 truy vấn thật (`label_quality.json`), kết quả đóng băng v1 bổ sung `B_hold1`, kết quả xác nhận v2 (`hold2`, `hold2u`, đường cong cơ cấu `mix_reweight` và `p*`), phân tích và dự báo hoà vốn (`P1`, `P2`), đối chiếu cổng chi phí (`G0`, `G1`, `G2`), huấn luyện gộp chuyển giao LOGO (`Z0`, `F100`, `F+`), ablation đầy đủ 38 cột, thí nghiệm 6 tổ hợp ALT lỗi thời, phân rã chi phí suy luận/cổng S08 và kết quả kiểm thử hệ thống 7 vùng của S12, kết thúc bằng đoạn tổng kết 7 câu không dùng từ "định luật". Toàn bộ 17 bảng (`Bảng 3.1`–`Bảng 3.17`) và 12 hình (`Hình 3.1`–`Hình 3.12`) đã được đánh số liên tục, kiểm chứng tồn tại tệp hình, kiểm chứng 0 lỗi LaTeX ngoài bảng `LATEX` của `scripts/build_vku_report.py`, và trích xuất 40 mục số liệu mới vào `docs/results/claims_report_b.json`.

## 2. Số quan trọng

| Chỉ số | Giá trị | Nguồn (file) |
|---|---|---|
| Tổng số lượt kiểm tra đúng đắn `verify` (`mismatches = 0`) | `65.000` lượt (`20k` v1 + `5k` vùng mới + `21k` `hold2/hold2u` + `19k` ALT tĩnh/động) | `hold2_integrity.md`, `new_graphs_summary.md`, `time_weights_setup.md` |
| Độ trùng nhãn chia đôi 11 tập (`7 dev` + `4 hold1`) | `92,30%`–`98,07%` (nhóm mới TB `97,01%`, nhóm cũ TB `94,53%`) | `docs/results/label_quality.md`, `docs/results/label_quality.json` |
| Lệch phiên `ha_noi_big dev` (`bidir` `t_mới/t_cũ` / tỉ lệ đổi nhãn) | S01: `0,644` (`-35,6%`) / `27,33%`; Cửa sổ `hold2` (`dev500`): `0,686` (`-31,4%`) / `30,8%` | `docs/results/session_drift.md`, `docs/results/RESULTS_FINAL_V2.json` |
| Kết quả đóng băng v1 trên `ha_noi_big` (`B_dev` vs `B_hold1`) | `1,089` (`B_dev = astar`) vs **`1,048`** `[1,030; 1,068]` (`B_hold1 = bidir`) | `docs/results/RESULTS_FINAL_V2.json:section1_v1_reproduction` |
| Headline bảo thủ v2 (`hold2` / `hold2u`) trên 3 vùng `> 80k` đỉnh | `ho_chi_minh`: `1,041` / `1,046` · `ha_noi_big`: `1,040` / `1,070` · `vn_north`: `1,028` / `1,051` (`p* = 0,0%`) | `docs/results/RESULTS_FINAL_V2.json:section2_within_graph` |
| Headline bảo thủ v2 (`hold2`) trên 4 vùng `≤ 51k` đỉnh | `da_nang` `0,997` · `ha_noi` `0,994` · `hue` `0,983` · `hai_phong` `0,979` (`p*` không đạt) | `docs/results/RESULTS_FINAL_V2.json:section2_within_graph` |
| Cổng `G2` (`3,095 µs`) so với `G1` 10 km trên `hold2` | Nội vùng: `1,0089` vs `0,9947` (`+0,0142`) · LOGO `F100`: `1,0028` vs `0,9771` (`+0,0258`) | `docs/results/RESULTS_FINAL_V2.json:section5_gates` |
| Chuyển giao LOGO `V2` trên `hold2` (`Z0` / `F100` / `F+(300)` vs Nội vùng) | `0,994` / `1,003` / `1,008` so với `1,009` (so với đơn nguồn v1: `0,820`–`0,962`) | `docs/results/RESULTS_FINAL_V2.json:section3_transfer_logo` |
| Dự báo hoà vốn tại `N = 300` trên 7 vùng chiều dài `hold2` | `P2`: `MAE = 0,0200` (thắng 2 đối chứng), Acc `92,9%` · `P1`: Acc `100,0%`, `MAE = 0,0320` (không thắng `net=1` `0,0223`) | `docs/results/RESULTS_FINAL_V2.json:section6_breakeven` |
| ALT lỗi thời trên `hold2` (`alt_fresh/A*`, `alt_stale` vs `bidir` ở `tpeak`, P5 ML) | `alt_fresh/A* = 5,33×–7,69×`; `alt_stale` chậm hơn `bidir` `1,59×–1,87×` ở `tpeak`; P5 ML `0/6` tổ hợp `net > 1` (`0,942–0,989`) | `docs/results/RESULTS_FINAL_V2.json:section7_alt_hold2` |
| Số mục truy vết mới trong `claims_report_b.json` | `40` mục (100% khớp chuỗi trong `docs/BAO_CAO_RoutePick.md`) | `docs/results/claims_report_b.json` |

## 3. File đã tạo / sửa

- `docs/BAO_CAO_RoutePick.md` — viết lại toàn bộ Chương 3 (Mục 3.1–3.12, Bảng 3.1–3.17, Hình 3.1–3.12 và đoạn tóm tắt cuối chương).
- `docs/results/claims_report_b.json` — tạo mới 40 mục số liệu bổ sung của Chương 3 theo chuẩn `{"id","value","text","source"}`.
- `docs/sessions/S13b_bao_cao_ch3.md` — đánh dấu hoàn thành toàn bộ công việc và tiêu chí.
- `docs/sessions/reports/S13b_REPORT.md` — báo cáo tổng kết phiên S13b.

### 3.1. Bảng ánh xạ đánh số cũ → mới của Bảng và Hình trong Chương 3

| Loại | Số hiệu cũ (v1) | Số hiệu mới (v2) | Mục mới | Nội dung và thay đổi |
|---|---|---|---|---|
| Bảng | *(chưa có)* | `Bảng 3.1` | 3.2 | Bảng mới: CV thời gian chạy và độ trùng nhãn chia đôi cho 9 vùng khảo sát (`label_quality.md`). |
| Bảng | *(chưa có)* | `Bảng 3.2` | 3.2.1 | Bảng mới: Chẩn đoán lệch phiên đo S01 (300 truy vấn) và `dev500` trong cửa sổ `hold2`. |
| Bảng | `Bảng 3.1` | `Bảng 3.3` | 3.3 | Viết lại hoàn toàn từ dữ liệu `dev` 3.000 truy vấn thật (`label_quality.json`), sửa lỗi trộn 1k/3k và lỗi % thắng ở 116k/297k. |
| Bảng | `Bảng 3.2` | `Bảng 3.4` | 3.4 | Kết quả đóng băng v1 trên `hold1`, bổ sung cột `B_hold1` và `Net (B_hold1)`. |
| Bảng | `Bảng 3.3` | `Bảng 3.5` | 3.4 | Kết quả đóng băng v1 tách riêng tầng truy vấn xa (`> 10` km) trên `hold1`. |
| Bảng | *(chưa có)* | `Bảng 3.6` | 3.5 | Bảng mới: Kết quả xác nhận đóng băng v2 trên tập phân tầng `hold2` cho 9 vùng khảo sát. |
| Bảng | *(chưa có)* | `Bảng 3.7` | 3.5 | Bảng mới: Kết quả v2 trên tập tự nhiên `hold2u` và đối chiếu song song v1 ↔ v2. |
| Bảng | *(chưa có)* | `Bảng 3.8` | 3.5 | Bảng mới: Đường cong cơ cấu khoảng cách `mix_reweight` (`p ∈ [0%, 60%]`), `p*` và `hold2u`. |
| Bảng | `Bảng 3.4` | `Bảng 3.9` | 3.6 | Phân tích hoà vốn (`T̄_base, h, φ, ρ, net`) mở rộng cho 9 vùng trên `hold2` (giữ số v1 trong lời văn). |
| Bảng | *(chưa có)* | `Bảng 3.10` | 3.6 | Bảng mới: MAE và độ chính xác quyết định của dự báo hoà vốn `P1`, `P2` theo cỡ pilot `N` trên `hold2`. |
| Bảng | `Bảng 3.5` | `Bảng 3.11` | 3.7 | Đối chiếu 3 cơ chế cổng (`G0`, `G1` 10 km, `G2` tuyến tính đóng băng) trên `hold2` (nội vùng & LOGO `F100`). |
| Bảng | *(chưa có)* | `Bảng 3.12` | 3.8 | Bảng mới: Lưới chọn biến thể LOGO trên `dev` (`V0..V2 × 4 họ mô hình` + `cost-sensitive`). |
| Bảng | `Bảng 3.6` | `Bảng 3.13` | 3.8 | Chuyển giao LOGO (`Z0`, `F100`, `F+`) trên `hold2` & `hold2u` đối chiếu nội vùng và đơn nguồn v1. |
| Bảng | `Bảng 3.7` | `Bảng 3.14` | 3.9 | Thay bằng ablation đầy đủ 38 cột trên 7 vùng (`ablation_v2.md`), ghi chú rõ lỗi 22 cột thiếu `lm_k` của bản cũ. |
| Bảng | `Bảng 3.8` | `Bảng 3.15` | 3.10 | Giữ bảng ALT chiều dài tĩnh v1 trên 3.000 truy vấn `dev` vùng `ha_noi_big`. |
| Bảng | *(chưa có)* | `Bảng 3.16` | 3.10 | Bảng mới: Kết quả 6 tổ hợp ALT lỗi thời (`alt_stale`, `alt_fresh`) trên tập `hold2` + chi phí tính lại landmark. |
| Bảng | `Bảng 3.9` | `Bảng 3.17` | 3.11 | Độ trễ suy luận ONNX đơn dòng / lô 256 và phân rã chi phí quyết định đóng băng v2 + cổng `G2` ở S08. |
| Hình | `Hình 3.1` | `Hình 3.1` | 3.3 | Giữ `figures/runtime_by_bucket_ha_noi_big.png`. |
| Hình | `Hình 3.2` | `Hình 3.2` | 3.3 | Giữ `figures/label_share_ha_noi_big.png`. |
| Hình | *(chưa có)* | `Hình 3.3` | 3.5 | Thêm `figures/net_vs_far_share.png`. |
| Hình | `Hình 3.3` | `Hình 3.4` | 3.6 | Đổi số `figures/scaling.png` từ `3.3` sang `3.4`. |
| Hình | *(chưa có)* | `Hình 3.5` | 3.6 | Thêm `figures/breakeven_pilot_error.png`. |
| Hình | *(chưa có)* | `Hình 3.6` | 3.8 | Thêm `figures/logo_net_by_graph.png`. |
| Hình | *(chưa có)* | `Hình 3.7` | 3.8 | Thêm `figures/transfer_hold2.png`. |
| Hình | `Hình 3.4` | `Hình 3.8` | 3.9 | Đổi số `figures/importance_ha_noi_big.png` từ `3.4` sang `3.8`. |
| Hình | `Hình 3.5` | `Hình 3.9` | 3.10 | Đổi số `figures/alt_portfolio.png` từ `3.5` sang `3.9`. |
| Hình | *(chưa có)* | `Hình 3.10` | 3.10 | Thêm `figures/alt_regimes_hold2.png`. |
| Hình | `Hình 3.6` | `Hình 3.11` | 3.12 | Đổi số `figures/demo_gated.png` từ `3.6` sang `3.11`. |
| Hình | `Hình 3.7` | `Hình 3.12` | 3.12 | Đổi số `figures/demo_ha_noi.png` từ `3.7` sang `3.12`. |

### 3.2. Danh sách tham chiếu chéo sang vùng khác

- **Từ Mở đầu, Chương 1, Chương 2, Phụ lục A, Phụ lục B (vùng của S13a) sang Chương 3:** Đã quét toàn văn vùng của S13a — S13a chỉ dẫn chiếu chung `"Chương 3"` mà không gọi cứng số hiệu `Bảng 3.x`, `Hình 3.x` hay `Mục 3.x` cũ nào, nên **0 tham chiếu bị gãy**.
- **Từ Chương 4, Kết luận và Phụ lục C (vùng của S13c) sang Chương 3:** Bản cũ từng gọi `Mục 3.9` (nay là `Mục 3.10`); phiên S13c chạy nối tiếp đã cập nhật toàn bộ tham chiếu theo đúng bảng ánh xạ trên (`Bảng 3.1`, `Bảng 3.2`, `Bảng 3.3`, `Bảng 3.8`, `Bảng 3.9`, `Bảng 3.10`, `Bảng 3.11`, `Bảng 3.13`, `Bảng 3.15`, `Bảng 3.16`, `Bảng 3.17`, `Mục 3.6`, `Mục 3.10`).

## 4. Tiêu chí hoàn thành

- [x] Chương 3 có đủ nội dung theo cấu trúc yêu cầu; mọi bảng đều có chú thích `**Bảng 3.x.**` kèm nguồn tệp dữ liệu; đã thay thế hoàn toàn Bảng 3.1 cũ bị lẫn nguồn 1.000/3.000 truy vấn bằng `Bảng 3.3` trích trực tiếp từ `label_quality.json`.
- [x] Nêu tường minh `B_hold1 = bidir` (`Net = 1,048`) và `B_hold2 = bidir` (`Net = 1,040`, `hold2u` `1,070`) cho `ha_noi_big`, giải thích đầy đủ sự lệch `dev`–`holdout` bằng kết quả chẩn đoán bất đối xứng ở S01 (`session_drift.md`) và phép đo xen kẽ `dev500_in_hold2_window`.
- [x] Mọi nhận định về huấn luyện gộp và chuyển giao khớp chính xác với `RESULTS_FINAL_V2.md` (đối chiếu đơn nguồn v1 `0,820`–`0,962` với LOGO `V2` đạt `Z0 = 0,994`, `F100 = 1,003`, `F+(300) = 1,008`).
- [x] `S13b_REPORT.md` có đầy đủ bảng ánh xạ đánh số cũ → mới và danh sách kiểm tra tham chiếu chéo.

## 5. Lệch so với kế hoạch / quyết định đã tự đưa ra

- **Bỏ mục kiểm tra trên máy thứ hai (theo đúng chỉ dẫn mục 12 của `S13b_bao_cao_ch3.md`):** Do phiên tuỳ chọn S11 không chạy (`docs/results/second_machine.md` không tồn tại), mục 3.12 về máy thứ hai được lược bỏ theo đúng hướng dẫn và mục "Kiểm thử hệ thống và ứng dụng minh hoạ" được đánh số liên tục thành `Mục 3.12` (đồng thời hạn chế "một máy" được ghi rõ ở Chương 4 Mục 4.5).
- **Ảnh minh hoạ ở Mục 3.12:** Theo `S12_REPORT.md`, 3 ảnh `demo_v2_*.png` chưa chụp được do trình duyệt tự động hết hạn mức (lỗi 429); tuân thủ quy tắc chỉ tham chiếu hình có thật trong `docs/figures/`, Mục 3.12 giữ hai hình `figures/demo_gated.png` và `figures/demo_ha_noi.png` để minh hoạ hai nhánh đóng/mở cổng và trình bày đầy đủ số liệu kiểm thử trực tuyến 7 vùng của cấu hình `G2` từ `S12_REPORT.md`.

## 6. Vấn đề cho phiên điều phối

- Không có vấn đề chặn. Toàn bộ ánh xạ số bảng/hình đã được chuyển trực tiếp cho S13c và S15.

## 7. Việc người dùng cần làm (nếu có)

- Không có.

## 8. Nếu được gọi tiếp (chỉ khi PARTIAL)

- Không áp dụng (`DONE`).

## 9. Nhật ký

| Ngày giờ | Việc |
|---|---|
| 2026-12-17 00:39 | Đọc `_COMMON.md`, `S13a_bao_cao_mo_dau_ch12.md`, `S13b_bao_cao_ch3.md`, `S13a_REPORT.md`, `S10_REPORT.md`, `S12_REPORT.md` và toàn bộ tệp kết quả nguồn trong `docs/results/`. |
| 2026-12-17 00:48 | Đọc toàn văn `docs/BAO_CAO_RoutePick.md`, kiểm tra `scripts/build_vku_report.py` và lập ánh xạ `Bảng 3.1`–`3.17`, `Hình 3.1`–`3.12`. |
| 2026-12-17 00:55 | Cập nhật Chương 3 (Mục 3.1–3.12 + đoạn tổng kết cuối chương) bằng `edit` và sinh `docs/results/claims_report_b.json` (40 mục). |
| 2026-12-17 10:33 | Kiểm định tự động LaTeX, cột bảng pipe, tồn tại tệp hình và khớp 100% chuỗi `claims`; hoàn tất `S13b_REPORT.md`. |
