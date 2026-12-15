Viết lại văn phong cho phần dưới đây của đồ án. Giữ NGUYÊN: mọi con số, trích dẫn [n], tiêu đề mục, thứ tự mục, toàn bộ bảng markdown và dòng hình ảnh (chép y nguyên từng dòng bảng/hình). Chỉ viết lại các đoạn văn xuôi.

Luật: văn học thuật tiếng Việt, khách quan, không "em/chúng em/mình/tôi"; đoạn 3–6 câu; giải thích thuật ngữ ngay trong câu khi xuất hiện lần đầu; không in đậm; không sáo ngữ; không thêm dữ kiện hay khẳng định mới; mỗi khẳng định kỹ thuật phải có căn cứ ngay trong câu.

Trả về đúng phần markdown đã viết lại, không giải thích gì thêm.

## CHƯƠNG 1. TỔNG QUAN VÀ CƠ SỞ LÝ THUYẾT

### 1.1. Bài toán tìm đường ngắn nhất


Cho đồ thị có hướng $G = (V, E)$ với hàm trọng số không âm $w: E \to \mathbb{R}_{\ge 0}$. Với hai đỉnh $s, t \in V$, bài toán tìm đường ngắn nhất yêu cầu tìm đường đi $P = (s = v_0, v_1, \dots, v_k = t)$ sao cho $\sum_{i=0}^{k-1} w(v_i, v_{i+1})$ nhỏ nhất.

Trong mạng đường, đỉnh biểu diễn giao lộ hoặc điểm trên đường, cạnh biểu diễn đoạn đường, trọng số là chiều dài (mét) hoặc thời gian đi. Đề tài xét truy vấn một nguồn – một đích, là đơn vị đo thời gian phản hồi của dịch vụ chỉ đường.

### 1.2. Các thuật toán trong phạm vi


Dijkstra. Duy trì tập đỉnh đã chốt và hàng đợi ưu tiên theo khoảng cách tạm thời; mỗi bước lấy đỉnh có khoảng cách nhỏ nhất, chốt nó và nới lỏng các cạnh ra. Với heap nhị phân, độ phức tạp là $O((|V| + |E|)\log|V|)$. Dijkstra đúng với trọng số không âm, không phụ thuộc heuristic, nhưng mở rộng theo hình tròn nên có thể duyệt nhiều đỉnh không cần thiết.

**A\*.** Là Dijkstra có thêm hàm heuristic $h(v)$ ước lượng khoảng cách từ $v$ đến $t$; hàng đợi ưu tiên theo $f(v) = g(v) + h(v)$. Nếu $h$ admissible (không lớn hơn khoảng cách thật) và consistent, A* vẫn cho lời giải tối ưu. Trong mạng đường, heuristic tự nhiên là khoảng cách đường chim bay. Heuristic càng sát khoảng cách thật thì số đỉnh mở rộng càng ít; nhưng chi phí tính $h$ cho mỗi lần nới lỏng và việc mạng đường Việt Nam có nhiều đường bao quanh (detour lớn) làm giảm lợi ích.

Bidirectional Dijkstra. Chạy đồng thời hai tìm kiếm từ $s$ và từ $t$ trên đồ thị và đồ thị đảo, dừng khi hai vùng gặp nhau. Điều kiện dừng đúng là khi tổng khóa nhỏ nhất của hai hàng đợi không nhỏ hơn độ dài đường đi tốt nhất đã tìm được; ứng viên tốt nhất có thể đi qua một đỉnh chung hoặc qua một cạnh nối hai phía. Về lý thuyết, thuật toán thường giảm số đỉnh mở rộng so với Dijkstra một phía, nhưng phải trả chi phí quản lý hai hàng đợi và hai mảng khoảng cách.

Bảng 1.1 tóm tắt đặc điểm của ba thuật toán.

**Bảng 1.1.** So sánh ba thuật toán trong phạm vi đề tài

| Tiêu chí | Dijkstra | A* | Bidirectional Dijkstra |
|---|---|---|---|
| Ý tưởng | Mở rộng từ nguồn theo khoảng cách nhỏ nhất | Mở rộng có định hướng nhờ heuristic | Tìm từ hai phía, gặp ở giữa |
| Điều kiện tối ưu | Trọng số không âm | Heuristic admissible/consistent | Trọng số không âm |
| Chi phí bộ nhớ | Trung bình | Trung bình | Cao hơn (hai phía) |
| Phụ thuộc dữ liệu | Thấp | Cao (chất lượng heuristic) | Trung bình |
| Điểm yếu | Duyệt rộng | Heuristic kém làm mất lợi thế | Overhead hai hàng đợi |

Không thuật toán nào tối ưu cho mọi truy vấn. Truy vấn rất ngắn thì chi phí khởi tạo quyết định; truy vấn dài và mạng đường thẳng thì A* có lợi; truy vấn trung bình trên mạng đường đô thị dày thì tìm hai phía thường thắng. Đây chính là động lực của việc chọn thuật toán theo từng truy vấn.

### 1.3. Bài toán chọn thuật toán


Bài toán algorithm selection được Rice phát biểu năm 1976 [1]: cho một tập thuật toán $A$, một phân bố bài toán $X$ và một độ đo hiệu năng $m$, cần tìm hàm chọn $S: X \to A$ sao cho kỳ vọng $m(S(x), x)$ là nhỏ nhất. Hệ thống chọn thuật toán thường gồm bốn thành phần: tập thuật toán (portfolio), bộ trích xuất đặc trưng, mô hình dự đoán và chiến lược chọn.

Hai họ tiếp cận phổ biến:

- Per-instance selection: mỗi bài toán là một instance độc lập, ví dụ một công thức SAT. SATzilla [4] và ASlib [5] là các hệ thống tiêu biểu; chúng học từ đặc trưng của instance để chọn solver.
- Per-query selection: mỗi instance là một truy vấn trên cùng một đồ thị. Đặc trưng không chỉ đến từ đồ thị mà còn từ cặp nguồn–đích, nên mô hình có thể học được rằng trên cùng một thành phố, truy vấn ngắn và truy vấn dài cần thuật toán khác nhau.

Đề tài đi theo họ thứ hai. Với mỗi truy vấn $x = (G, s, t)$, gọi $T(a, x)$ là thời gian chạy của thuật toán $a$. Nhãn huấn luyện là $a^\* = \arg\min_{a \in A} T(a, x)$, và mục tiêu của mô hình là dự đoán $a^\*$ từ các đặc trưng tính được trước khi chạy bất kỳ thuật toán nào.

Algorithm selection có nền tảng lý thuyết từ Rice [1] và được hệ thống hóa trong khảo sát của Kerschke và cộng sự [2]. Các hệ thống nổi bật gồm SATzilla [4] cho bài toán SAT và ASlib [5] – một thư viện chuẩn hóa việc đánh giá algorithm selection. Điểm chung của các hệ thống này là xây dựng portfolio, trích đặc trưng instance, huấn luyện mô hình dự đoán và đánh giá bằng chi phí thực tế thay vì chỉ bằng độ chính xác phân loại.

### 1.4. Học máy cho bài toán tìm đường
Hướng dùng học máy cho bài toán tìm đường được chia làm hai nhánh: chọn thuật toán trong một portfolio, hoặc thay đổi bên trong thuật toán. Đề tài đi theo nhánh thứ nhất.

- xAI-for-SPP (2025) benchmark chín thuật toán tìm đường trên đồ thị ngẫu nhiên, hình học và thực tế, sau đó dùng SHAP và học máy để chọn thuật toán cho cả đồ thị dựa trên đặc trưng của đồ thị [11].
- Dùng ML để tăng tốc Dijkstra: một số nghiên cứu dự đoán khoảng cách hoặc cắt tỉa cạnh bằng mô hình học, tức thay đổi bên trong thuật toán thay vì chọn trong portfolio.
- MAPFAST dùng học máy chọn thuật toán cho Multi-Agent Path Finding – cùng tinh thần nhưng khác bài toán và khác đặc trưng.

### 1.5. Engine định tuyến trong công nghiệp


OSRM dùng Contraction Hierarchies hoặc Multi-Level Dijkstra; GraphHopper dùng CH/ALT; pgRouting cung cấp Dijkstra, A*, Bidirectional Dijkstra như các hàm SQL [9][10][12]. Các engine này chọn một cấu hình cố định cho toàn hệ thống, không dùng mô hình học để chọn thuật toán theo từng truy vấn, và không công bố benchmark per-query trên dữ liệu Việt Nam.

### 1.6. Truy vấn nhóm và điểm hẹn


Bài toán tìm điểm hẹn cho nhiều người là một dạng group nearest neighbor (GNN), được nghiên cứu từ đầu những năm 2000 [13]: cho một tập điểm truy vấn (vị trí của từng người) và một tập ứng viên (địa điểm), tìm ứng viên tối thiểu hóa tổng hoặc cực đại khoảng cách. Biến thể "công bằng" tối thiểu hóa thời gian của người thiệt nhất. Với $k$ người và $m$ ứng viên, một lần gợi ý cần $k \times m$ truy vấn tìm đường – đây là workload mà chọn thuật toán theo từng truy vấn có thể có lợi, và là hướng mở rộng của demo.

### 1.7. Chi phí quyết định và cổng gọi mô hình


Mô hình có thể sai. Trong định tuyến, một lựa chọn sai không làm kết quả sai (cả ba thuật toán đều đúng) nhưng làm truy vấn chậm hơn. Có hai cách giới hạn rủi ro này.

Cách thứ nhất là từ chối theo độ tin cậy (selective prediction) [6][7]: nếu xác suất cao nhất mà mô hình gán cho một thuật toán nhỏ hơn ngưỡng τ thì không dùng lựa chọn đó mà quay về thuật toán fallback. Đánh đổi được mô tả bằng đường cong risk–coverage: tăng $\tau$ thì coverage giảm nhưng rủi ro trên phần đã quyết định cũng giảm. Cách này phù hợp khi mô hình có xác suất hiệu chuẩn tốt; với mô hình "mềm" như Random Forest trên dữ liệu này, đường cong gãy sớm nên nhóm chỉ giữ nó ở phụ lục.

Cách thứ hai – được dùng trong kết quả chính – là cổng theo chi phí: chỉ gọi mô hình khi truy vấn đủ đắt để 51 µs chi phí quyết định là đáng kể. Cổng này không cần xác suất hiệu chuẩn, chỉ cần một đại lượng đo trước khi chạy (khoảng cách chim bay), và trực tiếp bảo vệ độ trễ của các truy vấn phổ biến.

### 1.8. Khoảng trống


Trong nhóm 28 đề tài đăng ký của cộng đồng AWAD-FIT-HCMUS, không có đề tài nào về algorithm selection hay benchmark hiệu năng định tuyến. Trong tài liệu công bố, per-instance selection đã phổ biến và đã có per-graph selection cho shortest path; tuy nhiên per-query selection trên mạng đường Việt Nam, kèm kiểm tra chuyển giao giữa hai thành phố và cơ chế từ chối quyết định, là tổ hợp nhóm chưa tìm thấy trong các công trình đã khảo sát. Báo cáo không khẳng định "chưa từng có ai làm"; đây là khoảng trống theo phạm vi khảo sát của nhóm.

---

