# Ba thuật toán tìm đường đi ngắn nhất

Các thuật toán dưới đây tìm đường đi có tổng trọng số nhỏ nhất trên đồ thị. Đỉnh biểu diễn địa điểm, cạnh biểu diễn đường nối và trọng số có thể là khoảng cách, thời gian hoặc chi phí.

## 1. Dijkstra

Dijkstra bắt đầu từ đỉnh nguồn và lần lượt chọn đỉnh chưa xử lý có khoảng cách tạm thời nhỏ nhất. Sau đó, thuật toán cập nhật khoảng cách đến các đỉnh lân cận. Quá trình tiếp tục cho đến khi xử lý xong đỉnh đích hoặc không còn đỉnh có thể đi tới.

- **Điều kiện:** mọi trọng số cạnh phải không âm.
- **Ưu điểm:** bảo đảm tìm được đường đi ngắn nhất khi thỏa điều kiện; có thể tìm khoảng cách từ một nguồn tới nhiều đỉnh.
- **Hạn chế:** có thể duyệt nhiều đỉnh không nằm gần đích; không phù hợp với cạnh có trọng số âm.
- **Độ phức tạp:** thường là `O((V + E) log V)` khi dùng danh sách kề và hàng đợi ưu tiên, với `V` là số đỉnh và `E` là số cạnh.

## 2. A* (A-star)

A* ưu tiên những đỉnh có giá trị `f(n) = g(n) + h(n)` nhỏ nhất. Trong đó, `g(n)` là chi phí đã biết từ nguồn tới đỉnh `n`, còn `h(n)` là ước lượng chi phí từ `n` tới đích. Hàm ước lượng giúp hướng việc tìm kiếm về phía đích.

- **Điều kiện:** trọng số cạnh không âm. Để bảo đảm tối ưu, hàm `h` không được đánh giá cao hơn chi phí thực còn lại; với cách cài đặt đóng đỉnh mà không mở lại, `h` còn cần tính nhất quán.
- **Ưu điểm:** có thể duyệt ít đỉnh hơn Dijkstra nếu có hàm ước lượng tốt. Khi `h(n) = 0`, A* hoạt động như Dijkstra.
- **Hạn chế:** hiệu quả phụ thuộc vào hàm ước lượng và có thể cần nhiều bộ nhớ để lưu các đỉnh đã phát hiện.
- **Ứng dụng:** tìm đường từ một vị trí đến một đích cụ thể; chẳng hạn dùng khoảng cách đường chim bay làm ước lượng khi trọng số là khoảng cách phù hợp.

## 3. Bellman–Ford

Bellman–Ford khởi tạo khoảng cách từ nguồn, sau đó lặp lại việc cập nhật khoảng cách qua tất cả các cạnh tối đa `V - 1` lượt. Một lượt kiểm tra bổ sung giúp phát hiện chu trình có tổng trọng số âm có thể đi tới từ nguồn.

- **Điều kiện:** cho phép cạnh có trọng số âm. Đường đi ngắn nhất tới đích không xác định nếu một chu trình âm có thể đi tới từ nguồn và từ đó đi tiếp tới đích.
- **Ưu điểm:** xử lý được trọng số âm và phát hiện chu trình âm có thể đi tới từ nguồn.
- **Hạn chế:** thường chậm hơn Dijkstra trên đồ thị lớn.
- **Độ phức tạp:** `O(VE)` thời gian và thường `O(V)` bộ nhớ bổ sung.

## So sánh nhanh

| Thuật toán | Cạnh âm | Dùng ước lượng tới đích | Đặc điểm |
| --- | --- | --- | --- |
| Dijkstra | Không | Không | Phù hợp khi các chi phí không âm. |
| A* | Không | Có | Tập trung tìm đường tới một đích cụ thể. |
| Bellman–Ford | Có | Không | Xử lý cạnh âm và phát hiện chu trình âm. |
