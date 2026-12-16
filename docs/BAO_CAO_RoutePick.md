# BÁO CÁO ĐỒ ÁN CHUYÊN NGÀNH 2

## Xây dựng hệ thống chọn thuật toán tìm đường theo từng truy vấn trên mạng đường Việt Nam

Sinh viên thực hiện: Nguyễn Tùng Lâm – 23IT138; Đàm Thanh Phượng – 23IT219
Lớp: 23JIT – Khoa Khoa học Máy tính
Giảng viên hướng dẫn: TS. Đặng Đại Thọ
Trường: Đại học Công nghệ Thông tin và Truyền thông Việt–Hàn (VKU), Đại học Đà Nẵng
Học kỳ: 1, năm học 2026–2027

---

## TÓM TẮT

Báo cáo nghiên cứu việc chọn thuật toán tìm đường theo từng truy vấn trên bốn đồ thị OpenStreetMap
của Việt Nam (24.576 đến 297.114 đỉnh). Nhóm cài đặt Dijkstra, A* và Bidirectional Dijkstra trên
cùng một biểu diễn CSR, đo 3.000 truy vấn huấn luyện và 2.000 truy vấn holdout cho mỗi đồ thị với
11 lần lặp, và huấn luyện một MLP 64–32 trên 38 đặc trưng hình học, cấu trúc và landmark. Kết quả
chính, trong portfolio ba thuật toán cơ bản và với cơ cấu truy vấn 30/40/30 do nhóm thiết kế:
mô hình đạt net speedup 1,089× ở 116.073 đỉnh và 1,066× ở 297.114 đỉnh trên tập holdout độc lập (giảm 8,2% và 6,2% tổng thời gian, cải thiện p95 12,3% và 9,2%), nhưng chỉ hoà ở
hai đồ thị nhỏ: lỗ nhỏ 0,9% ở 24k và hoà ở 51k. Nhóm xác định nguyên nhân: lợi ích phụ thuộc *headroom* của
portfolio và độ đắt của truy vấn, không phải riêng số đỉnh; chi phí quyết định 51 µs là hằng số nên
ăn hết phần lợi ở truy vấn ~1 ms. Một cổng 10 km giữ median gần như không đổi trong khi vẫn giữ
phần lớn lợi ích ở đuôi. Thêm ALT làm headroom sụp từ 19,3% xuống 0,4% — đến mức ngay cả một oracle hoàn hảo trên portfolio
bốn thuật toán cũng lỗ sau khi trừ chi phí quyết định; giá trị của việc chọn bị chặn bởi headroom: khi có một thuật toán thống trị, headroom sụp về
0,41% – nhỏ hơn xa chi phí quyết định, nên lợi ích ròng chắc chắn âm. Mô hình không chuyển giao được giữa các thành phố
(0,82–0,96×).

---

## MỞ ĐẦU

### 1. Lý do chọn đề tài

Tìm đường ngắn nhất là một bài toán nền tảng của khoa học máy tính và là phần lõi của các ứng dụng bản đồ. Khi mạng đường được biểu diễn thành đồ thị có trọng số không âm, nhiều thuật toán cùng cho đáp án đúng cho một cặp điểm đi–đến. Tuy vậy, thời gian chạy của các thuật toán này thay đổi theo từng truy vấn, nên không thuật toán nào nhanh nhất cho mọi truy vấn.

Dijkstra duyệt các đỉnh theo thứ tự khoảng cách tăng dần từ điểm đi. Thuật toán này ổn định và không phải tính thêm đại lượng nào ngoài khoảng cách, nên chi phí khởi tạo thấp. A* dùng một hàm ước lượng khoảng cách còn lại (heuristic) để mở rộng ít đỉnh hơn, nhưng mỗi đỉnh phải tốn thêm công tính heuristic, và lợi thế giảm đi khi đường thực tế quanh co so với đường chim bay. Bidirectional Dijkstra tìm đồng thời từ điểm đi và điểm đến, mỗi phía chỉ mở rộng một vùng có bán kính bằng khoảng một nửa, nên thường nhanh hơn ở cự ly trung bình, nhưng phải duy trì hai hàng đợi ưu tiên.

Các thư viện định tuyến phổ biến như OSRM, GraphHopper hay pgRouting thường dùng một thuật toán hoặc một cấu hình tiền xử lý cố định cho toàn hệ thống [8][9][10]. Cách làm này đơn giản và dễ vận hành, nhưng không tận dụng được việc mỗi truy vấn có thể hợp với một thuật toán khác nhau. Ngược lại, lĩnh vực algorithm selection (chọn thuật toán theo từng bài toán cụ thể) đã chỉ ra rằng một mô hình học máy nhẹ có thể chọn thuật toán tốt hơn một lựa chọn cố định, khi đặc trưng của bài toán được trích xuất đầy đủ [1][2][3].

Đề tài RoutePick đặt câu hỏi này trên dữ liệu mạng đường Việt Nam: một mô hình học máy nhẹ, huấn luyện trên một vùng đô thị hoặc huấn luyện gộp trên nhiều vùng đô thị cắt theo hộp giới hạn kinh vĩ độ (bounding box — bbox), có chọn được thuật toán nhanh nhất cho từng cặp điểm đi–đến hay không, và chính sách chọn đó chuyển giao được tới mức nào sang một vùng đô thị mới chưa từng xuất hiện trong tập huấn luyện. Sản phẩm của đề tài không phải ứng dụng dẫn đường thương mại cho người dùng cuối, mà là một nền tảng thực nghiệm đo thời gian và chọn thuật toán có kiểm soát nhiễu hệ thống, kết hợp khung phân tích hoà vốn và cơ chế cổng chi phí chỉ gọi mô hình ở những truy vấn mà thời gian suy luận có khả năng được bù đắp.

### 2. Mục tiêu

- Cài đặt và kiểm chứng tính đúng đắn của ba thuật toán tìm đường cơ bản (Dijkstra, A*, Bidirectional Dijkstra) cùng hai chế độ thuật toán ALT (A* dùng cận dưới landmark) trên cùng một biểu diễn đồ thị nén dạng mảng (CSR).
- Xây dựng quy trình chuyển dữ liệu OpenStreetMap thành các vùng đô thị cắt theo bbox ở nhiều quy mô, sinh các tập truy vấn phân tầng và ngẫu nhiên đều, đồng thời thiết lập giao thức đo thời gian thực thi có khoá cách ly tiến trình và kiểm định độ trôi phiên đo.
- Thiết kế các biến thể đặc trưng cấp truy vấn không phụ thuộc quy mô kết hợp đặc trưng ngữ cảnh cấp đồ thị, với cận dưới landmark hai chiều hợp lệ trên mạng đường có hướng, nhằm huấn luyện và đánh giá mô hình chọn thuật toán gộp qua nhiều vùng đô thị.
- Đánh giá nghiêm ngặt bằng hai thế hệ tập kiểm tra độc lập được đóng băng cấu hình trước khi sinh dữ liệu (`freeze-v1` và `freeze-v2`), đối chiếu đồng thời theo hai mốc thuật toán cố định tốt nhất trên tập phát triển và trên tập kiểm tra.
- Lượng hoá chi phí quyết định, xây dựng cổng gọi mô hình dựa trên phân tích hoà vốn để so sánh với cổng khoảng cách cố định 10 km, và kiểm tra khả năng dự báo điều kiện hoà vốn chỉ từ một mẫu thử nhỏ (pilot) trước khi triển khai trên vùng mới.
- Đo hiệu năng của thuật toán ALT khi bảng landmark bị lỗi thời dưới trọng số thời gian tăng (ùn tắc giờ cao điểm và sự cố cục bộ) so với landmark tính mới, làm rõ giới hạn của bài toán chọn thuật toán khi tập ứng viên có thuật toán dùng chỉ mục.
- Xây dựng bộ kiểm thử tự động, giao diện lập trình FastAPI, ứng dụng minh hoạ bản đồ ngoại tuyến và hồ sơ tái lập thực nghiệm đầy đủ.

### 3. Đối tượng và phạm vi nghiên cứu

Đối tượng nghiên cứu là bài toán chọn thuật toán tìm đường ngắn nhất một nguồn–một đích theo từng truy vấn trong tập thuật toán cơ bản gồm Dijkstra, A* và Bidirectional Dijkstra, cùng phép mở rộng sang tập năm thuật toán có thêm ALT dùng landmark lỗi thời và landmark tính mới. Phạm vi dữ liệu khảo sát chín vùng đô thị cắt theo bbox từ tệp OpenStreetMap Việt Nam (`vietnam-latest.osm.pbf`), có số đỉnh sau khi lọc thành phần liên thông mạnh lớn nhất trải từ 17.204 đến 297.114 đỉnh (`can_tho`, `nha_trang`, `da_nang`, `hue`, `hai_phong`, `ha_noi`, `ho_chi_minh`, `ha_noi_big`, `vn_north`). Theo quy tắc sàng lọc quy mô đăng ký trước (ngưỡng tối thiểu 25.000 đỉnh đối với vùng bổ sung mới sau tối đa một lần mở rộng bbox thêm 0,05 độ mỗi phía), hai vùng dưới ngưỡng là Cần Thơ (17.204 đỉnh) và Nha Trang (18.505 đỉnh) được loại khỏi tập huấn luyện và chấm điểm, để lại bảy vùng hoạt động chính thức từ 24.576 đến 297.114 đỉnh.

Về giao thức đánh giá và chế độ trọng số, nghiên cứu sử dụng hai thế hệ tập kiểm tra độc lập đóng băng trước khi sinh dữ liệu: tập holdout thế hệ một (`hold1`, phân tầng trên bốn vùng cũ) làm mốc kết quả đóng băng gốc, và tập holdout thế hệ hai gồm cả phân phối phân tầng (`hold2`) lẫn phân phối ngẫu nhiên đều tự nhiên (`hold2u`) trên bảy vùng hoạt động làm bằng chứng xác nhận mở rộng. Trong toàn bộ bài toán chính, trọng số cạnh là chiều dài đoạn đường tính bằng mét; hai chế độ trọng số thời gian đi ước lượng bằng giây (giờ cao điểm toàn cục `tpeak` và sự cố cục bộ `tinc`, bên cạnh khảo sát sơ bộ ở Phụ lục C) chỉ được dùng trong thí nghiệm chuyên biệt về ALT trên ba vùng đô thị (`da_nang`, `ha_noi`, `ha_noi_big`). Các thuật toán tiền xử lý phân cấp nặng như Contraction Hierarchies (CH), Multi-Level Dijkstra (MLD), Customizable Route Planning (CRP) và việc so sánh tốc độ tuyệt đối với các hệ thống định tuyến thương mại nằm ngoài phạm vi đề tài.

### 4. Đóng góp

Đề tài đóng góp sáu kết quả về phương pháp thực nghiệm, mô hình hoá và hệ thống kiểm chứng trên dữ liệu mạng đường Việt Nam.

Thứ nhất, đề tài thiết lập một quy trình đo benchmark C++17 có kiểm soát nhiễu hệ thống trên chín vùng đô thị cắt theo bbox từ OpenStreetMap Việt Nam. Giao thức đo kết hợp cơ chế khoá cách ly tiến trình nền, ép chế độ nguồn điện hiệu năng cao, phép đo kiểm chứng đầu–cuối cửa sổ (canary) để loại bỏ các phiên bị trôi nhiệt, chẩn đoán lệch phiên đo giữa các đợt thu thập dữ liệu, cùng kỷ luật đóng băng cấu hình hai lần độc lập (`freeze-v1` và `freeze-v2`) trước khi sinh các tập kiểm tra cuối.

Thứ hai, đề tài xây dựng hệ thống đặc trưng không phụ thuộc quy mô kết hợp ngữ cảnh cấp đồ thị cho bài toán chọn thuật toán tìm đường trên mạng có hướng. Các cận dưới từ 16 landmark hai chiều được chuẩn hoá theo khoảng cách đường chim bay và đường kính hộp giới hạn, ghép với các bất biến vĩ mô của mạng đường để huấn luyện bộ chọn gộp trên nhiều vùng đô thị và đánh giá khả năng chuyển giao bằng giao thức bỏ-một-đồ-thị (LOGO) ở cả chế độ không mẫu đích lẫn chế độ hiệu chỉnh ít mẫu đích.

Thứ ba, đề tài đề xuất khung phân tích hoà vốn liên kết trực tiếp tốc độ tăng ròng (net speedup) với ba đại lượng vật lý gồm biên lợi ích tối đa của tập thuật toán (headroom), tỉ lệ khai thác của mô hình và tỉ lệ chi phí quyết định trên thời gian chạy trung bình. Từ phân tích hoà vốn này, nhóm xây dựng và kiểm định hai phương pháp dự báo điều kiện hoà vốn trực tiếp từ một mẫu thử nhỏ (pilot) — gồm một bộ dự báo hồi quy không cần mô hình chọn và một bộ dự báo dùng mô hình gộp không mẫu đích — đối chiếu với các mốc dự báo ngây thơ.

Thứ tư, đề tài thiết kế và đối chiếu có hệ thống các cơ chế cổng chi phí đặt trước bộ chọn học máy nhằm bảo vệ độ trễ trung vị của các truy vấn ngắn. Bên cạnh cổng ngưỡng khoảng cách cố định 10 km của phiên bản đóng băng đầu tiên, nhóm dẫn xuất cổng hồi quy tuyến tính thuần NumPy ước lượng trực tiếp thời gian chạy của thuật toán mặc định so với ngưỡng hoà vốn lý thuyết ở chi phí vài micro-giây mỗi truy vấn, lựa chọn cấu hình theo quy tắc chấp nhận đăng ký trước trên tập phát triển.

Thứ năm, đề tài thực hiện thí nghiệm định lượng về thuật toán ALT dưới trọng số thời gian biến động (giờ cao điểm và sự cố cục bộ) trên mạng đường có hướng. Thí nghiệm so sánh trực tiếp ALT dùng bảng landmark thông thoáng đã lỗi thời với ALT tính lại landmark mới và ba thuật toán không chỉ mục, qua đó kiểm chứng giới hạn của việc chọn thuật toán bằng học máy khi trong tập ứng viên xuất hiện một thuật toán khai thác trực tiếp cận dưới landmark.

Thứ sáu, đề tài hoàn thiện nền tảng phần mềm tái lập đầu–cuối gồm binary C++17, thư viện huấn luyện và xuất mô hình ONNX bằng Python, bộ kiểm thử tự động kiểm tra tính hợp lệ của cận dưới cùng tính bất biến của hằng số đóng băng, giao diện FastAPI và ứng dụng bản đồ ngoại tuyến minh hoạ trực quan hai nhánh quyết định qua cổng chi phí.

### 5. Bố cục báo cáo

Báo cáo được tổ chức thành bốn chương và ba phụ lục. Chương 1 trình bày cơ sở lý thuyết của bài toán tìm đường ngắn nhất, khung chọn thuật toán theo truy vấn và đa miền đồ thị, tính hợp lệ của cận dưới ALT khi trọng số cạnh tăng, cùng nguyên lý cổng gọi mô hình theo chi phí. Chương 2 mô tả kiến trúc hệ thống có lớp kiểm soát đo lường, dữ liệu chín vùng đô thị cắt theo bbox và bốn loại tập truy vấn, thiết kế các biến thể đặc trưng không phụ thuộc quy mô, giao thức huấn luyện gộp LOGO, quy tắc hai baseline bảo thủ, cơ chế cổng chi phí, phương pháp dự báo hoà vốn từ mẫu thử và bộ kiểm thử tự động. Chương 3 trình bày kết quả kiểm chứng chất lượng đo và lệch phiên, kết quả đóng băng v1 cùng kết quả xác nhận v2 trên các tập kiểm tra độc lập, phân tích độ nhạy cơ cấu truy vấn, dự báo hoà vốn, chuyển giao đa vùng và thí nghiệm ALT lỗi thời. Chương 4 tổng hợp các quy luật thực nghiệm, thảo luận những hạn chế về dữ liệu cũng như phạm vi thuật toán, và đề xuất hướng phát triển tiếp theo.

---

## CHƯƠNG 1. TỔNG QUAN VÀ CƠ SỞ LÝ THUYẾT

### 1.1. Bài toán tìm đường ngắn nhất


Cho đồ thị có hướng $G = (V, E)$ với hàm trọng số không âm $w(e) \ge 0$ cho mọi cạnh $e \in E$. Với hai đỉnh $s, t \in V$, bài toán tìm đường ngắn nhất yêu cầu tìm đường đi hữu hạn $P = (s = v_0, v_1, \dots, v_k = t)$ sao cho tổng trọng số $\sum_{i=0}^{k-1} w(v_i, v_{i+1})$ đạt giá trị nhỏ nhất.

Trong mạng đường, đỉnh biểu diễn giao lộ hoặc điểm trên đường, cạnh biểu diễn đoạn đường, trọng số là chiều dài (mét) hoặc thời gian đi. Đề tài xét truy vấn một nguồn – một đích, là đơn vị đo thời gian phản hồi của dịch vụ chỉ đường.

### 1.2. Các thuật toán trong phạm vi


Dijkstra. Duy trì tập đỉnh đã chốt và hàng đợi ưu tiên theo khoảng cách tạm thời; mỗi bước lấy đỉnh có khoảng cách nhỏ nhất, chốt nó và nới lỏng các cạnh ra. Với heap nhị phân, độ phức tạp là $O((|V| + |E|)\log|V|)$. Dijkstra đúng với trọng số không âm, không phụ thuộc heuristic, nhưng mở rộng theo hình tròn nên có thể duyệt nhiều đỉnh không cần thiết.

A*. Là mở rộng của Dijkstra có thêm hàm ước lượng (heuristic) $h(v)$ xấp xỉ khoảng cách còn lại từ $v$ đến $t$, sắp xếp hàng đợi ưu tiên theo khóa $f(v) = g(v) + h(v)$ [15]. Nếu $h$ thỏa tính chất không vượt quá khoảng cách thật (admissible) và nhất quán theo từng cạnh (consistent, tức $h(u) \le w(u, v) + h(v)$), A* đảm bảo tìm được lời giải tối ưu mà không cần mở lại đỉnh đã chốt. Trong mạng đường với trọng số chiều dài, heuristic tự nhiên là khoảng cách đường chim bay; cận dưới càng sát khoảng cách thật thì số đỉnh mở rộng càng giảm, nhưng chi phí lượng giác ở mỗi bước nới lỏng cạnh và hệ số đường vòng lớn trên mạng thực tế có thể làm suy giảm lợi thế này.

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
- Per-query selection: mỗi instance là một truy vấn trên cùng một đồ thị. Đặc trưng không chỉ đến từ đồ thị mà còn từ cặp nguồn–đích, nên mô hình có thể học được rằng trên cùng một vùng đô thị, truy vấn ngắn và truy vấn dài cần thuật toán khác nhau.

Đề tài đi theo họ thứ hai. Với mỗi truy vấn $x = (G, s, t)$, gọi $T(a, x)$ là thời gian chạy thực tế của thuật toán $a \in A$. Nhãn huấn luyện tối ưu là $a^* = \arg\min_{a \in A} T(a, x)$, và mục tiêu của bộ chọn là dự đoán thuật toán tiệm cận hiệu năng của $a^*$ chỉ từ các đặc trưng trích xuất trước khi chạy thuật toán tìm đường.

Algorithm selection có nền tảng từ mô hình trừu tượng của Rice [1] và được hệ thống hóa toàn diện trong khảo sát của Kerschke và cộng sự [2]. Các hệ thống chuẩn như SATzilla [4] và thư viện benchmark ASlib [5] đều nhấn mạnh nguyên tắc đánh giá bộ chọn bằng tổng chi phí hoặc thời gian thực thi thực tế thay vì độ chính xác phân loại thuần túy, bởi sai lầm giữa hai thuật toán có thời gian chạy xấp xỉ nhau hầu như không gây thiệt hại trong khi chọn nhầm vào thuật toán suy biến ở đuôi phân phối có thể làm tăng độ trễ gấp nhiều lần.

Khi mở rộng bài toán chọn thuật toán theo truy vấn sang huấn luyện gộp và chuyển giao qua nhiều miền đồ thị đường bộ khác nhau (cross-domain / cross-graph selection), thách thức cốt lõi nằm ở sự dịch chuyển phân phối đặc trưng và phân phối nhãn giữa các vùng đô thị [2][5][11] [CẦN TRÍCH DẪN]. Các đặc trưng mang đơn vị vật lý tuyệt đối (như khoảng cách đường chim bay hay cận dưới landmark tính bằng mét) gắn chặt ranh giới phân lớp với kích thước không gian của vùng huấn luyện: cùng một truy vấn dài 12 km là truy vấn xuyên biên ở vùng đô thị 25.000 đỉnh nhưng chỉ là truy vấn tầm trung ở vùng liên tỉnh 300.000 đỉnh. Ngược lại, nếu loại bỏ hoàn toàn quy mô để chỉ giữ các tỉ số hình học vô hướng, bộ chọn lại mất thông tin về số chặng đường tuyệt đối và độ đắt thời gian của truy vấn, vốn là đại lượng quyết định xem lợi thế mở rộng ít đỉnh của A* có bù được chi phí tính heuristic và chi phí suy luận mô hình hay không, đồng thời thuật toán mặc định tốt nhất của mỗi vùng cũng thay đổi theo cấu trúc tô-pô như tỉ lệ đường một chiều hay độ dài đoạn đường trung bình.

### 1.4. Học máy cho bài toán tìm đường
Hướng dùng học máy cho bài toán tìm đường được chia làm hai nhánh: chọn thuật toán trong một portfolio, hoặc thay đổi bên trong thuật toán. Đề tài đi theo nhánh thứ nhất.

- xAI-for-SPP (2025) benchmark chín thuật toán tìm đường trên đồ thị ngẫu nhiên, hình học và thực tế, sau đó dùng SHAP và học máy để chọn thuật toán cho cả đồ thị dựa trên đặc trưng của đồ thị [11].
- Dùng ML để tăng tốc Dijkstra: một số nghiên cứu dự đoán khoảng cách hoặc cắt tỉa cạnh bằng mô hình học, tức thay đổi bên trong thuật toán thay vì chọn trong portfolio.
- MAPFAST dùng học máy chọn thuật toán cho Multi-Agent Path Finding – cùng tinh thần nhưng khác bài toán và khác đặc trưng.

### 1.5. Engine định tuyến trong công nghiệp


OSRM dùng Contraction Hierarchies (CH) hoặc Multi-Level Dijkstra (MLD); GraphHopper hỗ trợ CH và ALT (A* with Landmarks); pgRouting cung cấp Dijkstra, A* và Bidirectional Dijkstra dưới dạng các hàm truy vấn cơ sở dữ liệu không gian [8][9][10][12]. Các hệ thống này thường cố định một chiến lược định tuyến cho từng chế độ vận hành thay vì dùng mô hình học máy chọn thuật toán theo từng truy vấn, và chưa công bố bộ số liệu đối chiếu theo từng truy vấn trên các vùng đô thị Việt Nam.

Trong nhóm thuật toán có tiền xử lý nhẹ, ALT chọn trước một tập đỉnh mốc (landmark), tính sẵn khoảng cách ngắn nhất hai chiều giữa mọi đỉnh với từng mốc trên trọng số cơ sở $w$, rồi dùng bất đẳng thức tam giác để sinh cận dưới cho A* [8]. Một tính chất quan trọng khi vận hành dưới giao thông động là bảng landmark tính trên trạng thái đường thông thoáng $w$ vẫn giữ nguyên tính hợp lệ và tính nhất quán khi mạng đường chuyển sang trạng thái ùn tắc hoặc sự cố cục bộ có trọng số mới $w'$ chỉ tăng trên mọi cạnh ($w'(u, v) \ge w(u, v) \ge 0$). Thật vậy, với cận dưới $h_{stale}(u) = \max_k \max\big(0,\ d_w(L_k, t) - d_w(L_k, u),\ d_w(u, L_k) - d_w(t, L_k)\big)$, bất đẳng thức tam giác trên $w$ bảo đảm hiệu giá trị giữa hai đầu mỗi cạnh $(u, v) \in E$ luôn bị chặn bởi $w(u, v)$, cho chứng minh một dòng:

$$h_{stale}(u) - h_{stale}(v) \le w(u, v) \le w'(u, v)$$

Kết hợp với $h_{stale}(t) = 0$, việc cộng dồn bất đẳng thức trên dọc theo đường đi ngắn nhất dưới $w'$ suy ra $h_{stale}(s) \le d_{w'}(s, t)$, nghĩa là ALT dùng landmark lỗi thời vẫn đảm bảo tìm đúng đường đi tối ưu mà không cần tính lại bảng mốc ngay lập tức, dù độ chặt của cận dưới sẽ suy giảm theo mức độ ùn tắc.

### 1.6. Truy vấn nhóm và điểm hẹn


Bài toán tìm điểm hẹn cho nhiều người là một dạng group nearest neighbor (GNN), được nghiên cứu từ đầu những năm 2000 [13]: cho một tập điểm truy vấn (vị trí của từng người) và một tập ứng viên (địa điểm), tìm ứng viên tối thiểu hóa tổng hoặc cực đại khoảng cách. Biến thể "công bằng" tối thiểu hóa thời gian của người thiệt nhất. Với $k$ người và $m$ ứng viên, một lần gợi ý cần $k \times m$ truy vấn tìm đường – đây là workload mà chọn thuật toán theo từng truy vấn có thể có lợi, và là hướng mở rộng của demo.

### 1.7. Chi phí quyết định và cổng gọi mô hình


Mô hình có thể sai. Trong định tuyến, một lựa chọn sai không làm kết quả sai (cả ba thuật toán đều đúng) nhưng làm truy vấn chậm hơn. Có hai cách giới hạn rủi ro này.

Cách thứ nhất là từ chối theo độ tin cậy (selective prediction) [6][7]: nếu xác suất cao nhất mà mô hình gán cho một thuật toán nhỏ hơn ngưỡng τ thì không dùng lựa chọn đó mà quay về thuật toán fallback. Đánh đổi được mô tả bằng đường cong risk–coverage: tăng $\tau$ thì coverage giảm nhưng rủi ro trên phần đã quyết định cũng giảm. Cách này phù hợp khi mô hình có xác suất hiệu chuẩn tốt; với mô hình "mềm" như Random Forest trên dữ liệu này, đường cong gãy sớm nên nhóm chỉ giữ nó ở phụ lục.

Cách thứ hai — được áp dụng làm cơ chế chính của đề tài — là cổng gọi mô hình theo chi phí truy vấn: chỉ kích hoạt bộ chọn học máy khi truy vấn được ước lượng là đủ đắt để bù đắp thời gian trích đặc trưng và suy luận. Ở dạng đơn giản nhất (cổng cố định `G1`, đóng băng ở phiên bản v1), hệ thống dùng ngưỡng khoảng cách đường chim bay 10 km làm đại diện không tốn chi phí tính toán cho độ đắt của truy vấn, trực tiếp giữ nguyên độ trễ của các truy vấn ngắn và trung bình. Ở dạng tổng quát hơn được dẫn xuất từ phân tích hoà vốn trong phiên bản v2, cổng chi phí sử dụng một mô hình hồi quy tuyến tính gọn nhẹ tính trực tiếp bằng phép nhân vô hướng để dự đoán logarit thời gian chạy của thuật toán mặc định và chỉ mở cổng khi thời gian dự đoán vượt ngưỡng hoà vốn suy ra từ chi phí quyết định chia cho biên lợi ích kỳ vọng (`G2`, được chọn làm cổng đóng băng v2 sau khi vượt qua quy tắc kiểm định đăng ký trước trên tập phát triển), bên cạnh biến thể đối chứng hồi quy trực tiếp mức thời gian tiết kiệm của từng truy vấn so với chi phí suy luận (`G3`, đã được so sánh thực nghiệm nhưng không đạt tiêu chí thay thế).

### 1.8. Khoảng trống

Trong danh mục 28 đề tài đăng ký cùng đợt tham khảo tại cộng đồng AWAD-FIT-HCMUS, chưa có đề tài nào khảo sát bài toán chọn thuật toán theo truy vấn hoặc thiết lập giao thức đo hiệu năng định tuyến trên mạng đường thực tế. Trong tài liệu học thuật đã công bố, chọn thuật toán theo bài toán (per-instance) [2][4][5] và chọn thuật toán cho toàn đồ thị tìm đường [11] đã được nghiên cứu rộng rãi; tuy nhiên tổ hợp gồm chọn thuật toán theo từng truy vấn trên nhiều vùng đô thị Việt Nam cắt theo bbox, huấn luyện gộp với đặc trưng không phụ thuộc quy mô, phân tích và dự báo hoà vốn từ mẫu thử kết hợp cổng chi phí tuyến tính, cùng đánh giá ALT dưới landmark lỗi thời vẫn là khoảng trống thực nghiệm theo phạm vi khảo sát tài liệu của nhóm. Báo cáo giới hạn kết luận trong phạm vi các công trình đã khảo sát và không tuyên bố tính duy nhất tuyệt đối ngoài phạm vi đó.

---

## CHƯƠNG 2. PHƯƠNG PHÁP

### 2.1. Phát biểu bài toán

Cho đồ thị mạng đường có hướng $G = (V, E)$ và tập thuật toán cơ bản $A = \{$Dijkstra, A*, Bidirectional$\}$ (hoặc tập mở rộng năm thuật toán khi khảo sát thêm hai biến thể ALT ở thí nghiệm trọng số động). Với mỗi truy vấn tìm đường một nguồn–một đích $x = (s, t)$:

1. Trích vector đặc trưng $\phi(x)$ thuộc không gian thực $d$ chiều chỉ từ các phép tra cứu thời gian hằng số hoặc tuyến tính theo số mốc (hình học tọa độ, cấu trúc bậc cục bộ, cận dưới từ 16 landmark hai chiều và các bất biến cấp đồ thị đã tính sẵn).
2. Đánh giá điều kiện mở cổng chi phí trên truy vấn $x$ (cổng khoảng cách cố định 10 km `G1` ở phiên bản đóng băng v1, hoặc cổng hồi quy tuyến tính dự đoán thời gian chạy mặc định `G2` ở phiên bản đóng băng v2).
3. Nếu cổng đóng: bỏ qua mô hình phân loại và gọi thẳng thuật toán cố định mặc định của vùng đô thị đó. Nếu cổng mở: đưa $\phi(x)$ qua mô hình phân loại đã xuất sang ONNX để nhận phân phối xác suất $p(a \mid \phi(x))$ và chọn $\hat a = \arg\max_{a \in A} p(a \mid \phi(x))$.
4. Thực thi thuật toán được chọn trên đồ thị CSR, trả về đường đi ngắn nhất kèm thời gian thực thi và chi phí quyết định đã chi trả.

Mục tiêu tối ưu của toàn hệ thống là cực tiểu hóa tổng thời gian thực thi cộng chi phí quyết định trên luồng truy vấn, không phải cực đại hóa độ chính xác phân loại đơn thuần. Lý do là việc chọn nhầm giữa hai thuật toán có tốc độ tương đương hầu như không làm tăng độ trễ, trong khi chọn nhầm sang thuật toán suy biến trên một truy vấn đường dài có thể làm thời gian phản hồi tăng gấp đôi.

### 2.2. Kiến trúc hệ thống

Hệ thống được thiết kế thành năm tầng tách biệt giữa xử lý dữ liệu tĩnh, kiểm soát môi trường đo, thực thi thuật toán C++17, huấn luyện–đóng băng mô hình và phục vụ trực tuyến:

```text
Tầng 1 (Dữ liệu đồ thị): [OSM .osm.pbf] → [pyrosm cắt bbox + lọc SCC] → [CSV đỉnh/cạnh, landmark k=16, graphfeat.json] → [SQLite]
Tầng 2 (Kiểm soát đo): [Khoá đo lock.ps1 (.bench_lock / .heavy_lock) + nguồn AC / High Performance] → [Canary đầu–cuối cửa sổ (bench_canary.py) + nhật ký _manifest.jsonl]
Tầng 3 (Đo thời gian): [Binary C++17 CSR: Dijkstra / A* / Bidir / ALT stale & fresh] → [runs.csv + kiểm tra chéo verify 0 sai lệch]
Tầng 4 (Đặc trưng & ML): [CityContext + biến đổi không phụ thuộc quy mô V0..V2] → [Huấn luyện trong vùng & gộp LOGO, cổng G1/G2, dự báo hoà vốn P1/P2] → [Đóng băng ONNX + freeze_v2.json]
Tầng 5 (Phục vụ & Demo): [FastAPI đọc cấu hình đóng băng] → [Web MapLibre ngoại tuyến] → [Chạy thật binary C++17, hiển thị hai nhánh qua cổng chi phí]
```

So với kiến trúc ban đầu, phiên bản hoàn thiện bổ sung hai lớp bảo vệ ở Tầng 2 gồm cơ chế khoá đo liên tiến trình (`scripts/lock.ps1`) và phép đo kiểm chứng canary đầu–cuối mỗi cửa sổ (`scripts/bench_canary.py` phối hợp với `scripts/run_bench_batch.ps1`). Hai lớp này ngăn các tác vụ nặng chạy song song làm biến dạng thời gian chạy ở thang mili-giây và tự động đánh dấu vô hiệu những phiên đo bị hạ xung nhịp do nhiệt. Tầng giao diện lập trình FastAPI gọi lại trực tiếp binary C++17 và hàm trích đặc trưng dùng trong huấn luyện, bảo đảm sự đồng nhất giữa môi trường thực nghiệm và môi trường minh họa.

### 2.3. Dữ liệu

Nguồn dữ liệu và tiền xử lý. Toàn bộ mạng đường được trích xuất từ tệp OpenStreetMap Việt Nam định dạng `.osm.pbf` tải từ Geofabrik theo giấy phép ODbL [14]. Do các dịch vụ truy vấn trực tuyến Overpass và Nominatim bị giới hạn trong môi trường thực nghiệm, nhóm sử dụng thư viện `pyrosm` đọc trực tiếp tệp PBF cục bộ và cắt theo hộp giới hạn kinh vĩ độ (`lon_min, lat_min, lon_max, lat_max`) thay cho hàm truy vấn theo ranh giới hành chính của OSMnx. Vì vậy, mỗi đồ thị trong báo cáo được gọi chính xác là một vùng đô thị cắt theo bbox, không đồng nhất với toàn bộ địa giới hành chính của tỉnh hay thành phố cùng tên.

Quy trình dựng mỗi vùng đô thị thực hiện ba bước tất định trong `pipeline/build_graph.py`. Bước một lọc mạng đường dành cho xe cơ giới (`network_type="driving"`), áp dụng quy tắc chiều đi `oneway` của OpenStreetMap, gộp các chuỗi đỉnh trung gian bậc hai thành một cung duy nhất và chỉ giữ cạnh có trọng số nhỏ nhất nếu xuất hiện cạnh song song. Bước hai trích xuất thành phần liên thông mạnh (SCC) lớn nhất để bảo đảm mọi cặp nguồn–đích đều tồn tại đường đi có hướng; với các vùng vượt quá 150.000 đỉnh, phép tìm SCC chuyển từ NetworkX sang `scipy.sparse.csgraph` cài đặt bằng C để giữ thời gian dựng dưới một phút. Bước ba đánh lại chỉ số đỉnh liên tục từ $0$ đến $n - 1$ và xuất các tệp `nodes.csv`, `edges.csv`, `graph.json` cùng bảng khoảng cách hai chiều tới 16 landmark chọn bằng thuật toán lấy mẫu điểm xa nhất (farthest-point sampling).

Trọng số cạnh và tính hợp lệ của heuristic. Trong toàn bộ bài toán chính, trọng số mỗi cạnh có hướng là thuộc tính chiều dài thực `length` (mét) do `pyrosm` trả về và đã được cộng dồn dọc theo chuỗi đoạn đường gộp bậc hai, không phải khoảng cách đường chim bay (haversine) tính lại giữa hai đỉnh đầu mút. Vì `pyrosm` tích lũy chiều dài trên mặt ellipsoid WGS84 trong khi hàm heuristic của A* trong binary C++17 tính khoảng cách đường tròn lớn trên mặt cầu bán kính $R = 6.371$ km, nhóm kiểm tra tỉ số $r$ giữa `length` và khoảng cách haversine trên toàn bộ tập cạnh: giá trị nhỏ nhất đo được nằm trong khoảng $r_{\min} = 0,9994$–$0,9997$, tức chiều dài cạnh nhỏ hơn công thức mặt cầu tối đa 0,06%. Độ chênh dưới 0,06% này không gây sai lệch đường đi ngắn nhất thực tế, được xác nhận độc lập bằng lệnh `verify` đối chiếu khoảng cách của A*, Bidirectional và ALT với Dijkstra cho kết quả 0 sai lệch trên mọi tập truy vấn đã sinh.

Chín vùng đô thị khảo sát và quy tắc sàng lọc. Để mở rộng phạm vi từ bốn vùng ban đầu của phiên bản v1 (`da_nang`, `ha_noi`, `ha_noi_big`, `vn_north`), phiên bản v2 khảo sát thêm năm vùng mới trải dọc ba miền (`hue`, `hai_phong`, `ho_chi_minh`, `can_tho`, `nha_trang`) dưới quy tắc sàng lọc đăng ký trước: một vùng bổ sung mới phải đạt tối thiểu 25.000 đỉnh sau lọc SCC; nếu thiếu, hộp giới hạn chỉ được phép mở rộng tối đa một lần thêm 0,05 độ mỗi phía. Áp dụng quy tắc này, vùng Huế tăng từ 21.871 lên 26.075 đỉnh sau một lần mở rộng và đạt chuẩn cùng Hải Phòng (30.513 đỉnh) và vùng lõi TP. Hồ Chí Minh (82.451 đỉnh); ngược lại, Cần Thơ (12.713 lên 17.204 đỉnh) và Nha Trang (14.343 lên 18.505 đỉnh) vẫn dưới ngưỡng 25.000 đỉnh sau một lần mở rộng nên được đánh dấu loại khỏi danh sách huấn luyện–đánh giá (`excluded = True` trong `ml/graphs.py`). Như vậy, chín vùng được dựng và kiểm chứng dữ liệu đầy đủ, trong đó bảy vùng hợp thành danh sách hoạt động `ml.graphs.ALL` (Bảng 2.1). Riêng ba vùng khu vực phía Bắc được thiết kế lồng nhau theo hộp giới hạn Hà Nội ⊂ Hà Nội mở rộng ⊂ Bắc Bộ trên cùng một lõi địa lý (với `vn_north` cắt theo khung `105,40–106,20` độ kinh đông và giữ các cung biên nối tới `106,21` độ), cho phép tách ảnh hưởng của quy mô đồ thị (50.909 → 116.073 → 297.114 đỉnh) khỏi sự khác biệt hình thái vùng miền. Trên cả chín vùng, đồ thị đường lái xe do `pyrosm` trích xuất đã loại sẵn các mảnh rời rạc nên phép kiểm tra liên thông mạnh ghi nhận 100,0% số đỉnh trích xuất nằm trong một SCC duy nhất.

**Bảng 2.1.** Chín vùng đô thị cắt theo bbox từ OpenStreetMap Việt Nam (nguồn: `data/processed/*_graph.json` và `docs/results/new_graphs_summary.md`)

| Vùng đô thị (`slug`) | Nhóm và trạng thái | Hộp giới hạn (kinh độ ; vĩ độ) | Số đỉnh | Cạnh có hướng | Bậc ra TB | SCC giữ lại |
|---|---|---|---:|---:|---:|---|
| Cần Thơ (`can_tho`) | Khảo sát v2 (loại, < 25k đỉnh) | 105,55–106,00 ; 9,85–10,25 | 17.204 | 42.870 | 2,492 | 100,0% (1 SCC) |
| Nha Trang (`nha_trang`) | Khảo sát v2 (loại, < 25k đỉnh) | 109,00–109,40 ; 12,05–12,50 | 18.505 | 44.103 | 2,383 | 100,0% (1 SCC) |
| Đà Nẵng (`da_nang`) | Cũ (`OLD`, đưa vào `ALL`) | 107,90–108,35 ; 15,95–16,15 | 24.576 | 64.210 | 2,613 | 100,0% (1 SCC) |
| Huế (`hue`) | Mới (`NEW`, đưa vào `ALL`) | 107,35–107,80 ; 16,23–16,63 | 26.075 | 65.495 | 2,512 | 100,0% (1 SCC) |
| Hải Phòng (`hai_phong`) | Mới (`NEW`, đưa vào `ALL`) | 106,50–106,85 ; 20,72–20,98 | 30.513 | 70.777 | 2,320 | 100,0% (1 SCC) |
| Hà Nội (`ha_noi`) | Cũ (`OLD`, đưa vào `ALL`) | 105,70–105,95 ; 20,90–21,15 | 50.909 | 124.787 | 2,451 | 100,0% (1 SCC) |
| TP. Hồ Chí Minh (`ho_chi_minh`) | Mới (`NEW`, đưa vào `ALL`) | 106,60–106,90 ; 10,68–10,92 | 82.451 | 189.995 | 2,304 | 100,0% (1 SCC) |
| Hà Nội mở rộng (`ha_noi_big`) | Cũ (`OLD`, đưa vào `ALL`) | 105,62–106,02 ; 20,82–21,22 | 116.073 | 288.443 | 2,485 | 100,0% (1 SCC) |
| Bắc Bộ (`vn_north`) | Cũ (`OLD`, đưa vào `ALL`) | 105,40–106,20 ; 20,50–21,30 | 297.114 | 733.879 | 2,470 | 100,0% (1 SCC) |

Bốn loại tập truy vấn và quy tắc sinh. Kịch bản `pipeline/generate_queries.py` rút ngẫu nhiên một bể ứng viên gồm $40 \times N$ cặp đỉnh phân biệt, loại bỏ mọi cặp có khoảng cách đường chim bay dưới 100 m để tránh truy vấn tầm thường và khử trùng lặp theo cặp không thứ tự $\{\min(s, t), \max(s, t)\}$. Công cụ hỗ trợ hai chế độ lấy mẫu thông qua tham số `--mode`: chế độ phân tầng `stratified` (mặc định, giữ tương thích từng byte với v1) áp hạn ngạch 30% tầng gần (`near`, $< 2$ km), 40% tầng trung bình (`mid`, $2$–$10$ km) và 30% tầng xa (`far`, $> 10$ km), tự động bù từ phần dư ứng viên khi mạng liên tỉnh thưa như `vn_north` thiếu cặp ngắn (làm tỉ lệ tầng xa thực tế trên `dev` của `vn_north` đạt 49,4%); trong khi chế độ ngẫu nhiên đều `uniform` rút không hoàn lại trực tiếp từ bể cặp hợp lệ không áp hạn ngạch tầng, phản ánh phân phối khoảng cách tự nhiên của từng vùng. Bốn loại tập truy vấn tách biệt được sử dụng trong đề tài được tóm tắt ở Bảng 2.2, trong đó `hold2` và `hold2u` chỉ được sinh sau thời điểm gắn thẻ đóng băng `freeze-v2` và được kiểm định bằng `scripts/s09_hold2_tools.py` để bảo đảm 0 cặp không thứ tự trùng với `dev`, `hold1` hay trùng chéo lẫn nhau.

**Bảng 2.2.** Bốn loại tập truy vấn và vai trò trong quy trình thực nghiệm (nguồn: `docs/PIPELINE_FREEZE_V2.md`)

| Ký hiệu tập | Phạm vi vùng | Cỡ mẫu / vùng | Seed | Chế độ sinh (`--mode`) | Thời điểm sinh và vai trò sử dụng |
|---|---|---:|---:|---|---|
| `dev` | 9 vùng đã dựng (7 vùng `ALL` dùng cho ML) | 3.000 | 42 | `stratified` (30/40/30) | Sinh từ đầu; huấn luyện mô hình, chạy LOGO chọn biến thể và cổng, rút mẫu thử dự báo hoà vốn |
| `hold1` | 4 vùng cũ (`OLD`) | 2.000 | 2027 | `stratified` (30/40/30) | Sinh sau `freeze-v1`; giữ kết quả đóng băng v1 và kiểm tra tái hiện lịch sử |
| `hold2` | 7 vùng hoạt động (`ALL`) | 2.000 | 3031 | `stratified` (30/40/30) | Chỉ sinh sau `freeze-v2`; tập kiểm tra cuối chính thức theo cơ cấu phân tầng |
| `hold2u` | 7 vùng hoạt động (`ALL`) | 1.000 | 3032 | `uniform` (tự nhiên) | Chỉ sinh sau `freeze-v2`; tập kiểm tra cuối độc lập với cơ cấu thiết kế 30/40/30 |

### 2.4. Giao thức benchmark

Đo thời gian thực thi ở mức truy vấn đơn lẻ. Trình đo `benchmark/src` được cài đặt bằng C++17 (biên dịch với cờ tối ưu `-O2 -DNDEBUG`, chạy đơn luồng), biểu diễn đồ thị bằng cấu trúc hàng thưa nén (CSR) đồng thời cho cả chiều thuận và chiều nghịch để Bidirectional Dijkstra và phép kiểm tra landmark không chịu chi phí cấp phát động. Đồng hồ đo sử dụng `std::chrono::steady_clock` theo quy trình sáu bước: (1) nạp đồ thị và bảng landmark một lần duy nhất vào bộ nhớ cho toàn bộ tệp truy vấn, tách thời gian nạp khỏi thời gian tìm đường; (2) chạy một lượt khởi động (warm-up) không ghi nhận kết quả cho mỗi thuật toán; (3) đo 11 lần lặp độc lập trên từng truy vấn và lấy giá trị trung vị làm thời gian đại diện nhằm kháng nhiễu đột biến của hệ điều hành; (4) xoay vòng thứ tự gọi các thuật toán qua từng lần lặp để triệt tiêu thiên lệch bộ nhớ đệm (cache); (5) ghi nhận đầy đủ thời gian chạy (`runtime_ms`), số đỉnh mở rộng (`nodes_expanded`) và độ dài đường đi (`path_length_m`); và (6) chạy chế độ `verify` đối chiếu độ dài đường đi của mọi thuật toán với Dijkstra trong dung sai số thực $10^{-6}$. Để bảo toàn tuyệt đối tệp thực thi v1 đã đóng băng (`routepick_bench.exe`), các mở rộng dòng lệnh phục vụ thí nghiệm 5 thuật toán ALT được biên dịch ra tệp riêng `routepick_bench_v2.exe` và đã được kiểm chứng tương đương thời gian thực thi xen kẽ thiết kế đối xứng ABBA với độ lệch ghép cặp dưới 1% (đạt ngưỡng $\le 5\%$ đăng ký trước trong `docs/results/exe_equivalence.md`).

Khoá đo cách ly tiến trình và kiểm soát nguồn điện. Vì một truy vấn tìm đường trên đồ thị 25.000–300.000 đỉnh chỉ kéo dài từ 0,1 đến 10 ms, bất kỳ tác vụ nền nặng CPU hay băng thông bộ nhớ nào chạy đồng thời đều có thể làm đảo nhãn thuật toán nhanh nhất. Để giải quyết vấn đề này, đề tài thiết lập cơ chế khoá phối hợp liên phiên trong `scripts/lock.ps1` kết hợp trình chạy lô `scripts/run_bench_batch.ps1`. Mọi công việc tiêu tốn CPU nhưng không đo giờ (dựng đồ thị, huấn luyện mô hình, biên dịch C++, chạy kiểm tra đúng đắn) bắt buộc giữ khoá chia sẻ `.heavy_lock.<phiên>`, khoá này tự động chờ nếu đang có phiên đo thời gian. Ngược lại, mọi phép đo thời gian phải xin khoá độc quyền `.bench_lock`: trình điều phối xếp hàng tuần tự sau phiên đo trước, đợi toàn bộ khoá `.heavy_lock.*` giải phóng, theo dõi cho tới khi tải CPU toàn hệ thống duy trì dưới ngưỡng rảnh liên tục, kiểm tra máy đang cắm nguồn điện xoay chiều (AC) chứ không chạy pin, và chuyển cấu hình nguồn Windows sang chế độ hiệu năng cao (`SCHEME_MIN`) trong suốt cửa sổ đo trước khi khôi phục trạng thái cũ.

Kiểm định canary đầu–cuối cửa sổ đo. Ngay sau khi khóa độc quyền được thiết lập và ngay trước khi đóng cửa sổ đo, `run_bench_batch.ps1` tự động gọi `scripts/bench_canary.py` trên một tập chuẩn cố định gồm 200 truy vấn rút từ vùng Hà Nội (`seed = 99`, đo 11 lần lặp cho ba thuật toán cơ bản). Phép đo đối chứng này thực hiện hai kiểm tra: nếu trung vị thời gian chạy của bất kỳ thuật toán nào ở cuối cửa sổ lệch quá 10% so với đầu cửa sổ (ngưỡng trôi nội phiên `INTRA_DRIFT_LIMIT = 0,10`, thường xảy ra khi bộ xử lý máy tính xách tay bị hạ xung do tích nhiệt sau nhiều phút chạy liên tục), toàn bộ cửa sổ đo bị gắn cờ không hợp lệ (`valid = false`) trong sổ nhật ký `data/benchmarks/_manifest.jsonl` và bắt buộc phải đo lại sau khi máy nguội; đồng thời nếu số đo lệch quá 15% so với mốc chuẩn lịch sử (`_canary_baseline.json`), hệ thống phát cảnh báo lệch liên phiên. Mỗi dòng nhật ký trong `_manifest.jsonl` lưu kèm mã commit Git, mã băm SHA256 của tệp thực thi, cấu hình nguồn điện và độ trôi canary để phục vụ kiểm toán truy vết.

Phương pháp chẩn đoán lệch phiên đo (session drift). Ở phiên bản v1, tập phát triển `dev` và tập kiểm tra `hold1` được đo ở hai phiên cách nhau nhiều giờ để tránh tinh chỉnh trên cùng phiên chạy. Nhằm kiểm tra xem sự thay đổi trạng thái nhiệt và tải nền giữa hai thời điểm đo có gây dịch chuyển bất đối xứng giữa các thuật toán hay không (chẳng hạn Bidirectional Dijkstra dùng hai hàng đợi và duyệt hai mảng đồ thị nên nhạy với băng thông bộ nhớ đệm L3 hơn A*), nhóm xây dựng giao thức chẩn đoán trong `scripts/session_drift.py` (phương pháp ghi tại `docs/results/session_drift.md`, kết quả định lượng trình bày tại Chương 3). Giao thức này rút cố định 300 truy vấn trên mỗi tập `dev` và `hold1` của vùng nghi vấn cùng các vùng đối chứng, đo lại đồng thời cả hai tập ngay trong cùng một cửa sổ sạch có canary hợp lệ, rồi so sánh tỉ số thời gian chạy ghép cặp từng truy vấn, tỉ lệ lật nhãn thuật toán nhanh nhất và thứ tự tổng thời gian của baseline cố định so với dữ liệu gốc. Dựa trên cơ chế này, giao thức thu thập dữ liệu đánh giá cuối quy định các cửa sổ đo dài phải được chia nhỏ theo từng vùng đô thị kèm thời gian nghỉ hạ nhiệt, đồng thời chèn thêm một tập đối chứng gồm 500 truy vấn `dev` (`query_id` chia hết cho 6) đo xen kẽ ngay trong cửa sổ đo `hold2` (`dev500_in_hold2_window`) để giám sát trực tiếp độ ổn định nhãn giữa tập huấn luyện và tập đánh giá cuối.

### 2.5. Đặc trưng

Nguyên tắc không rò rỉ và tập đặc trưng gốc `V0` (38 chiều). Mọi đặc trưng đầu vào của bộ chọn phải tính được trước khi thực thi thuật toán tìm đường với chi phí nhỏ hơn nhiều so với bản thân phép tìm đường; mọi cột phụ thuộc kết quả chạy như thời gian thực thi, số đỉnh mở rộng hay chiều dài đường đi thật đều bị loại trừ nghiêm ngặt (và được kiểm tra tự động trong bộ kiểm thử). Ở phiên bản đóng băng v1 (`pipeline/features.py`), lớp `CityContext` trích xuất 38 đặc trưng tạo thành biến thể gốc `V0`, chia làm ba nhóm: (i) 6 đặc trưng hình học gồm khoảng cách đường chim bay `euclidean_m`, độ lệch đông–tây và bắc–nam có dấu (`dx_m`, `dy_m`), trị tuyệt đối (`abs_dx`, `abs_dy`) và logarit `log_euclidean` $= \log(1 + euclidean\_m)$; (ii) 10 đặc trưng cấu trúc cục bộ gồm bậc ra tại đỉnh nguồn và đích (`degree_src`, `degree_dst`), giá trị nhỏ nhất, lớn nhất và tỉ số hai bậc (`deg_min`, `deg_max`, `deg_ratio`), bậc trung bình của các đỉnh kề (`nb_deg_src`, `nb_deg_dst`), độ dài cạnh ra trung bình quanh hai đầu (`edge_len_src`, `edge_len_dst`) và ước lượng số chặng `hops_estimate`; cùng (iii) 22 đặc trưng cận dưới từ 16 landmark hai chiều.

Cận dưới landmark hai chiều và tính bất biến hoán vị trên đồ thị có hướng. Với mỗi đỉnh mốc $L_k$ ($k = 1, \dots, 16$) và khoảng cách đường đi ngắn nhất thật $d(s, t)$ trên đồ thị có hướng, bất đẳng thức tam giác theo hai chiều đi qua mốc cho hai cận dưới độc lập:

$$d(L_k, t) \le d(L_k, s) + d(s, t) \;\Rightarrow\; d(s, t) \ge d(L_k, t) - d(L_k, s)$$

$$d(s, L_k) \le d(s, t) + d(t, L_k) \;\Rightarrow\; d(s, t) \ge d(s, L_k) - d(t, L_k)$$

Lấy cực đại không âm trên toàn bộ 16 đỉnh mốc thu được cận dưới hợp lệ trên mạng đường có hướng:

$$h(s, t) = \max\big(0,\ \max_k \max\big(d(L_k, t) - d(L_k, s),\ d(s, L_k) - d(t, L_k)\big)\big)$$

Công thức trị tuyệt đối một chiều $|d(L_k, s) - d(L_k, t)|$ thường gặp trên đồ thị vô hướng không còn đúng khi mạng có đường một chiều và có thể vượt quá $d(s, t)$, làm A*/ALT trả về đường đi không tối ưu; vì vậy hệ thống tiền xử lý tính đủ cả cây đường đi ngắn nhất chiều đi $d(L_k, \cdot)$ lẫn chiều về $d(\cdot, L_k)$ cho cả 16 mốc. Hơn nữa, do thứ tự đánh số mốc `L_1..L_16` ở Đà Nẵng không mang cùng ý nghĩa không gian với `L_1..L_16` ở Hà Nội hay TP. Hồ Chí Minh, 16 giá trị cận dưới của mỗi truy vấn được sắp xếp giảm dần thành `lm_1 >= lm_2 >= ... >= lm_16` trước khi tổng hợp thêm 6 thống kê bất biến hoán vị (`lb_max`, `lb_mean`, `lb_std`, `lb_over_euclid`, `euclid_over_lb`, `lb_hops`).

Đặc trưng không phụ thuộc quy mô (`s_*`), ngữ cảnh cấp đồ thị (`g_*`) và bốn biến thể `V0..V2`. Mặc dù `V0` đạt tính bất biến hoán vị mốc, 26 trong số 38 cột của `V0` vẫn mang đơn vị mét tuyệt đối (`euclidean_m`, `dx_m`, `dy_m`, `abs_dx`, `abs_dy`, `edge_len_src`, `edge_len_dst`, `lm_1..lm_16`, `lb_max`, `lb_mean`, `lb_std`), khiến bộ phân loại học ngưỡng chia cứng theo kích thước vùng nguồn và thất bại khi chuyển giao sang vùng có quy mô khác. Để khắc phục, mô-đun `pipeline/features_v2.py` giữ lại 11 cột cấu trúc và tỉ số vốn đã vô hướng từ v1 (`V1_BASE`: `degree_src`, `degree_dst`, `deg_min`, `deg_max`, `deg_ratio`, `nb_deg_src`, `nb_deg_dst`, `hops_estimate`, `lb_over_euclid`, `euclid_over_lb`, `lb_hops`) và xây dựng thêm 7 đặc trưng chuẩn hoá không phụ thuộc quy mô mang tiền tố `s_*`: tỉ số khoảng cách chim bay trên đường kính đường chéo hộp tọa độ vùng `s_euclid_over_diam`, logarit số chặng ước lượng `s_log_hops` $= \log(1 + hops\_estimate)$, bốn tỉ số độ chặt của bốn mốc mạnh nhất so với khoảng cách chim bay `s_lm1_over_euclid`..`s_lm4_over_euclid`, và tỉ số cận dưới trung bình trên khoảng cách chim bay `s_lbmean_over_euclid` (mọi phép chia có mẫu số bằng 0 hoặc không hữu hạn được gán tất định về `0,0`). Song song đó, mô-đun `pipeline/graph_features.py` trích xuất một lần cho mỗi vùng tệp `<slug>_graphfeat.json` không cần tìm đường trực tuyến, cung cấp 4 đặc trưng ngữ cảnh cấp đồ thị đưa vào mô hình (`g_log_n` là logarit tự nhiên số đỉnh, `g_lbtight` là trung vị `lb_over_euclid` trên 500 cặp đỉnh ngẫu nhiên cách nhau $\ge 100$ m với `seed = 7`, `g_oneway_share` là tỉ lệ cạnh có hướng không có cung ngược lại, và `g_mean_edge_len` là độ dài cạnh trung bình tính bằng mét) cùng 2 đại lượng phụ trợ (`g_diam_m` dùng chuẩn hoá `s_euclid_over_diam` và `g_deg3plus_share`). Bốn tổ hợp biến thể đặc trưng ứng viên được định nghĩa tại Bảng 2.3 để tách bạch vai trò của tính vô hướng, tín hiệu độ dài logarit và ngữ cảnh đồ thị.

**Bảng 2.3.** Bốn biến thể đặc trưng ứng viên trong quy trình chọn mô hình gộp (nguồn: `pipeline/features_v2.py` và `ml/freeze_v2.json`)

| Biến thể | Số chiều | Thành phần cột đặc trưng | Mục đích thiết kế và trạng thái đóng băng |
|---|---:|---|---|
| `V0` | 38 | Toàn bộ 6 cột hình học, 10 cột cấu trúc cục bộ và 22 cột landmark gốc của v1 | Mốc đối chứng v1 (chứa các đại lượng mét tuyệt đối; giữ cho tái hiện `hold1`) |
| `V1` | 18 | 11 cột vô hướng gốc (`V1_BASE`) + 7 cột chuẩn hoá không phụ thuộc quy mô (`s_*`) | Kiểm tra giả thuyết loại bỏ hoàn toàn quy mô không gian tuyệt đối |
| `V1a` | 19 | 18 cột của `V1` + `log_euclidean` | Khôi phục tín hiệu độ đắt đơn điệu theo logarit khoảng cách truy vấn |
| `V2` | 23 | 19 cột của `V1a` + 4 cột ngữ cảnh đồ thị (`g_log_n`, `g_lbtight`, `g_oneway_share`, `g_mean_edge_len`) | Cung cấp ngữ cảnh cấu trúc vĩ mô của vùng; biến thể được chọn trong `ml/freeze_v2.json` |

Việc chọn biến thể triển khai cho v2 chỉ được thực hiện bằng giao thức kiểm chứng chéo bỏ-một-đồ-thị (LOGO) trên tập phát triển `dev` của 7 vùng hoạt động theo quy tắc đăng ký trước (ưu tiên tốc độ tăng ròng trung bình cao nhất, chọn biến thể gọn hơn nếu chênh lệch dưới `0,005`). Theo kết quả quyết định được đóng băng trong `ml/freeze_v2.json`, biến thể `V2` (23 cột) được chọn làm biểu diễn đặc trưng chính thức cho toàn bộ đánh giá cuối và triển khai hệ thống v2 (số liệu so sánh LOGO trên tập `dev` được trình bày ở Chương 3).

### 2.6. Mô hình

Kiến trúc phân loại, trọng số nhạy chi phí và cấu hình đóng băng. Trên tập phát triển, đề tài so sánh bốn họ bộ phân loại gồm hồi quy logistic chuẩn hoá (`StandardScaler` + `LogisticRegression` với `class_weight="balanced"`), rừng ngẫu nhiên (`RandomForestClassifier`), cây tăng cường gradient theo biểu đồ tần suất (`HistGradientBoostingClassifier`, 300 vòng lặp) và mạng nơ-ron truyền thẳng đa tầng `MLPClassifier` có hai tầng ẩn kích thước `64–32` đứng sau bước chuẩn hoá `StandardScaler` (`max_iter = 1500`, `early_stopping = True`, `seed = 42`), bên cạnh phương án đối chứng hồi quy trực tiếp thời gian chạy $\log(1 + T_a)$ cho từng thuật toán ở v1. Ngoài chế độ huấn luyện phân lớp đều, mô-đun `ml/pooled.py` khảo sát thêm cơ chế gán trọng số mẫu nhạy chi phí (cost-sensitive learning): mỗi truy vấn huấn luyện được nhân trọng số bằng độ chênh lệch tương đối giữa thuật toán nhanh thứ nhì và thuật toán nhanh nhất `(t_second - t_best) / t_best`, cắt ngưỡng trong đoạn `[0,02; 2,0]` và chuẩn hoá về kỳ vọng bằng 1 để ưu tiên các truy vấn có mức phạt chọn sai lớn. Đối với đánh giá nội vùng trên tập `dev`, dự đoán được sinh bằng kiểm chứng chéo phân tầng 5-fold ngoài fold; khi đóng băng triển khai, mô hình khớp trên toàn bộ tập `dev` tương ứng và xuất sang định dạng ONNX (`zipmap = False`) chạy đơn luồng trên `onnxruntime`. Áp dụng quy tắc chọn họ mô hình và trọng số chi phí đăng ký trước trên tập `dev`, cấu hình đóng băng `ml/freeze_v2.json` giữ thống nhất kiến trúc MLP `64–32` kèm `StandardScaler` với chế độ không gán trọng số chi phí (`cost_sensitive = false`) cho mọi vùng đô thị nhằm tránh bậc tự do chọn mô hình riêng theo từng tập dữ liệu và bảo đảm đường suy luận ONNX gọn nhẹ.

Huấn luyện gộp nhiều vùng đô thị và giao thức chuyển giao LOGO (`Z0`, `F100`, `F+`). Để khắc phục hạn chế của v1 khi mô hình huấn luyện đơn lẻ trên một vùng nguồn không chuyển giao được sang vùng đích khác quy mô, phiên bản v2 xây dựng giao thức huấn luyện gộp bỏ-một-đồ-thị (Leave-One-Graph-Out — LOGO) trong `ml/pooled.py`. Với mỗi vùng đích $g$ trong 7 vùng hoạt động, bộ huấn luyện nguồn gộp đúng `3.000` truy vấn `dev` từ mỗi vùng trong 6 vùng còn lại (tổng cộng `18.000` truy vấn nguồn, `seed = 42`), huấn luyện bộ chọn trên đặc trưng `V2`, sau đó đánh giá trên vùng đích $g$ mà không sử dụng bất kỳ thông tin nào từ các tập kiểm tra `hold2` hay `hold2u`. Vì một chính sách có cổng chi phí trên vùng đích mới cần biết cả bộ phân loại lẫn thuật toán cố định mặc định (`baseline_hat`) dùng cho các truy vấn dưới cổng, ba chế độ chuyển giao theo lượng dữ liệu đo thử ở vùng đích được thiết kế để đối chiếu trực tiếp với mô hình huấn luyện nội vùng:

1. Chế độ `Z0` (Zero-shot hoàn toàn — 0 truy vấn đo ở vùng đích): không thực hiện bất kỳ phép đo thời gian nào trên vùng đích. Thuật toán mặc định dưới cổng `baseline_hat` được ước lượng bằng cách huấn luyện ba mô hình hồi quy `HistGradientBoostingRegressor` dự đoán $\log(1 + T_a)$ trên `18.000` mẫu gộp của 6 vùng nguồn rồi chọn thuật toán có tổng thời gian dự đoán nhỏ nhất trên bảng đặc trưng của vùng đích; các truy vấn mở cổng do MLP gộp nguồn quyết định.
2. Chế độ `F100` (Headline chuyển giao — mẫu thử 100 truy vấn chỉ chọn mặc định): hoán vị tất định tập `dev` của vùng đích bằng `seed = 5` và chỉ dùng thời gian chạy của `100` truy vấn đầu tiên để tìm thuật toán có tổng thời gian thực tế nhỏ nhất làm `baseline_hat`, trong khi bộ phân loại MLP giữ nguyên trọng số huấn luyện từ 6 vùng nguồn mà không huấn luyện lại.
3. Chế độ `F+(N)` (Hiệu chỉnh gộp bổ sung mẫu đích): sử dụng cùng hoán vị tất định của tập `dev` vùng đích (`seed = 5`), lấy $N \in \{300, 1000, 3000\}$ truy vấn đầu tiên vừa để xác định `baseline_hat` vừa gộp chung vào `18.000` mẫu nguồn để huấn luyện lại MLP (`seed = 42`). Toàn bộ $N$ mẫu bổ sung đều rút từ tập `dev` của vùng đích, giữ nguyên tính độc lập tuyệt đối của các tập kiểm tra cuối `hold2` và `hold2u`.

### 2.7. Baseline và độ đo

Hai mốc baseline cố định và quy tắc headline bảo thủ. Trong bài toán tối ưu tổng thời gian phục vụ của hệ thống định tuyến, mốc so sánh tự nhiên là thuật toán cố định có tổng thời gian chạy nhỏ nhất trên tập truy vấn, không phải thuật toán về nhất ở nhiều truy vấn đơn lẻ nhất (hai tiêu chí này có thể khác nhau khi một thuật toán thắng đa số truy vấn ngắn nhưng chịu đuôi trễ rất nặng ở một số truy vấn dài). Hơn nữa, khi hai thuật toán dẫn đầu có tổng thời gian sát nhau hoặc chịu lệch phiên đo giữa các đợt thu thập dữ liệu, thuật toán có tổng thời gian nhỏ nhất trên tập phát triển `dev` có thể khác với thuật toán có tổng thời gian nhỏ nhất trên tập kiểm tra độc lập. Để loại bỏ hoàn toàn sự mập mờ định nghĩa có thể làm đẹp số liệu, đề tài định nghĩa tường minh và tách biệt hai mốc baseline cố định cho mỗi vùng đô thị:

- `B_dev`: thuật toán cố định $a \in A$ có tổng thời gian thực thi nhỏ nhất trên tập phát triển `dev` của vùng đô thị đó. Đây là thuật toán mặc định khả thi mà hệ thống biết trước và sử dụng ở nhánh đóng cổng khi triển khai thực tế.
- `B_hold`: thuật toán cố định $a \in A$ có tổng thời gian thực thi nhỏ nhất tính trực tiếp trên chính tập kiểm tra đang được chấm điểm (`hold1`, `hold2` hoặc `hold2u`), đại diện cho lựa chọn cố định hậu nghiệm mạnh nhất trên tập đánh giá đó.

Trong khi các bảng kết quả đóng băng v1 (`hold1`) được giữ nguyên làm mốc lịch sử và được bổ sung thêm cột đối chiếu theo `B_hold`, toàn bộ đánh giá xác nhận v2 báo cáo song song tốc độ tăng ròng theo cả hai mốc và áp dụng quy tắc headline bảo thủ đã đăng ký trước trong `ml/freeze_v2.json` — luôn lấy giá trị thấp hơn trong hai số làm kết quả chính thức của mỗi vùng:

$$net_{headline} = \min\big(net(B_{dev}),\ net(B_{hold})\big)$$

Chi phí quyết định thực tế. Thời gian tìm đường của chính sách chọn bắt buộc phải cộng thêm chi phí tính toán mà bộ chọn tiêu tốn trước khi gọi thuật toán tìm đường. Ở cấu hình đóng băng v1 (`hold1`), chi phí quyết định được cố định là $c = 51$ µs cho mỗi lần mở cổng gọi mô hình (gồm 3 µs trích đặc trưng và 48,1 µs suy luận ONNX một dòng trên CPU đơn luồng, lấy trung vị của 7 vòng × 300 lần đo) và chi phí kiểm tra cổng khoảng cách bằng 0. Ở đợt đóng băng v2 (`scripts/measure_overhead_v2.py`, `docs/results/overhead_v2.json`), toàn bộ chi phí được đo lại trong cửa sổ khoá độc quyền khi CPU rảnh trên vùng Hà Nội: độ trễ suy luận ONNX một dòng của biến thể `V2` (23 cột) giảm xuống còn `42,7827` µs, nhưng phép đo v2 tính gộp đầy đủ cả chi phí khởi tạo và sao chép bảng `pandas.DataFrame` của chuỗi `CityContext.features` cộng `add_v2_columns` trên lô 300 truy vấn là `66,0520` µs/truy vấn, đưa tổng chi phí mô hình và đặc trưng lên $c = 108,8347$ µs mỗi lần mở cổng (lệch quá ngưỡng 20% so với 51 µs). Tuân thủ quy tắc đăng ký trước `D8`, toàn bộ đánh giá v2 áp dụng mức phạt bảo thủ $c = 108,8347$ µs cho mỗi truy vấn mở cổng gọi mô hình, cộng thêm chi phí đánh giá cổng tuyến tính `G2` là $c_{gate} = 3,095$ µs tính trên mọi truy vấn (riêng phép kiểm tra tái hiện v1 trên `hold1` vẫn giữ đúng $51$ µs của cấu hình v1).

Hệ thống độ đo chính và phụ. Với tập truy vấn đánh giá và mốc so sánh cố định $T_{base}(x)$ (`B_dev` hoặc `B_hold`), gọi $T_{policy}(x)$ là thời gian chạy thuật toán mà chính sách thực thi tại truy vấn $x$ và $c(x) = c \cdot \mathbb{1}_{gate}(x) + c_{gate}$ là chi phí quyết định tại truy vấn đó (với $\mathbb{1}_{gate}(x) = 1$ nếu mở cổng gọi MLP và bằng $0$ nếu đóng cổng). Các độ đo được định nghĩa thống nhất như sau:

- Tốc độ tăng ròng theo tổng thời gian (net speedup — độ đo chính): $net = \big(\sum_x T_{base}(x)\big) / \big(\sum_x (T_{policy}(x) + c(x))\big)$, kèm khoảng tin cậy 95% ước lượng bằng phương pháp bootstrap ghép cặp 2.000 lần lấy mẫu có hoàn lại theo truy vấn với `seed = 7`.
- Phần trăm thời gian giảm: $100 \times (1 - 1 / net)$, áp dụng cùng quy ước dấu cho tổng thời gian, độ thay đổi trung vị (`median`) và phân vị thứ 95 (`p95`) — giá trị dương biểu thị chính sách nhanh hơn baseline (thời gian giảm), giá trị âm biểu thị chậm hơn — kèm bộ đếm số truy vấn thắng / hoà / thua (`W/T/L`) sau khi đã cộng $c(x)$ và tỉ lệ mở cổng (`coverage`).
- Bộ chọn lý tưởng (oracle) và biên lợi ích tối đa (headroom): đặt $T_{oracle}(x) = \min_{a \in A} T(a, x)$, tốc độ tăng lý tưởng là $oracle = \big(\sum_x T_{base}(x)\big) / \big(\sum_x T_{oracle}(x)\big)$ và biên lợi ích tối đa theo tỉ lệ thời gian có thể tiết kiệm là $h = 1 - \big(\sum_x T_{oracle}(x)\big) / \big(\sum_x T_{base}(x)\big) = 1 - 1 / oracle$.
- Hai đại lượng đo mức khai thác headroom được phân biệt tường minh: tỉ lệ khoảng cách tốc độ tăng tới oracle đã lấp sau khi trừ chi phí là $(net - 1) / (oracle - 1)$, còn hệ số khai thác thời gian trước khi trừ chi phí dùng trong phân tích hoà vốn là $\varphi = \big(\sum_x T_{base}(x) - \sum_x T_{policy}(x)\big) / \big(\sum_x T_{base}(x) - \sum_x T_{oracle}(x)\big)$. Khi đặt tỉ lệ chi phí quyết định tương đối $\rho = \big(\sum_x c(x)\big) / \big(\sum_x T_{base}(x)\big)$, đẳng thức phân tích hoà vốn viết gọn thành $net = 1 / (1 - \varphi \cdot h + \rho)$, từ đó điều kiện cần và đủ để chính sách có lãi ròng ($net > 1$) là $\varphi \cdot h > \rho$.

Đề tài không dùng trung bình cộng của các tỉ số tốc độ từng truy vấn làm độ đo chính vì đại lượng đó gán trọng số ngang nhau cho một truy vấn 0,1 ms và một truy vấn 30 ms, làm sai lệch tổng thông lượng phục vụ thực tế. Giữa các vùng đô thị khác nhau, báo cáo chỉ tổng hợp thống kê mô tả (số vùng đạt $net > 1$ và trung bình cộng), không chạy kiểm định giả thuyết thống kê trên cỡ mẫu 7 vùng.

### 2.8. Cổng quyết định

Chi phí suy luận ONNX và trích đặc trưng xấp xỉ một hằng số trên mỗi lần gọi, trong khi thời gian tìm đường thực tế biến thiên qua ba bậc độ lớn từ dưới 0,2 ms ở truy vấn nội đô ngắn đến hàng chục mili-giây ở truy vấn liên tỉnh. Nếu gọi mô hình cho mọi truy vấn (chế độ không cổng `G0`, giữ làm mốc đối chứng), chi phí quyết định sẽ làm suy giảm đáng kể độ trễ trung vị của đa số truy vấn ngắn vốn không có nhiều chênh lệch tuyệt đối giữa ba thuật toán. Trong khi phương án từ chối dự đoán theo ngưỡng xác suất hậu nghiệm $\tau$ đòi hỏi phải chạy xong toàn bộ mô hình ONNX mới biết có từ chối hay không (nên vẫn phải trả đủ chi phí suy luận $c$ và chỉ được giữ ở mức khảo sát phụ), cổng theo chi phí quyết định ngay trước khi gọi ONNX.

Hai thế hệ cổng theo chi phí được thiết kế và đối chiếu trong `ml/gate.py`:

- Cổng khoảng cách cố định 10 km (`G1` — đóng băng ở v1, giữ làm mốc đối chứng ở v2): nếu khoảng cách đường chim bay giữa nguồn và đích nhỏ hơn 10 km, hệ thống đóng cổng và chạy thẳng thuật toán mặc định của vùng mà không gọi mô hình ($c_{gate} = 0$); nếu từ 10 km trở lên, hệ thống mở cổng gọi MLP. Ngưỡng 10 km trùng với ranh giới tầng truy vấn xa của thiết kế phân tầng, đơn giản và không cần tham số học, nhưng chưa xét tới sự khác biệt về mật độ đỉnh và tốc độ duyệt giữa các vùng đô thị (cùng cự ly 10 km trên vùng liên tỉnh thưa nhanh hơn nhiều so với xuyên tâm đô thị dày đặc).
- Cổng tuyến tính học từ phân tích hoà vốn (`G2` — được chọn và đóng băng ở v2 dưới cấu hình `G2_pooled`): xuất phát từ điều kiện hoà vốn $\varphi \cdot h > c / T_{base}$, một truy vấn đơn lẻ chỉ kỳ vọng bù đắp được chi phí gọi mô hình $c$ khi thời gian chạy của thuật toán mặc định vượt ngưỡng hoà vốn $θ = c / (\hat\varphi \cdot \hat h)$ (quy ước $θ = +\infty$, tức luôn đóng cổng, nếu $\hat\varphi \le 0$ hoặc $\hat h \le 0$). Để tránh gọi thêm một mô hình phức tạp làm triệt tiêu ý nghĩa tiết kiệm của cổng, `G2` sử dụng hồi quy tuyến tính chuẩn hoá Ridge trên đúng 7 đặc trưng rẻ sẵn có trong biến thể `V2` (`log_euclidean`, `lb_over_euclid`, `s_lm1_over_euclid`, `g_log_n`, `g_lbtight`, `g_oneway_share`, `g_mean_edge_len`) nhằm ước lượng $\log T_{base}(x)$ chỉ bằng một phép chuẩn hoá z-score và tích vô hướng thuần NumPy, mở cổng khi và chỉ khi giá trị thời gian dự đoán $\hat T_{base}(x)$ vượt ngưỡng đóng băng $θ = 1,5779$ ms (hiệu chỉnh từ dữ liệu gộp `dev` tại phiên S07). Bên cạnh `G2`, nhóm cũng thử nghiệm cổng tuyến tính `G3` hồi quy trực tiếp lượng thời gian tiết kiệm tuyệt đối $g(x) = T_{base}(x) - T_{oracle}(x)$ để so với ngưỡng $c$.

Theo quy tắc chấp nhận đăng ký trước tại `docs/results/decision_gate.md` (ứng viên cổng học được phải có thời gian tính cổng đơn dòng $\le 5,0$ µs, khoảng tin cậy bootstrap ghép cặp 95% của hiệu tốc độ tăng ròng so với `G1` trên tập `dev` gộp hoàn toàn dương và mức tăng trung bình đạt $\ge +0,005$), phép đo thực nghiệm trong khoá độc quyền xác nhận `G2_pooled` chỉ tốn `3,095` µs/truy vấn và đạt đầy đủ tiêu chí chấp nhận, trong khi `G3` (tốn `2,288` µs/truy vấn) không cải thiện so với `G1`. Do đó, `G2_pooled` được đóng băng làm cổng chính thức của cấu hình v2 trong `ml/freeze_v2.json`, đồng thời cả `G0` và `G1` vẫn được chấm đối chứng trên tập kiểm tra cuối.

---

### 2.9. Triển khai, đóng băng thực nghiệm và kiểm thử tự động

Kiến trúc triển khai và bộ kiểm thử tự động (`tests/`). Bốn thành phần phần mềm của hệ thống gồm binary C++17 (`routepick_bench.exe` cho v1 và `routepick_bench_v2.exe` cho mở rộng ALT), gói xử lý dữ liệu và học máy Python (`pipeline/`, `ml/`, `scripts/`), dịch vụ FastAPI (`api/`) và giao diện bản đồ ngoại tuyến React + MapLibre (`web/`). Để bảo đảm tính bất biến của kết quả v1 đồng thời phục vụ cấu hình mới, kịch bản `scripts/deploy_models_v2.py` đọc trực tiếp tệp đóng băng `ml/freeze_v2.json` và xuất mô hình ONNX kèm tệp cấu hình cổng `deploy.json` vào thư mục tách biệt `ml/models/<slug>_deploy_v2/`, giữ nguyên vẹn thư mục `ml/models/<slug>/` của v1. Thay cho việc chỉ kiểm tra thủ công như ở bản đầu, hệ thống đã được bổ sung bộ kiểm thử đơn vị và tích hợp tự động bằng `pytest` trong thư mục `tests/` gồm 8 tệp kiểm thử tự động: kiểm tra đúng 38 cột v1, tính đơn điệu giảm dần của 16 mốc và không rò rỉ cột thời gian hay nhãn (`test_features.py`); kiểm tra cấu trúc 4 biến thể `V0..V2`, tính bất biến vô hướng của `V1` và cơ chế khử giá trị không hữu hạn khi chia cho 0 (`test_features_v2.py`); đối chiếu trực tiếp tính hợp lệ $0 \le h(s, t) \le d(s, t)$ của cận dưới landmark hai chiều với kết quả Dijkstra CSR (`test_lowerbound.py`); bảo vệ các hằng số đóng băng v1 (`test_frozen_constants.py`); kiểm tra độ khớp nhãn 100% giữa mô hình `scikit-learn` và phiên bản xuất `onnxruntime` (`test_onnx_parity.py`); kiểm chứng công thức `net_gated`, trọng số nhạy chi phí và luồng LOGO `Z0`/`F100`/`F+` (`test_pooled.py`); kiểm thử công thức ngưỡng $θ$, phép dự đoán tuyến tính thuần NumPy và ràng buộc độ trễ $\le 5$ µs của cổng `G2`/`G3` (`test_gate.py`); cùng kiểm tra độ khớp trong dung sai $10^{-6}$ giữa vector đặc trưng `V2` trích trực tuyến tại tầng FastAPI và bảng đặc trưng huấn luyện ngoại tuyến (`test_api_features_v2.py`). Bên cạnh đó, phép `verify` cấp độ C++ kiểm tra khớp khoảng cách đường đi ngắn nhất giữa mọi thuật toán với Dijkstra trên toàn bộ các tập truy vấn, còn các điểm cuối HTTP (`/query`, `/nearest/{city}`, `/queries/sample/{city}`, `/queries/{city}/{id}`, `/benchmark/summary`, `/history`) được kiểm tra cả ca hợp lệ lẫn mã lỗi biên (400, 503); phần chưa bao phủ là kiểm thử chịu tải nhiều luồng truy vấn đồng thời qua mạng.

Kỷ luật đóng băng hai lần và nguyên tắc chấm tập kiểm tra cuối đúng một lần. Để ngăn hiện tượng rò rỉ quyết định thiết kế sang tập đánh giá cuối, đề tài áp dụng quy trình đóng băng hai giai đoạn độc lập được kiểm chứng qua lịch sử Git. Ở giai đoạn một (`docs/PIPELINE_FREEZE.md`, thẻ `freeze-v1`), cấu hình 38 đặc trưng `V0`, MLP `64–32`, cổng 10 km và chi phí 51 µs được chốt cố định trước khi sinh và đo tập `hold1` (`seed = 2027`) trên bốn vùng cũ. Ở giai đoạn hai (`docs/PIPELINE_FREEZE_V2.md`, tệp cấu hình máy đọc `ml/freeze_v2.json`, thẻ `freeze-v2`), toàn bộ lựa chọn của đợt mở rộng — gồm danh sách 7 vùng hoạt động, biến thể `V2` (23 cột), mô hình MLP không trọng số chi phí, hệ số cổng tuyến tính `G2_pooled`, chi phí quyết định đo mới (`108,8347` µs cộng `3,095` µs cổng), quy tắc hai baseline và mã băm toàn vẹn SHA256 của mã nguồn cùng tệp thực thi — được ghi cố định và xác nhận chưa tồn tại bất kỳ tệp `*hold2*` nào trên đĩa trước khi gắn thẻ. Chỉ sau mốc `freeze-v2`, các tập `hold2` (`seed = 3031`) và `hold2u` (`seed = 3032`) mới được sinh, đo trong khoá độc quyền và chấm điểm đúng một lần duy nhất bằng kịch bản tất định `scripts/final_eval_v2.py` mà không thay đổi bất kỳ siêu tham số hay ngưỡng quyết định nào sau khi xem kết quả.

Phương pháp dự báo điều kiện hoà vốn từ mẫu thử nhỏ (`P1`, `P2`). Trong thực tế triển khai cho một vùng đô thị hoặc chế độ trọng số mới, người vận hành muốn biết liệu việc cài đặt bộ chọn có mang lại $net > 1$ hay không từ một mẫu thử nhỏ (pilot) gồm $N \in \{50, 100, 300, 1000\}$ truy vấn, thay vì phải đo hàng nghìn truy vấn và huấn luyện thử toàn bộ pipeline. Mô-đun `ml/breakeven.py` đánh giá khả năng dự báo này bằng cách rút ngẫu nhiên không hoàn lại $N$ truy vấn từ tập `dev` của từng điểm thực nghiệm (lặp 50 lần độc lập cho mỗi cỡ mẫu $N$ với `master_seed = 202607`) và so sánh hai bộ dự báo với giá trị `net` thật đo trên tập kiểm tra độc lập:

1. Bộ dự báo `P1` (dựa trên phân tích hoà vốn, không cần mô hình phân loại): chỉ từ thời gian chạy của các thuật toán trên $N$ truy vấn mẫu thử, tính trực tiếp thời gian mặc định trung bình $\bar T_{pilot}$, biên lợi ích tối đa $h_{pilot}$ và tỉ lệ truy vấn mở cổng khoảng cách ($\ge 10$ km) để suy ra chi phí tương đối $\hat\rho$; hệ số khai thác kỳ vọng được ước lượng theo hồi quy tuyến tính bình phương tối thiểu $\hat\varphi = a + b \cdot \log \bar T_{pilot}$ khớp trên tập `dev` của các vùng đô thị khác (loại bỏ toàn bộ các điểm có cùng vùng đô thị đang xét — leave-one-graph-group-out), từ đó dự báo $\hat{net} = 1 / (1 - \hat\varphi \cdot h_{pilot} + \hat\rho)$ đối chiếu với tốc độ tăng ròng thật của mô hình nội vùng.
2. Bộ dự báo `P2` (dùng mô hình gộp không mẫu đích trên mẫu thử): chạy trực tiếp bộ phân loại MLP huấn luyện gộp LOGO từ các vùng chiều dài còn lại kết hợp cổng chi phí đã đóng băng trên $N$ truy vấn mẫu thử để tính tốc độ tăng ròng ước lượng $\hat{net}$.

Chất lượng dự báo được lượng hoá bằng sai số tuyệt đối trung bình (MAE) và độ chính xác quyết định nhị phân ($net > 1$ hay $net \le 1$), đặt cạnh hai mốc đối chứng ngây thơ gồm dự báo hằng số hoà vốn $\hat{net} = 1,00$ (`naive_one`) và dự báo bằng trung bình cộng tốc độ tăng ròng trên tập `dev` của các vùng khác (`naive_mean`).

Thiết kế thí nghiệm ALT với landmark lỗi thời dưới trọng số thời gian động. Nhằm kiểm chứng câu hỏi thực tiễn khi nào nên dùng thẳng thuật toán ALT và điều gì xảy ra khi trọng số giao thông biến động làm bảng landmark tĩnh bị lỗi thời, đề tài thiết lập thí nghiệm trên ba vùng đô thị (`da_nang`, `ha_noi`, `ha_noi_big`) dưới hai chế độ trọng số thời gian chỉ tăng so với trạng thái thông thoáng `tfree` (tốc độ cơ sở theo cấp đường OpenStreetMap từ 15 đến 90 km/h trong `pipeline/build_graph.py` và `pipeline/perturb_weights.py`):

- Chế độ giờ cao điểm toàn cục (`tpeak`): vận tốc mỗi cấp đường bị nhân với hệ số suy giảm từ `0,40` đến `0,85`, làm vận tốc tối đa toàn mạng giảm còn $76,5$ km/h (`21,25` m/s) và trọng số thời gian của mọi cạnh tăng từ `1,18` đến `2,50` lần so với `tfree`; hệ số nhân heuristic đường chim bay của A* được đặt tương ứng bằng `--h-scale 0.047059` ($1 / 21,25$ s/m) để bảo toàn tính không vượt quá khoảng cách thật.
- Chế độ sự cố cục bộ (`tinc`): chọn ngẫu nhiên tất định 5 đỉnh làm tâm sự cố (`seed = 11`) và nhân 3 trọng số thời gian `tfree` cho mọi cạnh có trung điểm nằm trong bán kính `1.500` m quanh các tâm này, giữ nguyên vận tốc tối đa ngoài vùng sự cố là $90,0$ km/h (`25,00` m/s, `--h-scale 0.04`).

Trên mỗi tổ hợp trong 6 tổ hợp `(vùng đô thị, chế độ trọng số)`, binary `routepick_bench_v2.exe` đo đồng thời tập 5 thuật toán gồm `dijkstra`, `astar`, `bidir`, `alt_stale` (chạy ALT với nguyên bảng 16 landmark hai chiều đã tính trên mạng thông thoáng `tfree`, vẫn đảm bảo tính nhất quán và tối ưu theo chứng minh ở Mục 1.5) và `alt_fresh` (chạy ALT với bảng 16 landmark được tính lại hoàn toàn trên trọng số `tpeak` hoặc `tinc` tương ứng, kèm phép đo thời gian tính lại 32 cây Dijkstra của bảng mốc mới). Toàn bộ đặc trưng đầu vào của bộ chọn học máy trong thí nghiệm này được trích xuất trong ngữ cảnh `tfree` để phản ánh đúng tình huống hệ thống chỉ nắm được thông tin mốc trước khi biến động giao thông xảy ra, và cả 6 tổ hợp đều bắt buộc vượt qua bước `verify` với 0 sai lệch đường đi ngắn nhất giữa cả 5 thuật toán.

## CHƯƠNG 3. THỰC NGHIỆM VÀ KẾT QUẢ

### 3.1. Môi trường thực nghiệm


Toàn bộ thí nghiệm chạy trên một máy: Intel Core i7-9850H (6 nhân, 12 luồng), 32 GB RAM, Windows 11, g++ 16.2 (w64devkit), Python 3.11.9, scikit-learn 1.9.1, onnxruntime 1.31.1. Benchmark C++ biên dịch với `-O2 -DNDEBUG`; mọi phép đo chạy đơn luồng, không có tiến trình nặng khác.

### 3.2. Kiểm chứng chất lượng benchmark


Ba kiểm tra độc lập trước khi dùng số liệu:

1. Đúng đắn: 20.000 truy vấn, ba thuật toán cho cùng khoảng cách, 0 sai lệch.
2. Ổn định nhãn: chia đôi 11 lần đo thành hai nhóm, nhãn "thuật toán nhanh nhất" trùng nhau 92,3% (Đà Nẵng) và 93,4% (Hà Nội) – phần không trùng rơi vào các cặp có chênh lệch dưới 5%.
3. Trọng số: $r_{\min} = 0{,}9994$ trên toàn bộ cạnh của bốn đồ thị, như đã nêu ở Mục 2.3.

### 3.3. Runtime và nhãn theo quy mô


**Bảng 3.1.** Trung vị runtime (ms) trên tập huấn luyện 3.000 truy vấn, và tỉ lệ truy vấn mà mỗi thuật toán là nhanh nhất.

| Đồ thị | Dijkstra | A* | Bidir | Dijkstra thắng | A* thắng | Bidir thắng | Cố định tốt nhất |
|---|---:|---:|---:|---:|---:|---:|---|
| Đà Nẵng (24k) | 0,98 | 0,58 | 0,67 | 15% | 35% | 50% | Bidirectional |
| Hà Nội (51k) | 1,33 | 0,75 | 0,75 | 15% | 41% | 44% | Bidirectional |
| Hà Nội mở rộng (116k) | 1,42 | 0,69 | 1,13 | 2% | 55% | 43% | **A\*** |
| Bắc Bộ (297k) | 4,89 | 2,57 | 3,78 | 4% | 55% | 41% | **A\*** |

Hai điều đáng chú ý. Thứ nhất, không thuật toán nào thắng mọi truy vấn: tỉ lệ thắng trải từ 2% đến 55% và thay đổi theo quy mô. Thứ hai, thuật toán cố định tốt nhất tự nó đổi theo quy mô: Bidirectional ở hai đồ thị nhỏ, A* ở hai đồ thị lớn. Đây là bằng chứng thực nghiệm trực tiếp cho tiền đề của đề tài: một lựa chọn cố định không thể đúng cho mọi quy mô.

![Hình 3.1. Phân bố runtime theo nhóm khoảng cách, Hà Nội mở rộng](figures/runtime_by_bucket_ha_noi_big.png)

![Hình 3.2. Tỉ lệ thuật toán nhanh nhất theo nhóm khoảng cách, Hà Nội mở rộng](figures/label_share_ha_noi_big.png)

### 3.4. Kết quả trên tập holdout


Đây là bảng chính của báo cáo. Cấu hình được đóng băng trước khi sinh truy vấn holdout, mỗi đồ thị chỉ chấm một lần, không tune lại.

**Bảng 3.2.** Holdout 2.000 truy vấn mỗi đồ thị, cấu hình MLP + cổng 10 km, trừ 51 µs mỗi lần gọi mô hình.

| Đồ thị | Baseline | Net speedup | CI 95% | Tổng giảm | Median | p95 | Oracle |
|---|---|---:|---|---:|---:|---:|---:|
| Đà Nẵng (24k) | Bidir | 0,991 | [0,984; 0,999] | −0,9% | +0,5% | −2,9% | 1,104 |
| Hà Nội (51k) | Bidir | 1,005 | [0,996; 1,014] | +0,5% | +3,0% | −2,2% | 1,104 |
| Hà Nội mở rộng (116k) | A* | **1,089** | [1,063; 1,115] | **+8,2%** | −0,4% | **+12,3%** | 1,211 |
| Bắc Bộ (297k) | A* | **1,066** | [1,046; 1,087] | **+6,2%** | −0,1% | **+9,2%** | 1,122 |

Quy ước dấu trong bảng: dương = nhanh hơn (thời gian giảm), âm = chậm hơn. Vì vậy median −0,4%
nghĩa là chậm hơn 0,4%, còn p95 +12,3% nghĩa là nhanh hơn 12,3%.

Coverage (tỉ lệ truy vấn thực sự gọi mô hình) là 30% ở ba đồ thị đầu và 49% ở Bắc Bộ; tỉ lệ headroom khai thác lần lượt là âm / 5% / 42% / 54%.

**Bảng 3.3.** Cùng cấu hình, tách theo tầng khoảng cách. Tầng gần và trung bình không gọi mô hình nên bằng đúng baseline; toàn bộ lợi ích nằm ở tầng xa.

| Đồ thị | Tầng xa: net | Tầng xa: thời gian giảm | Tầng xa: median |
|---|---:|---:|---:|
| Đà Nẵng | 0,987 | −1,3% | −2,2% |
| Hà Nội | 1,007 | +0,7% | −0,7% |
| Hà Nội mở rộng | **1,110** | **+9,9%** | −0,7% |
| Bắc Bộ | **1,073** | **+6,8%** | −0,7% |

Ba con số "khai thác headroom" và cách phân biệt. Trong báo cáo chỉ dùng một định nghĩa cho tuyên bố
chính: *khoảng cách tới oracle đã lấp* $= (\text{net}-1)/(\text{oracle}-1)$, bằng 42% ở 116k và
54% ở 297k. Con số $\varphi$ trong Bảng 3.4 là trước khi trừ chi phí (50,6% và 59,9%), cao hơn
vì chưa trừ 51 µs; sau khi trừ, phần headroom còn lại là 46,8% và 57,1%. Ba số khác nhau vì khác
mẫu số và khác việc đã trừ chi phí hay chưa — không dùng lẫn.

Đối chiếu với cross-validation. Cùng pipeline, chấm trên tập huấn luyện 3.000 truy vấn: 0,975 / 1,003 / 1,099 / 1,056. Lệch so với holdout lần lượt +0,016 / +0,002 / −0,010 / +0,010 – mọi lệch đều dưới ngưỡng 0,02 đặt trước, nên không có dấu hiệu chọn mô hình trên chính dữ liệu đánh giá.

### 3.5. Quy mô, headroom và vì sao không đơn điệu


![Hình 3.3. Net speedup và headroom theo bốn quy mô; cột phải là cái giá của việc quyết định ở median](figures/scaling.png)

Kết quả không tăng đơn điệu theo số đỉnh: 0,991 → 1,005 → 1,089 → 1,066. Nguyên nhân nằm ở headroom, không nằm ở số đỉnh:

- Ở 116k, oracle là 1,211: A* thắng 55% nhưng thua rất đậm ở một số truy vấn, nên còn nhiều đất để chọn.
- Ở 297k, oracle chỉ còn 1,122: mạng liên tỉnh có đường dài, ít lựa chọn thay thế, A* đã gần tối ưu. Bộ chọn vẫn khai thác 54% headroom nhưng headroom nhỏ hơn nên lợi ích tuyệt đối nhỏ hơn.

Phân rã định lượng. Gọi $h = 1 - \text{oracle}/\text{baseline}$ là headroom (theo thời gian),
$\varphi$ là tỉ lệ headroom mà chính sách lấy được, và $\rho = c \cdot \text{coverage} / \bar{T}_{\text{base}}$
là chi phí quyết định tính theo tỉ lệ thời gian trung bình. Khi đó

$$\text{net} = \frac{1}{1 - \varphi h + \rho}, \qquad \text{net} > 1 \iff \varphi h > \rho.$$

**Bảng 3.4.** Phân rã trên tập holdout ($c = 51$ µs). $\varphi$ là tỉ lệ headroom **trước khi trừ chi phí**;
cột cuối là phần headroom còn lại sau khi trừ chi phí, đúng bằng $\varphi - \rho/h$.

| Đồ thị | $h$ | Phần $h$ nằm trong vùng cổng | Khai thác trong vùng cổng | $\varphi$ | $\rho$ | net |
|---|---:|---:|---:|---:|---:|---:|
| Đà Nẵng (24k) | 9,44% | 58,4% | 17,1% | 0,10 | 1,80% | 0,991 |
| Hà Nội (51k) | 9,46% | 66,6% | 27,5% | 0,18 | 1,24% | 1,005 |
| Hà Nội mở rộng (116k) | 17,43% | 80,3% | 63,0% | 0,51 | 0,67% | 1,089 |
| Bắc Bộ (297k) | 10,86% | 95,0% | 63,1% | 0,60 | 0,31% | 1,066 |

Việc tách hai cột giữa cho thấy cổng không phải nút thắt ở đồ thị nhỏ: 58–67% headroom vẫn nằm
trong vùng cổng, nhưng ở đó mô hình chỉ lấy được 17–27%. Vậy nguyên nhân chính ở 24k–51k là **chất
lượng mô hình**, không phải cổng. Ở 116k–297k, mô hình lấy được 63% headroom trong vùng cổng, và
phần lớn headroom (80–95%) nằm trong vùng đó, nên kết quả tốt.

Từ đây suy ra một ngưỡng cho từng đồ thị: chỉ nên cài bộ chọn khi thời gian truy vấn trung bình
$\bar{T}_{\text{base}} > \dfrac{c \cdot \text{coverage}}{\varphi h}$. Đây là cách phát biểu lại điều kiện
$\varphi h > \rho$ bằng mili giây, không phải quy tắc chung cho đồ thị chưa biết, vì $\varphi$ và $h$
phải đo trước. Với $c = 51$ µs và
$\varphi \approx 0{,}1$–$0{,}6$ đo được, ngưỡng lần lượt là 1,62 ms (Đà Nẵng, thực tế 0,85 ms →
lỗ), 0,90 ms (Hà Nội, thực tế 1,23 ms → lãi nhẹ), 0,17 ms (116k, thực tế 2,28 ms → lãi rõ) và
0,38 ms (297k, coverage 49%, thực tế 8,08 ms → lãi). Với ALT, $h = 0{,}41\%$ nên ngưỡng là 12,4 ms nếu gọi model mọi truy vấn
(gấp 24 lần thời gian ALT thực tế 0,52 ms) và 3,7 ms nếu dùng cổng 10 km (vẫn gấp 7 lần) —
không thể hoà vốn ở cả hai chế độ.

Cách đọc: $\varphi$ tăng theo quy mô (0,10 → 0,18 → 0,51 → 0,60) vì mô hình dự đoán tốt hơn khi
truy vấn đắt và tín hiệu landmark rõ hơn; $\rho$ giảm vì chi phí 51 µs chia cho thời gian truy vấn
lớn hơn. Ở 24k, $\varphi h = 0{,}94\%$ nhỏ hơn $\rho = 1{,}80\%$ nên lỗ; ở 116k, $\varphi h = 8{,}9\%$
lớn hơn nhiều lần $\rho = 0{,}67\%$ nên lãi. Đây là phân rã giải thích, không phải định luật:
$\varphi$ đo được chứ chưa dự đoán được trước khi huấn luyện.

Nói cách khác, giá trị của việc chọn phụ thuộc headroom × độ đắt của truy vấn, không phải riêng $|V|$. Ở hai đồ thị nhỏ, truy vấn chỉ tốn ~1 ms nên 51 µs chi phí quyết định ăn hết phần lợi; ở hai đồ thị lớn, truy vấn đắt hơn nhiều lần nên chi phí đó không đáng kể.

Một điểm cần nói rõ: giữa bốn đồ thị không chỉ khác số đỉnh mà còn khác vùng địa lý và độ dài truy vấn. Ba đồ thị Hà Nội lồng nhau nên chuỗi 51k → 116k → 297k tách được phần nào ảnh hưởng quy mô; Đà Nẵng là thành phố khác nên chỉ dùng làm bản lặp, không nối vào cùng một đường xu hướng.

### 3.6. Cái giá của việc quyết định và cổng 10 km


**Bảng 3.5.** Cùng mô hình, cùng dữ liệu, khác nhau ở chỗ có gọi mô hình cho mọi truy vấn hay không.

| Đồ thị | Chế độ | Coverage | Net speedup | Median | p95 |
|---|---|---:|---:|---:|---:|
| Hà Nội mở rộng | Không cổng | 94% | 1,107 | −9,5% | +16,4% |
| Hà Nội mở rộng | **Có cổng 10 km** | 30% | **1,089** | **−0,4%** | **+12,3%** |
| Bắc Bộ | Không cổng | 98% | 1,057 | −2,7% | +9,5% |
| Bắc Bộ | **Có cổng 10 km** | 49% | **1,066** | **−0,1%** | **+9,2%** |

Ở 116k, bản không cổng mất 9,5% median – đúng bằng 51 µs trên một truy vấn median 0,54 ms. Cổng 10 km đưa median về gần như trung tính (−0,4%) mà chỉ giảm 1,8 điểm phần trăm net speedup, và vẫn giữ +12,3% ở p95. Đây là đánh đổi đúng cho một dịch vụ định tuyến: không làm chậm ca phổ biến, chỉ trả chi phí quyết định ở nơi có khả năng thu hồi.

### 3.7. Chuyển giao giữa các thành phố


**Bảng 3.6.** Huấn luyện trên một đồ thị, chấm trên đồ thị khác, cùng giao thức net và 51 µs.

| Hướng | Accuracy | Net speedup | CI 95% | Tổng thời gian giảm |
|---|---:|---:|---|---:|
| Đà Nẵng → Hà Nội | 0,565 | 0,962 | [0,956; 0,968] | −3,9% |
| Hà Nội → Đà Nẵng | 0,470 | 0,820 | [0,806; 0,834] | −22,0% |
| Đà Nẵng → Hà Nội mở rộng | 0,316 | 0,937 | [0,912; 0,960] | −6,7% |
| Hà Nội mở rộng → Hà Nội | 0,428 | 0,883 | [0,868; 0,898] | −13,3% |

Kết quả trung thực là: mô hình không chuyển giao được. Ở mọi hướng, net speedup dưới 1,0; hướng tệ nhất mất 22% tổng thời gian. Nguyên nhân là phân bố nhãn và độ trễ tương đối giữa các thuật toán khác nhau theo thành phố: A* chiếm ưu thế ở Hà Nội mở rộng nhưng chỉ ngang Bidirectional ở Đà Nẵng, nên mô hình học "thiên vị" của thành phố nguồn sẽ chọn sai ở thành phố đích.

Đây là lý do nhóm không đưa chuyển giao vào kết quả chính. Bộ chọn phải được huấn luyện lại cho từng đồ thị; cái chuyển giao được là quy trình, không phải trọng số mô hình. Chi phí trọn gói cho mỗi đồ thị mới gồm ba phần: tính 16 landmark hai chiều (32 lần Dijkstra, vài giây),
chạy benchmark sinh nhãn 3.000 truy vấn × 11 lần × 3 thuật toán (khoảng 10 phút ở 116k và 25 phút ở 297k
trên máy thử), và huấn luyện MLP (vài giây) — tổng khoảng 15–30 phút cho một đồ thị mới. Đây là chi phí
offline, không nằm trên đường phục vụ, và vẫn rẻ hơn nhiều so với triển khai một mô hình sai.

### 3.8. Ablation đặc trưng


**Bảng 3.7.** Bỏ bớt nhóm đặc trưng, 5-fold CV trên 116k (metric speedup trung bình so với baseline).

| Nhóm đặc trưng | Số chiều | Accuracy | Speedup |
|---|---:|---:|---:|
| Hình học | 6 | 0,815 | 1,005 |
| Cấu trúc cục bộ | 10 | 0,820 | 1,008 |
| Landmark | 6 | 0,874 | 1,033 |
| Hình học + cấu trúc | 16 | 0,830 | 1,012 |
| Hình học + landmark | 12 | 0,896 | 1,040 |
| Tất cả | 22 | 0,894 | 1,041 |

Nhóm landmark đóng góp nhiều nhất: chỉ 6 chiều landmark đã cho speedup 1,033, trong khi 16 chiều hình học cộng cấu trúc chỉ đạt 1,012. Kết quả này hợp lý về mặt cơ chế: cận dưới landmark đo trực tiếp mức độ "thẳng" của hành lang tìm kiếm, đúng đại lượng quyết định A* có lợi hay không.

![Hình 3.4. Mức quan trọng đặc trưng (random forest, Hà Nội mở rộng)](figures/importance_ha_noi_big.png)

### 3.9. Phụ lục: ALT và bài học về độ đa dạng portfolio


Nhóm cài thêm ALT (A* với heuristic landmark hai chiều ở Mục 2.5) để trả lời câu hỏi "sao không dùng thuật toán mạnh hơn?". ALT được kiểm chứng đúng đắn (0 sai lệch trên 1.000 truy vấn) và đo trên 116k.

**Bảng 3.8.** Tổng thời gian 3.000 truy vấn ở 116k khi thêm ALT.

| Thuật toán | Tổng thời gian | Ghi chú |
|---|---:|---|
| Dijkstra | 12.148 ms | |
| A* | 8.011 ms | baseline của portfolio 3 thuật toán |
| Bidirectional | 8.554 ms | |
| **ALT** | **1.566 ms** | nhanh 5,1× so với A*, thắng 97,6% truy vấn |

![Hình 3.5. Thêm ALT làm headroom của bài toán chọn sụp từ 19,3% xuống 0,4%](figures/alt_portfolio.png)

Khi thêm ALT, oracle của portfolio 4 thuật toán là 1.560 ms, tức oracle / luôn-ALT = 1,004: headroom sụp từ 19,3% xuống 0,4%. Vì oracle lấy giá trị nhỏ nhất trên các lần đo có nhiễu nên nó hơi lạc quan; headroom thật còn thấp hơn 0,4%.

Điều này dẫn tới một kết luận mạnh hơn "headroom co lại": trên portfolio có ALT, bộ chọn không thể có lãi. Ngay cả một oracle hoàn hảo trên bốn thuật toán, trừ 51 µs cho mỗi lần gọi, cũng chỉ đạt
$1.566/(1.560 + 0{,}051\times3.000) = 0{,}914$ khi gọi model mọi truy vấn, và $0{,}973$ khi dùng cổng
10 km. Không có mô hình nào, dù hoàn hảo, cứu được bài toán.

Bài học có cơ chế: giá trị của algorithm selection bị chặn bởi headroom của portfolio. Khi có một thuật toán thống trị, headroom không bằng 0 tuyệt đối mà sụp về 0,41%, nhỏ hơn xa chi phí quyết định — nên lợi ích ròng chắc chắn âm. Một portfolio "đa dạng" nhưng có ALT vẫn không có headroom. Ba thuật toán giáo trình tuy yếu hơn ALT nhưng tương đối ngang sức, nên chọn đúng giữa chúng có ý nghĩa.

Kết quả này khớp với ablation ở Mục 3.8: nhóm landmark là nhóm đặc trưng mạnh nhất (speedup 1,033 khi chỉ dùng 6 chiều), đúng thứ thông tin mà ALT khai thác trực tiếp. Bộ chọn học được giá trị của landmark, nhưng ALT biến giá trị đó thành thuật toán tốt hơn là chọn giữa ba thuật toán yếu hơn.

Vì sao không bỏ ML để dùng thẳng ALT? Vì ALT chỉ đảm bảo đúng khi cận dưới landmark admissible trên
đúng bộ trọng số đang dùng. Chỉ cần trọng số đổi theo giờ cao điểm, loại đường hoặc lệnh cấm là bảng
landmark tĩnh mất tính hợp lệ và phải tính lại; trong khi đó đặc trưng landmark vẫn dùng được như tín hiệu
xấp xỉ cho mô hình học, không cần ràng buộc admissible. Nói cách khác, ALT cần bảng landmark tính cho đúng bộ trọng số đang dùng; nếu trọng số chỉ tăng (kẹt xe),
landmark của trạng thái free-flow vẫn là cận dưới hợp lệ nhưng độ chặt giảm. Thí nghiệm trọng số thời gian
ở Phụ lục C cho thấy khi hàm trọng số đổi, headroom có thể sụp xuống dưới chi phí quyết định và bộ chọn
cũng mất giá trị. Vì vậy cả ALT lẫn bộ chọn đều phải đo lại headroom cho từng chế độ trọng số.

Hệ quả thực tiễn: nếu mục tiêu là tốc độ tuyệt đối trên trọng số tĩnh, hãy cài ALT; nếu mục tiêu là
nghiên cứu *khi nào việc chọn có lợi*, portfolio phải được thiết kế để không có thuật toán nào áp đảo.

### 3.10. Chi phí suy luận


Chi phí quyết định đo trực tiếp trên ONNX Runtime, một dòng, CPU đơn luồng, trung vị của 7 vòng × 300 lần:

**Bảng 3.9.** Độ trễ suy luận một dòng (µs).

| Mô hình | ONNX một dòng | Batch 256 dòng / dòng |
|---|---:|---:|
| Logistic Regression | 29,1 | 0,9 |
| Random Forest 50 cây | 28,2 | 1,6 |
| Random Forest 100 cây | 31,9 | 2,5 |
| Random Forest 400 cây | 43,7 | 6,3 |
| **MLP 64–32 (triển khai)** | **48,1** | **1,8** |

Hai quan sát. Thứ nhất, độ trễ gần như không phụ thuộc kích thước mô hình: RF 50 cây và RF 400 cây chỉ chênh 15 µs, vì chi phí gọi ONNX Runtime (~27–30 µs) chiếm phần lớn. Vì vậy giảm số cây – khuyến nghị ban đầu của một reviewer – không cải thiện đáng kể net speedup; nhóm đã kiểm chứng và báo cáo lại. Thứ hai, chạy theo lô hạ chi phí xuống 1–6 µs/dòng, tức gần như miễn phí so với thời gian tìm đường.

### 3.11. Kiểm thử hệ thống và demo


Demo chạy thật ba thuật toán trên bản đồ offline, gọi đúng binary benchmark, và áp đúng cấu hình đóng băng: MLP ONNX, cổng 10 km, 51 µs.

![Hình 3.6. Truy vấn dưới cổng: không gọi mô hình, dùng thuật toán cố định tốt nhất](figures/demo_gated.png)

![Hình 3.7. Truy vấn trên cổng: MLP chọn A* với độ tin cậy 77%](figures/demo_ha_noi.png)

Hai ảnh cho thấy đúng hai nhánh của chính sách. Ở truy vấn 8,30 km (dưới cổng), hệ thống không gọi mô hình, chạy Bidirectional và ghi rõ chi phí quyết định ~3 µs. Ở truy vấn 18,58 km, hệ thống gọi MLP, mô hình chọn A* với 77% và A* thắng thật (1,16 ms so với 10,6 ms của Dijkstra).

---

## CHƯƠNG 4. THẢO LUẬN

### 4.1. Ba chế độ của bài toán chọn thuật toán

Kết quả thực nghiệm cho phép phát biểu một quy tắc định lượng theo độ đắt của truy vấn. Khi truy vấn rẻ (dưới khoảng 1 ms), chi phí quyết định, tức thời gian suy luận của mô hình cho mỗi lần gọi, lớn hơn phần lợi tiềm năng, nên chọn thuật toán không có lãi và nên dùng một luật cố định; đây là trường hợp của Đà Nẵng và Hà Nội. Khi truy vấn đắt vừa (2–10 ms), headroom, tức phần thời gian tối đa có thể tiết kiệm nhờ luôn chọn đúng thuật toán, lớn trong khi chi phí quyết định chiếm tỉ lệ nhỏ, nên việc chọn có lãi rõ. Hà Nội mở rộng thuộc nhóm này, với mức giảm 8,2% tổng thời gian và 12,3% p95 (phân vị 95 của thời gian truy vấn). Khi truy vấn rất đắt nhưng ít lựa chọn (trên 10 ms), chi phí quyết định không đáng kể nhưng headroom co lại, nhiều khả năng vì một thuật toán đã gần tối ưu, như oracle (bộ chọn lý tưởng) chỉ đạt 1,122 ở 297k so với 1,211 ở 116k. Việc chọn vẫn có lãi nhưng ít hơn, với mức giảm 6,2% tổng thời gian ở Bắc Bộ.

Quy tắc này giải thích vì sao đường cong net speedup theo quy mô không đơn điệu. Nó cũng cho người thiết kế hệ thống một tiêu chí đo được trước khi quyết định có cài bộ chọn hay không. Cụ thể, cần đo headroom $h$ và chi phí quyết định tương đối $\rho$ (chi phí các lần gọi mô hình tính theo tỉ lệ so với thời gian truy vấn trung bình), rồi chỉ cài bộ chọn nếu $\varphi h > \rho$, trong đó $\varphi$ là tỉ lệ headroom mà mô hình khai thác được và $\varphi \approx 0{,}5$ là mức thực nghiệm trên dữ liệu này. Ở 297k, $\varphi h = 6{,}5\%$ vẫn lớn hơn $\rho = 0{,}31\%$ nên bộ chọn vẫn có lãi.

### 4.2. Vì sao lợi ích khiêm tốn ở quy mô nhỏ

Lợi ích ở quy mô nhỏ khiêm tốn do ba nguyên nhân cộng lại. Thứ nhất, thời gian tìm đường nhỏ: ở 24k đỉnh, median (trung vị thời gian truy vấn) chỉ 0,67 ms, nên chi phí quyết định 51 µs chiếm 7,6% thời gian đó. Thứ hai, headroom nhỏ: oracle chỉ đạt 1,104 vì ba thuật toán tương đối ngang nhau trên mạng đô thị nhỏ. Thứ ba, nhiễu đo cùng bậc với tín hiệu: ở nhiều truy vấn, chênh lệch giữa các thuật toán dưới 0,1 ms, trong khi nhãn thuật toán nhanh nhất có thể đổi ở khoảng 7–8% truy vấn khi chia đôi số lần đo. Ở quy mô lớn, cả ba nguyên nhân đảo chiều: truy vấn đắt hơn, headroom lớn hơn và nhiễu tương đối nhỏ hơn.

### 4.3. Bài học từ ALT: portfolio quyết định giá trị của bộ chọn

Kết quả ALT (Mục 3.9) là bài học quan trọng nhất về mặt phương pháp. ALT là thuật toán A* dùng heuristic landmark hai chiều, còn portfolio là tập các thuật toán mà bộ chọn được phép lựa chọn. Một bộ chọn chỉ có ý nghĩa khi các lựa chọn trong portfolio so kè được với nhau. Nếu một thuật toán áp đảo, headroom tiến về 0 và ngay cả một bộ chọn hoàn hảo cũng không bù nổi chi phí quyết định: sau khi trừ 51 µs cho mỗi lần gọi, bộ chọn hoàn hảo trên bốn thuật toán chỉ đạt 0,914 so với luôn dùng ALT khi gọi mô hình cho mọi truy vấn, và 0,973 khi dùng cổng 10 km. Nhận định này có thể mở rộng, như một giả thuyết chưa được kiểm chứng trong đề tài, cho các hệ thống định tuyến thương mại: khi một engine đã dùng CH (Contraction Hierarchies) hoặc MLD (Multi-Level Dijkstra), headroom giữa các biến thể của nó có thể rất nhỏ.

### 4.4. Hạn chế

1. Mô hình không chuyển giao được giữa các thành phố: net speedup khi huấn luyện trên một đồ thị rồi chấm trên đồ thị khác nhỏ hơn 1,0 ở mọi hướng, nên mô hình phải được huấn luyện lại cho từng đồ thị.
2. Portfolio chỉ gồm ba thuật toán cơ bản. Ở đồ thị 116k, ALT nhanh hơn A* 5,1 lần nhưng làm headroom giảm còn 0,4%, nên không thể vừa đưa ALT vào portfolio vừa giữ được giá trị của bài toán chọn. Các thuật toán công nghiệp như CH, MLD và CRP (Customizable Route Planning) nằm ngoài phạm vi đề tài.
3. Phép đo chỉ thực hiện trên một máy, một luồng. Số đo tuyệt đối sẽ khác trên CPU khác, còn các kết luận định tính (chi phí quyết định gần như không đổi, lợi ích phụ thuộc headroom) nhiều khả năng giữ nguyên nhưng chưa được kiểm chứng trên máy khác.
4. Trọng số của đồ thị chính là chiều dài đoạn đường. Thí nghiệm trọng số thời gian ở Phụ lục C cho thấy khi chuyển sang trọng số giờ cao điểm, tỉ lệ truy vấn mà A* thắng gần như biến mất, headroom giảm còn 1,7–3,4% và bộ chọn không còn lãi; tuy nhiên bảng tốc độ dùng trong thí nghiệm là giả định, chưa phải dữ liệu giao thông thật.
5. Cơ cấu truy vấn do nhóm thiết kế theo tỉ lệ 30/40/30 giữa các tầng khoảng cách. Tỉ lệ này ảnh hưởng trực tiếp đến net speedup tổng, nên báo cáo tách kết quả theo tầng để người đọc có thể tự cân lại theo cơ cấu khác.
6. Đề tài chưa có baseline thương mại. So sánh với OSRM hoặc GraphHopper trên cùng bộ truy vấn là việc nên làm, nhưng vượt phạm vi của một đồ án 2 tín chỉ.

### 4.5. Hướng phát triển

Có bốn hướng phát triển. Hướng thứ nhất là dùng trọng số theo thời gian với dữ liệu tốc độ thật (giờ cao điểm, loại đường) thay cho bảng giả định ở Phụ lục C. Hướng thứ hai là xây dựng bộ chọn theo chi phí dự đoán thay vì cổng khoảng cách, tức dự đoán thời gian của thuật toán cố định rồi chỉ gọi mô hình khi giá trị dự đoán vượt một ngưỡng tính bằng ms. Hướng thứ ba là dùng portfolio có ALT nhưng giới hạn phạm vi, chẳng hạn chỉ bật ALT cho truy vấn rất dài và giữ A*/Bidirectional cho phần còn lại; khi đó bài toán chọn có thể trở lại có ý nghĩa. Hướng thứ tư là phục vụ theo lô nhiều truy vấn, chẳng hạn bài toán $k$ nguồn × $m$ đích (điểm hẹn nhóm), nơi chi phí quyết định trên mỗi truy vấn giảm xuống 1–2 µs.

---

## KẾT LUẬN


Đề tài đặt ra câu hỏi liệu một mô hình học máy nhẹ có chọn được thuật toán tìm đường nhanh nhất cho từng truy vấn hay không, và lợi ích đó có bền vững hay không. Dựa trên 20.000 truy vấn và bốn đồ thị có từ 24.576 đến 297.114 đỉnh, câu trả lời là có, nhưng chỉ trong những điều kiện nhất định.

Kết quả chính như sau.

1. Đề tài xây dựng bộ benchmark có thể tái lập cho ba thuật toán trên bốn đồ thị OSM Việt Nam, với 3.000 truy vấn huấn luyện và 2.000 truy vấn holdout (tập truy vấn kiểm tra tách riêng khỏi dữ liệu huấn luyện) cho mỗi đồ thị. Mỗi truy vấn được đo 11 lần, và khoảng cách do ba thuật toán trả về không có sai lệch nào trên 20.000 truy vấn.
2. Mô hình chọn thuật toán (MLP 64–32, 38 đặc trưng) đạt net speedup (tỉ lệ giữa tổng thời gian của thuật toán cố định tốt nhất và tổng thời gian của bộ chọn, đã tính chi phí suy luận) 1,089× ở 116k và 1,066× ở 297k trên tập holdout độc lập. Tương ứng, tổng thời gian giảm 8,2% và 6,2%, p95 cải thiện 12,3% và 9,2%, và mô hình khai thác 42% và 54% headroom của oracle. Lợi ích này gắn với cơ cấu truy vấn 30/40/30 do nhóm thiết kế và tập trung ở tầng xa, nơi riêng tầng trên 10 km đạt 1,110× ở 116k.
3. Ở quy mô nhỏ, bộ chọn không có lãi. Ở 24k, bộ chọn lỗ nhỏ 0,9%, với khoảng tin cậy 95% là [0,984; 0,999] không chứa 1,0, nên đây là lỗ thật chứ không phải hoà. Ở 51k, kết quả là hoà vì khoảng tin cậy [0,996; 1,014] chứa 1,0. Báo cáo ghi nhận thẳng kết quả này.
4. Cổng quyết định 10 km là cơ chế then chốt: cổng này giữ median gần như không đổi, chỉ chậm đi 0,4% thay vì 9,5% khi gọi mô hình cho mọi truy vấn, mà vẫn giữ phần lớn lợi ích ở đuôi phân phối.
5. Việc chuyển giao mô hình giữa các thành phố không thành công: net speedup chỉ đạt 0,82–0,96×, nên mô hình phải được huấn luyện lại cho từng đồ thị. Thứ có thể chuyển giao là quy trình, không phải trọng số mô hình.
6. ALT nhanh hơn A* 5,1 lần nhưng làm headroom giảm từ 19,3% xuống 0,4%. Ngay cả oracle bốn thuật toán, nếu phải trả 51 µs mỗi lần gọi, cũng chỉ đạt 0,914 khi không dùng cổng và 0,973 khi dùng cổng. Vì vậy giá trị của algorithm selection (chọn thuật toán theo từng bài toán) bị chặn bởi headroom: khi một thuật toán thống trị, headroom giảm về 0,41% và lợi ích ròng âm.

**Bảng 4.1.** Đối chiếu mục tiêu ở phần Mở đầu với kết quả thực tế.

| Mục tiêu | Kết quả | Mức đạt |
|---|---|---|
| Bộ benchmark tái lập cho ba thuật toán trên bốn đồ thị | 20.000 truy vấn, 11 lần đo mỗi truy vấn, 0 sai lệch khoảng cách | Đạt |
| Mô hình chọn thuật toán theo từng truy vấn | MLP, holdout 1,089× ở 116k và 1,066× ở 297k; 0,991× và 1,005× ở hai đồ thị nhỏ | Đạt một phần: chỉ có lãi ở hai đồ thị lớn |
| Đánh giá chuyển giao giữa các thành phố | 0,962 / 0,820 / 0,937 / 0,883 ở bốn hướng | Không đạt, và đây là kết quả được báo cáo |
| Cơ chế hạn chế rủi ro khi mô hình sai | Cổng 10 km giữ median −0,4% thay vì −9,5% | Đạt |
| Demo, báo cáo và slide | API + web chạy offline, báo cáo 38 trang, 15 slide | Đạt |

Quá trình thực hiện đã sửa ba lỗi phương pháp, và cả ba đều đáng ghi lại. Lỗi thứ nhất là dùng trung bình tỉ số thời gian làm thước đo, vì đại lượng này không phản ánh chi phí của cả hệ thống; thước đo phù hợp hơn là tổng thời gian. Lỗi thứ hai là dùng cận dưới landmark một chiều trên đồ thị có hướng, nơi cận này không còn hợp lệ. Lỗi thứ ba là chọn baseline (thuật toán cố định dùng làm mốc so sánh) theo số truy vấn mà thuật toán thắng thay vì theo tổng thời gian, và hai cách chọn này dẫn tới hai kết luận khác nhau. Cả ba lỗi đều được phát hiện qua kiểm chứng độc lập chứ không dựa trên nhận định chủ quan.

Về giá trị thực tiễn, với một hệ thống định tuyến, kết quả cho một quy tắc ra quyết định. Trước hết cần đo thời gian truy vấn trung bình và headroom; nếu truy vấn dưới khoảng 1 ms thì không nên cài bộ chọn học máy, còn nếu trên khoảng 2 ms và headroom lớn thì bộ chọn có lãi và nên đặt cổng quyết định để bảo vệ median. Các ngưỡng này rút ra từ bốn đồ thị đã đo, nên cần được đo lại trên hệ thống cụ thể trước khi áp dụng.

---





4 minutes ago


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

```text
routepick/
├─ pipeline/     build_graph.py, generate_queries.py (--mode stratified|uniform),
│                extract_features.py, features.py, features_v2.py (V0..V2, s_*),
│                graph_features.py (g_*), perturb_weights.py,
│                export_web_geojson.py, build_db.py
├─ benchmark/    src/{graph,algorithms,main}.cpp – CLI C++17
│                binaries: routepick_bench.exe (v1), routepick_bench_v2.exe (ALT 5 algos)
│                modes: bench, verify, landmarks, solve, nearest
├─ ml/           graphs.py (registry 9 vùng), pooled.py (LOGO, Z0/F100/F+),
│                gate.py (G0..G3), breakeven.py (P1/P2), ablation_v2.py,
│                freeze_v2.json, train.py, evaluate.py, selective.py, policy.py
├─ api/          main.py, schemas.py – dịch vụ FastAPI đọc cấu hình đóng băng
├─ web/          React + MapLibre, bản đồ ngoại tuyến từ GeoJSON
├─ scripts/      lock.ps1, run_bench_batch.ps1, bench_canary.py, session_drift.py,
│                label_quality.py, s09_hold2_tools.py, measure_overhead_v2.py,
│                deploy_models_v2.py, final_eval_v2.py, mix_reweight.py,
│                build_bench.ps1, deploy_models.py, final_tables.py, holdout_eval.py
├─ tests/        conftest.py, test_features.py, test_features_v2.py,
│                test_lowerbound.py, test_frozen_constants.py,
│                test_onnx_parity.py, test_pooled.py, test_gate.py,
│                test_api_features_v2.py
├─ data/         raw/ (.osm.pbf), processed/ (nodes, edges, graph.json, landmarks,
│                graphfeat.json, queries, features), benchmarks/ (runs, _manifest.jsonl)
└─ docs/         BAO_CAO_RoutePick.md, PIPELINE_FREEZE.md, PIPELINE_FREEZE_V2.md,
                 figures/, results/
```

Quy trình tái lập toàn bộ thực nghiệm v1 và v2 từ dòng lệnh tại thư mục gốc kho mã (sử dụng đường dẫn tương đối):

```text
# 1. Dựng vùng đô thị cắt theo bbox, sinh 16 landmark hai chiều và tính đặc trưng cấp đồ thị
python pipeline/build_graph.py --pbf data/raw/vietnam-latest.osm.pbf --city hai_phong --bbox 106.50,20.72,106.85,20.98 --out-dir data/processed
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build_bench.ps1 -Out benchmark/build/routepick_bench_v2.exe
./benchmark/build/routepick_bench.exe landmarks --graph data/processed --city hai_phong --k 16 --out data/processed/hai_phong_landmarks.csv
python pipeline/graph_features.py --graphs all

# 2. Sinh tập truy vấn phát triển (dev) và hai tập kiểm tra cuối sau freeze-v2 (phân tầng và tự nhiên)
python pipeline/generate_queries.py --city hai_phong --n 3000 --seed 42 --mode stratified --out data/processed/hai_phong_dev_queries.csv
python pipeline/generate_queries.py --city hai_phong --n 2000 --seed 3031 --mode stratified --out data/processed/hai_phong_hold2_queries.csv
python pipeline/generate_queries.py --city hai_phong --n 1000 --seed 3032 --mode uniform --out data/processed/hai_phong_hold2u_queries.csv
python scripts/s09_hold2_tools.py integrity --out docs/results/hold2_integrity.json
python scripts/s09_hold2_tools.py jobs

# 3. Đo thời gian trong cửa sổ khoá độc quyền có kiểm định canary đầu–cuối và kiểm tra verify
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run_bench_batch.ps1 -Jobs data/benchmarks/_jobs/S09_main.json -Name S09_main -Exe benchmark/build/routepick_bench.exe
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run_bench_batch.ps1 -Jobs data/benchmarks/_jobs/S09_alt.json -Name S09_alt -Exe benchmark/build/routepick_bench_v2.exe
./benchmark/build/routepick_bench_v2.exe verify --graph data/processed --city da_nang_tpeak --queries data/processed/da_nang_hold2_queries.csv --algos dijkstra,astar,bidir,alt_stale,alt_fresh --h-scale 0.047059 --landmarks-stale data/processed/da_nang_tfree_landmarks.csv --landmarks-fresh data/processed/da_nang_tpeak_landmarks.csv

# 4. Trích đặc trưng, chọn biến thể/cổng trên tập dev (trước đóng băng) và đo chi phí quyết định
python pipeline/extract_features.py --city hai_phong --queries data/processed/hai_phong_dev_queries.csv --runs data/benchmarks/hai_phong_dev_runs.csv --out data/processed/hai_phong_dev_features.csv
python pipeline/features_v2.py --graphs all --splits dev
python ml/pooled.py verify-v1
python ml/pooled.py logo --graphs all --variants V0,V1,V1a,V2 --families logreg,mlp,histgb,rf --out docs/results/logo_dev.json
python ml/pooled.py transfer --graphs all --variant V2 --family mlp --out docs/results/logo_dev_transfer.json
python ml/gate.py measure-cost --variant V2 --out docs/results/gate_cost_tmp.json
python ml/gate.py eval --decision-variant docs/results/decision_variant.md --cost-json docs/results/gate_cost_tmp.json --out docs/results/gate_dev.json --decision-out docs/results/decision_gate.md
python ml/breakeven.py --decision-variant docs/results/decision_variant.md --decision-gate docs/results/decision_gate.md --out docs/results/breakeven_dev.json --fig docs/figures/breakeven_pilot_error.png
python scripts/measure_overhead_v2.py

# 5. Đánh giá cuối đúng một lần theo ml/freeze_v2.json, xuất mô hình ONNX v2, chạy pytest và mở demo
python scripts/final_eval_v2.py
python scripts/deploy_models_v2.py
python -m pytest -q
uvicorn api.main:app --port 8000
cd web; npm run dev
```

## PHỤ LỤC C. TRỌNG SỐ THỜI GIAN: THÍ NGHIỆM BỔ SUNG

Mục này được chạy sau khi báo cáo đã đóng băng, để kiểm tra một giả thuyết trước đó chỉ được lập luận: khi trọng số đổi theo giờ cao điểm, bộ chọn vẫn còn đất. Kết quả là giả thuyết đó không được ủng hộ trong thiết lập này.

Thiết lập. Giữ nguyên topology của Đà Nẵng (24.576 đỉnh) và Hà Nội (50.909 đỉnh), chỉ đổi trọng số cạnh: lần lượt là chiều dài (như kết quả chính) và thời gian đi ước lượng ở giờ cao điểm, t = length / (v_class × 0,4–0,85), với tốc độ theo lớp đường từ 30 đến 90 km/h. Cùng 3.000 truy vấn dev và 11 lần đo, đánh giá bằng dự đoán ngoài fold — đây không phải tập holdout đã đóng băng. Bảng tốc độ và hệ số giờ cao điểm là giả định của nhóm, không phải dữ liệu giao thông thật.

Một lưu ý kỹ thuật: vì trọng số là giây, heuristic của A* phải nhân thêm 1/v_max với v_max = 76,5 km/h. Nếu không, A* mất tính admissible và trả về đường đi sai; lần chạy đầu đã mắc đúng lỗi này và verify bắt được 2.822 trên 3.000 truy vấn sai lệch.

**Bảng C.1.** Cùng topology, hai bộ trọng số (3.000 truy vấn dev, dự đoán ngoài fold, CI bootstrap 95%).

| Đồ thị | Trọng số | Cố định tốt nhất | Oracle | h | ρ | φ | net | CI 95% |
|---|---|---|---|---|---|---|---|---|
| Đà Nẵng | chiều dài | Bidir | 1,095 | 8,7% | 2,22% | 0,07 | 0,984 | [0,977; 0,991] |
| Đà Nẵng | thời gian | Bidir | 1,035 | 3,4% | 2,70% | 0,15 | 0,979 | [0,972; 0,986] |
| Hà Nội | chiều dài | Bidir | 1,108 | 9,7% | 1,38% | 0,24 | 1,009 | [1,001; 1,018] |
| Hà Nội | thời gian | Bidir | 1,017 | 1,7% | 1,94% | −0,01 | 0,981 | [0,977; 0,985] |

Ba quan sát.

1. A* yếu đi vì heuristic, không phải vì bản thân "trọng số động": với trọng số giây, cận dưới hav/v_max (v_max = 76,5 km/h) lỏng hơn nhiều so với tốc độ đô thị thực tế 12–20 km/h, nên A* mở rộng gần như Dijkstra và chỉ còn thắng 1% truy vấn (trước đó 32–39%). Nếu có heuristic tốt hơn cho trọng số thời gian, bức tranh có thể khác; báo cáo chỉ kết luận cho cấu hình đang dùng.
2. Headroom sụp: oracle còn 1,017–1,035, tức h = 1,7–3,4%, nhỏ hơn ρ = 1,9–2,7%. Net 0,979–0,981 với CI không chứa 1, và φ ≈ 0 hoặc âm ở Hà Nội, nghĩa là mô hình không học được gì ở chế độ này.
3. Chính sách học theo trọng số chiều dài chạy trên trọng số thời gian cho net 0,855 (Đà Nẵng) và 0,710 (Hà Nội); chiều ngược lại 0,983 và 0,987. Đây là dịch chuyển nhãn — mô hình vẫn chọn A* trong khi A* đã mất ưu thế — nên kết luận là không chuyển được qua hàm trọng số, không phải "học lại thì luôn cứu được".

Kết luận. Trong thiết lập này, đổi hàm trọng số làm headroom co xuống dưới chi phí quyết định, nên bộ chọn không có lãi. Đây là một phản ví dụ cho giả thuyết "trọng số động cứu bộ chọn", không phải bằng chứng rằng mọi trọng số động đều như vậy. Bài học: phải đo headroom cho từng chế độ trọng số. ALT cũng cần bảng landmark tính cho đúng bộ trọng số (nếu trọng số chỉ tăng thì landmark free-flow vẫn là cận dưới hợp lệ, nhưng độ chặt giảm); ALT dưới trọng số thời gian chưa được đo trong báo cáo này và là hướng phát triển.

Hạn chế. Một bảng tốc độ giả định, hai đồ thị, một hàm trọng số tĩnh, đánh giá trên tập dev 3.000 truy vấn. Phép gộp chuỗi bậc 2 chỉ giữ lại một lớp đường cho mỗi cạnh gộp, nên thời gian là xấp xỉ. Đây là thí nghiệm phụ lục, không dùng để thay đổi kết quả chính.

## PHỤ LỤC B. DANH SÁCH ĐẶC TRƯNG

**Bảng B.1.** Danh mục đầy đủ các đặc trưng cấp truy vấn và cấp đồ thị (nguồn: `pipeline/features.py`, `pipeline/features_v2.py` và `pipeline/graph_features.py`)

| Nhóm | Tên cột | Số cột | Định nghĩa và ý nghĩa vật lý |
|---|---|---:|---|
| Hình học gốc | `euclidean_m`, `dx_m`, `dy_m`, `abs_dx`, `abs_dy` | 5 | Khoảng cách đường chim bay (mét) và độ lệch đông–tây, bắc–nam có dấu cùng trị tuyệt đối |
| Hình học logarit | `log_euclidean` | 1 | $\log(1 + euclidean\_m)$, tín hiệu độ đắt đơn điệu theo logarit khoảng cách truy vấn |
| Cấu trúc cục bộ (vô hướng) | `degree_src`, `degree_dst`, `deg_min`, `deg_max`, `deg_ratio`, `nb_deg_src`, `nb_deg_dst` | 7 | Bậc ra tại đỉnh nguồn/đích, cực tiểu, cực đại, tỉ số hai bậc và bậc ra trung bình của các đỉnh kề |
| Cấu trúc cục bộ (mét) | `edge_len_src`, `edge_len_dst` | 2 | Độ dài cạnh ra trung bình quanh đỉnh nguồn và đỉnh đích (mét) |
| Ước lượng số chặng | `hops_estimate` | 1 | Khoảng cách đường chim bay chia cho độ dài cạnh trung bình toàn đồ thị |
| Landmark sắp thứ tự | `lm_1` … `lm_16` | 16 | 16 cận dưới hai chiều $\max\big(d(L_k, t) - d(L_k, s),\ d(s, L_k) - d(t, L_k),\ 0\big)$, sắp giảm dần theo từng truy vấn |
| Landmark tổng hợp (mét) | `lb_max`, `lb_mean`, `lb_std` | 3 | Giá trị lớn nhất, trung bình và độ lệch chuẩn của 16 cận dưới landmark (mét) |
| Landmark tổng hợp (tỉ số) | `lb_over_euclid`, `euclid_over_lb`, `lb_hops` | 3 | Tỉ số `lb_max` trên `euclidean_m`, tỉ số nghịch đảo và ước lượng số chặng từ `lb_max` |
| Chuẩn hoá không phụ thuộc quy mô (`s_*`) | `s_euclid_over_diam` | 1 | Khoảng cách đường chim bay `euclidean_m` chia cho đường kính đường chéo vùng `g_diam_m` |
| Chuẩn hoá không phụ thuộc quy mô (`s_*`) | `s_log_hops` | 1 | $\log(1 + hops\_estimate)$, nén dải biến thiên số chặng giữa vùng nhỏ và vùng liên tỉnh |
| Chuẩn hoá không phụ thuộc quy mô (`s_*`) | `s_lm1_over_euclid` … `s_lm4_over_euclid` | 4 | Bốn cận dưới landmark mạnh nhất (`lm_1` đến `lm_4`) chia cho `euclidean_m` |
| Chuẩn hoá không phụ thuộc quy mô (`s_*`) | `s_lbmean_over_euclid` | 1 | Trung bình 16 cận dưới landmark `lb_mean` chia cho `euclidean_m` |
| Ngữ cảnh cấp đồ thị (`g_*`, vào mô hình) | `g_log_n` | 1 | Logarit tự nhiên của số đỉnh trong vùng đô thị ($\log n$) |
| Ngữ cảnh cấp đồ thị (`g_*`, vào mô hình) | `g_lbtight` | 1 | Trung vị `lb_over_euclid` trên 500 cặp đỉnh ngẫu nhiên cách nhau $\ge 100$ m (`seed = 7`) |
| Ngữ cảnh cấp đồ thị (`g_*`, vào mô hình) | `g_oneway_share` | 1 | Tỉ lệ cạnh có hướng không tồn tại cung chiều ngược lại trong đồ thị |
| Ngữ cảnh cấp đồ thị (`g_*`, vào mô hình) | `g_mean_edge_len` | 1 | Độ dài cạnh có hướng trung bình của toàn vùng đô thị (mét) |
| Ngữ cảnh cấp đồ thị (phụ trợ `graphfeat.json`) | `g_diam_m`, `g_deg3plus_share` | 2 | Đường chéo haversine của hộp tọa độ đỉnh (dùng chuẩn hoá `s_euclid_over_diam`) và tỉ lệ đỉnh bậc ra $\ge 3$ |

**Bảng B.2.** Thành phần cột của bốn biến thể đặc trưng `V0..V2` và tập con cổng tuyến tính `G2` (nguồn: `pipeline/features_v2.py` và `ml/freeze_v2.json`)

| Biến thể / thành phần | Số chiều | Các cột/nhóm cột được đưa vào theo đúng thứ tự trích xuất | Vai trò trong thực nghiệm |
|---|---:|---|---|
| `V0` | 38 | 6 cột hình học (`euclidean_m`..`log_euclidean`) + 10 cột cấu trúc cục bộ + `lm_1..lm_16` + 6 cột landmark tổng hợp | Biến thể đóng băng v1 (`freeze-v1`), đối chứng trên `hold1` và LOGO |
| `V1` | 18 | 11 cột vô hướng gốc (`degree_src`..`nb_deg_dst`, `hops_estimate`, `lb_over_euclid`, `euclid_over_lb`, `lb_hops`) + 7 cột `s_*` | Biến thể thuần tuý không phụ thuộc quy mô (loại bỏ mọi cột mét và `log_euclidean`) |
| `V1a` | 19 | 18 cột của `V1` + `log_euclidean` | Bổ sung tín hiệu quy mô logarit của khoảng cách truy vấn |
| `V2` | 23 | 19 cột của `V1a` + 4 cột ngữ cảnh đồ thị (`g_log_n`, `g_lbtight`, `g_oneway_share`, `g_mean_edge_len`) | Biến thể đóng băng chính thức của v2 (`freeze-v2`) |
| Cổng `G2` | 7 | `log_euclidean`, `lb_over_euclid`, `s_lm1_over_euclid`, `g_log_n`, `g_lbtight`, `g_oneway_share`, `g_mean_edge_len` | Tập con trích trực tiếp từ `V2` cho cổng hồi quy tuyến tính thuần NumPy |

---
