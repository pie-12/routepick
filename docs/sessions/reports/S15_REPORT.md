**Trạng thái: DONE**

# S15 — Kiểm toán cuối và đóng gói RoutePick

**Cập nhật lần cuối:** 17/12/2026, giờ Việt Nam (UTC+7)

## 1. Tóm tắt

Bộ kiểm toán đối chiếu 224 mục số liệu và không còn cảnh báo. Cả hai bộ DOCX/PDF đã được dựng lại từ nguồn đã sửa. Bản VKU có 87 trang, trong đó 68 trang nội dung chính. Bản thường có 85 trang.

Các kiểm thử tự động và hai lần kiểm tra đường đi đều đạt. Tag cục bộ `final-v2` đánh dấu bản bàn giao S15. Không chạy lại đánh giá cuối và không sửa số liệu, kết luận hoặc cấu hình đóng băng.

## 2. Số quan trọng

| Chỉ số | Giá trị | Nguồn kiểm tra |
|---|---|---|
| Số liệu, chuỗi cấm, tham chiếu | 224 mục, 0 vấn đề còn lại | `docs/results/audit_report.md`, `docs/results/audit_report.json` |
| Phạm vi | 9 vùng dựng, 4 vùng có hold1, 7 vùng có hold2 và hold2u | `ml/graphs.py`, `docs/results/new_graphs_summary.md`, `docs/results/RESULTS_FINAL_V2.json` |
| Mục lục | 54 liên kết VKU và 52 liên kết bản thường khớp số trang tại đích | Đối chiếu liên kết PDF bằng `pypdf` |
| Chú thích | 25 bảng, 12 hình trong mỗi PDF. Danh mục VKU khớp cả 37 số trang | `docs/_vku_lists.md`, DOCX và PDF |
| Kiểm thử | 21 đạt, 1 cảnh báo đếm lõi CPU của joblib | `python -m pytest -q` |
| Kiểm tra Đà Nẵng | Mỗi exe kiểm tra 200 truy vấn, 0 sai lệch, 0 cặp không tới được | `verify --graph data/processed --city da_nang --queries data/processed/da_nang_queries_3k.csv --limit 200` |
| Tệp dữ liệu | 4 vùng cũ đủ 17/17 tệp, 3 vùng mới đủ 14 tệp áp dụng do không có hold1 | `python -m ml.graphs` |
| Sao lưu | Khoảng 17,6 MiB, 88 tệp kết quả và 10 ONNX gồm 7 mô hình v2 và 3 mô hình cũ | `D:\Work\Uni\backup_routepick_20261217.zip` |

## 3. File đã tạo hoặc sửa

| Tệp nộp và tài liệu bảo vệ | Quy mô |
|---|---|
| `docs/BAO_CAO_RoutePick_VKU.docx` và `docs/BAO_CAO_RoutePick_VKU.pdf` | 87 trang, bản chính |
| `docs/BAO_CAO_RoutePick.docx` và `docs/BAO_CAO_RoutePick.pdf` | 85 trang, bản thường |
| `docs/SLIDES_RoutePick.html` | 16 slide ngoại tuyến |
| `docs/QA_BAO_VE.md` và `docs/VIDEO_KICHBAN.md` | Hỏi đáp và kịch bản quay. Kịch bản giữ nguyên |

Nguồn và công cụ gồm `docs/BAO_CAO_RoutePick.md`, `docs/_vku_content.md`, `docs/_vku_lists.md`, `README.md`, `scripts/build_slides.py` và `scripts/audit_numbers.py`. Xem kích thước, phiên bản thư viện, SHA-256 và các mốc Git trong [MANIFEST.md](../../results/MANIFEST.md).

Các lỗi đã xử lý được ghi trong [báo cáo kiểm toán](../../results/audit_report.md).

- Giữ nguyên 68 trang nội dung ở README. Mở đầu ở trang PDF 9, Kết luận kết thúc ở trang PDF 76, Tài liệu tham khảo bắt đầu ở trang PDF 77. Bộ kiểm toán kiểm tra riêng dãy số 1–68 và tổng số trang. Các phép thử thay sai tổng, số trang nội dung hoặc khoảng đánh số đều phát hiện được lỗi.
- Giữ phạm vi khảo sát 9 vùng ở Bảng 2.1 và 3.1. Sửa câu dẫn Bảng 3.3, Bảng 3.6 và 3.9, phần tóm tắt, thảo luận, kết luận, Bảng 4.1, README, hỏi đáp và slide. Bảy vùng hoạt động gồm bốn vùng cũ và ba vùng mới. Ngưỡng 25.000 đỉnh chỉ áp dụng cho năm vùng bổ sung. Đà Nẵng có 24.576 đỉnh và thuộc nhóm cũ. Cần Thơ và Nha Trang chỉ có dòng ghi lý do loại trong các bảng đánh giá.
- Sửa câu dẫn để danh mục VKU trỏ đến chú thích Hình 3.5 ở trang 43 thay vì câu nhắc ở trang 42. Hình dùng tập dev, Bảng 3.10 đối chiếu trên hold2.
- Giữ các sửa đổi từ lượt đầu S15 về trích dẫn [16], ký hiệu vô cực, thứ tự phụ lục, các tham chiếu bảng và hình, số trang Bảng 4.1, mô tả trọng số cạnh và chuỗi cấm.

## 4. Tiêu chí hoàn thành

- [x] Kiểm toán đạt 0 sai lệch chưa giải quyết và 0 chuỗi cấm.
- [x] Hai bộ DOCX/PDF mới, số trang đã điền. Kiểm tra toàn văn PDF không thấy `minutes ago`, `[[` hoặc `[CẦN TRÍCH DẪN]`. Mục lục có liên kết và danh mục VKU đã được đối chiếu.
- [x] Pytest và verify đạt. `python scripts/final_eval_v2.py --help` chạy được. Không có tệp trên 50 MB đưa vào Git.
- [x] Commit theo nhóm đường dẫn, gắn tag `final-v2` cho commit kết thúc S15 và sao lưu ở thư mục cha. ZIP chỉ bổ sung ONNX ngoài các tệp Git, loại bốn thư mục quy định.
- [x] Liệt kê sản phẩm nộp ở mục 3 và công việc của người dùng ở mục 7.

## 5. Lệch so với kế hoạch và quyết định

- S11 được bỏ qua theo chỉ dẫn của người dùng. S12 còn phần giao diện tuỳ chọn và ba ảnh demo. Phần giao diện được tách khỏi bản đóng gói S15, theo dõi tại [S12_REPORT.md](S12_REPORT.md).
- Tách commit sản phẩm `901e5e2` khỏi commit kiểm toán và manifest `e80cb0d` để biên bản ghi được đúng mã commit của tài liệu đã kiểm tra. Commit `6aae0fa` ghi nhận hai tệp đã được chuyển khỏi repo ở S00. Commit `a956af1` bổ sung tài liệu điều phối. Mã commit cuối lấy bằng `git rev-parse final-v2` và cũng nằm trong chú thích ZIP.

## 6. Vấn đề cho phiên điều phối

Không có lỗi chặn. Joblib dùng số lõi logic khi không xác định được số lõi vật lý trên Windows. Bảng 3.6 và 3.9 trong bản VKU có cột hẹp, một số nhãn và số liệu xuống dòng. Bố cục mẫu được giữ nguyên theo phạm vi sửa nhất quán. Nên chú ý các bảng này khi đọc bản in thử.

## 7. Việc người dùng cần làm

1. Quay video theo [kịch bản](../../VIDEO_KICHBAN.md).
2. Chụp ba ảnh demo theo [S12, mục 7](S12_REPORT.md#7-việc-người-dùng-cần-làm-nếu-có), gồm Đà Nẵng với `q=2438` và `q=2585`, Huế với `q=1597`.
3. Đọc soát bản VKU 87 trang, kiểm tra bản in thử rồi in và nộp theo yêu cầu của khoa.

## 8. Nếu được gọi tiếp

S15 đã hoàn thành. Có thể đối chiếu lại bằng lệnh trong [báo cáo kiểm toán](../../results/audit_report.md).

## 9. Nhật ký

| Ngày giờ (UTC+7) | Việc |
|---|---|
| 17/12/2026 11:17 | Lượt đầu ghi nhận 224 mục và một cảnh báo số trang trong README. |
| 17/12/2026 11:43–11:46 | Kiểm tra khoá, đối chiếu số trang, xử lý cảnh báo và sửa phạm vi các vùng. |
| 17/12/2026 11:47–11:53 | Dựng slide, hai bộ báo cáo và sửa tham chiếu Hình 3.5 sau khi kiểm tra bản dựng. |
| 17/12/2026 11:53–11:55 | Kiểm tra PDF, DOCX, 21 kiểm thử, hai exe, registry và giao diện dòng lệnh. |
| 17/12/2026, sau 11:55 | Chạy lại kiểm toán trên commit sản phẩm, lập manifest, kiểm tra nội dung ZIP và chốt bản nộp. |
