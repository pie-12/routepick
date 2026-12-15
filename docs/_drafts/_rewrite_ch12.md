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

## CHƯƠNG 2. PHƯƠNG PHÁP

### 2.1. Phát biểu bài toán


Cho đồ thị mạng đường $G$ và portfolio $A = \{$Dijkstra, A*, Bidirectional$\}$. Với mỗi truy vấn $x = (s, t)$:

1. Trích vector đặc trưng $\phi(x) \in \mathbb{R}^d$ chỉ dùng thông tin tính được nhanh (hình học, bậc đỉnh, cận dưới landmark).
2. Mô hình dự đoán phân phối xác suất $p(a \mid \phi(x))$ hoặc thời gian chạy kỳ vọng $\hat T(a, x)$.
3. Nếu truy vấn dưới cổng chi phí (khoảng cách chim bay $< 10$ km): chạy thuật toán cố định tốt nhất, không gọi mô hình. Ngược lại chọn $\hat a = \arg\max_a p(a \mid \phi(x))$.
4. Chạy $\hat a$ và trả về đường đi kèm bằng chứng thời gian.

Mục tiêu là tối thiểu hóa kỳ vọng thời gian chạy, không phải tối đa hóa độ chính xác phân loại: chọn nhầm sang thuật toán gần nhất thường chỉ mất vài phần trăm, trong khi chọn nhầm sang thuật toán chậm nhất có thể mất gấp đôi.

### 2.2. Kiến trúc hệ thống


Hệ thống gồm bốn tầng:

```
[OSM .osm.pbf] → [pyrosm + lọc SCC] → [CSV đỉnh/cạnh] → [SQLite]
                                            ↓
[Benchmark C++17: Dijkstra / A* / Bidirectional] → [runs.csv]
                                            ↓
[Trích đặc trưng: hình học, bậc, landmark] → [features.csv] → [Huấn luyện + CV]
                                            ↓
[FastAPI] → [Web demo MapLibre] → chọn A/B, chạy thật, hiện thời gian + quyết định
```

Tầng tính toán nặng (benchmark C++) tách khỏi tầng giao diện. API gọi lại đúng binary benchmark cho các truy vấn live, nhờ đó số liệu trên demo và số liệu huấn luyện đến từ cùng một cài đặt.

### 2.3. Dữ liệu


Nguồn. Dữ liệu OpenStreetMap tải từ Geofabrik dưới dạng `.osm.pbf` của Việt Nam (ODbL) [14]. Các endpoint Overpass/Nominatim bị chặn trong môi trường thực hiện, nên nhóm dùng pyrosm đọc trực tiếp PBF và cắt theo bounding box thay cho `graph_from_place` của OSMnx.

Tiền xử lý. Với mỗi đồ thị:

1. Lọc mạng đường phù hợp xe cơ giới (`network_type="driving"`), áp dụng quy tắc `oneway`, gộp chuỗi đỉnh bậc 2.
2. Chỉ giữ thành phần liên thông mạnh lớn nhất, bảo đảm mọi cặp truy vấn đều có đường. Với đồ thị trên 150.000 đỉnh, bước này dùng `scipy.sparse.csgraph` thay cho NetworkX để giữ thời gian dựng dưới một phút.
3. Đánh lại chỉ số đỉnh về $0..n-1$, lưu `nodes.csv`, `edges.csv` và `graph.json`.

Trọng số cạnh. Trọng số là thuộc tính `length` do pyrosm trả về, đã cộng dồn theo chuỗi đường sau khi gộp đỉnh bậc 2; nhóm không tính lại bằng haversine giữa hai đầu mút. Để bảo đảm heuristic đường chim bay của A* vẫn admissible, nhóm kiểm tra tỉ số $r = \text{length} / \text{haversine}$ trên toàn bộ cạnh của cả bốn đồ thị: $r_{\min} = 0{,}9994$–$0{,}9997$, tức `length` có thể nhỏ hơn haversine tối đa 0,06% (do `length` tính trên ellipsoid WGS84 còn heuristic tính trên mặt cầu $R = 6.371$ km). Sai lệch này nhỏ hơn nhiều so với sai số đo, và phép `verify` trên 20.000 truy vấn cho 0 sai lệch khoảng cách giữa ba thuật toán.

**Bảng 2.1.** Bốn đồ thị, xếp theo quy mô. Ba đồ thị Hà Nội lồng nhau: Hà Nội ⊂ Hà Nội mở rộng ⊂ Bắc Bộ, nhờ đó có thể tách ảnh hưởng của quy mô khỏi ảnh hưởng của vùng địa lý.

| Đồ thị | Kinh độ – vĩ độ | Đỉnh | Cạnh có hướng | Bậc ra TB | SCC |
|---|---|---:|---:|---:|---:|
| Đà Nẵng | 107,90–108,35 ; 15,95–16,15 | 24.576 | 64.210 | 2,61 | 1 |
| Hà Nội | 105,70–105,95 ; 20,90–21,15 | 50.909 | 124.787 | 2,45 | 1 |
| Hà Nội mở rộng | 105,62–106,02 ; 20,82–21,22 | 116.073 | 288.443 | 2,49 | 1 |
| Bắc Bộ | 105,40–106,21 ; 20,50–21,30 | 297.114 | 733.879 | 2,47 | 1 |

Sinh truy vấn. Mỗi đồ thị có hai tập truy vấn độc lập:

- Tập huấn luyện: 3.000 cặp nguồn–đích, phân tầng 900 gần (< 2 km) / 1.200 trung bình (2–10 km) / 900 xa (> 10 km), seed 42.
- Tập holdout: 2.000 cặp, cùng tỉ lệ phân tầng, seed 2027, sinh sau khi cấu hình đã được đóng băng (Mục 2.8).

Cả hai loại bỏ cặp trùng đỉnh hoặc gần hơn 100 m. Ở đồ thị Bắc Bộ, mật độ đường thưa hơn nên tỉ lệ truy vấn rơi vào tầng xa cao hơn thiết kế (49% thay vì 30%); báo cáo ghi nhận điều này khi đọc kết quả theo tầng.

### 2.4. Giao thức benchmark


Benchmark viết bằng C++17, biểu diễn đồ thị dạng CSR cho cả hai chiều, đo bằng `std::chrono::steady_clock`:

- Nạp đồ thị một lần cho cả file truy vấn; thời gian nạp không tính vào runtime.
- Mỗi thuật toán chạy một lần warm-up (bỏ) trước khi đo.
- Mỗi truy vấn đo 11 lần cho mỗi thuật toán, lấy median.
- Xoay vòng thứ tự thuật toán sau mỗi lần lặp để tránh thiên lệch cache lạnh.
- Ghi `runtime_ms`, `nodes_expanded`, `path_length_m`.
- Kiểm tra chéo: khoảng cách của A*, Bidirectional (và ALT khi bật) phải bằng Dijkstra. Kết quả: 0 sai lệch trên 20.000 truy vấn (12.000 huấn luyện + 8.000 holdout).

Tập huấn luyện và tập holdout được đo ở hai phiên riêng, cách nhau vài giờ, để tránh việc tinh chỉnh trên cùng phiên đo.

### 2.5. Đặc trưng


Đặc trưng phải tính được trước khi chạy thuật toán, nếu không mô hình sẽ rò rỉ đáp án. Ba nhóm, tổng 38 chiều:

**Bảng 2.2.** Các nhóm đặc trưng

| Nhóm | Số chiều | Nội dung |
|---|---:|---|
| Hình học | 6 | khoảng cách chim bay, hiệu tọa độ đông–tây và bắc–nam, trị tuyệt đối, log khoảng cách |
| Cấu trúc cục bộ | 10 | bậc ra của nguồn và đích, min/max/tỉ số, bậc trung bình lân cận, độ dài cạnh trung bình quanh hai đỉnh, ước lượng số chặng |
| Landmark (ALT) | 22 | 16 cận dưới đã sắp xếp giảm dần, cộng max / mean / std, tỉ lệ cận dưới trên khoảng cách chim bay, tỉ lệ nghịch, cận dưới chia độ dài cạnh trung bình |

Cận dưới landmark trên đồ thị có hướng. Với landmark $L$, gọi $d(s,t)$ là khoảng cách thật. Từ bất đẳng thức tam giác:

$$d(L,t) \le d(L,s) + d(s,t) \;\Rightarrow\; d(s,t) \ge d(L,t) - d(L,s)$$

$$d(s,L) \le d(s,t) + d(t,L) \;\Rightarrow\; d(s,t) \ge d(s,L) - d(t,L)$$

Vì vậy

$$h(s,t) = \max\Big(0,\ \max_k \max\big(d(L_k,t) - d(L_k,s),\ d(s,L_k) - d(t,L_k)\big)\Big)$$

là cận dưới hợp lệ trên đồ thị có hướng. Công thức một chiều $|d(L,s) - d(L,t)|$ thường được dùng trong tài liệu chỉ đúng trên đồ thị vô hướng; trên mạng đường một chiều nó có thể vượt khoảng cách thật và làm A* trả lời sai. Nhóm tính cả khoảng cách xuôi $d(L,\cdot)$ và ngược $d(\cdot,L)$ cho 16 landmark chọn bằng farthest-point sampling, rồi kiểm chứng: $\max(h/d) = 1{,}0000$ và độ chặt trung vị $h/d = 0{,}95$.

Bất biến hoán vị. Ở phiên bản đầu, 8 landmark được đặt tên `lb_0..lb_7` theo thứ tự chọn; khi áp mô hình của thành phố này sang thành phố khác, `lb_0` của Đà Nẵng không tương ứng với `lb_0` của Hà Nội. Nhóm sửa bằng cách sắp xếp 16 giá trị giảm dần trong từng truy vấn và chỉ giữ thêm các thống kê bất biến hoán vị. Nhờ vậy vector đặc trưng có cùng ngữ nghĩa ở mọi thành phố.

### 2.6. Mô hình


Năm họ mô hình được so sánh: Logistic Regression (chuẩn hóa đặc trưng, `class_weight="balanced"`), Random Forest (50–400 cây), HistGradientBoosting (300 vòng), MLP (64–32, early stopping) và một phương án hồi quy chi phí (một HistGradientBoostingRegressor cho mỗi thuật toán, dự đoán $\log(1+T)$ rồi chọn $\arg\min$).

Đánh giá bằng 5-fold stratified cross-validation; mọi metric chính sách tính trên dự đoán ngoài fold.

Mô hình triển khai là MLP 64–32, một lựa chọn cố định cho cả bốn quy mô, vì ba lý do:

1. Chất lượng chính sách tốt nhất ở hai đồ thị lớn (1,122× ở 116k và 1,060× ở 297k trên dự đoán ngoài fold, so với 1,080× và 1,027× của Random Forest).
2. Xuất được ONNX và chạy ổn định với onnxruntime.
3. HistGradientBoosting nhỉnh hơn MLP khoảng 0,007× ở 116k nhưng không xuất được ONNX với phiên bản skl2onnx hiện tại (lỗi chuyển đổi thuộc tính), nên chỉ dùng làm mốc tham chiếu offline; chênh lệch này nằm trong nửa độ rộng khoảng tin cậy.

Việc chốt một họ mô hình cho mọi quy mô là để tránh bậc tự do "chọn mô hình theo dataset sau khi đã xem kết quả".

### 2.7. Baseline và độ đo


Baseline là thuật toán cố định có tổng thời gian nhỏ nhất trên chính tập đang xét – không phải thuật toán thắng nhiều truy vấn nhất. Hai tiêu chí này khác nhau: ở 116k, A* thắng 55% truy vấn nhưng Bidirectional lại có tổng thời gian gần bằng; ở Đà Nẵng, Bidirectional thắng cả hai. Baseline được chốt trên tập huấn luyện rồi áp nguyên sang holdout, không chọn lại trên holdout.

Chi phí quyết định được trừ vào mọi truy vấn có gọi mô hình: 3 µs trích đặc trưng cộng 48,1 µs suy luận ONNX (trung vị của 7 vòng × 300 lần đo), tổng 51 µs.

Các độ đo chính:

- Net speedup $= \dfrac{\sum_x T_{\text{base}}(x)}{\sum_x \big(T_{\text{policy}}(x) + c(x)\big)}$, với $c(x)$ là chi phí quyết định.
- Phần trăm thời gian giảm $= 1 - 1/\text{net speedup}$ – dùng thống nhất cho tổng, median và p95, tránh trộn hai quy ước phần trăm.
- Khoảng tin cậy 95% theo bootstrap ghép cặp 2.000 lần.
- Oracle: tổng thời gian nếu luôn chọn thuật toán nhanh nhất; headroom $= \text{oracle}/\text{baseline} - 1$.
- Tỉ lệ headroom khai thác $= (\text{net} - 1)/(\text{oracle} - 1)$.

Nhóm không dùng trung bình tỉ số làm metric chính: nó cho trọng số bằng nhau giữa một truy vấn 50 µs và một truy vấn 50 ms, và không phản ánh chi phí hệ thống.

### 2.8. Cổng quyết định


Chi phí 51 µs là hằng số, trong khi thời gian tìm đường biến thiên ba bậc độ lớn. Với một truy vấn 0,5 ms, quyết định chiếm hơn 10% ngân sách; với truy vấn 10 ms, nó chỉ còn 0,5%. Vì vậy nhóm đóng băng một cổng theo chi phí:

- Nếu khoảng cách chim bay $< 10$ km: chạy luôn thuật toán cố định tốt nhất của đồ thị, không gọi mô hình (chỉ trả 3 µs trích đặc trưng).
- Nếu $\ge 10$ km: gọi MLP và chạy thuật toán nó chọn.

Ngưỡng 10 km cố định cho mọi đồ thị, trùng ranh giới tầng "xa" của thiết kế truy vấn, và được chốt trước khi sinh tập holdout. Bản không cổng (gọi mô hình mọi truy vấn) được báo cáo như hàng đối chứng để thấy đúng giá của 51 µs. Selective prediction theo ngưỡng xác suất được giữ ở mức phụ lục, không dùng trong kết quả chính.

---

### 2.9. Triển khai và kiểm thử hệ thống

Hệ thống gồm bốn thành phần chạy cùng một cài đặt: binary C++17 (benchmark và solve), pipeline Python (đặc trưng, huấn luyện, xuất ONNX), API FastAPI và web React + MapLibre. API gọi binary qua subprocess với đường dẫn tương đối và thư mục làm việc cố định, nhờ đó số liệu trên demo và số liệu dùng để huấn luyện đến từ cùng một mã nguồn.

Kiểm thử được chia làm bốn nhóm.

Đúng đắn của thuật toán. Lệnh verify so khoảng cách của A*, Bidirectional và ALT với Dijkstra trên từng truy vấn: 0 sai lệch trên 20.000 truy vấn (12.000 huấn luyện và 8.000 holdout); ALT được kiểm riêng trên 3.000 truy vấn và cũng khớp hoàn toàn.

Nhất quán giữa huấn luyện và phục vụ. Hai phía dùng chung lớp CityContext để trích đặc trưng nên không có hai cài đặt song song. Mô hình sau khi xuất ONNX được so với bản scikit-learn trên 500 dòng: chênh lệch xác suất lớn nhất 8,2×10⁻⁷ và tỉ lệ trùng nhãn 100%.

Trọng số và tính admissible. Tỉ số length/haversine được kiểm trên toàn bộ cạnh của bốn đồ thị, nhỏ nhất 0,9994; vì vậy heuristic đường chim bay không thể vượt khoảng cách thật quá 0,06%, và verify xác nhận không có sai lệch đường đi.

Giao diện lập trình. Các endpoint /query, /nearest/{city}, /queries/sample/{city}, /queries/{city}/{id}, /benchmark/summary và /history được kiểm bằng tay với ba trường hợp: truy vấn hợp lệ, chỉ số ngoài phạm vi (400) và thành phố chưa dựng đồ thị (503). Mỗi lần dự đoán được ghi vào SQLite để đối chiếu sau.

Phần kiểm thử này còn hạn chế: chưa có unit test tự động, chưa có kiểm thử tải và chưa đo độ trễ end-to-end của API khi có nhiều truy vấn đồng thời.

