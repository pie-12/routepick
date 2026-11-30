## CHƯƠNG 2. PHƯƠNG PHÁP

### 2.1. Phát biểu bài toán

Cho đồ thị mạng đường $G$ và tập thuật toán ứng viên (portfolio) $A = \{$Dijkstra, A*, Bidirectional$\}$. Với mỗi truy vấn $x = (s, t)$ từ đỉnh nguồn đến đỉnh đích, quy trình xử lý của hệ thống diễn ra qua bốn bước tuần tự:

1. Trích xuất vector đặc trưng $\phi(x) \in \mathbb{R}^d$ chỉ từ các thông tin có thể tính nhanh trước khi tìm kiếm, bao gồm đặc trưng hình học, bậc đỉnh và cận dưới khoảng cách dựa trên các đỉnh mốc (landmark).
2. Sử dụng mô hình học máy để dự đoán phân phối xác suất $p(a \mid \phi(x))$ cho từng thuật toán hoặc ước lượng thời gian chạy kỳ vọng $\hat T(a, x)$.
3. Nếu truy vấn nằm dưới ngưỡng cổng chi phí (khoảng cách đường chim bay $< 10$ km), hệ thống chạy trực tiếp thuật toán cố định tốt nhất mà không gọi mô hình; ngược lại, hệ thống chọn thuật toán $\hat a = \arg\max_a p(a \mid \phi(x))$.
4. Thực thi $\hat a$ và trả về đường đi ngắn nhất kèm bằng chứng về thời gian chạy.

Mục tiêu của bài toán là tối thiểu hóa kỳ vọng thời gian chạy thay vì tối đa hóa độ chính xác phân loại. Cách tiếp cận này xuất phát từ sự bất đối xứng về chi phí sai sót giữa các thuật toán trong portfolio. Cụ thể, việc chọn nhầm sang thuật toán có tốc độ gần nhất thường chỉ làm tăng thời gian chạy thêm vài phần trăm, trong khi chọn nhầm sang thuật toán chậm nhất có thể khiến thời gian thực thi tăng gấp đôi.

### 2.2. Kiến trúc hệ thống

Kiến trúc tổng thể của hệ thống được tổ chức thành bốn tầng xử lý nối tiếp từ khâu chuẩn bị dữ liệu đến giao diện minh họa:

~~~
[OSM .osm.pbf] → [pyrosm + lọc SCC] → [CSV đỉnh/cạnh] → [SQLite]
                                            ↓
[Benchmark C++17: Dijkstra / A* / Bidirectional] → [runs.csv]
                                            ↓
[Trích đặc trưng: hình học, bậc, landmark] → [features.csv] → [Huấn luyện + CV]
                                            ↓
[FastAPI] → [Web demo MapLibre] → chọn A/B, chạy thật, hiện thời gian + quyết định
~~~

Trong cấu trúc này, tầng tính toán nặng đảm nhiệm việc đánh giá thực nghiệm (benchmark) bằng C++ được tách riêng khỏi tầng giao diện. Dữ liệu mạng đường sau khi lọc thành phần liên thông mạnh (SCC) được lưu xuống tệp CSV và SQLite để phục vụ đồng thời cho bộ benchmark C++17, khâu trích đặc trưng và quá trình huấn luyện có kiểm định chéo (CV). Ở tầng phục vụ, dịch vụ API viết bằng FastAPI gọi trực tiếp đúng tệp thực thi (binary) benchmark này để xử lý các truy vấn trực tiếp (live) trên web demo MapLibre. Nhờ đó, số liệu hiển thị trên demo và số liệu dùng để huấn luyện mô hình đều đến từ cùng một cài đặt duy nhất.

### 2.3. Dữ liệu

Dữ liệu mạng đường OpenStreetMap của Việt Nam được tải từ nguồn Geofabrik dưới định dạng nén `.osm.pbf` theo giấy phép dữ liệu mở ODbL [14]. Do các dịch vụ truy vấn trực tuyến Overpass và Nominatim bị chặn trong môi trường thực hiện, nhóm sử dụng thư viện pyrosm để đọc trực tiếp tệp PBF và cắt vùng theo khung bao tọa độ (bounding box) thay cho hàm `graph_from_place` của OSMnx. Quy trình tiền xử lý áp dụng thống nhất cho mỗi đồ thị gồm ba bước:

1. Lọc mạng đường phù hợp cho xe cơ giới (`network_type="driving"`), áp dụng quy tắc đường một chiều (`oneway`) và gộp các chuỗi đỉnh bậc 2.
2. Chỉ giữ lại thành phần liên thông mạnh lớn nhất nhằm bảo đảm mọi cặp truy vấn đều có đường đi; đối với đồ thị có quy mô trên 150.000 đỉnh, bước này sử dụng `scipy.sparse.csgraph` thay cho NetworkX để giữ thời gian dựng dưới một phút.
3. Đánh lại chỉ số đỉnh về dải $0..n-1$ và lưu kết quả ra các tệp `nodes.csv`, `edges.csv` cùng `graph.json`.

Trọng số trên mỗi cạnh là thuộc tính `length` do pyrosm trả về, vốn đã được cộng dồn dọc theo chuỗi đường sau khi gộp các đỉnh bậc 2, và nhóm không tính lại bằng khoảng cách đường chim bay (haversine) giữa hai đầu mút. Để bảo đảm hàm ước lượng đường chim bay của thuật toán A* vẫn giữ được tính chấp nhận được (admissible, không vượt quá khoảng cách thật), nhóm kiểm tra tỉ số $r = \text{length} / \text{haversine}$ trên toàn bộ cạnh của cả bốn đồ thị. Kết quả đo cho thấy $r_{\min} = 0{,}9994$–$0{,}9997$, nghĩa là giá trị `length` có thể nhỏ hơn khoảng cách haversine tối đa 0,06% do `length` được tính trên mô hình hình cầu dẹt (ellipsoid) WGS84 còn hàm ước lượng tính trên mặt cầu bán kính $R = 6.371$ km. Sai lệch này nhỏ hơn đáng kể so với sai số đo thời gian, và phép kiểm tra chéo `verify` trên 20.000 truy vấn xác nhận 0 sai lệch khoảng cách giữa ba thuật toán. Quy mô của bốn đồ thị được tổng hợp trong Bảng 2.1.

**Bảng 2.1.** Bốn đồ thị, xếp theo quy mô. Ba đồ thị Hà Nội lồng nhau: Hà Nội ⊂ Hà Nội mở rộng ⊂ Bắc Bộ, nhờ đó có thể tách ảnh hưởng của quy mô khỏi ảnh hưởng của vùng địa lý.

| Đồ thị | Kinh độ – vĩ độ | Đỉnh | Cạnh có hướng | Bậc ra TB | SCC |
|---|---|---:|---:|---:|---:|
| Đà Nẵng | 107,90–108,35 ; 15,95–16,15 | 24.576 | 64.210 | 2,61 | 1 |
| Hà Nội | 105,70–105,95 ; 20,90–21,15 | 50.909 | 124.787 | 2,45 | 1 |
| Hà Nội mở rộng | 105,62–106,02 ; 20,82–21,22 | 116.073 | 288.443 | 2,49 | 1 |
| Bắc Bộ | 105,40–106,21 ; 20,50–21,30 | 297.114 | 733.879 | 2,47 | 1 |

Trên mỗi đồ thị, nhóm sinh hai tập truy vấn độc lập để tách biệt khâu huấn luyện với khâu đánh giá cuối cùng. Tập huấn luyện gồm 3.000 cặp nguồn–đích được tạo với hạt giống ngẫu nhiên (seed) 42 và phân tầng theo khoảng cách gồm 900 cặp gần (< 2 km), 1.200 cặp trung bình (2–10 km) và 900 cặp xa (> 10 km). Tập đánh giá giữ lại (holdout) gồm 2.000 cặp có cùng tỉ lệ phân tầng, sử dụng seed 2027 và chỉ được sinh sau khi toàn bộ cấu hình hệ thống đã được đóng băng theo Mục 2.8. Cả hai tập đều loại bỏ các cặp trùng đỉnh hoặc có khoảng cách nhỏ hơn 100 m. Riêng ở đồ thị Bắc Bộ, mật độ đường thưa hơn khiến tỉ lệ truy vấn rơi vào tầng xa đạt 49% thay vì mức thiết kế 30%, và đặc điểm này được ghi nhận khi phân tích kết quả theo tầng.

### 2.4. Giao thức benchmark

Bộ benchmark được viết bằng C++17, sử dụng cấu trúc lưu trữ hàng nén (CSR — Compressed Sparse Row) cho cả đồ thị xuôi và đồ thị đảo, đồng thời đo thời gian thực thi bằng đồng hồ đơn điệu `std::chrono::steady_clock`. Đồ thị chỉ được nạp một lần duy nhất cho toàn bộ tệp truy vấn và thời gian nạp không được tính vào thời gian chạy (runtime). Trước khi đo chính thức, mỗi thuật toán chạy một lượt làm nóng (warm-up) bị bỏ qua, sau đó mỗi truy vấn được đo lặp lại 11 lần cho từng thuật toán và lấy giá trị trung vị (median). Thứ tự gọi các thuật toán được xoay vòng sau mỗi lần lặp để tránh thiên lệch do bộ nhớ đệm lạnh (cache lạnh), đồng thời hệ thống ghi nhận đầy đủ các trường `runtime_ms`, `nodes_expanded` và `path_length_m`.

Tính đúng đắn của các cài đặt được xác minh bằng phép kiểm tra chéo yêu cầu độ dài đường đi của A*, Bidirectional (và ALT khi được bật) phải trùng khớp với Dijkstra. Phép kiểm tra này cho kết quả 0 sai lệch trên toàn bộ 20.000 truy vấn, gồm 12.000 truy vấn huấn luyện và 8.000 truy vấn holdout. Ngoài ra, tập huấn luyện và tập holdout được đo ở hai phiên chạy riêng cách nhau vài giờ để tránh ảnh hưởng từ việc tinh chỉnh trên cùng một phiên đo.

### 2.5. Đặc trưng

Tất cả đặc trưng đầu vào đều phải tính được trước khi chạy thuật toán tìm đường để loại trừ nguy cơ rò rỉ đáp án vào mô hình. Hệ đặc trưng gồm 38 chiều chia thành ba nhóm chính như trình bày trong Bảng 2.2.

**Bảng 2.2.** Các nhóm đặc trưng

| Nhóm | Số chiều | Nội dung |
|---|---:|---|
| Hình học | 6 | khoảng cách chim bay, hiệu tọa độ đông–tây và bắc–nam, trị tuyệt đối, log khoảng cách |
| Cấu trúc cục bộ | 10 | bậc ra của nguồn và đích, min/max/tỉ số, bậc trung bình lân cận, độ dài cạnh trung bình quanh hai đỉnh, ước lượng số chặng |
| Landmark (ALT) | 22 | 16 cận dưới đã sắp xếp giảm dần, cộng max / mean / std, tỉ lệ cận dưới trên khoảng cách chim bay, tỉ lệ nghịch, cận dưới chia độ dài cạnh trung bình |

Cách tính cận dưới khoảng cách từ các đỉnh mốc (landmark) cần được xây dựng phù hợp với đồ thị có hướng. Với một landmark $L$ và khoảng cách thật $d(s,t)$ từ nguồn đến đích, bất đẳng thức tam giác cho hai ràng buộc sau:

$$d(L,t) \le d(L,s) + d(s,t) \;\Rightarrow\; d(s,t) \ge d(L,t) - d(L,s)$$

$$d(s,L) \le d(s,t) + d(t,L) \;\Rightarrow\; d(s,t) \ge d(s,L) - d(t,L)$$

Từ hai ràng buộc này, biểu thức sau đây là một cận dưới hợp lệ trên đồ thị có hướng:

$$h(s,t) = \max\Big(0,\ \max_k \max\big(d(L_k,t) - d(L_k,s),\ d(s,L_k) - d(t,L_k)\big)\Big)$$

Công thức một chiều $\vert{}d(L,s) - d(L,t)\vert{}$ thường xuất hiện trong tài liệu chỉ đúng trên đồ thị vô hướng; khi áp dụng lên mạng đường có đường một chiều, biểu thức đó có thể lớn hơn khoảng cách thật và làm thuật toán A* trả về lời giải sai. Do vậy, nhóm tính cả khoảng cách xuôi $d(L,\cdot)$ lẫn khoảng cách ngược $d(\cdot,L)$ cho 16 landmark được chọn bằng phương pháp lấy mẫu điểm xa nhất (farthest-point sampling). Phép kiểm chứng trên dữ liệu thực nghiệm cho thấy $\max(h/d) = 1{,}0000$ và độ chặt trung vị đạt $h/d = 0{,}95$.

Hệ đặc trưng đồng thời cần bảo đảm tính bất biến hoán vị để có thể chuyển giao giữa các thành phố. Ở phiên bản ban đầu, 8 landmark được đặt tên cố định `lb_0..lb_7` theo thứ tự chọn nên khi áp dụng mô hình từ thành phố này sang thành phố khác, cột `lb_0` của Đà Nẵng không tương ứng về mặt địa lý với `lb_0` của Hà Nội. Nhóm khắc phục bằng cách sắp xếp 16 giá trị cận dưới theo thứ tự giảm dần trong từng truy vấn và chỉ giữ thêm các thống kê bất biến hoán vị. Nhờ cách chuẩn hóa này, các chiều của vector đặc trưng duy trì cùng một ngữ nghĩa ở mọi thành phố.

### 2.6. Mô hình

Nhóm đối chiếu năm họ mô hình học máy khác nhau trên cùng tập đặc trưng đầu vào. Nhóm mô hình phân loại gồm Logistic Regression (đã chuẩn hóa đặc trưng với tham số cân bằng lớp `class_weight="balanced"`), Random Forest (50–400 cây), HistGradientBoosting (300 vòng) và mạng nơ-ron đa tầng MLP (cấu trúc hai lớp ẩn 64–32 kèm cơ chế dừng sớm early stopping). Song song với đó là một phương án hồi quy chi phí dùng một mô hình HistGradientBoostingRegressor riêng cho mỗi thuật toán để dự đoán giá trị $\log(1+T)$ rồi chọn thuật toán theo $\arg\min$. Quá trình đánh giá được thực hiện theo kiểm định chéo phân tầng 5 phần (5-fold stratified cross-validation), trong đó mọi độ đo chính sách đều tính trên dự đoán ngoài fold.

Từ các kết quả so sánh, nhóm chốt MLP 64–32 làm mô hình triển khai cố định cho cả bốn quy mô đồ thị dựa trên ba lý do:

1. Mô hình đạt chất lượng chính sách tốt nhất trên hai đồ thị lớn với hệ số 1,122× ở mốc 116k và 1,060× ở mốc 297k trên dự đoán ngoài fold, cao hơn mức 1,080× và 1,027× của Random Forest.
2. Mô hình xuất được sang định dạng ONNX (Open Neural Network Exchange) và thực thi ổn định trên thư viện onnxruntime.
3. Dù HistGradientBoosting nhỉnh hơn MLP khoảng 0,007× ở đồ thị 116k, chênh lệch này nằm trong nửa độ rộng khoảng tin cậy và mô hình này không xuất được sang ONNX với phiên bản skl2onnx hiện tại do lỗi chuyển đổi thuộc tính, nên chỉ được dùng làm mốc tham chiếu ngoại tuyến (offline).

Việc chốt cố định một họ mô hình duy nhất cho mọi quy mô nhằm loại bỏ bậc tự do chọn mô hình theo từng tập dữ liệu sau khi đã quan sát kết quả.

### 2.7. Baseline và độ đo

Mốc đối chứng (baseline) được định nghĩa là thuật toán cố định đạt tổng thời gian chạy nhỏ nhất trên tập dữ liệu đang xét, không phải thuật toán thắng nhiều truy vấn nhất. Hai tiêu chí này khác nhau trên thực tế: tại đồ thị 116k, A* thắng 55% số truy vấn nhưng Bidirectional có tổng thời gian gần tương đương, trong khi tại Đà Nẵng thì Bidirectional dẫn đầu ở cả hai tiêu chí. Để bảo đảm tính khách quan, baseline được chốt trên tập huấn luyện rồi áp nguyên sang tập holdout mà không chọn lại trên holdout.

Chi phí ra quyết định được trừ trực tiếp vào mọi truy vấn có gọi mô hình, gồm 3 µs cho khâu trích đặc trưng và 48,1 µs cho suy luận ONNX (trung vị của 7 vòng nhân 300 lần đo), tổng cộng là 51 µs. Hệ thống đánh giá hiệu năng dựa trên năm độ đo chính:

- Net speedup $= \dfrac{\sum_x T_{\text{base}}(x)}{\sum_x \big(T_{\text{policy}}(x) + c(x)\big)}$, với $c(x)$ là chi phí quyết định.
- Phần trăm thời gian giảm $= 1 - 1/\text{net speedup}$, được dùng thống nhất cho tổng thời gian, trung vị (median) và phân vị 95 (p95) để tránh trộn lẫn hai quy ước phần trăm.
- Khoảng tin cậy 95% được tính bằng phương pháp lấy mẫu lại có hoàn lại ghép cặp (bootstrap ghép cặp) lặp lại 2.000 lần.
- Cận trên lý tưởng (oracle) là tổng thời gian nếu luôn chọn đúng thuật toán nhanh nhất, đi kèm dư địa cải thiện headroom $= \text{oracle}/\text{baseline} - 1$.
- Tỉ lệ headroom khai thác $= (\text{net} - 1)/(\text{oracle} - 1)$.

Nhóm không dùng trung bình của các tỉ số làm độ đo chính do cách tính này đặt trọng số ngang nhau cho một truy vấn 50 µs và một truy vấn 50 ms, qua đó không phản ánh đúng chi phí tính toán tổng thể của hệ thống.

### 2.8. Cổng quyết định

Chi phí 51 µs là một đại lượng cố định, trong khi thời gian thực thi thuật toán tìm đường biến thiên qua ba bậc độ lớn. Đối với một truy vấn chạy trong 0,5 ms, khâu quyết định chiếm hơn 10% ngân sách thời gian, còn với truy vấn 10 ms thì tỉ trọng này chỉ còn 0,5%. Vì vậy, nhóm đóng băng một cổng gọi mô hình theo chi phí dựa trên khoảng cách đường chim bay:

- Nếu khoảng cách đường chim bay $< 10$ km, hệ thống chạy ngay thuật toán cố định tốt nhất của đồ thị mà không gọi mô hình, chỉ tốn 3 µs trích đặc trưng.
- Nếu khoảng cách đường chim bay $\ge 10$ km, hệ thống gọi mô hình MLP và thực thi thuật toán được chọn.

Ngưỡng 10 km được giữ cố định cho mọi đồ thị, trùng với ranh giới tầng truy vấn xa của thiết kế dữ liệu và đã được chốt trước khi sinh tập holdout. Phiên bản không cổng (gọi mô hình trên mọi truy vấn) được báo cáo như một hàng đối chứng nhằm thể hiện rõ chi phí thực tế của 51 µs. Phương án dự đoán có chọn lọc (selective prediction) theo ngưỡng xác suất chỉ được lưu ở phần phụ lục và không dùng trong các kết quả chính.

---

### 2.9. Triển khai và kiểm thử hệ thống

Hệ thống hoàn chỉnh kết nối bốn thành phần cùng vận hành trên một nền cài đặt gồm tệp thực thi C++17 (phục vụ benchmark và giải truy vấn solve), chuỗi xử lý Python (trích đặc trưng, huấn luyện và xuất ONNX), API FastAPI và giao diện web React kết hợp MapLibre. Dịch vụ API gọi trực tiếp tệp thực thi C++ thông qua tiến trình con (subprocess) với đường dẫn tương đối và thư mục làm việc cố định. Cách triển khai này bảo đảm số liệu hiển thị trên demo và số liệu huấn luyện đều phát sinh từ cùng một mã nguồn.

Hoạt động kiểm thử được tổ chức thành bốn nhóm nhằm kiểm tra độ tin cậy xuyên suốt hệ thống. Đối với tính đúng đắn của thuật toán, lệnh verify so sánh khoảng cách của A*, Bidirectional và ALT với Dijkstra trên từng truy vấn, đạt 0 sai lệch trên toàn bộ 20.000 truy vấn (12.000 huấn luyện và 8.000 holdout), còn ALT được kiểm riêng trên 3.000 truy vấn và cũng khớp hoàn toàn. Đối với tính nhất quán giữa huấn luyện và phục vụ, hai phía dùng chung lớp CityContext để trích đặc trưng nên không phát sinh hai cài đặt song song; đồng thời mô hình sau khi xuất sang ONNX được đối chiếu với bản scikit-learn trên 500 dòng dữ liệu, ghi nhận chênh lệch xác suất lớn nhất 8,2×10⁻⁷ và tỉ lệ trùng nhãn 100%.

Đối với trọng số cạnh và tính chấp nhận được của hàm ước lượng, tỉ số length/haversine được kiểm tra trên toàn bộ cạnh của bốn đồ thị với giá trị nhỏ nhất là 0,9994, cho thấy heuristic đường chim bay không vượt quá khoảng cách thật quá 0,06% và lệnh verify xác nhận không có sai lệch đường đi. Đối với giao diện lập trình, các điểm cuối (endpoint) gồm /query, /nearest/{city}, /queries/sample/{city}, /queries/{city}/{id}, /benchmark/summary và /history được kiểm thử thủ công với ba kịch bản là truy vấn hợp lệ, chỉ số ngoài phạm vi (mã lỗi 400) và thành phố chưa dựng đồ thị (mã lỗi 503), kèm cơ chế ghi nhật ký mỗi lần dự đoán vào SQLite để đối chiếu sau. Bên cạnh các kiểm tra trên, phần kiểm thử vẫn còn giới hạn là chưa có kiểm thử đơn vị (unit test) tự động, chưa thực hiện kiểm thử tải và chưa đo độ trễ toàn trình (end-to-end) của API khi có nhiều truy vấn đồng thời.





Neon
Cao