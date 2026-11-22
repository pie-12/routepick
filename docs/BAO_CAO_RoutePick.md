# BÁO CÁO ĐỒ ÁN CHUYÊN NGÀNH 2

## RoutePick – Học cách chọn thuật toán tìm đường theo từng truy vấn trên bản đồ Việt Nam

**Sinh viên thực hiện:** Nguyễn Tùng Lâm – 23IT138; Đàm Thanh Phượng – 23IT219
**Lớp:** 23JIT – Khoa Kỹ thuật Phần mềm
**Giảng viên hướng dẫn:** TS. Đặng Đại Thọ
**Trường:** Đại học Công nghệ Thông tin và Truyền thông Việt–Hàn (VKU), Đại học Đà Nẵng
**Học kỳ:** 1, năm học 2026–2027

---

## MỞ ĐẦU

### 1. Lý do chọn đề tài

Bài toán tìm đường ngắn nhất là một trong những bài toán nền tảng của khoa học máy tính và là lõi của mọi ứng dụng bản đồ. Với một mạng đường có trọng số không âm, nhiều thuật toán cùng cho lời giải đúng, nhưng **không có thuật toán nào nhanh nhất cho mọi truy vấn**. Dijkstra duyệt rộng nhưng ổn định và có chi phí khởi tạo thấp; A* mở rộng ít đỉnh hơn nhờ heuristic nhưng lại tốn thêm chi phí tính heuristic và có thể mất lợi thế khi mạng đường quanh co; Bidirectional Dijkstra tìm từ hai phía, thường thắng ở cự ly trung bình nhưng phải quản lý hai hàng đợi ưu tiên.

Các thư viện định tuyến phổ biến như OSRM, GraphHopper hay pgRouting thường chọn một thuật toán hoặc một cấu hình tiền xử lý cố định cho toàn hệ thống [8][9][10]. Cách làm này đơn giản, dễ vận hành, nhưng bỏ qua việc mỗi truy vấn có thể phù hợp với một thuật toán khác nhau. Trong khi đó, lĩnh vực *algorithm selection* đã chứng minh rằng một mô hình học máy nhẹ có thể chọn thuật toán tốt hơn một lựa chọn cố định nếu biết trích xuất đặc trưng của bài toán [1][2][3].

Đề tài **RoutePick** được xây dựng để trả lời câu hỏi đó trên dữ liệu Việt Nam: liệu một mô hình học máy nhẹ, huấn luyện trên mạng đường của một thành phố, có thể chọn thuật toán tìm đường nhanh nhất cho từng cặp điểm đi–đến, và chuyển được sang thành phố khác hay không. Sản phẩm không phải một ứng dụng dẫn đường cho người dùng cuối, mà là một **nền tảng benchmark và chọn thuật toán** có số liệu đo được, có giải thích và có cơ chế an toàn khi mô hình không chắc chắn.

### 2. Mục tiêu

- Cài đặt và kiểm chứng ba thuật toán Dijkstra, A*, Bidirectional Dijkstra trên cùng một biểu diễn đồ thị.
- Xây dựng pipeline chuyển dữ liệu OpenStreetMap của Đà Nẵng và Hà Nội thành đồ thị có trọng số, sinh truy vấn phân tầng và đo thời gian chạy có thể tái lập.
- Trích xuất đặc trưng của truy vấn và đồ thị, huấn luyện mô hình phân loại chọn thuật toán nhanh nhất.
- Đánh giá trong cùng thành phố và kiểm tra chuyển giao giữa hai thành phố.
- Bổ sung cơ chế selective prediction: khi mô hình không đủ tự tin thì từ chối quyết định và quay về thuật toán an toàn.
- Xây dựng web demo, cơ sở dữ liệu benchmark, báo cáo và slide.

### 3. Đóng góp

1. **Bộ benchmark tái lập** cho ba thuật toán tìm đường trên mạng đường OSM của Đà Nẵng (24.576 đỉnh) và Hà Nội (50.909 đỉnh), với 1.000 truy vấn mỗi thành phố, 11 lần đo mỗi truy vấn và kiểm tra chéo khoảng cách giữa ba thuật toán.
2. **Mô hình chọn thuật toán theo từng truy vấn** dùng đặc trưng hình học, cấu trúc cục bộ của đồ thị và cận dưới landmark (ALT); so sánh bốn họ mô hình và một phương án hồi quy chi phí.
3. **Đánh giá chuyển giao giữa hai thành phố** theo cả hai chiều, kèm phân tích theo nhóm khoảng cách.
4. **Cơ chế selective prediction** với đường cong risk–coverage, phân tích đánh đổi giữa coverage, speedup và mức chậm tệ nhất, so sánh hai lựa chọn fallback.
5. **Nền tảng demo** chạy thật ba thuật toán trên bản đồ, hiển thị thời gian, lựa chọn của mô hình, độ tin cậy và đường đi.

### 4. Bố cục báo cáo

Báo cáo gồm năm chương: Chương 1 trình bày cơ sở lý thuyết; Chương 2 tổng quan công trình liên quan; Chương 3 mô tả bài toán, dữ liệu và phương pháp; Chương 4 trình bày thực nghiệm và kết quả; Chương 5 thảo luận, hạn chế và hướng phát triển.

---

## CHƯƠNG 1. CƠ SỞ LÝ THUYẾT

### 1.1. Bài toán tìm đường ngắn nhất

Cho đồ thị có hướng $G = (V, E)$ với hàm trọng số không âm $w: E \to \mathbb{R}_{\ge 0}$. Với hai đỉnh $s, t \in V$, bài toán tìm đường ngắn nhất yêu cầu tìm đường đi $P = (s = v_0, v_1, \dots, v_k = t)$ sao cho $\sum_{i=0}^{k-1} w(v_i, v_{i+1})$ nhỏ nhất.

Trong mạng đường, đỉnh biểu diễn giao lộ hoặc điểm trên đường, cạnh biểu diễn đoạn đường, trọng số là chiều dài (mét) hoặc thời gian đi. Đề tài xét truy vấn **một nguồn – một đích**, là đơn vị đo thời gian phản hồi của dịch vụ chỉ đường.

### 1.2. Các thuật toán trong phạm vi

**Dijkstra.** Duy trì tập đỉnh đã chốt và hàng đợi ưu tiên theo khoảng cách tạm thời; mỗi bước lấy đỉnh có khoảng cách nhỏ nhất, chốt nó và nới lỏng các cạnh ra. Với heap nhị phân, độ phức tạp là $O((|V| + |E|)\log|V|)$. Dijkstra đúng với trọng số không âm, không phụ thuộc heuristic, nhưng mở rộng theo hình tròn nên có thể duyệt nhiều đỉnh không cần thiết.

**A\*.** Là Dijkstra có thêm hàm heuristic $h(v)$ ước lượng khoảng cách từ $v$ đến $t$; hàng đợi ưu tiên theo $f(v) = g(v) + h(v)$. Nếu $h$ admissible (không lớn hơn khoảng cách thật) và consistent, A* vẫn cho lời giải tối ưu. Trong mạng đường, heuristic tự nhiên là khoảng cách đường chim bay. Heuristic càng sát khoảng cách thật thì số đỉnh mở rộng càng ít; nhưng chi phí tính $h$ cho mỗi lần nới lỏng và việc mạng đường Việt Nam có nhiều đường bao quanh (detour lớn) làm giảm lợi ích.

**Bidirectional Dijkstra.** Chạy đồng thời hai tìm kiếm từ $s$ và từ $t$ trên đồ thị và đồ thị đảo, dừng khi hai vùng gặp nhau. Điều kiện dừng đúng là khi tổng khóa nhỏ nhất của hai hàng đợi không nhỏ hơn độ dài đường đi tốt nhất đã tìm được; ứng viên tốt nhất có thể đi qua một đỉnh chung hoặc qua một cạnh nối hai phía. Về lý thuyết, thuật toán thường giảm số đỉnh mở rộng so với Dijkstra một phía, nhưng phải trả chi phí quản lý hai hàng đợi và hai mảng khoảng cách.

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

- **Per-instance selection:** mỗi bài toán là một instance độc lập, ví dụ một công thức SAT. SATzilla [4] và ASlib [5] là các hệ thống tiêu biểu; chúng học từ đặc trưng của instance để chọn solver.
- **Per-query selection:** mỗi instance là một truy vấn trên cùng một đồ thị. Đặc trưng không chỉ đến từ đồ thị mà còn từ cặp nguồn–đích, nên mô hình có thể học được rằng trên cùng một thành phố, truy vấn ngắn và truy vấn dài cần thuật toán khác nhau.

Đề tài đi theo họ thứ hai. Với mỗi truy vấn $x = (G, s, t)$, gọi $T(a, x)$ là thời gian chạy của thuật toán $a$. Nhãn huấn luyện là $a^\* = \arg\min_{a \in A} T(a, x)$, và mục tiêu của mô hình là dự đoán $a^\*$ từ các đặc trưng tính được **trước khi** chạy bất kỳ thuật toán nào.

### 1.4. Selective prediction

Mô hình có thể sai. Trong định tuyến, một lựa chọn sai không làm kết quả sai (cả ba thuật toán đều đúng) nhưng làm truy vấn chậm hơn. Selective prediction [6][7] bổ sung cơ chế **từ chối quyết định**: nếu độ tin cậy của mô hình nhỏ hơn ngưỡng $\tau$, hệ thống không dùng lựa chọn của mô hình mà quay về một thuật toán fallback an toàn.

Đánh đổi này được mô tả bằng đường cong **risk–coverage**: khi tăng $\tau$, coverage (tỉ lệ truy vấn mô hình dám quyết định) giảm, nhưng rủi ro trên phần quyết định cũng giảm. Đường cong này cho phép chọn ngưỡng theo mục tiêu vận hành, ví dụ "giữ ít nhất 80% coverage" hoặc "không để 95% truy vấn chậm hơn fallback quá 10%".

### 1.5. Độ đo

Với $N$ truy vấn, gọi $t_i(a)$ là thời gian chạy thuật toán $a$ trên truy vấn $i$, $t_i^\* = \min_a t_i(a)$ và $\hat a_i$ là thuật toán được chọn:

- **Top-1 accuracy:** $\frac{1}{N}\sum_i \mathbb{1}[\hat a_i = a_i^\*]$.
- **Speedup so với baseline cố định $b$:** $\frac{1}{N}\sum_i \frac{t_i(b)}{t_i(\hat a_i)}$.
- **Regret:** $\frac{1}{N}\sum_i \frac{t_i(\hat a_i) - t_i^\*}{t_i^\*}$.
- **Win rate:** tỉ lệ truy vấn mà lựa chọn nhanh hơn baseline cố định.
- **Coverage:** tỉ lệ truy vấn mô hình dám quyết định.
- **Worst-case slowdown:** $\max_i \frac{t_i(\hat a_i)}{t_i(b)}$.
- **Inference overhead:** thời gian trích đặc trưng và dự đoán cho một truy vấn.

Ngoài ra, **oracle** (luôn chọn thuật toán nhanh nhất) là cận trên không đạt được trong thực tế, dùng để đo mô hình đã khai thác bao nhiêu phần tiềm năng.

---

## CHƯƠNG 2. CÔNG TRÌNH LIÊN QUAN

### 2.1. Algorithm selection

Algorithm selection có nền tảng lý thuyết từ Rice [1] và được hệ thống hóa trong khảo sát của Kerschke và cộng sự [2]. Các hệ thống nổi bật gồm SATzilla [4] cho bài toán SAT và ASlib [5] – một thư viện chuẩn hóa việc đánh giá algorithm selection. Điểm chung của các hệ thống này là xây dựng portfolio, trích đặc trưng instance, huấn luyện mô hình dự đoán và đánh giá bằng chi phí thực tế thay vì chỉ bằng độ chính xác phân loại.

### 2.2. Học máy cho bài toán tìm đường

- **xAI-for-SPP** (2025) benchmark chín thuật toán tìm đường trên đồ thị ngẫu nhiên, hình học và thực tế, sau đó dùng SHAP và học máy để chọn thuật toán **cho cả đồ thị** dựa trên đặc trưng của đồ thị [11].
- **Dùng ML để tăng tốc Dijkstra:** một số nghiên cứu dự đoán khoảng cách hoặc cắt tỉa cạnh bằng mô hình học, tức thay đổi bên trong thuật toán thay vì chọn trong portfolio.
- **MAPFAST** dùng học máy chọn thuật toán cho Multi-Agent Path Finding – cùng tinh thần nhưng khác bài toán và khác đặc trưng.

### 2.3. Engine định tuyến trong công nghiệp

OSRM dùng Contraction Hierarchies hoặc Multi-Level Dijkstra; GraphHopper dùng CH/ALT; pgRouting cung cấp Dijkstra, A*, Bidirectional Dijkstra như các hàm SQL [9][10][12]. Các engine này chọn một cấu hình cố định cho toàn hệ thống, không dùng mô hình học để chọn thuật toán theo từng truy vấn, và không công bố benchmark per-query trên dữ liệu Việt Nam.

### 2.4. Truy vấn nhóm và điểm hẹn

Bài toán tìm điểm hẹn cho nhiều người là một dạng **group nearest neighbor** (GNN), được nghiên cứu từ đầu những năm 2000 [13]: cho một tập điểm truy vấn (vị trí của từng người) và một tập ứng viên (địa điểm), tìm ứng viên tối thiểu hóa tổng hoặc cực đại khoảng cách. Biến thể "công bằng" tối thiểu hóa thời gian của người thiệt nhất. Với $k$ người và $m$ ứng viên, một lần gợi ý cần $k \times m$ truy vấn tìm đường – đây là workload mà chọn thuật toán theo từng truy vấn có thể có lợi, và là hướng mở rộng của demo.

### 2.5. Khoảng trống

Trong nhóm 28 đề tài đăng ký của cộng đồng AWAD-FIT-HCMUS, không có đề tài nào về algorithm selection hay benchmark hiệu năng định tuyến. Trong tài liệu công bố, per-instance selection đã phổ biến và đã có per-graph selection cho shortest path; tuy nhiên **per-query selection trên mạng đường Việt Nam, kèm kiểm tra chuyển giao giữa hai thành phố và cơ chế từ chối quyết định**, là tổ hợp nhóm chưa tìm thấy trong các công trình đã khảo sát. Báo cáo không khẳng định "chưa từng có ai làm"; đây là khoảng trống theo phạm vi khảo sát của nhóm.

---

## CHƯƠNG 3. PHƯƠNG PHÁP

### 3.1. Phát biểu bài toán

Cho đồ thị mạng đường $G$ và portfolio $A = \{$Dijkstra, A*, Bidirectional$\}$. Với mỗi truy vấn $x = (s, t)$:

1. Trích vector đặc trưng $\phi(x) \in \mathbb{R}^d$ chỉ dùng thông tin tính được nhanh (hình học, bậc đỉnh, cận dưới landmark).
2. Mô hình dự đoán phân phối xác suất $p(a \mid \phi(x))$ hoặc thời gian chạy kỳ vọng $\hat T(a, x)$.
3. Chọn $\hat a = \arg\max_a p(a \mid \phi(x))$; nếu $\max_a p(a \mid \phi(x)) < \tau$ thì dùng fallback.
4. Chạy $\hat a$ và trả về đường đi kèm bằng chứng thời gian.

Mục tiêu là tối thiểu hóa kỳ vọng thời gian chạy, không phải tối đa hóa độ chính xác phân loại: chọn nhầm sang thuật toán gần nhất thường chỉ mất vài phần trăm, trong khi chọn nhầm sang thuật toán chậm nhất có thể mất gấp đôi.

### 3.2. Kiến trúc hệ thống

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

### 3.3. Dữ liệu

**Nguồn.** Dữ liệu OpenStreetMap tải từ Geofabrik dưới dạng `.osm.pbf` của Việt Nam (ODbL) [14]. Trong môi trường thực hiện, các endpoint Overpass/Nominatim bị chặn nên nhóm dùng pyrosm đọc trực tiếp PBF và cắt theo bounding box, thay cho `graph_from_place` của OSMnx.

**Tiền xử lý.** Với mỗi thành phố:

1. Lọc mạng đường phù hợp xe cơ giới (`network_type="driving"`), áp dụng quy tắc `oneway`, gộp chuỗi đỉnh bậc 2.
2. Chỉ giữ **thành phần liên thông mạnh lớn nhất**, bảo đảm mọi cặp truy vấn đều có đường.
3. Tính lại độ dài cạnh bằng công thức haversine giữa hai đầu mút, dùng làm trọng số; nhờ vậy heuristic đường chim bay của A* là admissible theo đúng trọng số.
4. Đánh lại chỉ số đỉnh về $0..n-1$, lưu `nodes.csv` (id, osm_id, lat, lon), `edges.csv` (u, v, length_m) và `graph.json` (thống kê).

**Bảng 3.1.** Thống kê hai đồ thị

| Thành phố | Bounding box (lon, lat) | Đỉnh | Cạnh có hướng | Bậc ra TB | Thành phần liên thông mạnh |
|---|---|---:|---:|---:|---:|
| Đà Nẵng | 107.90–108.35, 15.95–16.15 | 24.576 | 64.210 | 2,61 | 1 (24.576) |
| Hà Nội | 105.70–105.95, 20.90–21.15 | 50.909 | 124.787 | 2,45 | 1 (50.909) |

**Sinh truy vấn.** Mỗi thành phố sinh 1.000 cặp nguồn–đích, phân tầng theo khoảng cách đường chim bay: 300 cặp gần (< 2 km), 400 cặp trung bình (2–10 km), 300 cặp xa (> 10 km). Loại các cặp trùng đỉnh hoặc gần hơn 100 m. Nguồn và đích lấy đều trên tập đỉnh của thành phần liên thông mạnh, seed cố định để tái lập.

### 3.4. Giao thức benchmark

Benchmark viết bằng C++17, biểu diễn đồ thị dạng CSR (compressed sparse row) cho cả hai chiều, đo bằng `std::chrono::steady_clock`:

- Nạp đồ thị một lần cho cả file truy vấn; thời gian nạp không tính vào runtime.
- Mỗi thuật toán chạy **một lần warm-up** (bỏ) trước khi đo.
- Mỗi truy vấn đo **11 lần** cho mỗi thuật toán, lấy **median**.
- **Xoay vòng thứ tự** ba thuật toán sau mỗi lần lặp, để thuật toán chạy trước không phải chịu chi phí cache lạnh một cách hệ thống.
- Ghi lại `runtime_ms`, `nodes_expanded`, `path_length_m` cho từng lần.
- **Kiểm tra chéo:** trên cả 2.000 truy vấn, khoảng cách của A* và Bidirectional phải bằng Dijkstra (sai số 0). Kết quả: 0 sai lệch.

### 3.5. Đặc trưng

Đặc trưng phải tính được **trước khi** chạy thuật toán, nếu không mô hình sẽ rò rỉ đáp án. Ba nhóm:

**Bảng 3.2.** Các nhóm đặc trưng

| Nhóm | Đặc trưng | Chi phí |
|---|---|---|
| Hình học | khoảng cách chim bay, thành phần đông/tây và bắc/nam, log khoảng cách | O(1) |
| Cấu trúc cục bộ | bậc ra của nguồn/đích, min/max, bậc trung bình lân cận, độ dài cạnh trung bình quanh đỉnh, ước lượng số chặng | O(1) tra cứu |
| Landmark (ALT) | với 8 landmark, $|d(L_k,s) - d(L_k,t)|$, max/mean/std, tỉ lệ với khoảng cách chim bay | O(1) tra cứu |

Landmark được chọn bằng **farthest-point sampling**: bắt đầu từ đỉnh 0, lặp lại việc chạy Dijkstra từ landmark vừa chọn và chọn đỉnh xa nhất theo khoảng cách ngắn nhất tới tập landmark. Khoảng cách từ mọi đỉnh tới 8 landmark được tính offline một lần. Theo bất đẳng thức tam giác, $\max_k |d(L_k,s) - d(L_k,t)|$ là **cận dưới** của khoảng cách thật, và tỉ lệ cận dưới trên khoảng cách chim bay phản ánh mức độ quanh co của mạng đường – thông tin mà A* cần để biết heuristic của nó tốt đến đâu.

### 3.6. Mô hình

Bốn họ mô hình phân loại: Logistic Regression (chuẩn hóa đặc trưng, `class_weight="balanced"`), Random Forest (400 cây, lá tối thiểu 3), HistGradientBoosting (300 vòng, learning rate 0,08) và MLP (64–32, early stopping). Thêm một **phương án hồi quy chi phí**: một HistGradientBoostingRegressor cho mỗi thuật toán, dự đoán $\log(1 + T(a,x))$ rồi chọn $\arg\min$ – tối ưu trực tiếp chi phí thay vì nhãn.

Đánh giá bằng **5-fold stratified cross-validation**; dự đoán ngoài fold (out-of-fold) được dùng để tính mọi metric chính sách, tránh đánh giá trên dữ liệu huấn luyện.

### 3.7. Baseline

1. Luôn Dijkstra, luôn A*, luôn Bidirectional.
2. **Luật khoảng cách:** nếu khoảng cách chim bay lớn hơn ngưỡng thì A*, ngược lại Bidirectional; ngưỡng được tune trên tập huấn luyện của từng fold.
3. **Oracle:** luôn chọn thuật toán nhanh nhất (cận trên).

### 3.8. Selective prediction

Với xác suất dự đoán $p$, nếu $\max_a p(a \mid x) < \tau$ thì fallback. Báo cáo so sánh **hai lựa chọn fallback**: Dijkstra (an toàn cổ điển, nhưng trên dữ liệu này chậm nhất) và thuật toán cố định tốt nhất (Bidirectional). Với mỗi $\tau$ từ 0,40 đến 0,99, ghi lại coverage, speedup, regret, độ chậm thêm trung bình, p95 và mức chậm tệ nhất.

---

## CHƯƠNG 4. THỰC NGHIỆM VÀ KẾT QUẢ

### 4.1. Môi trường thực nghiệm

Toàn bộ số liệu trong chương này được đo trên một máy laptop: Intel Core i7-9850H (6 nhân, 12 luồng, 2,6 GHz), 32 GB RAM, Windows 11. Benchmark biên dịch bằng g++ 16.2.0 với `-O2 -static`; pipeline và mô hình chạy bằng Python 3.11.9, scikit-learn 1.9.1; mô hình triển khai trong demo dùng onnxruntime 1.31.1.

Mỗi thành phố có 1.000 truy vấn, mỗi truy vấn đo 11 lần cho mỗi thuật toán (sau một lần warm-up), lấy trung vị. Thứ tự ba thuật toán được xoay vòng sau mỗi lần lặp để loại bỏ thiên lệch do cache lạnh.

### 4.2. Kiểm chứng chất lượng benchmark

Trước khi dùng số liệu để huấn luyện, nhóm kiểm tra ba tính chất: tính đúng, độ ổn định và độ lớn của chênh lệch.

**Tính đúng.** Lệnh `verify` chạy Dijkstra, A* và Bidirectional trên toàn bộ 2.000 truy vấn của hai thành phố và so sánh khoảng cách. Kết quả: **0 sai lệch, 0 truy vấn không có đường**. A* và Bidirectional cho cùng độ dài đường đi với Dijkstra trên từng truy vấn, xác nhận cài đặt heuristic và điều kiện dừng của tìm kiếm hai phía là đúng.

**Độ ổn định.** Với 11 lần đo mỗi truy vấn, hệ số biến thiên (CV = độ lệch chuẩn / trung bình) của từng cặp (truy vấn, thuật toán) có trung vị 7,2% (Đà Nẵng) và 7,5% (Hà Nội); phân vị 90 là 16,5% và 18,8%; chỉ 6,1% và 9,0% số cặp vượt ngưỡng 20% – đạt mục tiêu đặt ra trong kế hoạch.

Một kiểm tra mạnh hơn: chia 11 lần đo thành hai nửa (5 và 6 lần), tính nhãn "thuật toán nhanh nhất" độc lập trên từng nửa rồi so sánh. Hai nửa đồng ý **92,3%** (Đà Nẵng) và **93,4%** (Hà Nội). Nói cách khác, nhãn huấn luyện không phải là nhiễu đo đạc: nếu đo lại, khoảng 92–93% truy vấn vẫn giữ nguyên thuật toán thắng.

**Độ lớn chênh lệch.** Khoảng cách tương đối giữa thuật toán nhanh nhất và nhanh thứ hai có trung vị **22,3%** (Đà Nẵng) và **24,9%** (Hà Nội); 73,2% và 76,8% số truy vấn có chênh lệch trên 10%. Đây là điều kiện để việc chọn đúng thuật toán có ý nghĩa: phần lớn truy vấn có một thuật toán thắng rõ ràng, không phải ba thuật toán ngang nhau trong sai số đo.

### 4.3. Phân bố runtime và nhãn

Bảng 4.1 tóm tắt thời gian chạy trung vị và số đỉnh mở rộng.

**Bảng 4.1.** Runtime trung vị và số đỉnh mở rộng

| Thành phố | Thuật toán | Runtime trung vị (ms) | Đỉnh mở rộng (trung vị) | Tỉ lệ thắng |
|---|---|---:|---:|---:|
| Đà Nẵng | Dijkstra | 0,984 | 7.268 | 14,9% |
| Đà Nẵng | A* | **0,578** | 1.148 | 35,5% |
| Đà Nẵng | Bidirectional | 0,671 | 4.310 | **49,6%** |
| Hà Nội | Dijkstra | 1,331 | 9.400 | 15,4% |
| Hà Nội | A* | **0,746** | 1.495 | 40,7% |
| Hà Nội | Bidirectional | 0,752 | 4.711 | **43,9%** |

Hai quan sát quan trọng:

1. **A* mở rộng ít đỉnh hơn 6–7 lần** so với Dijkstra (1.148 so với 7.268 đỉnh) nhưng chỉ nhanh hơn khoảng 1,7 lần. Phần lớn thời gian còn lại là chi phí cố định: khởi tạo mảng, cấp phát heap, tính heuristic. Trên đồ thị cỡ 25–50 nghìn đỉnh, hằng số của thuật toán quan trọng không kém số đỉnh mở rộng.
2. **Dijkstra vẫn thắng 15% số truy vấn.** Đó là các truy vấn rất ngắn (dưới 1 km), nơi A* và Bidirectional không kịp "hoàn vốn" chi phí khởi tạo hai cấu trúc dữ liệu. Tỉ lệ này đủ lớn để một baseline "luôn A*" hoặc "luôn Bidirectional" bỏ phí cơ hội.

Hình 4.1 cho thấy phân bố runtime theo ba nhóm khoảng cách, và Hình 4.2 cho thấy tỉ lệ thuật toán thắng trong từng nhóm.

![Hình 4.1. Phân bố runtime theo nhóm khoảng cách (Đà Nẵng)](figures/runtime_by_bucket_da_nang.png)

![Hình 4.2. Tỉ lệ thuật toán nhanh nhất theo nhóm khoảng cách (Đà Nẵng)](figures/label_share_da_nang.png)

Quy luật rõ nhất: với truy vấn dưới 1 km, **Dijkstra thắng 61%**; từ 1–2 km trở lên, Bidirectional chiếm ưu thế; ở dải 5–10 km, A* và Bidirectional gần như chia đôi. Trên 20 km, A* mất lợi thế vì mạng đường ở vùng ven có nhiều đường bao quanh, heuristic đường chim bay kém sát, trong khi tìm hai phía vẫn hưởng lợi từ việc chia đôi không gian tìm kiếm.

### 4.4. Chọn thuật toán trong cùng thành phố

Bảng 4.2 là kết quả 5-fold cross-validation, dự đoán ngoài fold. Mọi con số speedup đều so với thuật toán cố định tốt nhất trên chính thành phố đó (Bidirectional ở cả hai thành phố).

**Bảng 4.2.** Kết quả trong cùng thành phố (5-fold CV, dự đoán ngoài fold)

| Mô hình | ĐN accuracy | ĐN macro-F1 | ĐN speedup | ĐN regret | HN accuracy | HN macro-F1 | HN speedup | HN regret |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Luôn Dijkstra | – | – | 0,833 | 64,6% | – | – | 0,826 | 75,6% |
| Luôn A* | – | – | 1,056 | 27,8% | – | – | 1,109 | 22,6% |
| Luôn Bidirectional | – | – | 1,000 | 24,4% | – | – | 1,000 | 26,6% |
| Luật khoảng cách | 47,1% | 0,223 | 1,001 | 26,2% | 40,7% | 0,204 | 0,988 | 28,9% |
| Logistic Regression | 53,8% | 0,530 | 1,106 | 17,4% | 56,6% | 0,567 | 1,131 | 17,0% |
| Random Forest | 60,4% | 0,592 | **1,123** | 14,1% | **64,5%** | **0,651** | **1,166** | **11,5%** |
| HistGradientBoosting | **62,5%** | **0,596** | 1,120 | **13,8%** | 60,4% | 0,606 | 1,149 | 13,2% |
| MLP | 54,3% | 0,425 | 1,071 | 18,9% | 55,6% | 0,544 | 1,127 | 15,7% |
| Hồi quy chi phí (HistGB) | 59,2% | 0,559 | 1,110 | 15,3% | 57,1% | 0,558 | 1,132 | 14,9% |
| **Oracle (cận trên)** | 100% | 1,000 | **1,244** | 0% | 100% | 1,000 | **1,266** | 0% |

**Kết quả chính.** Mô hình tốt nhất đạt speedup **1,123×** (Đà Nẵng) và **1,166×** (Hà Nội) so với thuật toán cố định tốt nhất, tức giảm 11,5–14,2% thời gian chờ trung bình. So với oracle, mô hình khai thác được 50–55% tiềm năng lý thuyết (1,123/1,244 và 1,166/1,266).

**Nhận xét về từng họ mô hình.**

- **Luật khoảng cách gần như vô dụng:** speedup 1,001 và 0,988, tức không tốt hơn chọn cố định. Lý do là một ngưỡng khoảng cách không phân biệt được các tình huống mà chất lượng heuristic (độ quanh co của mạng đường) mới là yếu tố quyết định. Đây là bằng chứng định lượng rằng "luật đơn giản" không đủ.
- **Logistic Regression** đạt 1,106/1,131 – khá tốt so với mức đơn giản của nó, cho thấy phần lớn tín hiệu nằm ở quan hệ tuyến tính giữa đặc trưng và lựa chọn.
- **Random Forest** là mô hình tốt nhất về speedup ở cả hai thành phố, dù accuracy không cao nhất ở Đà Nẵng. Đây là minh họa cho việc tối đa hóa accuracy không đồng nghĩa với tối thiểu hóa chi phí: một số lỗi "chọn nhầm" chỉ mất vài phần trăm, số khác mất gấp đôi.
- **HistGradientBoosting** có accuracy và macro-F1 cao nhất ở Đà Nẵng nhưng speedup thấp hơn Random Forest. Ngược lại ở Hà Nội, nó thấp hơn cả hai chỉ số.
- **MLP** kém ổn định nhất (macro-F1 0,425 ở Đà Nẵng), phù hợp với kỳ vọng khi dữ liệu huấn luyện chỉ 1.000 dòng.
- **Hồi quy chi phí** (dự đoán log runtime rồi chọn argmin) không vượt được phân loại, dù về lý thuyết nó tối ưu trực tiếp chi phí. Với 1.000 mẫu, sai số hồi quy trên từng thuật toán lớn hơn lợi ích của việc mô hình hóa chi phí.

**Ma trận nhầm lẫn** (Hình 4.3) cho thấy mô hình chủ yếu nhầm giữa A* và Bidirectional – hai thuật toán có thời gian chạy sát nhau – và hiếm khi nhầm sang Dijkstra. Đây là dạng sai số ít tốn kém.

![Hình 4.3. Ma trận nhầm lẫn ngoài fold (Đà Nẵng)](figures/confusion_da_nang.png)

![Hình 4.4. Feature quan trọng nhất (Hà Nội)](figures/importance_ha_noi.png)

Hình 4.4 cho thấy các đặc trưng landmark và khoảng cách hình học chiếm vị trí đầu; các đặc trưng bậc đỉnh chỉ đóng vai trò phụ. Điều này khớp với trực giác: điều quyết định A* có thắng hay không là **heuristic sát đến đâu**, và cận dưới landmark đo được chính điều đó.

> **Lưu ý về đánh giá:** nếu đánh giá mô hình trên chính dữ liệu huấn luyện, speedup tăng lên 1,226× và 1,178× – cao hơn hẳn kết quả cross-validation. Báo cáo chỉ dùng số cross-validation cho mọi kết luận.

### 4.5. Chuyển giao giữa hai thành phố

**Bảng 4.3.** Kết quả cross-city (huấn luyện một thành phố, kiểm tra thành phố còn lại)

| Hướng | Accuracy | Macro-F1 | Speedup | Khoảng tin cậy 95% | Regret | Thắng baseline |
|---|---:|---:|---:|---|---:|---:|
| Đà Nẵng → Hà Nội | 58,5% | 0,581 | **1,118** | [1,097; 1,140] | 16,3% | 27,9% |
| Hà Nội → Đà Nẵng | 45,6% | 0,441 | **1,073** | [1,043; 1,106] | 23,0% | 36,2% |

Cả hai hướng đều **vượt baseline cố định** một cách có ý nghĩa thống kê (khoảng tin cậy bootstrap không chứa 1,0), nhưng mức giảm so với huấn luyện cùng thành phố là khác nhau:

- Mô hình Đà Nẵng sang Hà Nội gần như **không giảm** (1,123 → 1,118).
- Mô hình Hà Nội sang Đà Nẵng giảm mạnh hơn (1,166 → 1,073), accuracy từ 64,5% xuống 45,6%.

**Giải thích.** Tập Đà Nẵng có bounding box rộng, bao gồm cả vùng ven và đường nối dài, nên mô hình học được quan hệ giữa khoảng cách, độ quanh co và lựa chọn thuật toán theo nhiều dải. Tập Hà Nội tập trung ở lõi đô thị dày đặc, nơi hầu hết truy vấn ngắn và trung bình; mô hình Hà Nội vì thế "chuyên môn hóa" cho đô thị và dự đoán kém khi gặp các truy vấn dài, thưa của Đà Nẵng. Phân tích theo nhóm khoảng cách xác nhận: hướng Hà Nội → Đà Nẵng chỉ đạt speedup 1,012 ở nhóm xa, trong khi nhóm gần đạt 1,062.

Kết quả này trả lời trực tiếp câu hỏi nghiên cứu: **mô hình chuyển được sang thành phố khác, nhưng mức chuyển giao phụ thuộc vào việc tập huấn luyện có bao phủ đủ đa dạng truy vấn hay không**, chứ không chỉ vào việc hai thành phố có cùng quy mô đồ thị.

### 4.6. Ablation đặc trưng

**Bảng 4.4.** Đóng góp của từng nhóm đặc trưng (HistGB, 5-fold CV, speedup so với cố định)

| Nhóm đặc trưng | Số đặc trưng | Đà Nẵng | Hà Nội |
|---|---:|---:|---:|
| Hình học | 6 | 1,072 | 1,106 |
| Cấu trúc cục bộ | 10 | 1,073 | 1,102 |
| Landmark | 14 | 1,089 | 1,141 |
| Hình học + cấu trúc | 16 | 1,082 | 1,102 |
| **Hình học + landmark** | **20** | **1,121** | **1,158** |
| Tất cả | 30 | 1,120 | 1,149 |

Ba kết luận:

1. **Landmark là nhóm đặc trưng mạnh nhất.** Chỉ với 14 đặc trưng landmark (không có khoảng cách hình học), mô hình đạt 1,089/1,141 – cao hơn cả nhóm hình học và cấu trúc.
2. **Hình học + landmark là tổ hợp tốt nhất**, tốt hơn "tất cả". Thêm đặc trưng cấu trúc cục bộ không giúp ích và có thể gây nhiễu (1,120 so với 1,121; 1,149 so với 1,158).
3. Điều này có ý nghĩa thực tiễn: chỉ cần **8 lần chạy Dijkstra offline** để tính khoảng cách landmark, cộng với khoảng cách chim bay, là đủ cho mô hình. Không cần trích xuất đặc trưng đồ thị phức tạp.

### 4.7. Selective prediction

Bảng 4.5 trình bày đường cong risk–coverage trên dự đoán ngoài fold của Đà Nẵng, với hai lựa chọn fallback.

**Bảng 4.5.** Đánh đổi coverage – chi phí (Đà Nẵng, dự đoán ngoài fold)

| Fallback | τ | Coverage | Speedup vs fallback (toàn bộ) | Speedup trên phần quyết định | Regret | p95 chậm thêm | Chậm thêm tệ nhất |
|---|---:|---:|---:|---:|---:|---:|---:|
| Dijkstra | 0,40 | 96,0% | 1,493 | 1,514 | 15,3% | 0,064 ms | 2,405 ms |
| Dijkstra | 0,50 | 65,5% | 1,366 | 1,559 | 26,9% | 0,000 ms | 0,862 ms |
| Dijkstra | 0,70 | 14,4% | 1,053 | 1,365 | 59,2% | 0,000 ms | 0,344 ms |
| Bidirectional | 0,40 | 96,0% | 1,122 | 1,127 | 14,0% | 0,338 ms | 1,590 ms |
| Bidirectional | 0,50 | 65,5% | 1,115 | 1,176 | 13,8% | 0,121 ms | 1,441 ms |
| Bidirectional | 0,70 | 14,4% | 1,042 | 1,294 | 20,2% | 0,000 ms | 1,177 ms |

Ba phát hiện:

1. **Random Forest khá "khiêm tốn" về xác suất.** Ở τ = 0,5, chỉ 65,5% truy vấn được quyết định; ở τ = 0,7 còn 14,4%. Nguyên nhân là xác suất của rừng là trung bình phiếu của 400 cây, hiếm khi đạt trên 0,9. Với HistGradientBoosting (xác suất bão hòa hơn), cùng ngưỡng 0,6 giữ được 94,5% coverage – nhưng độ tin cậy cao đó không đồng nghĩa với chính xác hơn.
2. **Fallback quyết định ý nghĩa của con số.** Với fallback Dijkstra, "speedup" trông rất đẹp (1,49×) nhưng một phần lớn là do Dijkstra chậm: bản thân việc luôn dùng Bidirectional đã nhanh hơn Dijkstra 1,20×. Với fallback Bidirectional – thuật toán cố định tốt nhất – speedup 1,122× ở coverage 96% là con số trung thực hơn về giá trị của mô hình.
3. **Abstention không miễn phí.** Khi τ tăng, coverage giảm và speedup tổng giảm (1,122 → 1,042), trong khi regret tăng (14,0% → 20,2%) vì các truy vấn bị bỏ qua rơi về fallback – một thuật toán không tối ưu cho truy vấn đó. Selective prediction chỉ có lợi khi fallback rẻ; nếu fallback đắt, nó biến "không chắc" thành "chậm".

Hình 4.5 vẽ đường cong risk–coverage.

![Hình 4.5. Đường cong risk–coverage (Đà Nẵng, fallback Dijkstra)](figures/risk_coverage_da_nang.png)

Trên dữ liệu chéo thành phố (Đà Nẵng → Hà Nội), coverage ở τ = 0,5 chỉ còn 61,0% và ở τ = 0,7 còn 6,7% – mô hình gặp dữ liệu lệch phân bố nên kém tự tin hơn. Đây là hành vi mong muốn của một cơ chế an toàn: khi ra khỏi vùng đã học, mô hình tự rút lui.

### 4.8. Chi phí suy luận

Một bộ chọn theo từng truy vấn chỉ có nghĩa nếu chi phí quyết định nhỏ hơn thời gian nó tiết kiệm. Nhóm đo ba đường:

- **Trích đặc trưng:** khoảng 1,0 ms cho 300 truy vấn, tức **~3 µs/truy vấn** (chủ yếu là tra cứu bảng).
- **Dự đoán bằng scikit-learn cho một dòng:** 28–70 ms tùy thời điểm đo. Đây là chi phí triển khai, không phải chi phí tính toán: rừng 400 cây chỉ cần vài chục microsecond để duyệt, nhưng mỗi lần gọi `predict_proba` cho một dòng phải đi qua kiểm tra kiểu, cấp phát và dispatch nội bộ. Đo theo lô 1.000 dòng chỉ còn 36 µs/dòng.
- **Dự đoán qua ONNX Runtime:** **39,8 µs** (Đà Nẵng) và **41,6 µs** (Hà Nội) cho một dòng, với 100% dự đoán trùng khớp scikit-learn.

So với runtime tìm đường trung vị (0,70 ms ở Đà Nẵng), overhead ONNX chiếm **5,7%**; ở Hà Nội là **5,5%**. Khấu trừ overhead, lợi ích ròng của bộ chọn còn khoảng 6–10% – vẫn dương, nhưng cho thấy bài toán này nhạy cảm với chi phí triển khai: nếu dùng scikit-learn trực tiếp trong serving, overhead lớn hơn cả thời gian tiết kiệm và bộ chọn trở nên vô nghĩa.

Trong demo, một truy vấn trọn vẹn (gọi binary C++, nạp đồ thị, chạy 3 thuật toán × 5 lần, suy luận) mất khoảng **150–180 ms** khi cache đã ấm và dưới 1 giây ở lần đầu.

### 4.9. Demo

Hình 4.6 là giao diện demo: bản đồ vẽ trực tiếp mạng đường (không phụ thuộc tile server, chạy offline), chọn hai điểm A/B, chạy ba thuật toán và hiển thị thời gian, đường đi, lựa chọn của mô hình kèm độ tin cậy và cờ fallback.

![Hình 4.6. Demo RoutePick – chọn điểm, chạy ba thuật toán, hiện quyết định của mô hình (Đà Nẵng)](figures/demo_da_nang.png)

![Hình 4.7. Demo trên Hà Nội – truy vấn dài, A* thắng rõ rệt](figures/demo_ha_noi.png)

Trong ví dụ Hình 4.7, truy vấn dài 10,05 km: Dijkstra 8,94 ms, A* 4,01 ms, Bidirectional 4,69 ms. Mô hình chọn A* với độ tin cậy 70,5% và A* thực sự nhanh nhất – đúng kiểu truy vấn mà A* có lợi thế. Đây là kịch bản demo tốt nhất để trình bày: một truy vấn dài cho thấy A* thắng, một truy vấn ngắn cho thấy Dijkstra thắng, và mô hình chọn đúng trong cả hai trường hợp.

---

## CHƯƠNG 5. THẢO LUẬN

### 5.1. Diễn giải kết quả

Kết quả khẳng định tiền đề của đề tài: **không có thuật toán nào nhanh nhất cho mọi truy vấn**. Trên cùng một đồ thị, ba thuật toán thay nhau thắng; tỉ lệ thắng của Dijkstra (15%) đủ lớn để không thể bỏ qua, và khoảng cách giữa thuật toán nhanh nhất và nhanh thứ hai có trung vị trên 20%.

Mô hình học được quy luật này và đạt 1,12–1,17× so với lựa chọn cố định tốt nhất, tương đương 50–55% khoảng cách tới oracle. Đây là mức hợp lý cho một bài toán mà bản thân nhãn có 6–7% nhiễu đo và 25% truy vấn có chênh lệch dưới 10% (gần như không thể phân biệt).

Điểm đáng chú ý về mặt phương pháp: **đặc trưng landmark (cận dưới ALT) là tín hiệu mạnh nhất**, mạnh hơn cả bậc đỉnh hay mật độ cục bộ. Điều này hợp lý vì A* chỉ thắng khi heuristic sát, và cận dưới landmark đo trực tiếp độ sát đó. Về triển khai, chỉ cần 8 lần Dijkstra offline là có đủ đặc trưng.

### 5.2. Vì sao lợi ích còn khiêm tốn

Ba lý do, theo thứ tự quan trọng:

1. **Đồ thị nhỏ, runtime ngắn.** Trên đồ thị 25–50 nghìn đỉnh, thời gian tìm đường chỉ 0,6–1,3 ms. Ở quy mô này, chi phí cố định của thuật toán chiếm tỉ trọng lớn, và chênh lệch tương đối giữa các thuật toán bị nén lại. Trên mạng đường cấp quốc gia hoặc thành phố lớn (200 nghìn–1 triệu đỉnh), thời gian tìm đường là 10–100 ms và phần tiết kiệm tuyệt đối sẽ lớn hơn nhiều.
2. **Chỉ có ba thuật toán.** Portfolio càng đa dạng, algorithm selection càng có đất. Thêm ALT hoặc Contraction Hierarchies sẽ tạo ra khác biệt lớn hơn giữa các lựa chọn – nhưng cũng kéo theo chi phí tiền xử lý và bộ nhớ, là hướng mở rộng chứ không phải MVP.
3. **Nhãn có nhiễu.** Với 11 lần đo, khoảng 7% nhãn có thể đổi nếu đo lại. Một phần "lỗi" của mô hình thực chất là lỗi của nhãn.

### 5.3. Fallback: an toàn hay trung thực?

Kết quả selective cho thấy một nghịch lý thú vị: **fallback Dijkstra cho con số speedup đẹp hơn nhưng không an toàn hơn**. Dijkstra chậm hơn Bidirectional 17–21% trên trung bình, nên khi mô hình từ chối quyết định, nó đẩy truy vấn về một lựa chọn tệ hơn. Ngược lại, fallback về thuật toán cố định tốt nhất giữ được phần lớn speedup (1,122× ở coverage 96%) và có mức chậm thêm tệ nhất thấp hơn.

Bài học: **"thuật toán an toàn" phải được định nghĩa theo chi phí, không theo cảm giác quen thuộc.** Dijkstra an toàn về tính đúng đắn (mọi thuật toán trong đề tài đều đúng), nhưng không an toàn về hiệu năng. Một hệ thống thực tế nên dùng fallback là thuật toán cố định tốt nhất đo được trên workload của mình.

### 5.4. Hạn chế

- **Phạm vi thuật toán hẹp:** chỉ ba thuật toán cơ bản; chưa có ALT, CH, MLD – những thuật toán được dùng trong engine thực tế.
- **Trọng số là độ dài:** chưa dùng thời gian đi (travel time) hay dữ liệu giao thông; kết quả có thể khác nếu trọng số là thời gian.
- **Hai thành phố, bounding box tùy chọn:** Hà Nội là vùng lõi 0,25° × 0,25°, không phải toàn thành phố; kết quả cross-city phụ thuộc vào lựa chọn vùng.
- **Nhiễu đo:** runtime cỡ mili giây, dù đã dùng 11 lần đo và xoay vòng thứ tự, vẫn còn 6–9% cặp (truy vấn, thuật toán) có CV trên 20%.
- **Mô hình nhỏ:** 1.000 mẫu/thành phố; chưa thử học sâu hay mô hình chuỗi.
- **Chi phí triển khai:** nếu không export ONNX, overhead scikit-learn lớn hơn lợi ích.

### 5.5. Hướng phát triển

1. **Mở rộng portfolio:** thêm ALT (A* với landmark) và CH; khi đó bài toán chọn thuật toán trở nên khó và có giá trị hơn.
2. **Trọng số thời gian:** dùng `travel_time` từ maxspeed, và kiểm tra xem lựa chọn thuật toán có thay đổi theo trọng số hay không.
3. **Đồ thị lớn hơn:** mở rộng lên toàn thành phố (100–200 nghìn đỉnh) để đo lợi ích tuyệt đối.
4. **Workload nhóm:** dùng bài toán tìm điểm hẹn cho nhiều người (group nearest neighbor) làm workload thực tế – mỗi lần gợi ý cần $k \times m$ truy vấn, nên tiết kiệm 10% mỗi truy vấn nhân lên thành lợi ích đáng kể.
5. **Học trực tuyến:** cập nhật mô hình khi có truy vấn mới, thích nghi với thay đổi phần cứng và dữ liệu.
6. **Calibration và abstention theo chi phí:** thay vì ngưỡng xác suất, dùng ngưỡng trên chênh lệch thời gian kỳ vọng (cost-sensitive abstention).

---

## KẾT LUẬN

Đề tài đã xây dựng RoutePick – một nền tảng benchmark và chọn thuật toán tìm đường theo từng truy vấn trên mạng đường Việt Nam – với ba kết quả chính:

1. **Bộ benchmark tái lập** cho Dijkstra, A*, Bidirectional trên Đà Nẵng (24.576 đỉnh) và Hà Nội (50.909 đỉnh), 1.000 truy vấn/thành phố, 11 lần đo/truy vấn, kiểm tra chéo khoảng cách tuyệt đối giữa ba thuật toán (0 sai lệch). Nhãn có độ ổn định 92–93% qua kiểm tra chia đôi.
2. **Mô hình chọn thuật toán** đạt speedup 1,123× (Đà Nẵng) và 1,166× (Hà Nội) so với thuật toán cố định tốt nhất, tương đương 50–55% khoảng cách tới oracle; đặc trưng landmark là nhóm tín hiệu mạnh nhất.
3. **Đánh giá chuyển giao** cho thấy mô hình vẫn vượt baseline khi sang thành phố khác (1,118× và 1,073×), nhưng mức chuyển giao phụ thuộc vào độ đa dạng của tập huấn luyện; kèm cơ chế selective prediction với đường cong risk–coverage và phân tích chi phí suy luận (40 µs với ONNX).

Hạn chế lớn nhất là quy mô đồ thị nhỏ khiến lợi ích tuyệt đối thấp, và portfolio chỉ có ba thuật toán. Hướng phát triển tự nhiên là mở rộng portfolio (ALT/CH), dùng trọng số thời gian, và áp dụng cho workload nhóm như tìm điểm hẹn.

---

## TÀI LIỆU THAM KHẢO

[1] J. R. Rice, "The algorithm selection problem," *Advances in Computers*, vol. 15, pp. 65–118, 1976.

[2] P. Kerschke, H. H. Hoos, F. Neumann, H. Trautmann, "Automated algorithm selection: Survey and perspectives," *Evolutionary Computation*, vol. 27, no. 1, pp. 3–45, 2019.

[3] E. W. Dijkstra, "A note on two problems in connexion with graphs," *Numerische Mathematik*, vol. 1, pp. 269–271, 1959.

[4] L. Xu, F. Hutter, H. H. Hoos, K. Leyton-Brown, "SATzilla: Portfolio-based algorithm selection for SAT," *Journal of Artificial Intelligence Research*, vol. 32, pp. 565–606, 2008.

[5] B. Bischl, P. Kerschke, L. Kotthoff, et al., "ASlib: A benchmark library for algorithm selection," *Artificial Intelligence*, vol. 237, pp. 41–58, 2016.

[6] C. K. Chow, "On optimum recognition error and reject tradeoff," *IEEE Transactions on Information Theory*, vol. 16, no. 1, pp. 41–46, 1970.

[7] Y. Geifman, R. El-Yaniv, "Selective classification for deep neural networks," *NeurIPS*, 2017.

[8] D. Delling, P. Sanders, D. Schultes, D. Wagner, "Engineering route planning algorithms," in *Algorithmics of Large and Complex Networks*, Springer, 2009.

[9] OSRM documentation, "Algorithms and data structures," https://project-osrm.org.

[10] GraphHopper documentation, "Routing algorithms," https://www.graphhopper.com.

[11] xAI-for-SPP, "Explainable AI for shortest path problems," GitHub repository, 2025.

[12] pgRouting documentation, "Shortest path algorithms," https://pgrouting.org.

[13] D. Papadias, Q. Zhang, Y. Mamoulis, Y. Tao, "Group nearest neighbor queries," *ICDE*, 2003.

[14] OpenStreetMap contributors, OpenStreetMap data, ODbL license, https://www.openstreetmap.org.

[15] P. E. Hart, N. J. Nilsson, B. Raphael, "A formal basis for the heuristic determination of minimum cost paths," *IEEE Transactions on Systems Science and Cybernetics*, vol. 4, no. 2, pp. 100–107, 1968.

---

## PHỤ LỤC A. CẤU TRÚC MÃ NGUỒN VÀ CÁCH CHẠY

```
routepick/
├─ pipeline/     build_graph.py, generate_queries.py, extract_features.py,
│               features.py, export_web_geojson.py, build_db.py
├─ benchmark/    src/{graph,algorithms,main}.cpp – CLI C++17 (bench/verify/landmarks/solve/nearest)
├─ ml/           train.py, evaluate.py, selective.py, ablation.py, policy.py
├─ api/          main.py, schemas.py – FastAPI
├─ web/          React + MapLibre, bản đồ offline từ GeoJSON
├─ scripts/      build_bench.ps1, make_figures.py, export_onnx.py, measure_overhead.py
└─ data/         raw/ (PBF), processed/ (graph, queries, features), benchmarks/ (runs)
```

Toàn bộ pipeline chạy lại được từ đầu:

```powershell
python pipeline/build_graph.py --pbf data/raw/vietnam-latest.osm.pbf --city da_nang `
  --bbox 107.90,15.95,108.35,16.15 --out-dir data/processed
python pipeline/generate_queries.py --city da_nang --out data/processed/da_nang_queries.csv --n 1000
.\scripts\build_bench.ps1
.\benchmark\build\routepick_bench.exe bench --city da_nang `
  --queries data/processed/da_nang_queries.csv --out data/benchmarks/da_nang_runs.csv --repeat 11
.\benchmark\build\routepick_bench.exe landmarks --city da_nang --k 8 --out data/processed/da_nang_landmarks.csv
python pipeline/extract_features.py --city da_nang `
  --queries data/processed/da_nang_queries.csv --runs data/benchmarks/da_nang_runs.csv `
  --out data/processed/da_nang_features.csv
python ml/train.py --features data/processed/da_nang_features.csv --out-dir ml/models/da_nang
python scripts/export_onnx.py --city da_nang
uvicorn api.main:app --port 8000
cd web; npm run dev
```

## PHỤ LỤC B. DANH SÁCH ĐẶC TRƯNG

| Nhóm | Tên | Ý nghĩa |
|---|---|---|
| Hình học | `euclidean_m`, `dx_m`, `dy_m`, `abs_dx`, `abs_dy`, `log_euclidean` | khoảng cách chim bay và thành phần đông–tây, bắc–nam |
| Cấu trúc | `degree_src`, `degree_dst`, `deg_min`, `deg_max`, `deg_ratio` | bậc ra của hai đầu |
| Cấu trúc | `nb_deg_src`, `nb_deg_dst` | bậc trung bình của lân cận |
| Cấu trúc | `edge_len_src`, `edge_len_dst` | độ dài cạnh trung bình quanh đỉnh |
| Cấu trúc | `hops_estimate` | khoảng cách chim bay / độ dài cạnh trung bình |
| Landmark | `lb_0` … `lb_7` | $\lvert d(L_k,s)-d(L_k,t)\rvert$ cho 8 landmark |
| Landmark | `lb_max`, `lb_mean`, `lb_std` | thống kê cận dưới |
| Landmark | `lb_over_euclid`, `euclid_over_lb`, `lb_hops` | độ sát của cận dưới so với khoảng cách chim bay / số chặng |

---
