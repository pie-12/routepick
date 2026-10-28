# PHẦN MỞ ĐẦU

## 1. Lý do chọn đề tài

Trong các ứng dụng bản đồ và dịch vụ định tuyến, bài toán tìm đường ngắn nhất là một trong những bài toán nền tảng của khoa học máy tính. Với một mạng đường có trọng số không âm, nhiều thuật toán cùng giải được bài toán này nhưng không thuật toán nào nhanh nhất cho mọi truy vấn. Dijkstra duyệt không gian tìm kiếm rộng nhưng ổn định; A* giảm số đỉnh cần mở rộng khi heuristic sát với khoảng cách thực; Bidirectional Dijkstra tìm từ hai phía và thường hiệu quả với các truy vấn có khoảng cách trung bình. Sự khác biệt này càng rõ trên mạng đường thực tế, nơi mật độ, hình học và phân bố trọng số thay đổi theo từng khu vực.

Các thư viện định tuyến phổ biến như OSRM, GraphHopper hay pgRouting thường chọn một thuật toán hoặc một cấu hình tiền xử lý cố định cho toàn bộ hệ thống [8], [9], [10]. Cách làm này đơn giản và ổn định nhưng bỏ qua việc mỗi truy vấn có thể phù hợp với một thuật toán khác nhau. Trong khi đó, lĩnh vực algorithm selection đã chứng minh rằng một mô hình học máy nhẹ có thể chọn thuật toán tốt hơn một lựa chọn cố định nếu biết cách trích xuất đặc trưng của bài toán [1], [2]. Tuy nhiên, phần lớn nghiên cứu algorithm selection tập trung vào bài toán SAT, CSP, QBF hoặc chọn thuật toán cho cả một đồ thị, chưa đi sâu vào việc chọn thuật toán theo từng cặp điểm đi–đến trên mạng đường Việt Nam.

Đề tài RoutePick được xây dựng để giải quyết khoảng trống đó. Hệ thống tạo một bộ benchmark tái lập cho ba thuật toán Dijkstra, A* và Bidirectional Dijkstra trên mạng đường OpenStreetMap của Đà Nẵng và Hà Nội; sau đó huấn luyện một mô hình học máy nhẹ để dự đoán thuật toán nhanh nhất cho từng truy vấn. Đề tài cũng kiểm tra khả năng chuyển giao giữa hai thành phố và bổ sung cơ chế selective prediction: khi mô hình không đủ tự tin, hệ thống từ chối quyết định và quay về Dijkstra để giới hạn rủi ro. Cách tiếp cận này phù hợp với định hướng nghiên cứu ứng dụng, có dữ liệu công khai, không cần huấn luyện mô hình lớn và có thể triển khai trên máy tính cá nhân.

## 2. Mục tiêu và sản phẩm dự kiến

Mục tiêu tổng quát của đề tài là xây dựng một nền tảng benchmark và chọn thuật toán tìm đường theo từng truy vấn, có khả năng đo lường, giải thích và tái lập trên dữ liệu mạng đường Việt Nam.

Các mục tiêu cụ thể gồm:

- Cài đặt và kiểm chứng ba thuật toán Dijkstra, A* và Bidirectional Dijkstra trên cùng một biểu diễn đồ thị.
- Xây dựng pipeline tải, làm sạch và chuyển đổi mạng đường OpenStreetMap của Đà Nẵng và Hà Nội thành đồ thị có trọng số.
- Sinh bộ truy vấn phân tầng theo khoảng cách, đo thời gian chạy và lưu kết quả benchmark có thể tái lập.
- Trích xuất đặc trưng của đồ thị và truy vấn, huấn luyện mô hình phân loại để chọn thuật toán nhanh nhất.
- Đánh giá mô hình trong cùng thành phố và kiểm tra khả năng chuyển giao Đà Nẵng sang Hà Nội.
- Bổ sung cơ chế selective prediction với ngưỡng tin cậy và fallback Dijkstra, phân tích đánh đổi giữa coverage và regret.
- Xây dựng web demo, cơ sở dữ liệu benchmark và báo cáo kỹ thuật.

Sản phẩm dự kiến của đề tài gồm:

- Mã nguồn của pipeline dữ liệu, benchmark C++, huấn luyện mô hình, API và giao diện web.
- Bộ dữ liệu benchmark gồm graph, truy vấn và thời gian chạy của ba thuật toán.
- Mô hình chọn thuật toán đã huấn luyện, kèm feature list và bảng metric.
- Web demo cho phép chọn hai điểm trên bản đồ, chạy ba thuật toán và hiển thị thuật toán được mô hình chọn.
- Báo cáo đồ án, slide tiếng Anh và video demo.

Điểm khác biệt của sản phẩm là việc chọn thuật toán theo từng truy vấn, không chỉ theo toàn bộ đồ thị; có kiểm tra chuyển giao giữa hai thành phố; và có cơ chế từ chối quyết định khi mô hình không chắc chắn.

## 3. Đối tượng và phạm vi nghiên cứu

Đối tượng nghiên cứu của đề tài là bài toán tìm đường ngắn nhất trên mạng đường có trọng số không âm và bài toán chọn thuật toán theo từng truy vấn. Đối tượng sử dụng dự kiến là lập trình viên xây dựng engine định tuyến, sinh viên học thuật toán và nhóm nghiên cứu algorithm selection; đây không phải ứng dụng dẫn đường cho người dùng cuối.

Phạm vi của đề tài được giới hạn như sau:

- Ba thuật toán: Dijkstra, A* và Bidirectional Dijkstra.
- Hai thành phố: Đà Nẵng và Hà Nội; mỗi thành phố có khoảng 1.000 truy vấn.
- Đồ thị tĩnh lấy từ OpenStreetMap, trọng số là độ dài hoặc thời gian đi dự kiến.
- Mô hình học máy nhẹ, huấn luyện trên máy tính cá nhân, không dùng GPU mạnh.
- Demo chạy cục bộ hoặc trên một máy chủ nhỏ.

Đề tài không thực hiện các nội dung sau: cập nhật giao thông thời gian thực, dự báo ùn tắc, ứng dụng chỉ đường hoàn chỉnh cho người dùng cuối, tối ưu hóa đa mục tiêu giữa thời gian và bộ nhớ, ALT hoặc Contraction Hierarchies, và các mô hình ngôn ngữ lớn. Các giới hạn này giúp phạm vi phù hợp với thời gian thực hiện và năng lực của nhóm.

## 4. Phương pháp nghiên cứu

Đề tài sử dụng kết hợp bốn phương pháp:

- Nghiên cứu lý thuyết: tổng hợp các thuật toán tìm đường, lý thuyết algorithm selection và các nghiên cứu liên quan để xác định bài toán, baseline và metric.
- Nghiên cứu thực nghiệm: xây dựng pipeline dữ liệu, cài đặt thuật toán, đo thời gian chạy và huấn luyện mô hình trên dữ liệu thật.
- Thiết kế hệ thống: phân tích yêu cầu, thiết kế kiến trúc, cơ sở dữ liệu, API và giao diện demo.
- Đánh giá định lượng: so sánh mô hình với các baseline bằng top-1 accuracy, speedup, regret, coverage và worst-case slowdown; kiểm tra chéo trong cùng thành phố và giữa hai thành phố.

Quy trình thực hiện gồm năm bước: thu thập và làm sạch dữ liệu OSM; cài đặt và kiểm chứng ba thuật toán; sinh truy vấn và đo benchmark; trích xuất đặc trưng và huấn luyện mô hình; đánh giá, phân tích lỗi và hoàn thiện demo.

# CHƯƠNG 1: TỔNG QUAN LÝ THUYẾT VÀ CÔNG NGHỆ

Chương này trình bày bài toán tìm đường ngắn nhất, các thuật toán trong phạm vi đề tài, lý thuyết algorithm selection, dữ liệu OpenStreetMap và công nghệ sử dụng. Nội dung chương là cơ sở để phân tích yêu cầu và thiết kế hệ thống ở Chương 2.

## 1.1. Bài toán tìm đường ngắn nhất

Cho đồ thị có hướng hoặc vô hướng G = (V, E), mỗi cạnh e thuộc E có trọng số không âm w(e). Với hai đỉnh s và t, bài toán tìm đường ngắn nhất yêu cầu tìm đường đi từ s đến t sao cho tổng trọng số là nhỏ nhất. Trong mạng đường, đỉnh biểu diễn giao lộ hoặc điểm trên đường, cạnh biểu diễn đoạn đường và trọng số là chiều dài hoặc thời gian đi.

Bài toán có nhiều biến thể: một nguồn–một đích, một nguồn–nhiều đích, nhiều nguồn–nhiều đích. Đề tài tập trung vào truy vấn một nguồn–một đích vì đây là dạng phổ biến trong dịch vụ chỉ đường và là đơn vị để đo thời gian phản hồi.

Với một tập thuật toán A và một truy vấn x = (G, s, t), bài toán chọn thuật toán được phát biểu như sau: chọn a thuộc A sao cho thời gian chạy t(a, x) là nhỏ nhất, hoặc cực tiểu hóa một hàm chi phí. Trong thực tế, thời gian chạy chưa biết trước, nên hệ thống dùng các đặc trưng của G và x để dự đoán thuật toán phù hợp. Đây là dạng per-query algorithm selection, khác với per-instance selection khi mỗi instance là cả một đồ thị.

## 1.2. Các thuật toán trong phạm vi

**Dijkstra** là thuật toán tìm đường ngắn nhất từ một nguồn trên đồ thị có trọng số không âm. Thuật toán dùng hàng đợi ưu tiên, lặp lại việc lấy đỉnh có khoảng cách nhỏ nhất và cập nhật các đỉnh kề. Độ phức tạp thường được viết là O((|V| + |E|) log |V|) khi dùng heap. Dijkstra ổn định, không phụ thuộc heuristic nhưng có thể mở rộng nhiều đỉnh hơn cần thiết.

**A*** là biến thể của Dijkstra có thêm hàm heuristic h(v) ước lượng khoảng cách từ v đến đích. Nếu h là admissible và consistent, A* vẫn đảm bảo tìm được đường tối ưu nhưng thường mở rộng ít đỉnh hơn. Trong mạng đường, heuristic phổ biến là khoảng cách đường chim bay giữa v và t. Hiệu quả của A* phụ thuộc vào độ sát của heuristic: heuristic càng sát thì số đỉnh mở rộng càng ít.

**Bidirectional Dijkstra** chạy hai tìm kiếm, một từ nguồn và một từ đích, dừng khi hai vùng tìm kiếm gặp nhau. Cách này có thể giảm không gian tìm kiếm so với Dijkstra một phía, nhưng có thêm chi phí quản lý hai hàng đợi và kiểm tra điều kiện dừng. Hiệu quả phụ thuộc vào cấu trúc đồ thị và khoảng cách truy vấn.

Bảng 1.1 tóm tắt đặc điểm của ba thuật toán.

| Tiêu chí | Dijkstra | A* | Bidirectional Dijkstra |
|---|---|---|---|
| Ý tưởng chính | Mở rộng từ nguồn theo khoảng cách nhỏ nhất | Mở rộng có định hướng nhờ heuristic | Tìm từ hai phía, gặp ở giữa |
| Điều kiện tối ưu | Trọng số không âm | Heuristic admissible/consistent | Trọng số không âm |
| Chi phí bộ nhớ | Trung bình | Trung bình | Cao hơn do hai phía |
| Phụ thuộc dữ liệu | Thấp | Cao (chất lượng heuristic) | Trung bình |
| Điểm yếu | Có thể mở rộng rộng | Heuristic kém làm giảm lợi ích | Overhead hai tìm kiếm |

Không có thuật toán nào tối ưu cho mọi truy vấn. Với truy vấn dài và heuristic tốt, A* thường có lợi thế; với truy vấn trung bình, Bidirectional Dijkstra có thể nhanh hơn; với đồ thị có cấu trúc bất thường, Dijkstra là lựa chọn an toàn. Đây là động lực cho việc chọn thuật toán theo từng truy vấn.

## 1.3. Algorithm selection và học máy

Bài toán algorithm selection được Rice đặt nền móng từ năm 1976 [1]. Ý tưởng trung tâm là với một tập thuật toán và một phân bố bài toán, có thể học một hàm ánh xạ từ đặc trưng của instance sang thuật toán có hiệu năng tốt nhất. Các hệ thống nổi bật như SATzilla hay ASlib đã chứng minh hiệu quả của cách tiếp cận này trong miền SAT, CSP và QBF [3], [4].

Một hệ thống algorithm selection thường gồm bốn thành phần: tập thuật toán, bộ trích xuất đặc trưng, mô hình dự đoán và chiến lược chọn. Mô hình có thể là phân loại (chọn một thuật toán), hồi quy (dự đoán thời gian chạy) hoặc xếp hạng. Dữ liệu huấn luyện được tạo bằng cách chạy tất cả thuật toán trên nhiều instance và ghi lại thời gian, sau đó gán nhãn là thuật toán nhanh nhất.

Khác với per-instance selection, đề tài xét per-query selection: mỗi instance là một cặp source–target trên cùng một đồ thị. Đặc trưng không chỉ đến từ đồ thị mà còn từ truy vấn, ví dụ khoảng cách Euclidean, bậc của hai đỉnh, tỉ lệ giữa khoảng cách Euclidean và khoảng cách đường đi, hoặc chất lượng heuristic A*. Cách nhìn này cho phép mô hình học được rằng cùng một thành phố nhưng truy vấn ngắn và truy vấn dài có thể cần thuật toán khác nhau.

Một vấn đề thực tế là mô hình có thể dự đoán sai. Đề tài bổ sung selective prediction: nếu độ tin cậy của mô hình thấp hơn ngưỡng tin cậy, hệ thống không chọn thuật toán dự đoán mà quay về Dijkstra. Cách này đánh đổi coverage (tỉ lệ truy vấn mô hình dám quyết định) lấy độ an toàn (giới hạn worst-case slowdown). Đường cong risk–coverage là công cụ để chọn ngưỡng phù hợp.

## 1.4. Dữ liệu OpenStreetMap

OpenStreetMap (OSM) là bản đồ mở, được xây dựng bởi cộng đồng và phát hành dưới giấy phép ODbL [7]. Dữ liệu OSM biểu diễn mạng đường dưới dạng các node (điểm) và way (đường), kèm thẻ mô tả loại đường, tốc độ, một chiều và nhiều thuộc tính khác. Với bài toán định tuyến, có thể lọc các way phù hợp với phương tiện, chuyển thành đồ thị có hướng và gán trọng số.

Trong đề tài, dữ liệu OSM được tải qua OSMnx hoặc Geofabrik, sau đó chuyển thành đồ thị NetworkX. Bước tiền xử lý gồm: lọc mạng đường phù hợp, lấy thành phần liên thông mạnh lớn nhất để đảm bảo mọi cặp truy vấn đều có đường, đơn giản hóa đồ thị và gán trọng số là chiều dài hoặc thời gian đi. OSMnx cung cấp các hàm tải, lưu và xử lý đồ thị, giúp giảm công sức cài đặt [6].

Dữ liệu OSM có ưu điểm là công khai, miễn phí, phủ rộng và cập nhật liên tục. Hạn chế là chất lượng không đồng đều giữa các khu vực, một số thuộc tính có thể thiếu và đồ thị có thể có nhiều thành phần rời rạc. Đề tài xử lý các hạn chế này bằng cách lấy thành phần liên thông lớn nhất, kiểm tra số đỉnh/cạnh và loại các truy vấn không có đường.

## 1.5. Công nghệ sử dụng

Bảng 1.2 trình bày các công nghệ chính của hệ thống.

| Thành phần | Công nghệ | Vai trò |
|---|---|---|
| Ngôn ngữ xử lý dữ liệu | Python 3.11 | Tải OSM, sinh truy vấn, trích xuất đặc trưng |
| Benchmark | C++17 | Cài đặt thuật toán, đo thời gian chạy |
| Thư viện đồ thị | OSMnx, NetworkX | Xử lý graph, kiểm tra đường đi |
| Học máy | scikit-learn | Huấn luyện và đánh giá mô hình |
| API | FastAPI | Cung cấp endpoint dự đoán và benchmark |
| Cơ sở dữ liệu | SQLite | Lưu graph metadata, truy vấn, kết quả đo |
| Giao diện | React, Vite, MapLibre | Web demo chọn điểm và hiển thị kết quả |
| Quản lý mã nguồn | Git, GitHub | Phiên bản và cộng tác |

Python được chọn cho pipeline và học máy vì hệ sinh thái thư viện phong phú và tốc độ phát triển nhanh. C++ được chọn cho benchmark vì cần đo thời gian chạy chính xác và tránh nhiễu do trình thông dịch. FastAPI [12] phù hợp với API nhỏ, tự sinh tài liệu và dễ tích hợp với mô hình scikit-learn [11]. SQLite đủ cho quy mô dữ liệu của đồ án và không cần cài đặt server. React kết hợp MapLibre cho phép xây dựng giao diện bản đồ trực quan.

## 1.6. Liên hệ đề tài

Kiến trúc của RoutePick được chia thành bốn tầng: tầng dữ liệu, tầng benchmark, tầng học máy và tầng ứng dụng. Tầng dữ liệu chịu trách nhiệm tải và làm sạch OSM, sinh truy vấn và lưu kết quả. Tầng benchmark cài đặt ba thuật toán và đo thời gian chạy. Tầng học máy trích xuất đặc trưng, huấn luyện mô hình và đánh giá. Tầng ứng dụng cung cấp API và giao diện web.

Cách tách tầng này cho phép thay đổi một thành phần mà không ảnh hưởng đến các thành phần còn lại. Ví dụ, có thể thay mô hình phân loại bằng mô hình hồi quy mà không sửa benchmark; hoặc thay giao diện web mà không sửa API. Đây là lợi thế quan trọng trong một đồ án có thời gian thực hiện ngắn.

# CHƯƠNG 2: PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG

Chương này phân tích yêu cầu, thiết kế kiến trúc, dữ liệu, API và phương pháp đánh giá của hệ thống. Nội dung chương là cơ sở để triển khai và kiểm thử ở giai đoạn tiếp theo.

## 2.1. Mô tả bài toán và yêu cầu

Hệ thống hướng đến hai nhóm người dùng: lập trình viên xây dựng engine định tuyến và sinh viên/nhà nghiên cứu muốn so sánh thuật toán. Người dùng có thể chọn một thành phố, nhập hoặc chọn hai điểm trên bản đồ, chạy ba thuật toán và xem thời gian, đường đi và lựa chọn của mô hình. Ngoài ra, người dùng có thể xem bảng benchmark tổng hợp và kết quả đánh giá cross-city.

Các yêu cầu chức năng chính được trình bày trong Bảng 2.1.

| Mã | Yêu cầu | Mô tả |
|---|---|---|
| FR1 | Tải và xử lý graph | Đọc OSM, lấy thành phần liên thông, lưu graph |
| FR2 | Sinh truy vấn | Tạo cặp source–target theo phân tầng khoảng cách |
| FR3 | Chạy thuật toán | Thực thi Dijkstra, A*, Bidirectional |
| FR4 | Đo benchmark | Ghi runtime, số đỉnh mở rộng, độ dài đường đi |
| FR5 | Huấn luyện mô hình | Trích xuất đặc trưng, huấn luyện, lưu model |
| FR6 | Dự đoán | Chọn thuật toán cho một truy vấn mới |
| FR7 | Demo web | Chọn điểm, chạy, hiển thị kết quả và giải thích |
| FR8 | Xuất báo cáo | Kết xuất bảng metric và hình minh họa |

Các yêu cầu phi chức năng được trình bày trong Bảng 2.2.

| Mã | Yêu cầu | Tiêu chí |
|---|---|---|
| NFR1 | Tái lập | Cùng dữ liệu, cùng seed, cùng kết quả |
| NFR2 | Hiệu năng demo | Một truy vấn hiển thị trong vài giây |
| NFR3 | Độ chính xác | Khoảng cách ba thuật toán phải khớp |
| NFR4 | Khả dụng | Demo chạy cục bộ, không phụ thuộc API trả phí |
| NFR5 | Bảo mật | Không lộ khóa API, không có dữ liệu cá nhân |
| NFR6 | Khả năng bảo trì | Tách tầng, có README và test cơ bản |

## 2.2. Kiến trúc hệ thống

Hệ thống được thiết kế theo kiến trúc phân tầng, phù hợp với quy mô đồ án và không cần microservices. Hình 2.1 mô tả kiến trúc tổng thể.

![Hình 2.1. Kiến trúc tổng thể của hệ thống RoutePick](figures/routepick_architecture.png)

Luồng xử lý chính gồm các bước:

- Dữ liệu OSM được tải và chuẩn hóa thành đồ thị có trọng số.
- Pipeline sinh truy vấn và lưu vào cơ sở dữ liệu.
- Benchmark C++ chạy ba thuật toán trên từng truy vấn và ghi kết quả.
- Bộ trích xuất đặc trưng tạo bảng feature từ graph, truy vấn và runtime.
- Mô hình học máy được huấn luyện, đánh giá và lưu lại.
- API FastAPI đọc graph, chạy thuật toán và gọi mô hình khi có truy vấn mới.
- Giao diện web hiển thị bản đồ, thời gian chạy và lựa chọn của mô hình.

Kiến trúc này tách biệt phần tính toán nặng (benchmark C++) khỏi phần giao diện (web), nhờ đó có thể phát triển và kiểm thử độc lập. Nếu một thành phần gặp lỗi, các thành phần còn lại vẫn có thể được kiểm tra bằng dữ liệu đã lưu.

## 2.3. Thiết kế dữ liệu

Dữ liệu của hệ thống được tổ chức thành năm nhóm: graph, truy vấn, lần chạy benchmark, feature và dự đoán. Bảng 2.3 mô tả các bảng chính trong SQLite.

| Bảng | Trường chính | Mô tả |
|---|---|---|
| graph | city, nodes, edges, density, created_at | Metadata của đồ thị |
| query | query_id, city, source, target, euclidean_m, graph_distance_m | Truy vấn và khoảng cách |
| run | run_id, query_id, algorithm, runtime_ms, nodes_expanded, path_length_m | Kết quả từng lần chạy |
| feature | query_id, graph_n, graph_m, degree_src, degree_dst, ratio | Đặc trưng cho mô hình |
| prediction | query_id, model, predicted, confidence, fallback | Kết quả dự đoán |

Dữ liệu thô được lưu dưới dạng GraphML và CSV; dữ liệu tổng hợp có thể lưu Parquet để đọc nhanh. Quy ước đặt tên gồm tên thành phố, loại dữ liệu và phiên bản, ví dụ da_nang_queries.csv, da_nang_runs.csv.

Chất lượng dữ liệu được kiểm soát bằng các bước: chỉ giữ thành phần liên thông mạnh lớn nhất; loại truy vấn không có đường; kiểm tra khoảng cách ba thuật toán khớp nhau; lưu median của 3–5 lần chạy; ghi lại độ lệch chuẩn. Dữ liệu OSM được ghi attribution theo giấy phép ODbL.

## 2.4. Thiết kế API

API được thiết kế tối giản, phục vụ demo và nghiên cứu. Bảng 2.4 mô tả các endpoint chính.

| Endpoint | Method | Chức năng |
|---|---|---|
| /health | GET | Kiểm tra trạng thái dịch vụ |
| /graph/{city} | GET | Trả metadata của graph |
| /query | POST | Nhận source/target, chạy thuật toán, trả kết quả |
| /predict | POST | Nhận feature, trả thuật toán dự đoán |
| /benchmark/summary | GET | Trả bảng metric tổng hợp |
| /queries/sample | GET | Trả danh sách truy vấn mẫu |

Request /query gồm city, source, target. Response gồm danh sách kết quả của ba thuật toán, thuật toán được mô hình chọn, độ tin cậy và cờ fallback. API không yêu cầu xác thực trong phạm vi demo; nếu triển khai công khai, cần thêm giới hạn tần suất và kiểm soát truy cập.

Các mã lỗi được sử dụng: 200 cho thành công, 400 cho dữ liệu đầu vào không hợp lệ, 404 cho không tìm thấy graph hoặc node, 422 cho lỗi validation và 500 cho lỗi hệ thống. CORS được cấu hình cho địa chỉ web demo.

## 2.5. Phương pháp đánh giá

Đánh giá của đề tài so sánh mô hình với năm baseline: luôn dùng Dijkstra, luôn dùng A*, luôn dùng Bidirectional, luật đơn giản theo khoảng cách và oracle. Các metric chính được trình bày trong Bảng 2.5.

| Metric | Ý nghĩa |
|---|---|
| Top-1 accuracy | Tỉ lệ chọn đúng thuật toán nhanh nhất |
| Mean speedup | Tốc độ trung bình so với baseline cố định |
| Regret | Mức chênh lệch tương đối so với thuật toán tốt nhất |
| Coverage | Tỉ lệ truy vấn mô hình dám quyết định |
| Worst-case slowdown | Mức chậm nhất so với fallback |
| Inference overhead | Thời gian trích xuất đặc trưng và dự đoán |

Thí nghiệm được chia thành bốn nhóm: đánh giá trong cùng thành phố bằng 5-fold cross-validation; đánh giá chuyển giao Đà Nẵng sang Hà Nội; ablation với feature đồ thị, feature truy vấn và cả hai; và đánh giá selective prediction với ngưỡng tin cậy từ 0,50 đến 0,95. Kết quả được báo cáo kèm khoảng tin cậy bootstrap và phân tích lỗi theo nhóm khoảng cách.

## 2.6. Kế hoạch thử nghiệm

Bảng 2.6 tóm tắt các thí nghiệm dự kiến.

| Mã | Thí nghiệm | Dữ liệu | Kết quả kỳ vọng |
|---|---|---|---|
| E1 | Benchmark baseline | Đà Nẵng, 1.000 query | Runtime của 3 thuật toán |
| E2 | Within-city | Đà Nẵng, 5-fold | Accuracy, speedup, regret |
| E3 | Cross-city | Train Đà Nẵng, test Hà Nội | Mức giảm hiệu năng |
| E4 | Ablation | Feature graph/query | Đóng góp của từng nhóm feature |
| E5 | Selective | Xác suất dự đoán | Risk–coverage, coverage |

# CHƯƠNG 3: KẾ HOẠCH THỰC HIỆN VÀ KẾT QUẢ DỰ KIẾN

Chương này trình bày kế hoạch thực hiện trong 4,5 tuần, phân công công việc, sản phẩm dự kiến, rủi ro và tiêu chí đánh giá. Đây là kế hoạch của giai đoạn đề cương; các kết quả thực nghiệm sẽ được cập nhật trong báo cáo cuối kỳ.

## 3.1. Kế hoạch thực hiện

Bảng 3.1 trình bày kế hoạch theo tuần.

| Tuần | Thời gian | Công việc chính | Kết quả |
|---|---|---|---|
| 0 | 29/10–01/11 | Chốt đề tài, tạo repo, tải graph Đà Nẵng, cài đặt 3 thuật toán | Graph + thuật toán chạy đúng |
| 1 | 02/11–08/11 | Sinh 1.000 truy vấn, benchmark, trích xuất đặc trưng | Bộ dữ liệu benchmark |
| 2 | 09/11–15/11 | Huấn luyện mô hình, cross-city, selective prediction | Bảng metric + model |
| 3 | 16/11–22/11 | Web demo, API, cơ sở dữ liệu, bản thảo báo cáo | Demo chạy end-to-end |
| 4 | 23/11–30/11 | Hoàn thiện báo cáo, slide, video, kiểm thử và nộp | Sản phẩm hoàn chỉnh |

Các mốc kiểm soát gồm: cuối tuần 0 phải có ba thuật toán chạy đúng trên 20 truy vấn; cuối tuần 1 phải có benchmark đầy đủ; cuối tuần 2 phải có mô hình và bảng metric; cuối tuần 3 phải có demo chạy được; tuần 4 dành cho hoàn thiện và dự phòng.

## 3.2. Phân công công việc

Bảng 3.2 mô tả phân công dự kiến.

| Công việc | Thành viên 1 | Thành viên 2 |
|---|---|---|
| Thuật toán và benchmark | Chính | Kiểm thử, đối chiếu |
| Dữ liệu OSM và truy vấn | Hỗ trợ | Chính |
| Trích xuất đặc trưng và mô hình | Chính | Đánh giá, viết bảng |
| API và cơ sở dữ liệu | Hỗ trợ | Chính |
| Giao diện web | Hỗ trợ | Chính |
| Báo cáo và slide | Chính phần kỹ thuật | Chính phần trình bày |

Cách phân công đảm bảo mỗi thành viên có phần kỹ thuật rõ ràng để hội đồng đánh giá, đồng thời có phần phối hợp để hoàn thiện sản phẩm.

## 3.3. Sản phẩm dự kiến

Sản phẩm cuối kỳ gồm:

- Mã nguồn đầy đủ trên Git, có README hướng dẫn cài đặt và chạy.
- Bộ dữ liệu benchmark của Đà Nẵng và Hà Nội.
- Mô hình chọn thuật toán và bảng metric.
- API FastAPI và web demo.
- Báo cáo đồ án tối thiểu 20 trang, slide tiếng Anh và video demo.
- Nhật ký thí nghiệm và tài liệu mô tả cách tái lập.

## 3.4. Rủi ro và giảm thiểu

Bảng 3.3 liệt kê các rủi ro chính.

| Rủi ro | Mức | Giảm thiểu |
|---|---|---|
| Cô/thầy không đồng ý đổi đề tài | Trung bình | Hỏi tuần 0; phương án dự phòng |
| Tải OSM lỗi hoặc graph quá lớn | Trung bình | Cache GraphML; subset Hà Nội |
| Runtime noise | Cao | C++ benchmark; warm-up; median |
| Mô hình không thắng baseline | Trung bình | Báo cáo trung thực; fallback |
| Cross-city kém | Trung bình | Phân tích shift; fine-tune |
| Demo lỗi khi bảo vệ | Trung bình | Precompute; video dự phòng |

## 3.5. Tiêu chí đánh giá

Kết quả của đề tài được đánh giá theo ba mức:

- **Đạt:** 3 thuật toán đúng; benchmark 1 thành phố; 1 mô hình; demo + báo cáo.
- **Khá:** thắng baseline ở ít nhất 1 thành phố; có cross-city, selective; demo mượt.
- **Tốt:** thắng rõ; cross-city giữ speedup; risk–coverage đẹp; báo cáo chặt.

# KẾT LUẬN

Đề tài RoutePick đặt mục tiêu xây dựng một nền tảng benchmark và chọn thuật toán tìm đường theo từng truy vấn trên mạng đường Việt Nam. Cách tiếp cận kết hợp ba thuật toán kinh điển với học máy nhẹ, đánh giá chuyển giao giữa hai thành phố và cơ chế selective prediction để giới hạn rủi ro. Sản phẩm dự kiến gồm mã nguồn, bộ dữ liệu benchmark, mô hình, API, web demo và báo cáo.

Đóng góp chính của đề tài nằm ở việc chuyển bài toán algorithm selection từ mức đồ thị sang mức truy vấn, bổ sung đánh giá cross-city và cơ chế từ chối quyết định khi mô hình không chắc chắn. Các đóng góp này có thể được kiểm chứng bằng số liệu và tái lập bằng mã nguồn.

Hạn chế dự kiến của đề tài là dữ liệu OSM tĩnh, chưa có giao thông thời gian thực, chưa xét ALT/Contraction Hierarchies và chưa tối ưu hóa đa mục tiêu. Các hướng phát triển tiếp theo gồm mở rộng sang nhiều thành phố, thêm thuật toán ALT, cập nhật mô hình theo dữ liệu trực tuyến và tích hợp vào một engine định tuyến thực tế.

# TÀI LIỆU THAM KHẢO

[1] J. R. Rice, “The algorithm selection problem,” Advances in Computers, vol. 15, pp. 65–118, 1976.

[2] P. Kerschke, H. H. Hoos, F. Neumann, and H. Trautmann, “Automated algorithm selection: Survey and perspectives,” Evolutionary Computation, vol. 27, no. 1, pp. 3–45, 2019.

[3] L. Xu, F. Hutter, H. H. Hoos, and K. Leyton-Brown, “SATzilla: Portfolio-based algorithm selection for SAT,” Journal of Artificial Intelligence Research, vol. 32, pp. 565–606, 2008.

[4] B. Bischl et al., “ASlib: A benchmark library for algorithm selection,” Artificial Intelligence, vol. 237, pp. 41–58, 2016.

[5] K. Ivana, “xAI-for-SPP: Explainable AI for shortest path problems,” GitHub repository, 2025. [Online]. Available: https://github.com/krminaciv/xAI-for-SPP. [Accessed: Oct. 2026].

[6] G. Boeing, “OSMnx: New methods for acquiring, constructing, analyzing, and visualizing complex street networks,” Computers, Environment and Urban Systems, vol. 65, pp. 126–139, 2017.

[7] OpenStreetMap contributors, “OpenStreetMap data,” 2026. [Online]. Available: https://www.openstreetmap.org. [Accessed: Oct. 2026].

[8] Project OSRM, “OSRM documentation: Routing algorithms,” 2026. [Online]. Available: https://project-osrm.org. [Accessed: Oct. 2026].

[9] GraphHopper, “GraphHopper routing engine documentation,” 2026. [Online]. Available: https://www.graphhopper.com. [Accessed: Oct. 2026].

[10] pgRouting, “pgRouting documentation: Shortest path algorithms,” 2026. [Online]. Available: https://pgrouting.org. [Accessed: Oct. 2026].

[11] F. Pedregosa et al., “Scikit-learn: Machine learning in Python,” Journal of Machine Learning Research, vol. 12, pp. 2825–2830, 2011.

[12] S. Ramírez, “FastAPI documentation,” 2026. [Online]. Available: https://fastapi.tiangolo.com. [Accessed: Oct. 2026].
