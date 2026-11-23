# DANH MỤC TỪ VIẾT TẮT

| Từ viết tắt | Diễn giải |
|---|---|
| A* | Thuật toán A* (A-star) |
| ALT | A* với cận dưới landmark (A* with Landmarks) |
| CSR | Compressed Sparse Row — biểu diễn đồ thị dạng mảng nén |
| CV | Cross-validation — kiểm chứng chéo |
| MLP | Multi-layer Perceptron — mạng nơ-ron truyền thẳng |
| ONNX | Open Neural Network Exchange — định dạng trao đổi mô hình |
| OSM | OpenStreetMap |
| p95 | Phân vị thứ 95 của phân bố độ trễ |
| SCC | Strongly Connected Component — thành phần liên thông mạnh |
| TLTK | Tài liệu tham khảo |

# DANH MỤC BẢNG

| Số hiệu | Tên bảng | Trang |
|---|---|---|
| 1.1 | So sánh ba thuật toán trong phạm vi đề tài | 3 |
| 3.1 | Bốn đồ thị, xếp theo quy mô. Ba đồ thị Hà Nội lồng nhau: Hà Nội ⊂ Hà Nội mở r… | 9 |
| 3.2 | Các nhóm đặc trưng | 10 |
| 4.1 | Trung vị runtime (ms) trên tập huấn luyện 3.000 truy vấn, và tỉ lệ truy vấn m… | 13 |
| 4.2 | Holdout 2.000 truy vấn mỗi đồ thị, cấu hình MLP + cổng 10 km, trừ 51 µs mỗi l… | 14 |
| 4.3 | Cùng cấu hình, tách theo tầng khoảng cách. Tầng gần và trung bình không gọi m… | 15 |
| 4.4 | Phân rã trên tập holdout (c = 51 µs). φ là tỉ lệ headroom trước khi trừ chi p… | 16 |
| 4.5 | Cùng mô hình, cùng dữ liệu, khác nhau ở chỗ có gọi mô hình cho mọi truy vấn h… | 17 |
| 4.6 | Huấn luyện trên một đồ thị, chấm trên đồ thị khác, cùng giao thức net và 51 µ… | 18 |
| 4.7 | Bỏ bớt nhóm đặc trưng, 5-fold CV trên 116k (metric speedup trung bình so với… | 18 |
| 4.8 | Tổng thời gian 3.000 truy vấn ở 116k khi thêm ALT. | 19 |
| 4.9 | Độ trễ suy luận một dòng (µs). | 21 |

# DANH MỤC HÌNH

| Số hiệu | Tên hình | Trang |
|---|---|---|
| 4.1 | Phân bố runtime theo nhóm khoảng cách, Hà Nội mở rộng | 14 |
| 4.2 | Tỉ lệ thuật toán nhanh nhất theo nhóm khoảng cách, Hà Nội mở rộng | 14 |
| 4.3 | Net speedup và headroom theo bốn quy mô; cột phải là cái giá của việc quyết đ… | 16 |
| 4.4 | Mức quan trọng đặc trưng (random forest, Hà Nội mở rộng) | 19 |
| 4.5 | Thêm ALT làm headroom của bài toán chọn sụp từ 19,3% xuống 0,4% | 20 |
| 4.6 | Truy vấn dưới cổng: không gọi mô hình, dùng thuật toán cố định tốt nhất | 21 |
| 4.7 | Truy vấn trên cổng: MLP chọn A* với độ tin cậy 77% | 22 |
