# ROUTEPICK — CẬP NHẬT VÒNG 3 (delta so với vòng 2)

> **Lưu ý:** `HO_SO_DU_AN_ROUTEPICK.md` và mọi bảng số cũ trong đó **đã lỗi thời** (còn 1,123× / 1,166×,
> 1.000 truy vấn, cross-city dương). File này thay thế phần số liệu. Báo cáo và slide đã được viết lại.

Ngày: 23/11/2026. Hạn nộp: 30/11/2026.

## 1. Hai reviewer đã thống nhất gì ở vòng 2

Cả R1 và R2 đồng ý: dùng **một pipeline duy nhất** (MLP, không chọn mô hình theo dataset), headline
là bản **gated** (> 10 km mới gọi model), giữ bản ungated làm đối chứng, **một tập holdout độc lập**
đóng băng trước khi sinh dữ liệu, **ALT chỉ ở phụ lục**, báo đủ bốn mốc kể cả khi xấu, bỏ Wilcoxon,
không calibration isotonic trong kết quả chính, và dùng **thời gian giảm** thay vì tỉ lệ throughput.

Nhóm đã làm đúng toàn bộ danh sách trên.

## 2. Kết quả holdout (nguồn số liệu duy nhất)

Cấu hình đóng băng trong `docs/PIPELINE_FREEZE.md` **trước khi** sinh truy vấn holdout: MLP 64–32,
38 đặc trưng, ONNX, chi phí quyết định **51 µs** (3 µs đặc trưng + 48,1 µs suy luận), cổng 10 km,
baseline chọn trên tập huấn luyện.

| Đồ thị | Đỉnh | Baseline | Coverage | Net speedup | CI 95% | Tổng giảm | Median | p95 | Oracle | Headroom |
|---|---:|---|---:|---:|---|---:|---:|---:|---:|---:|
| Đà Nẵng | 24.576 | Bidirectional | 30% | 0,991 | [0,984; 0,999] | −0,9% | +0,5% | −2,9% | 1,104 | âm |
| Hà Nội | 50.909 | Bidirectional | 30% | 1,005 | [0,996; 1,014] | +0,5% | +3,0% | −2,2% | 1,104 | 5% |
| Hà Nội mở rộng | 116.073 | A* | 30% | **1,089** | [1,063; 1,115] | **+8,2%** | −0,4% | **+12,3%** | 1,211 | **42%** |
| Bắc Bộ | 297.114 | A* | 49% | **1,066** | [1,046; 1,087] | **+6,2%** | −0,1% | **+9,2%** | 1,122 | **54%** |

- CV (3.000 truy vấn) lệch holdout tối đa **0,016** – dưới ngưỡng 0,02 đặt trước.
- Theo tầng: tầng gần/trung bình không gọi model nên bằng đúng baseline; tầng xa đạt 0,987 / 1,007 /
  **1,110** / **1,073**.
- Bản ungated ở 116k: net 1,107 nhưng **median −9,5%** – đúng bằng 51 µs trên truy vấn 0,54 ms.

## 3. Bốn phát hiện mới (đáng bàn)

1. **Đường cong không đơn điệu:** 0,991 → 1,005 → 1,089 → 1,066. Nguyên nhân là **headroom**, không
   phải số đỉnh: oracle 1,211 ở 116k nhưng chỉ 1,122 ở 297k vì A* đã gần tối ưu trên mạng liên tỉnh.
2. **Chi phí quyết định là hằng số ~51 µs**, gần như không phụ thuộc mô hình (RF 50 cây 28,2 µs,
   RF 400 cây 43,7 µs, MLP 48,1 µs) vì overhead gọi ONNX Runtime chiếm phần lớn. Hệ quả: khuyến nghị
   "giảm 400 → 50 cây" của vòng 1 **không** cứu được net speedup; đã kiểm chứng và báo lại.
3. **Chuyển giao thất bại:** net 0,962 / 0,820 / 0,937 / 0,883 ở bốn hướng. Mô hình phải huấn luyện
   lại theo đồ thị; cái chuyển giao được là quy trình, không phải trọng số.
4. **ALT làm sụp bài toán:** ALT nhanh 5,1× so với A*, thắng 97,6% truy vấn; oracle 4 thuật toán /
   luôn-ALT = **1,004**, headroom từ 19,3% xuống **0,4%**.

## 4. Bốn câu cần hai bên chốt trước 27/11

1. **Net 1,089 ở 116k** là con số headline. Có nên trình bày thêm dạng "thời gian giảm 8,2%" trong
   cùng câu, hay chỉ dùng một quy ước? (Báo cáo hiện dùng cả hai, quy ước thời gian giảm.)
2. **Kết luận "lợi ích phụ thuộc headroom"** đã đủ mạnh để thành đóng góp khoa học chưa, hay chỉ nên
   là quan sát thực nghiệm? Nếu là đóng góp, cần thêm gì (ví dụ công thức dự báo break-even theo ms)?
3. **Cổng 10 km** là ngưỡng cố định. Có nên thay bằng cổng theo **chi phí dự đoán** (ms) trong báo
   cáo không, hay để ở phần hướng phát triển?
4. **Phần chuyển giao âm** nên đặt ở đâu: một mục trong kết quả (như hiện tại), hay chuyển hẳn sang
   hạn chế để không làm loãng thông điệp chính?

## 5. Trạng thái tài liệu

| Tài liệu | Trạng thái |
|---|---|
| `docs/BAO_CAO_RoutePick.md` / `.docx` / `.pdf` | **Đã viết lại**, 32 trang, 8.374 từ, 12 bảng, 7 hình |
| `docs/SLIDES_RoutePick.html` | **Đã viết lại**, 15 slide tiếng Anh |
| `docs/results/RESULTS_FINAL.md` | Bộ số cuối, có bảng holdout và ALT |
| `docs/PIPELINE_FREEZE.md` | Cấu hình đóng băng trước holdout |
| `docs/HO_SO_DU_AN_ROUTEPICK.md` | **Lỗi thời**, chỉ dùng tham khảo cấu trúc |
| Demo (`localhost:5173`) | Đã chạy đúng policy cuối: MLP ONNX, cổng 10 km, 51 µs |

## 6. Việc còn lại

- Rà lại toàn văn báo cáo lần cuối (đọc thành tiếng), tập trả lời 8 câu phản biện.
- Quay video demo 2–3 phút (chưa làm).
- Đóng băng 27/11; sau đó chỉ sửa chữ.
