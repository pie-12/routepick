# LỜI CẢM ƠN

Chúng em xin cảm ơn TS. Đặng Đại Thọ đã hướng dẫn nhóm trong suốt học kỳ. Những buổi trao đổi với thầy, đặc biệt là các câu hỏi về cách chọn baseline và cách đọc kết quả, đã khiến nhóm bỏ một số kết luận ban đầu và làm lại phần thực nghiệm. Phần phân rã hoà vốn ở Chương 4 cũng bắt đầu từ một góp ý của thầy về việc phải tách chi phí quyết định ra khỏi thời gian tìm đường.

Chúng em cảm ơn quý thầy cô Khoa Khoa học Máy tính đã góp ý cho đề cương và bản thử của đồ án. Các góp ý về độ đo và về việc kiểm chứng trên tập độc lập đã được nhóm đưa vào báo cáo này.

Chúng em cảm ơn bạn Đàm Thanh Phượng đã cùng thu thập dữ liệu, chạy benchmark và kiểm tra kết quả, và cảm ơn gia đình, bạn bè đã tạo điều kiện để nhóm hoàn thành đồ án đúng hạn.

Báo cáo vẫn còn thiếu sót, nhóm mong nhận được góp ý của quý thầy cô và các bạn.

Đà Nẵng, tháng 11 năm 2026

Nguyễn Tùng Lâm — Đàm Thanh Phượng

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
