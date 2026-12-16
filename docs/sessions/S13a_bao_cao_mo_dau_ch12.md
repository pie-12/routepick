# S13a — Viết lại báo cáo: Mở đầu, Chương 1, Chương 2, Phụ lục A và B

> Bước 1: đọc `docs/sessions/_COMMON.md` (bắt buộc), và **mục "Quy tắc chung của S13a/b/c"** bên dưới. Bước 2: làm đúng file này.

- **Loại:** viết tài liệu (không dùng CPU). **Ước lượng:** 5–8 giờ.
- **Điều kiện đầu vào (thiếu thì BLOCKED):** S08 DONE (`docs/PIPELINE_FREEZE_V2.md`, `ml/freeze_v2.json`), S02 DONE (`docs/results/new_graphs_summary.md`), S03 DONE (`docs/results/label_quality.md`). **Không cần** S10: bạn chỉ viết phần thiết kế, dữ liệu, phương pháp, **không dùng số liệu kết quả v2**.
- **Song song:** chạy cùng S09, S10, S12 được; S13b và S13c bắt đầu sau S10 và sửa **phần khác** của cùng file.

## Quy tắc chung của S13a/b/c (cả ba session đều áp dụng)

1. **Nguồn:** `docs/BAO_CAO_RoutePick.md` (một file duy nhất). Ba session sửa **cùng file** nhưng ở **vùng khác nhau**. Vì vậy:
   - **chỉ dùng công cụ `edit` theo từng đoạn** (đúng văn bản cũ → văn bản mới). **Cấm ghi đè cả file** bằng `write`; cấm `git checkout` hay sao chép file từ nơi khác đè lên.
   - Chỉ động vào vùng của mình (xem "Vùng sửa"). Đọc lại file trước **mỗi** lần `edit` vì session khác có thể đã đổi.
2. **Không build** DOCX/PDF (S15 làm). Không sửa `docs/_vku_*`.
3. **Văn phong:** tiếng Việt học thuật, khách quan; không dùng "em/chúng em/mình/tôi"; hạn chế "chúng ta"; dùng "nhóm" hoặc câu không chủ ngữ. Đoạn 3–6 câu; giải thích thuật ngữ ngay lần đầu; không in đậm tuỳ ý, không sáo ngữ ("đóng vai trò quan trọng", "trong thời đại ngày nay"); mỗi khẳng định kỹ thuật có căn cứ ngay trong câu.
4. **Định dạng Markdown phải qua được trình dựng:** tiêu đề `##`/`###`; chú thích bảng dạng `**Bảng x.y.** ...` đặt ngay trước bảng pipe; hình dạng `![Hình x.y. ...](figures/<tên>.png)`; công thức `$...$` hoặc `$$...$$` **chỉ dùng các lệnh LaTeX có trong bảng `LATEX` của `scripts/build_vku_report.py`** (đọc file đó). Số bảng/hình: **đánh số lại** liên tục trong chương của bạn; khi chèn bảng mới ở giữa, sửa số các bảng sau và mọi chỗ tham chiếu ("Bảng 3.4") trong **vùng của bạn**; báo cáo với điều phối các tham chiếu chéo sang vùng khác.
5. **Số liệu:** mọi con số lấy từ file kết quả (`RESULTS_FINAL_V2.json`, `RESULTS_FINAL.md`, `label_quality.json`, `new_graphs_summary.md`…) và có thể truy vết. Số **mới** chưa nằm trong `docs/results/claims.json` thì thêm vào `docs/results/claims_report_<a|b|c>.json` (cùng định dạng `{"id","value","text","source"}`; **không sửa** `claims.json`).
6. **Trung thực:** kết quả âm viết nguyên văn. Không dùng "định luật", "lý thuyết" cho công thức hoà vốn: gọi là **phân tích hoà vốn**. Gọi các đồ thị là **vùng đô thị cắt theo bbox**.
7. Giữ headline v1 như **kết quả đã đóng băng** (holdout seed 2027) và đặt v2 làm **bằng chứng bổ sung và xác nhận**; nếu hai bên mâu thuẫn, nêu cả hai và giải thích, không thay số cũ im lặng.
8. Commit: chỉ `docs/BAO_CAO_RoutePick.md` (và file claims của bạn) bằng `git commit docs/BAO_CAO_RoutePick.md ... -m ...`. Nếu có thay đổi của session khác trong file, **vẫn commit** (đó là trạng thái hiện tại của file), nhưng ghi chú trong báo cáo.

## Vùng sửa của S13a

Từ đầu `## MỞ ĐẦU` đến **ngay trước** `## CHƯƠNG 3`; cộng **PHỤ LỤC A** và **PHỤ LỤC B** (cuối file). **Không sửa** `## TÓM TẮT` (S13c), Chương 3 (S13b), Chương 4, Kết luận, Phụ lục C.

## Việc cần làm

### Mở đầu
- [x] 2. Mục tiêu: thêm mục tiêu mới (đánh giá huấn luyện gộp nhiều đồ thị; đo ALT với landmark lỗi thời; kiểm tra khả năng dự báo hoà vốn từ mẫu thử; kiểm tra trên đồ thị và holdout bổ sung).
- [x] 3. Phạm vi: **chín** vùng đô thị cắt theo bbox (số đỉnh theo `new_graphs_summary.md` và `*_graph.json`); hai holdout (v1 và v2); hai chế độ trọng số thời gian chỉ ở thí nghiệm ALT.
- [x] 4. Đóng góp: viết lại danh sách để phản ánh v2 mà **không nêu số kết quả** (số kết quả do S13c điền ở Tóm tắt/Kết luận). Ghi các đóng góp phương pháp: giao thức đo có canary và đóng băng hai lần (v1, v2); bộ chọn huấn luyện gộp với đặc trưng không phụ thuộc quy mô; phân tích hoà vốn dùng mẫu thử; thí nghiệm ALT lỗi thời.
- [x] 5. Bố cục: giữ bốn chương, mô tả lại theo nội dung mới.

### Chương 1
- [x] 1.3: thêm đoạn ngắn về chọn thuật toán qua nhiều "miền" (nhiều đồ thị), nêu khó khăn của đặc trưng không phụ thuộc quy mô. Chỉ dựa trên tài liệu đã có trong danh mục tham khảo, **không bịa trích dẫn mới**; nếu cần thêm tài liệu, đánh dấu `[CẦN TRÍCH DẪN]` để điều phối xử lý.
- [x] 1.5/1.7: mô tả **tính hợp lệ của ALT khi trọng số tăng** (landmark của đường thông thoáng vẫn là cận dưới hợp lệ và nhất quán khi mọi cạnh chỉ nặng thêm) bằng một đoạn ngắn có chứng minh một dòng.
- [x] 1.7: cổng chi phí: giữ cổng 10 km, thêm mô tả cổng suy ra từ phân tích hoà vốn (tuỳ `decision_gate.md`; nếu đã chọn giữ `G1` thì mô tả như phương án đã so sánh và không được chọn, **không** viết như đã dùng).

### Chương 2
- [x] 2.2 Kiến trúc: cập nhật sơ đồ văn bản (thêm hai lớp đo: canary, khoá đo).
- [x] 2.3 Dữ liệu: **Bảng 2.1 mới** với 9 vùng (bbox, đỉnh, cạnh, bậc ra, SCC giữ lại; lấy từ `*_graph.json` và `new_graphs_summary.md`); nói rõ ba đồ thị Hà Nội lồng nhau; mô tả bốn loại tập truy vấn (dev, hold1, hold2, hold2u) và cách sinh (kèm chế độ `uniform`); **sửa câu về trọng số** cho đúng: trọng số là `length` do pyrosm trả về (cộng dồn theo chuỗi), không phải haversine.
- [x] 2.4 Giao thức benchmark: thêm canary, khoá đo (cách ly tiến trình), kiểm tra lệch phiên; trình bày `session_drift.md` **ở dạng phương pháp** (kết quả của nó thuộc Chương 3).
- [x] 2.5 Đặc trưng: bốn biến thể `V0, V1, V1a, V2` và định nghĩa đặc trưng không phụ thuộc quy mô và đặc trưng đồ thị; ghi biến thể **đã chọn** theo `ml/freeze_v2.json` (không nêu số LOGO).
- [x] 2.6 Mô hình: huấn luyện gộp, LOGO, cost-sensitive nếu dùng; các chế độ `Z0/F100/F+`.
- [x] 2.7 Baseline và độ đo: **viết lại cho nhất quán** hai baseline `B_dev` và `B_hold`, quy tắc headline (số thấp hơn). **Xoá câu tự mâu thuẫn** hiện có ("baseline là tổng nhỏ nhất trên chính tập đang xét" cùng lúc với "chốt trên tập huấn luyện").
- [x] 2.8 Cổng: mô tả `G1` và (nếu quyết định ở `decision_gate.md`) cổng học được, kèm chi phí cổng.
- [x] 2.9 Triển khai và kiểm thử: nêu **bộ test tự động** mới (`tests/`) thay câu "chưa có unit test"; nêu đóng băng v2 và quy tắc "hold2 chỉ chấm một lần"; nêu phương pháp dự báo hoà vốn (P1, P2) và thí nghiệm ALT lỗi thời (D12).

### Phụ lục
- [x] **Phụ lục A** (cấu trúc mã và cách chạy): cập nhật cây thư mục (`docs/sessions` không cần), lệnh tái lập v2 (đọc `scripts/run_bench_batch.ps1`, `ml/pooled.py`, `scripts/final_eval_v2.py`).
- [x] **Phụ lục B** (danh sách đặc trưng): thêm các cột `s_*`, `g_*` và bảng biến thể `V0..V2`.

## Tiêu chí hoàn thành

- [x] Vùng của bạn không còn câu mâu thuẫn về baseline, không còn "haversine" sai, không còn "đồ thị thành phố" không chính xác, không còn "định luật".
- [x] Mọi số trong vùng của bạn có nguồn; không có số kết quả v2.
- [x] `S13a_REPORT.md` liệt kê: các mục đã sửa, số bảng/hình đã đánh lại, tham chiếu chéo sang vùng khác cần S13b/S13c chỉnh, các chỗ `[CẦN TRÍCH DẪN]`.
