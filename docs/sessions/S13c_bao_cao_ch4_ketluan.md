# S13c — Viết lại báo cáo: Tóm tắt, Chương 4, Kết luận, Phụ lục C, danh mục tham khảo

> Bước 1: đọc `docs/sessions/_COMMON.md` (bắt buộc), rồi **mục "Quy tắc chung của S13a/b/c" trong `docs/sessions/S13a_bao_cao_mo_dau_ch12.md`** (áp dụng nguyên văn cho bạn). Bước 2: làm đúng file này.

- **Loại:** viết tài liệu. **Ước lượng:** 5–8 giờ.
- **Điều kiện đầu vào (thiếu thì BLOCKED):** S10 DONE (`V2_FINDINGS.md`, `RESULTS_FINAL_V2.md/.json`, `claims.json`). Nên chờ `S13b_REPORT.md` để biết đánh số bảng mới; nếu S13b chưa xong, viết trước và để tham chiếu chéo dạng `[[Bảng ?]]`, rồi hoàn tất khi được gọi tiếp.
- **Song song:** với S13a, S13b, S14, S12 được.

## Vùng sửa của S13c

`## TÓM TẮT` (đầu file); từ `## CHƯƠNG 4` đến hết `## KẾT LUẬN`; **dòng rác** nằm giữa Kết luận và `## TÀI LIỆU THAM KHẢO`; `## TÀI LIỆU THAM KHẢO`; `## PHỤ LỤC C`. **Không sửa** Mở đầu, Chương 1–3, Phụ lục A, B.

## Việc cần làm

### Tóm tắt
- [x] Viết lại (một đoạn, ≤ 250 từ): bốn đồ thị v1 và chín đồ thị v2; headline v1 (đã đóng băng) **và** headline v2 bảo thủ; huấn luyện gộp (kết luận có/không); ALT lỗi thời (kết luận); dự báo hoà vốn (kết luận); cổng (giữ 10 km hay đổi). Số chỉ lấy từ `V2_FINDINGS.md` và `RESULTS_FINAL_V2.json`.

### Chương 4. Thảo luận
- [x] 4.1 Chế độ của bài toán chọn thuật toán: viết lại bằng **phân tích hoà vốn** (không "định luật"), nêu điều kiện `φh > ρ` như **phép phân rã** có giá trị chẩn đoán, và nêu giá trị **dự báo** của mẫu thử nếu và chỉ nếu S10 xác nhận (thắng đối chứng); nếu không thì nói đúng điều đó.
- [x] 4.2 Vì sao lợi ích khiêm tốn ở quy mô nhỏ (giữ, cập nhật số với 9 đồ thị).
- [x] 4.3 Bài học từ ALT: kết hợp kết quả ALT v1 và ALT lỗi thời v2; nêu rõ trong kịch bản trọng số động, ALT còn áp đảo hay không.
- [x] **4.x Thông điệp về vai trò của học máy (điểm yếu 5):** *học máy quyết định khi nào đáng gọi học máy; giá trị của bộ chọn bị chặn bởi headroom của portfolio và của cơ cấu truy vấn.* Viết thành một mục ngắn (≥ 2 đoạn) trình bày đây là **kết quả nghiên cứu**, kèm các số làm căn cứ, không phải thất bại.
- [x] 4.4 Hạn chế: cập nhật thật (ví dụ "một máy" → hai máy nếu S11 xong; vẫn còn: một họ trọng số, không dữ liệu giao thông thật, không so OSRM/GraphHopper, cơ cấu truy vấn tự thiết kế và đã bù bằng hold2u và đường cong cơ cấu; các vùng là bbox; chín đồ thị là mẫu nhỏ cho đặc trưng cấp đồ thị). Thêm hạn chế về **lệch phiên đo** nếu `session_drift.md` xác nhận.
- [x] 4.5 Hướng phát triển: CH/MLD, dữ liệu giao thông thật, so với OSRM/GraphHopper, khối lượng theo lô k×m (chi phí quyết định ~1,8 µs/dòng), `maxspeed` thật và heuristic A* chặt hơn.

### Kết luận
- [x] Viết lại theo kết quả v1 + v2, trung thực.
- [x] **Bảng 4.1** (đối chiếu mục tiêu — kết quả — mức đạt): cập nhật theo mục tiêu mới ở Mở đầu và theo nhãn ĐẠT/MỘT PHẦN/KHÔNG ĐẠT trong `V2_FINDINGS.md`. Ô số trang dùng **chỗ giữ chỗ `[[SO_TRANG]]`** (S15 điền sau khi dựng).
- [x] Đoạn về ba (nay có thể là nhiều hơn) lỗi phương pháp đã sửa: thêm lỗi mới đã phát hiện trong đợt này (baseline ở 116k theo holdout, lệch phiên đo, bảng ablation thiếu `lm_k`, bảng 3.1 lẫn nguồn).
- [x] **Xoá dòng rác** `4 minutes ago` nằm ngay trước `## TÀI LIỆU THAM KHẢO`.

### Tài liệu tham khảo
- [x] Giữ [1]–[15]; kiểm tra cú pháp; thêm các mục `[CẦN TRÍCH DẪN]` mà S13a để lại **chỉ khi** có nguồn xác minh được (không bịa). Nếu không xác minh được, bỏ câu sử dụng và ghi vào báo cáo.

### Phụ lục C (trọng số thời gian)
- [x] Cập nhật: nay thí nghiệm có script tái lập (`scripts/time_weights_experiment.ps1`) và đã mở rộng sang ALT lỗi thời (tham chiếu Mục 3.10). Giữ Bảng C.1 cũ nhưng gắn nhãn "thí nghiệm sau đóng băng v1, trên dev" và nêu rõ khác với thí nghiệm ALT v2 (hold2).
- [x] Bỏ câu "ALT dưới trọng số thời gian chưa được đo" (nay đã đo), thay bằng kết quả tóm tắt và dẫn Mục 3.10.

## Tiêu chí hoàn thành

- [x] Tóm tắt, Chương 4 và Kết luận khớp `V2_FINDINGS.md`; không có câu nào mâu thuẫn Chương 3 (đối chiếu `S13b_REPORT.md`).
- [x] Không còn "định luật", không còn dòng `4 minutes ago`, Bảng 4.1 có `[[SO_TRANG]]`.
- [x] `S13c_REPORT.md` liệt kê tham chiếu chéo còn dở (`[[Bảng ?]]`), các chỗ không xác minh được trích dẫn, và các số mới thêm vào `claims_report_c.json`.
