# S13c — báo cáo

**Trạng thái: DONE**
**Cập nhật lần cuối:** 2026-12-17 10:34 +07:00

## 1. Tóm tắt (3–6 dòng)

Phiên S13c đã hoàn thành việc viết lại các vùng được giao trong `docs/BAO_CAO_RoutePick.md` — gồm `## TÓM TẮT`, toàn bộ **Chương 4 (`## CHƯƠNG 4. THẢO LUẬN`, Mục 4.1–4.6)**, **`## KẾT LUẬN`** (kèm `Bảng 4.1` có chỗ giữ chỗ `[[SO_TRANG]]` và đoạn phân tích 7 lỗi phương pháp đã sửa), xoá sạch khối 7 dòng ký tự rác giao diện (`4 minutes ago`) trước mục tham khảo, cập nhật **`## TÀI LIỆU THAM KHẢO`** (`[1]`–`[16]`) và **`## PHỤ LỤC C`** — chỉ bằng công cụ `edit` mà không chạm vào Mở đầu, Chương 1–3, Phụ lục A hay Phụ lục B. Do thực hiện ngay sau khi S13b hoàn tất, toàn bộ tham chiếu chéo sang Chương 3 đều đã được điền số hiệu thật chính xác (`0` chỗ giữ chỗ `[[Bảng ?]]` còn dở). Đoạn Tóm tắt dài đúng `246` từ ($\le 250$ từ), văn bản không còn từ "định luật" hay dòng rác `4 minutes ago`, mọi công thức trong vùng sửa tuân thủ 100% bảng `LATEX` của `scripts/build_vku_report.py`, và 16 mục số liệu bổ sung đã được ghi vào `docs/results/claims_report_c.json`.

## 2. Số quan trọng

| Chỉ số | Giá trị | Nguồn (file) |
|---|---|---|
| Độ dài đoạn `## TÓM TẮT` | `246` từ (1 đoạn duy nhất, đạt ngưỡng `≤ 250` từ) | `docs/BAO_CAO_RoutePick.md` |
| Số mục thảo luận trong Chương 4 | `6` mục (`4.1`–`4.6`, bổ sung mới `Mục 4.4` hai đoạn về vai trò và giới hạn biên của học máy) | `docs/BAO_CAO_RoutePick.md` |
| Nhãn mức đạt trong `Bảng 4.1` (khớp `V2_FINDINGS.md`) | `6` mục tiêu `ĐẠT` · `2` mục tiêu `MỘT PHẦN` (dự báo hoà vốn pilot & ALT lỗi thời) · chỗ giữ chỗ `[[SO_TRANG]]` | `docs/results/V2_FINDINGS.md`, `docs/BAO_CAO_RoutePick.md` |
| Số lỗi phương pháp luận tổng kết ở Kết luận | `7` lỗi (`3` lỗi từ giai đoạn v1 + `4` lỗi phát hiện/sửa ở v2: `B_hold` ở 116k, lệch phiên đo, ablation thiếu `lm_k`, bảng 3.1 cũ lẫn nguồn) | `docs/BAO_CAO_RoutePick.md` |
| Tài liệu tham khảo bổ sung đã xác minh | `[16]` K. A. Smith-Miles, L. Lopes, *Computers & Operations Research*, vol. 39, no. 5, pp. 875–889, 2012 | `docs/BAO_CAO_RoutePick.md` (`## TÀI LIỆU THAM KHẢO`) |
| Số tham chiếu chéo còn dở (`[[Bảng ?]]`) | `0` (đã điền khớp hoàn toàn theo `S13b_REPORT.md`) | `docs/BAO_CAO_RoutePick.md` |
| Số mục truy vết mới trong `claims_report_c.json` | `16` mục (kiểm chứng khớp 100% cùng `76` mục `claims.json`, `59` mục `claims_report_a.json`, `40` mục `claims_report_b.json`) | `docs/results/claims_report_c.json` |

## 3. File đã tạo / sửa

- `docs/BAO_CAO_RoutePick.md` — viết lại `## TÓM TẮT`, `## CHƯƠNG 4` (Mục 4.1–4.6), `## KẾT LUẬN` (`Bảng 4.1` với `[[SO_TRANG]]`), xoá 7 dòng rác trước `## TÀI LIỆU THAM KHẢO`, bổ sung tài liệu `[16]` vào `## TÀI LIỆU THAM KHẢO` và cập nhật `## PHỤ LỤC C`.
- `docs/results/claims_report_c.json` — tạo mới 16 mục số liệu bổ sung xuất hiện ở Tóm tắt, Chương 4, Kết luận và Phụ lục C.
- `docs/sessions/S13c_bao_cao_ch4_ketluan.md` — đánh dấu hoàn thành toàn bộ công việc và tiêu chí.
- `docs/sessions/reports/S13c_REPORT.md` — báo cáo tổng kết phiên S13c.

## 4. Tiêu chí hoàn thành

- [x] Tóm tắt (`246` từ), Chương 4 và Kết luận khớp hoàn toàn với `V2_FINDINGS.md` và `RESULTS_FINAL_V2.json`; đối chiếu chặt với `S13b_REPORT.md` đảm bảo không có bất kỳ câu hay con số nào mâu thuẫn với Chương 3 (nêu nhất quán cả kết quả dương trên 3 vùng `> 80k` đỉnh, chuyển giao LOGO `F100 = 1,003` / `F+(300) = 1,008`, cổng `G2` `+0,0142` / `+0,0258`, lẫn các kết quả âm/một phần như 4 vùng `≤ 51k` có `net ≤ 1`, `MAE` của `P1` `0,0320` chưa thắng hằng `1,00`, và `0/6` tổ hợp ALT P5 có `net > 1`).
- [x] Kiểm chứng tự động toàn văn `docs/BAO_CAO_RoutePick.md`: `0` lần xuất hiện từ `"định luật"`, `0` lần xuất hiện `"4 minutes ago"` (đã xoá toàn bộ 7 dòng ký tự rác), và `Bảng 4.1` chứa đúng chỗ giữ chỗ `[[SO_TRANG]]`.
- [x] `S13c_REPORT.md` liệt kê đầy đủ trạng thái tham chiếu chéo (`0` chỗ `[[Bảng ?]]` còn dở), xử lý trích dẫn `[CẦN TRÍCH DẪN]` từ S13a và danh sách 16 mục mới trong `claims_report_c.json`.

## 5. Lệch so với kế hoạch / quyết định đã tự đưa ra

- **Xử lý đánh dấu `[CẦN TRÍCH DẪN]` của S13a mà không vi phạm ranh giới vùng sửa:** S13a để lại duy nhất 1 thẻ `[CẦN TRÍCH DẪN]` tại **Chương 1 — Mục 1.3** (dòng 121 hiện tại, bàn về dịch chuyển phân phối đặc trưng/nhãn khi chọn thuật toán đa miền). Vì quy tắc vùng sửa nghiêm cấm S13c chỉnh sửa Chương 1, S13c đã xác minh chính xác thông tin thư mục của công trình chuẩn K. A. Smith-Miles & L. Lopes (*"Measuring instance difficulty for combinatorial optimization problems," Computers & Operations Research*, vol. 39, no. 5, pp. 875–889, 2012) và bổ sung thành mục **`[16]`** trong `## TÀI LIỆU THAM KHẢO`. Phiên kiểm toán cuối **S15** (được quyền sửa lỗi nhất quán toàn văn) chỉ cần thay chuỗi `[CẦN TRÍCH DẪN]` ở Chương 1 Mục 1.3 bằng `[16]`.
- **Giữ nguyên vị trí khối `## PHỤ LỤC B`:** Do S13c không được phép sửa `## PHỤ LỤC B`, thứ tự cuối tệp hiện tại vẫn là `PHỤ LỤC A` → `PHỤ LỤC C` → `PHỤ LỤC B`; chuyển giao cho S15 đổi thứ tự `PHỤ LỤC B` lên trước `PHỤ LỤC C` trước khi chạy `build_vku_report.py`.

## 6. Vấn đề cho phiên điều phối (bàn giao cho S15)

1. **Tham chiếu chéo còn dở (`[[Bảng ?]]`):** **`0` vị trí** (tất cả tham chiếu bảng/hình/mục trong Chương 4, Kết luận và Phụ lục C đều đã trỏ tới số hiệu chính thức `Bảng 3.1`..`3.17`, `Mục 3.6`, `Mục 3.10`).
2. **Các chỗ không xác minh được trích dẫn:** **`0` vị trí** (vị trí duy nhất từ S13a đã được xác minh và thêm thành `[16]` trong `## TÀI LIỆU THAM KHẢO`).
3. **Ba tác vụ vệ sinh nhất quán nhỏ bàn giao cho S15 khi dựng PDF:**
   - Thay `[CẦN TRÍCH DẪN]` tại Chương 1 Mục 1.3 bằng `[16]`.
   - Đổi chỗ khối `## PHỤ LỤC B` lên ngay trước `## PHỤ LỤC C` ở cuối `docs/BAO_CAO_RoutePick.md` để Danh mục bảng xếp đúng thứ tự `Bảng B.1, Bảng B.2, Bảng C.1`.
   - Tại Chương 2 Mục 2.8 (vùng của S13a), biểu thức `$θ = +\infty$` dùng `\infty` chưa có trong bảng `LATEX` của `scripts/build_vku_report.py` (khi xuất DOCX sẽ mất ký hiệu `∞`); S15 có thể đổi `\infty` thành ký tự Unicode `∞` trước khi dựng DOCX/PDF, rồi điền số trang thật vào `[[SO_TRANG]]` ở `Bảng 4.1`.

## 7. Việc người dùng cần làm (nếu có)

- Không có.

## 8. Nếu được gọi tiếp (chỉ khi PARTIAL)

- Không áp dụng (`DONE`).

## 9. Nhật ký

| Ngày giờ | Việc |
|---|---|
| 2026-12-17 00:40 | Đọc `_COMMON.md`, `S13a_bao_cao_mo_dau_ch12.md`, `S13c_bao_cao_ch4_ketluan.md`, `V2_FINDINGS.md`, `RESULTS_FINAL_V2.md` và `S13a_REPORT.md`. |
| 2026-12-17 00:50 | Xác minh nguồn thư mục học thuật cho `[16]` (Smith-Miles & Lopes, 2012) phục vụ thẻ `[CẦN TRÍCH DẪN]` của S13a. |
| 2026-12-17 01:02 | Cập nhật `## TÓM TẮT`, `## CHƯƠNG 4` (Mục 4.1–4.6), `## KẾT LUẬN` (`Bảng 4.1` + `[[SO_TRANG]]`), xoá 7 dòng rác `4 minutes ago`, thêm `[16]` và cập nhật `## PHỤ LỤC C` bằng `edit`. |
| 2026-12-17 10:31 | Rút gọn `## TÓM TẮT` về đúng `246` từ (`≤ 250` từ), chuẩn hoá LaTeX về đúng bảng `LATEX` của `build_vku_report.py` và sinh `docs/results/claims_report_c.json` (16 mục). |
| 2026-12-17 10:34 | Chạy kiểm toán tự động toàn bộ 191 mục `claims` (`0` mục thiếu), hoàn tất `S13c_REPORT.md` và chuẩn bị commit. |
