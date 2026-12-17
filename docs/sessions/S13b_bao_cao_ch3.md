# S13b — Viết lại báo cáo: Chương 3 (Thực nghiệm và kết quả)

> Bước 1: đọc `docs/sessions/_COMMON.md` (bắt buộc), rồi **mục "Quy tắc chung của S13a/b/c" trong `docs/sessions/S13a_bao_cao_mo_dau_ch12.md`** (áp dụng nguyên văn cho bạn). Bước 2: làm đúng file này.

- **Loại:** viết tài liệu. **Ước lượng:** 6–10 giờ.
- **Điều kiện đầu vào (thiếu thì BLOCKED):** S10 DONE (`docs/results/RESULTS_FINAL_V2.md/.json`, `V2_FINDINGS.md`, `claims.json`), và các kết quả dev: `session_drift.md`, `label_quality.md`, `logo_dev*.md`, `alt_regimes_dev.md`, `decision_variant.md`, `decision_gate.md`, `breakeven_dev.md`. `second_machine.md` nếu S11 đã xong.
- **Song song:** với S13a, S13c, S14, S12 được. Bạn sửa vùng khác nhau của cùng file.

## Vùng sửa của S13b

Từ `## CHƯƠNG 3` đến **ngay trước** `## CHƯƠNG 4`. Không sửa vùng khác. Tham chiếu chéo sang vùng khác chỉ ghi vào báo cáo.

## Cấu trúc đề xuất cho Chương 3 (được phép điều chỉnh nếu số liệu đòi hỏi, nhưng giữ đủ nội dung)

1. **3.1 Môi trường thực nghiệm** (giữ; thêm giao thức đo: cắm sạc, canary, khoá).
2. **3.2 Kiểm chứng chất lượng benchmark:** đúng đắn (số truy vấn đã `verify`: cộng cả hold2, đồ thị mới), ổn định nhãn (bảng từ `label_quality.md` cho cả 9 đồ thị), và **3.2.x Lệch phiên đo** (kết quả `session_drift.md`: lệch có thật không; giải thích dev–hold1 của `ha_noi_big`; hệ quả).
3. **3.3 Runtime và nhãn theo quy mô:** **viết lại Bảng 3.1 hoàn toàn từ dữ liệu dev thật** của từng đồ thị (`label_quality.json`): trung vị runtime từng thuật toán, tỉ lệ thắng, baseline tốt nhất theo tổng. **Sửa lỗi nguồn cũ** (bảng cũ lẫn bản 1.000 và 3.000 truy vấn, và không khớp tỉ lệ thắng ở 116k, 297k). Ghi đúng "tập dev 3.000 truy vấn".
4. **3.4 Kết quả đóng băng v1 (holdout seed 2027):** giữ Bảng 3.2 và 3.3 v1; thêm **cột baseline `B_hold`** và nhận xét thẳng thắn về `ha_noi_big` (baseline A* do chọn trên dev; trên holdout Bidirectional có tổng thời gian nhỏ hơn; net so với `B_hold`).
5. **3.5 Kết quả xác nhận v2 (hold2, hold2u):** bảng 9 đồ thị × (hai baseline, headline bảo thủ, CI, median, p95, oracle); bảng hold2u (tự nhiên); đối chiếu v1 ↔ hold2 cho 4 đồ thị cũ; **đường cong net theo cơ cấu truy vấn** (hình `net_vs_far_share.png`, bảng `p*`).
6. **3.6 Quy mô, headroom, phân tích hoà vốn:** giữ phần phân rã `φ, h, ρ` nhưng gọi là phân tích hoà vốn; cập nhật bảng với 9 đồ thị; **dự báo từ mẫu thử** (P1, P2: MAE và độ chính xác quyết định theo N, đối chứng; hình `breakeven_pilot_error.png`). Nêu thẳng nếu không thắng đối chứng.
7. **3.7 Cái giá của việc quyết định và cổng:** `G0` so `G1` và (nếu thích hợp) cổng học được; kết luận theo `decision_gate.md`.
8. **3.8 Huấn luyện gộp và chuyển giao:** LOGO dev (chọn biến thể: bảng `logo_dev.md` rút gọn), kết quả hold2 cho `Z0`, `F100`, `F+`; đường cong theo N; **so với kết quả v1** (chuyển giao một đồ thị nguồn: net 0,82–0,96). Nói rõ kết luận mới là gì, dù tích cực hay không.
9. **3.9 Ablation đặc trưng:** thay bảng cũ bằng `ablation_v2.md` (đủ 38 cột, nêu lỗi bản cũ trong chú thích: bản cũ chỉ dùng 22 cột vì thiếu `lm_k`); kèm importance của biến thể chọn.
10. **3.10 ALT: portfolio và landmark lỗi thời:** giữ phần ALT v1 (headroom 19,3% → 0,4%); thêm kết quả **hold2** 6 tổ hợp (tốc độ ALT_stale/A*, ALT_fresh/A*, headroom portfolio 3 và 5, net, chi phí tính lại landmark); trả lời "sao không dùng ALT" bằng số.
11. **3.11 Chi phí suy luận:** bảng độ trễ ONNX; thêm chi phí đo lại ở S08 và chi phí cổng.
12. **3.12 Kiểm tra trên máy thứ hai** (chỉ nếu `second_machine.md` có; nếu S11 không chạy thì bỏ mục này và ghi "một máy" ở hạn chế).
13. **3.13 Kiểm thử hệ thống và demo:** cập nhật theo S12 (số đồ thị demo, ảnh `demo_v2_*.png` nếu có).

## Việc cần làm

- [x] Viết/viết lại các mục trên bằng `edit` theo từng đoạn. Mỗi bảng có chú thích `**Bảng 3.x.**` và nguồn (tên file) trong câu giới thiệu hoặc chú thích.
- [x] Hình: chỉ dùng hình đã có trong `docs/figures/` (kiểm tra tồn tại); copy-tham chiếu đúng tên.
- [x] **Không bỏ** kết quả âm: nếu huấn luyện gộp không hơn, ALT vẫn áp đảo, dự báo hoà vốn không thắng đối chứng, hay cổng học được không hơn 10 km thì viết **đúng như vậy**, kèm giải thích có căn cứ trong dữ liệu.
- [x] Mọi số kết quả lấy từ `RESULTS_FINAL_V2.json` hoặc file đã liệt kê; số mới thêm vào `docs/results/claims_report_b.json`.
- [x] Đánh số lại bảng/hình trong Chương 3 liên tục; ghi vào báo cáo bảng ánh xạ "số cũ → số mới" để S13c, S13a sửa tham chiếu chéo.
- [x] Cuối Chương 3 thêm đoạn **tóm tắt kết quả** 5–8 câu (không dùng "định luật").

## Tiêu chí hoàn thành

- [x] Chương 3 có đủ nội dung trên; mọi bảng có nguồn; không còn bảng 3.1 cũ lẫn nguồn.
- [x] Nêu đúng `B_hold` cho `ha_noi_big` và giải thích lệch dev–holdout bằng kết quả S01.
- [x] Không có câu "có chuyển giao" hay "không chuyển giao" nào **không** khớp `RESULTS_FINAL_V2.md`.
- [x] `S13b_REPORT.md` có bảng ánh xạ đánh số cũ → mới và danh sách tham chiếu chéo cần sửa.
