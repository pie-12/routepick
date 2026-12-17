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
| 1.1 | So sánh ba thuật toán trong phạm vi đề tài | 5 |
| 2.1 | Chín vùng đô thị cắt theo bbox từ OpenStreetMap Việt Nam (nguồn: `data/proces… | 12 |
| 2.2 | Bốn loại tập truy vấn và vai trò trong quy trình thực nghiệm (nguồn: `docs/PI… | 14 |
| 2.3 | Bốn biến thể đặc trưng ứng viên trong quy trình chọn mô hình gộp (nguồn: `pip… | 18 |
| 3.1 | Hệ số biến thiên thời gian chạy và độ ổn định nhãn chia đôi trên chín vùng đô… | 27 |
| 3.2 | Độ lệch thời gian chạy ghép cặp `t_mới / t_cũ`, tỉ lệ đổi nhãn và sự dịch chu… | 29 |
| 3.3 | Thời gian chạy trung vị, tổng thời gian, cơ cấu nhãn thắng và thuật toán cố đ… | 31 |
| 3.4 | Kết quả đóng băng v1 trên tập `hold1` (2.000 truy vấn/vùng, `V0` 38 cột, MLP… | 33 |
| 3.5 | Kết quả đóng băng v1 tách riêng trên tầng truy vấn xa (> 10 km) của tập `hold… | 34 |
| 3.6 | Kết quả v2 trên bảy vùng hoạt động với tập phân tầng `hold2` (2.000 truy vấn/… | 35 |
| 3.7 | Kết quả trên tập ngẫu nhiên đều tự nhiên `hold2u` (1.000 truy vấn/vùng, `seed… | 37 |
| 3.8 | Tốc độ tăng ròng bảo thủ trên `hold2` khi biến thiên tỉ lệ truy vấn xa p ∈ [0… | 38 |
| 3.9 | Phân tích hoà vốn ( T_base, h, φ, ρ, net) trên tập `hold2` của bảy vùng hoạt… | 41 |
| 3.10 | Sai số tuyệt đối trung bình (MAE) và độ chính xác quyết định nhị phân (net >… | 42 |
| 3.11 | Đối chiếu ba cơ chế cổng (`G0` không cổng, `G1` cố định 10 km, `G2` tuyến tín… | 44 |
| 3.12 | Trung bình tốc độ tăng ròng LOGO trên tập `dev` của 7 vùng hoạt động (cổng 10… | 46 |
| 3.13 | Kết quả chuyển giao LOGO (`Z0`, `F100`, `F+`) so với mô hình nội vùng trên tậ… | 47 |
| 3.14 | Kết quả cắt bỏ nhóm đặc trưng đầy đủ 38 cột (5-fold CV trên tập `dev` của 7 v… | 49 |
| 3.15 | Tổng thời gian chạy 3.000 truy vấn `dev` trên vùng Hà Nội mở rộng (116.073 đỉ… | 51 |
| 3.16 | Kết quả 6 tổ hợp ALT với landmark lỗi thời (`alt_stale`) và landmark tính mới… | 52 |
| 3.17 | Độ trễ suy luận ONNX đơn dòng, theo lô 256 dòng và phân rã chi phí quyết định… | 55 |
| 4.1 | Đối chiếu mục tiêu đề ra ở phần Mở đầu với kết quả thực tế (nguồn: `docs/resu… | 66 |
| B.1 | Danh mục đầy đủ các đặc trưng cấp truy vấn và cấp đồ thị (nguồn: `pipeline/fe… | vi |
| B.2 | Thành phần cột của bốn biến thể đặc trưng `V0..V2` và tập con cổng tuyến tính… | vii |
| C.1 | Thí nghiệm thăm dò sau đóng băng v1 trên tập `dev` (3.000 truy vấn, Portfolio… | ix |

# DANH MỤC HÌNH

| Số hiệu | Tên hình | Trang |
|---|---|---|
| 3.1 | Phân bố thời gian chạy theo tầng khoảng cách trên vùng Hà Nội mở rộng | 32 |
| 3.2 | Cơ cấu thuật toán nhanh nhất theo tầng khoảng cách trên vùng Hà Nội mở rộng | 33 |
| 3.3 | Đường cong tốc độ tăng ròng theo tỉ lệ truy vấn xa p trên hold2 và vị trí thự… | 39 |
| 3.4 | Tốc độ tăng ròng, biên lợi ích headroom và tác động chi phí quyết định ở trun… | 40 |
| 3.5 | Phân bố sai số dự báo hoà vốn từ mẫu thử theo kích thước pilot N trên tập phá… | 43 |
| 3.6 | So sánh tốc độ tăng ròng LOGO trên tập phát triển giữa bốn biến thể đặc trưng… | 47 |
| 3.7 | Đường cong chuyển giao LOGO theo số lượng truy vấn đích N và đối chiếu từng v… | 49 |
| 3.8 | Mức quan trọng đặc trưng trên vùng Hà Nội mở rộng cho thấy các cận dưới landm… | 50 |
| 3.9 | Bổ sung ALT tĩnh làm biên lợi ích của bài toán chọn thuật toán trên vùng Hà N… | 52 |
| 3.10 | Tổng thời gian thực thi năm thuật toán và biên lợi ích Portfolio 3 so với Por… | 53 |
| 3.11 | Minh hoạ nhánh truy vấn dưới ngưỡng cổng trên ứng dụng bản đồ ngoại tuyến: hệ… | 57 |
| 3.12 | Minh hoạ nhánh truy vấn vượt ngưỡng cổng trên ứng dụng bản đồ ngoại tuyến: hệ… | 57 |
