# BÁO CÁO ĐỒ ÁN CHUYÊN NGÀNH 2

## Xây dựng hệ thống chọn thuật toán tìm đường theo từng truy vấn trên mạng đường Việt Nam

Sinh viên thực hiện: Nguyễn Tùng Lâm – 23IT138; Đàm Thanh Phượng – 23IT219
Lớp: 23JIT – Khoa Khoa học Máy tính
Giảng viên hướng dẫn: TS. Đặng Đại Thọ
Trường: Đại học Công nghệ Thông tin và Truyền thông Việt–Hàn (VKU), Đại học Đà Nẵng
Học kỳ: 1, năm học 2026–2027

---

## TÓM TẮT

Báo cáo khảo sát việc chọn thuật toán tìm đường theo truy vấn (Dijkstra, A*, Bidirectional) trên bốn vùng đô thị OpenStreetMap Việt Nam cắt theo bbox ở v1 (`24.576`–`297.114` đỉnh) và chín vùng khảo sát ở v2 (bảy vùng hoạt động gồm bốn vùng cũ và ba vùng mới). Ở mốc v1 đóng băng (`hold1`, cổng 10 km, `51` µs), MLP `64–32` đạt tốc độ tăng ròng `1,089` ở `116.073` đỉnh (`1,048` theo `B_hold1`), `1,066` ở `297.114` đỉnh và `0,991`–`1,005` ở hai vùng nhỏ. Ở mốc xác nhận v2 bảo thủ (`hold2`/`hold2u`, chi phí `108,8347` + `3,095` µs, lấy số thấp hơn giữa `B_dev` và `B_hold`), cả ba vùng trên `80.000` đỉnh đều đạt lãi ròng có ý nghĩa thống kê (`1,041`/`1,046` ở TP. Hồ Chí Minh, `1,040`/`1,070` ở Hà Nội mở rộng, `1,028`/`1,051` ở Bắc Bộ), còn bốn vùng $\le 50.909$ đỉnh đạt `0,979`–`0,997`. Thay cổng 10 km bằng cổng tuyến tính `G2` (`3,095` µs) tăng trung bình `+0,0142` (nội vùng) và `+0,0258` (chuyển giao). Huấn luyện gộp LOGO trên đặc trưng `V2` chuyển giao thành công (`1,003` ở `F100`, `1,008` ở `F+(300)` so với `0,820`–`0,962` ở v1). Với mẫu thử `300` truy vấn, bộ dự báo `P2` thắng đối chứng (`MAE = 0,0200`, chính xác quyết định `92,9%`), còn `P1` đạt `100,0%` chính xác quyết định nhưng `MAE = 0,0320` chưa thắng hằng `1,00`. Dưới trọng số động, `alt_fresh` luôn áp đảo (`5,33×`–`7,69×` A*, `0/6` tổ hợp có lãi), còn `alt_stale` thua Bidirectional `1,59×`–`1,87×` ở giờ cao điểm.

---

## MỞ ĐẦU

### 1. Lý do chọn đề tài

Tìm đường ngắn nhất là một bài toán nền tảng của khoa học máy tính và là phần lõi của các ứng dụng bản đồ. Khi mạng đường được biểu diễn thành đồ thị có trọng số không âm, nhiều thuật toán cùng cho đáp án đúng cho một cặp điểm đi–đến. Tuy vậy, thời gian chạy của các thuật toán này thay đổi theo từng truy vấn, nên không thuật toán nào nhanh nhất cho mọi truy vấn.

Dijkstra duyệt các đỉnh theo thứ tự khoảng cách tăng dần từ điểm đi. Thuật toán này ổn định và không phải tính thêm đại lượng nào ngoài khoảng cách, nên chi phí khởi tạo thấp. A* dùng một hàm ước lượng khoảng cách còn lại (heuristic) để mở rộng ít đỉnh hơn, nhưng mỗi đỉnh phải tốn thêm công tính heuristic, và lợi thế giảm đi khi đường thực tế quanh co so với đường chim bay. Bidirectional Dijkstra tìm đồng thời từ điểm đi và điểm đến, mỗi phía chỉ mở rộng một vùng có bán kính bằng khoảng một nửa, nên thường nhanh hơn ở cự ly trung bình, nhưng phải duy trì hai hàng đợi ưu tiên.

Các thư viện định tuyến phổ biến như OSRM, GraphHopper hay pgRouting thường dùng một thuật toán hoặc một cấu hình tiền xử lý cố định cho toàn hệ thống [8][9][10][12]. Cách làm này đơn giản và dễ vận hành, nhưng không tận dụng được việc mỗi truy vấn có thể hợp với một thuật toán khác nhau. Ngược lại, lĩnh vực algorithm selection (chọn thuật toán theo từng bài toán cụ thể) đã chỉ ra rằng một mô hình học máy nhẹ có thể chọn thuật toán tốt hơn một lựa chọn cố định, khi đặc trưng của bài toán được trích xuất đầy đủ [1][2].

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

Thứ nhất, đề tài thiết lập một quy trình đo benchmark C++17 có kiểm soát nhiễu hệ thống trên bảy trong số chín vùng đô thị cắt theo bbox từ OpenStreetMap Việt Nam. Giao thức đo kết hợp cơ chế khoá cách ly tiến trình nền, ép chế độ nguồn điện hiệu năng cao, phép đo kiểm chứng đầu–cuối cửa sổ (canary) để loại bỏ các phiên có độ trôi vượt ngưỡng, chẩn đoán lệch phiên đo giữa các đợt thu thập dữ liệu, cùng kỷ luật đóng băng cấu hình hai lần độc lập (`freeze-v1` và `freeze-v2`) trước khi sinh các tập kiểm tra cuối.

Thứ hai, đề tài xây dựng hệ thống đặc trưng không phụ thuộc quy mô kết hợp ngữ cảnh cấp đồ thị cho bài toán chọn thuật toán tìm đường trên mạng có hướng. Các cận dưới từ 16 landmark hai chiều được chuẩn hoá theo khoảng cách đường chim bay còn khoảng cách đường chim bay được chia cho đường chéo hộp giới hạn. Các tỉ số này được ghép với các bất biến vĩ mô của mạng đường để huấn luyện bộ chọn gộp trên nhiều vùng đô thị và đánh giá khả năng chuyển giao bằng giao thức bỏ-một-đồ-thị (LOGO) ở cả chế độ không dùng nhãn đích cho bộ chọn lẫn chế độ hiệu chỉnh ít mẫu đích.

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


Dijkstra [3]. Duy trì tập đỉnh đã chốt và hàng đợi ưu tiên theo khoảng cách tạm thời; mỗi bước lấy đỉnh có khoảng cách nhỏ nhất, chốt nó và nới lỏng các cạnh ra. Với heap nhị phân, độ phức tạp là $O((|V| + |E|)\log|V|)$. Dijkstra đúng với trọng số không âm, không phụ thuộc heuristic, nhưng mở rộng theo hình tròn nên có thể duyệt nhiều đỉnh không cần thiết.

A*. Là mở rộng của Dijkstra có thêm hàm ước lượng (heuristic) $h(v)$ xấp xỉ khoảng cách còn lại từ $v$ đến $t$, sắp xếp hàng đợi ưu tiên theo khóa $f(v) = g(v) + h(v)$ [15]. Nếu $h$ thỏa tính chất không vượt quá khoảng cách thật (admissible) và nhất quán theo từng cạnh (consistent, tức $h(u) \le w(u, v) + h(v)$), A* đảm bảo tìm được lời giải tối ưu mà không cần mở lại đỉnh đã chốt. Trong mạng đường với trọng số chiều dài, heuristic tự nhiên là khoảng cách đường chim bay; cận dưới càng sát khoảng cách thật thì số đỉnh mở rộng càng giảm, nhưng chi phí lượng giác ở mỗi bước nới lỏng cạnh và hệ số đường vòng lớn trên mạng thực tế có thể làm suy giảm lợi thế này.

Bidirectional Dijkstra. Chạy đồng thời hai tìm kiếm từ $s$ và từ $t$ trên đồ thị và đồ thị đảo, ghi nhận đường ứng viên khi hai vùng gặp nhau. Điều kiện dừng đúng là khi tổng khóa nhỏ nhất của hai hàng đợi không nhỏ hơn độ dài đường đi tốt nhất đã tìm được; ứng viên tốt nhất có thể đi qua một đỉnh chung hoặc qua một cạnh nối hai phía. Về lý thuyết, thuật toán thường giảm số đỉnh mở rộng so với Dijkstra một phía, nhưng phải trả chi phí quản lý hai hàng đợi và hai mảng khoảng cách.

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

- Per-instance selection: mỗi bài toán là một instance độc lập, ví dụ một công thức SAT. SATzilla [4] chọn bộ giải dựa trên đặc trưng của từng bài toán. ASlib [5] là thư viện các bài toán chuẩn để đánh giá bộ chọn.
- Per-query selection: mỗi instance là một truy vấn trên cùng một đồ thị. Đặc trưng không chỉ đến từ đồ thị mà còn từ cặp nguồn–đích, nên mô hình có thể học được rằng trên cùng một vùng đô thị, truy vấn ngắn và truy vấn dài cần thuật toán khác nhau.

Đề tài đi theo họ thứ hai. Với mỗi truy vấn $x = (G, s, t)$, gọi $T(a, x)$ là thời gian chạy thực tế của thuật toán $a \in A$. Nhãn huấn luyện tối ưu là $a^* = \arg\min_{a \in A} T(a, x)$, và mục tiêu của bộ chọn là dự đoán thuật toán tiệm cận hiệu năng của $a^*$ chỉ từ các đặc trưng trích xuất trước khi chạy thuật toán tìm đường.

Algorithm selection có nền tảng từ mô hình trừu tượng của Rice [1] và được hệ thống hóa toàn diện trong khảo sát của Kerschke và cộng sự [2]. Các hệ thống chuẩn như SATzilla [4] và thư viện benchmark ASlib [5] đều nhấn mạnh nguyên tắc đánh giá bộ chọn bằng tổng chi phí hoặc thời gian thực thi thực tế thay vì độ chính xác phân loại thuần túy, bởi sai lầm giữa hai thuật toán có thời gian chạy xấp xỉ nhau hầu như không gây thiệt hại trong khi chọn nhầm vào thuật toán suy biến ở đuôi phân phối có thể làm tăng độ trễ gấp nhiều lần.

Khi mở rộng bài toán chọn thuật toán theo truy vấn sang huấn luyện gộp và chuyển giao qua nhiều miền đồ thị đường bộ khác nhau (cross-domain / cross-graph selection), thách thức cốt lõi nằm ở sự dịch chuyển phân phối đặc trưng và phân phối nhãn giữa các vùng đô thị [2][5][11][16]. Các đặc trưng mang đơn vị vật lý tuyệt đối (như khoảng cách đường chim bay hay cận dưới landmark tính bằng mét) gắn chặt ranh giới phân lớp với kích thước không gian của vùng huấn luyện: cùng một truy vấn dài 12 km là truy vấn xuyên biên ở vùng đô thị 25.000 đỉnh nhưng chỉ là truy vấn tầm trung ở vùng liên tỉnh 300.000 đỉnh. Ngược lại, nếu loại bỏ hoàn toàn quy mô để chỉ giữ các tỉ số hình học vô hướng, bộ chọn lại mất thông tin về số chặng đường tuyệt đối và độ đắt thời gian của truy vấn, vốn là đại lượng quyết định xem lợi thế mở rộng ít đỉnh của A* có bù được chi phí tính heuristic và chi phí suy luận mô hình hay không, đồng thời thuật toán mặc định tốt nhất của mỗi vùng cũng thay đổi theo cấu trúc tô-pô như tỉ lệ đường một chiều hay độ dài đoạn đường trung bình.

### 1.4. Học máy cho bài toán tìm đường
Hướng dùng học máy cho bài toán tìm đường được chia làm hai nhánh: chọn thuật toán trong một portfolio, hoặc thay đổi bên trong thuật toán. Đề tài đi theo nhánh thứ nhất.

- xAI-for-SPP (2025) benchmark chín thuật toán tìm đường trên đồ thị ngẫu nhiên, hình học và thực tế, sau đó dùng SHAP và học máy để chọn thuật toán cho cả đồ thị dựa trên đặc trưng của đồ thị [11].
- Dùng ML để tăng tốc Dijkstra: một số nghiên cứu dự đoán khoảng cách hoặc cắt tỉa cạnh bằng mô hình học, tức thay đổi bên trong thuật toán thay vì chọn trong portfolio.


### 1.5. Engine định tuyến trong công nghiệp


OSRM dùng Contraction Hierarchies (CH) hoặc Multi-Level Dijkstra (MLD); GraphHopper hỗ trợ CH và ALT (A* with Landmarks); pgRouting cung cấp Dijkstra, A* và Bidirectional Dijkstra dưới dạng các hàm truy vấn cơ sở dữ liệu không gian [8][9][10][12]. Các hệ thống này thường cố định một chiến lược định tuyến cho từng chế độ vận hành thay vì dùng mô hình học máy chọn thuật toán theo từng truy vấn, và chưa công bố bộ số liệu đối chiếu theo từng truy vấn trên các vùng đô thị Việt Nam.

Trong nhóm thuật toán có tiền xử lý nhẹ, ALT chọn trước một tập đỉnh mốc (landmark), tính sẵn khoảng cách ngắn nhất hai chiều giữa mọi đỉnh với từng mốc trên trọng số cơ sở $w$, rồi dùng bất đẳng thức tam giác để sinh cận dưới cho A* [8]. Một tính chất quan trọng khi vận hành dưới giao thông động là bảng landmark tính trên trạng thái đường thông thoáng $w$ vẫn giữ nguyên tính hợp lệ và tính nhất quán khi mạng đường chuyển sang trạng thái ùn tắc hoặc sự cố cục bộ có trọng số mới $w'$ chỉ tăng trên mọi cạnh ($w'(u, v) \ge w(u, v) \ge 0$). Thật vậy, với cận dưới $h_{stale}(u) = \max_k \max\big(0,\ d_w(L_k, t) - d_w(L_k, u),\ d_w(u, L_k) - d_w(t, L_k)\big)$, bất đẳng thức tam giác trên $w$ bảo đảm hiệu giá trị giữa hai đầu mỗi cạnh $(u, v) \in E$ luôn bị chặn bởi $w(u, v)$, cho chứng minh một dòng:

$$h_{stale}(u) - h_{stale}(v) \le w(u, v) \le w'(u, v)$$

Kết hợp với $h_{stale}(t) = 0$, việc cộng dồn bất đẳng thức trên dọc theo đường đi ngắn nhất dưới $w'$ suy ra $h_{stale}(s) \le d_{w'}(s, t)$, nghĩa là ALT dùng landmark lỗi thời vẫn đảm bảo tìm đúng đường đi tối ưu mà không cần tính lại bảng mốc ngay lập tức, dù độ chặt của cận dưới sẽ suy giảm theo mức độ ùn tắc.

### 1.6. Truy vấn nhóm và điểm hẹn


Bài toán tìm điểm hẹn cho nhiều người là một dạng group nearest neighbor (GNN), được nghiên cứu từ đầu những năm 2000 [13]: cho một tập điểm truy vấn (vị trí của từng người) và một tập ứng viên (địa điểm), tìm ứng viên tối thiểu hóa tổng hoặc cực đại khoảng cách. Biến thể "công bằng" tối thiểu hóa thời gian của người thiệt nhất. Với $k$ người và $m$ ứng viên, một lần gợi ý cần $k \times m$ truy vấn tìm đường – đây là workload mà chọn thuật toán theo từng truy vấn có thể có lợi, và là hướng mở rộng của demo.

### 1.7. Chi phí quyết định và cổng gọi mô hình


Mô hình có thể sai. Trong định tuyến, một lựa chọn sai không làm kết quả sai (cả ba thuật toán đều đúng) nhưng làm truy vấn chậm hơn. Có hai cách giới hạn rủi ro này.

Cách thứ nhất là từ chối theo độ tin cậy (selective prediction) [6][7]: nếu xác suất cao nhất mà mô hình gán cho một thuật toán nhỏ hơn ngưỡng τ thì không dùng lựa chọn đó mà quay về thuật toán fallback. Đánh đổi được mô tả bằng đường cong risk–coverage: tăng $\tau$ thì coverage giảm nhưng rủi ro trên phần đã quyết định cũng giảm. Cách này phù hợp khi mô hình có xác suất hiệu chuẩn tốt.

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

So với kiến trúc ban đầu, phiên bản hoàn thiện bổ sung hai lớp bảo vệ ở Tầng 2 gồm cơ chế khoá đo liên tiến trình (`scripts/lock.ps1`) và phép đo kiểm chứng canary đầu–cuối mỗi cửa sổ (`scripts/bench_canary.py` phối hợp với `scripts/run_bench_batch.ps1`). Hai lớp này ngăn các tác vụ nặng chạy song song làm biến dạng thời gian chạy ở thang mili-giây và tự động đánh dấu vô hiệu những phiên đo có độ trôi lớn. Tầng giao diện lập trình FastAPI gọi lại trực tiếp binary C++17 và hàm trích đặc trưng dùng trong huấn luyện, bảo đảm sự đồng nhất giữa môi trường thực nghiệm và môi trường minh họa.

### 2.3. Dữ liệu

Nguồn dữ liệu và tiền xử lý. Toàn bộ mạng đường được trích xuất từ tệp OpenStreetMap Việt Nam định dạng `.osm.pbf` tải từ Geofabrik theo giấy phép ODbL [14]. Do các dịch vụ truy vấn trực tuyến Overpass và Nominatim bị giới hạn trong môi trường thực nghiệm, nhóm sử dụng thư viện `pyrosm` đọc trực tiếp tệp PBF cục bộ và cắt theo hộp giới hạn kinh vĩ độ (`lon_min, lat_min, lon_max, lat_max`) thay cho hàm truy vấn theo ranh giới hành chính của OSMnx. Vì vậy, mỗi đồ thị trong báo cáo được gọi chính xác là một vùng đô thị cắt theo bbox, không đồng nhất với toàn bộ địa giới hành chính của tỉnh hay thành phố cùng tên.

Quy trình dựng mỗi vùng đô thị thực hiện ba bước tất định trong `pipeline/build_graph.py`. Bước một lọc mạng đường dành cho xe cơ giới (`network_type="driving"`), áp dụng quy tắc chiều đi `oneway` của OpenStreetMap, gộp các chuỗi đỉnh trung gian bậc hai thành một cung duy nhất và chỉ giữ cạnh có trọng số nhỏ nhất nếu xuất hiện cạnh song song. Bước hai trích xuất thành phần liên thông mạnh (SCC) lớn nhất để bảo đảm mọi cặp nguồn–đích đều tồn tại đường đi có hướng; với các vùng vượt quá 150.000 đỉnh, phép tìm SCC chuyển từ NetworkX sang `scipy.sparse.csgraph` cài đặt bằng C để giữ thời gian dựng dưới một phút. Bước ba đánh lại chỉ số đỉnh liên tục từ $0$ đến $n - 1$ và xuất các tệp `nodes.csv`, `edges.csv`, `graph.json`. Sau đó, lệnh `landmarks` của chương trình C++ tạo bảng khoảng cách hai chiều tới 16 landmark chọn bằng thuật toán lấy mẫu điểm xa nhất (farthest-point sampling).

Trọng số cạnh và tính hợp lệ của heuristic. Trong toàn bộ bài toán chính, trọng số mỗi cạnh có hướng là thuộc tính chiều dài thực `length` (mét) do `pyrosm` trả về và đã được cộng dồn dọc theo chuỗi đoạn đường gộp bậc hai, không phải khoảng cách đường chim bay (haversine) tính lại giữa hai đỉnh đầu mút. Vì `pyrosm` tích lũy chiều dài trên mặt ellipsoid WGS84 trong khi hàm heuristic của A* trong binary C++17 tính khoảng cách đường tròn lớn trên mặt cầu bán kính $R = 6.371$ km, nhóm kiểm tra tỉ số $r$ giữa `length` và khoảng cách haversine trên tập cạnh của bốn đồ thị v1: giá trị nhỏ nhất đo được nằm trong khoảng $r_{\min} = 0,9994$–$0,9997$, tức chiều dài cạnh nhỏ hơn công thức mặt cầu tối đa 0,06%. Do đó, tính chấp nhận được của heuristic không được bảo đảm chỉ từ tỉ số này. Kết quả kiểm tra thực nghiệm được nêu ở Mục 3.1.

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

Bốn loại tập truy vấn và quy tắc sinh. Kịch bản `pipeline/generate_queries.py` rút ngẫu nhiên một bể ứng viên gồm $40 \times N$ cặp đỉnh phân biệt, loại bỏ mọi cặp có khoảng cách đường chim bay dưới 100 m để tránh truy vấn tầm thường và khử trùng lặp theo cặp không thứ tự $\{\min(s, t), \max(s, t)\}$. Công cụ hỗ trợ hai chế độ lấy mẫu thông qua tham số `--mode`: chế độ phân tầng `stratified` (mặc định, giữ tương thích từng byte với v1) áp hạn ngạch mục tiêu 30% tầng gần (`near`, $< 2$ km), 40% tầng trung bình (`mid`, $2$–$10$ km) và 30% tầng xa (`far`, $> 10$ km), tự động bù từ phần dư ứng viên khi mạng liên tỉnh thưa như `vn_north` thiếu cặp ngắn (làm tỉ lệ tầng xa thực tế trên `dev` của `vn_north` đạt 49,4%); trong khi chế độ ngẫu nhiên đều `uniform` rút không hoàn lại trực tiếp từ bể cặp hợp lệ không áp hạn ngạch mục tiêu tầng, phản ánh phân phối khoảng cách tự nhiên của từng vùng. Bốn loại tập truy vấn tách biệt được sử dụng trong đề tài được tóm tắt ở Bảng 2.2, trong đó `hold2` và `hold2u` chỉ được sinh sau thời điểm gắn thẻ đóng băng `freeze-v2` và được kiểm định bằng `scripts/s09_hold2_tools.py` để bảo đảm 0 cặp không thứ tự trùng với `dev`, `hold1` hay trùng chéo lẫn nhau.

**Bảng 2.2.** Bốn loại tập truy vấn và vai trò trong quy trình thực nghiệm (nguồn: `docs/PIPELINE_FREEZE_V2.md`)

| Ký hiệu tập | Phạm vi vùng | Cỡ mẫu / vùng | Seed | Chế độ sinh (`--mode`) | Thời điểm sinh và vai trò sử dụng |
|---|---|---:|---:|---|---|
| `dev` | 9 vùng đã dựng (7 vùng `ALL` dùng cho ML) | 3.000 | 42 | `stratified` (mục tiêu 30/40/30) | Sinh từ đầu; huấn luyện mô hình, chạy LOGO chọn biến thể và cổng, rút mẫu thử dự báo hoà vốn |
| `hold1` | 4 vùng cũ (`OLD`) | 2.000 | 2027 | `stratified` (mục tiêu 30/40/30) | Sinh sau `freeze-v1`; giữ kết quả đóng băng v1 và kiểm tra tái hiện lịch sử |
| `hold2` | 7 vùng hoạt động (`ALL`) | 2.000 | 3031 | `stratified` (mục tiêu 30/40/30) | Chỉ sinh sau `freeze-v2`; tập kiểm tra cuối chính thức theo cơ cấu phân tầng |
| `hold2u` | 7 vùng hoạt động (`ALL`) | 1.000 | 3032 | `uniform` (tự nhiên) | Chỉ sinh sau `freeze-v2`; tập kiểm tra cuối độc lập với cơ cấu thiết kế 30/40/30 |

### 2.4. Giao thức benchmark

Đo thời gian thực thi ở mức truy vấn đơn lẻ. Trình đo `benchmark/src` được cài đặt bằng C++17 (biên dịch với cờ tối ưu `-O2 -DNDEBUG`, chạy đơn luồng), biểu diễn đồ thị bằng cấu trúc hàng thưa nén (CSR) đồng thời cho cả chiều thuận và chiều nghịch để Bidirectional Dijkstra và phép kiểm tra landmark không chịu chi phí cấp phát động. Đồng hồ đo sử dụng `std::chrono::steady_clock` theo quy trình sáu bước: (1) nạp đồ thị và bảng landmark một lần duy nhất vào bộ nhớ cho toàn bộ tệp truy vấn, tách thời gian nạp khỏi thời gian tìm đường; (2) chạy một lượt khởi động (warm-up) không ghi nhận kết quả cho mỗi thuật toán; (3) đo 11 lần lặp độc lập trên từng truy vấn và lấy giá trị trung vị làm thời gian đại diện nhằm kháng nhiễu đột biến của hệ điều hành; (4) xoay vòng thứ tự gọi các thuật toán qua từng lần lặp để triệt tiêu thiên lệch bộ nhớ đệm (cache); (5) ghi nhận đầy đủ thời gian chạy (`runtime_ms`), số đỉnh mở rộng (`nodes_expanded`) và độ dài đường đi (`path_length_m`); và (6) chạy chế độ `verify` đối chiếu độ dài đường đi của mọi thuật toán với Dijkstra trong dung sai số thực $10^{-6}$. Để bảo toàn tuyệt đối tệp thực thi v1 đã đóng băng (`routepick_bench.exe`), các mở rộng dòng lệnh phục vụ thí nghiệm 5 thuật toán ALT được biên dịch ra tệp riêng `routepick_bench_v2.exe` và đã được kiểm chứng tương đương thời gian thực thi xen kẽ thiết kế đối xứng ABBA với độ lệch ghép cặp dưới 1% (đạt ngưỡng $\le 5\%$ đăng ký trước trong `docs/results/exe_equivalence.md`).

Khoá đo cách ly tiến trình và kiểm soát nguồn điện. Vì một truy vấn tìm đường trên đồ thị 25.000–300.000 đỉnh chỉ kéo dài từ 0,1 đến 10 ms, bất kỳ tác vụ nền nặng CPU hay băng thông bộ nhớ nào chạy đồng thời đều có thể làm đảo nhãn thuật toán nhanh nhất. Để giải quyết vấn đề này, đề tài thiết lập cơ chế khoá phối hợp liên phiên trong `scripts/lock.ps1` kết hợp trình chạy lô `scripts/run_bench_batch.ps1`. Mọi công việc tiêu tốn CPU nhưng không đo giờ (dựng đồ thị, huấn luyện mô hình, biên dịch C++, chạy kiểm tra đúng đắn) bắt buộc giữ khoá chia sẻ `.heavy_lock.<phiên>`, khoá này tự động chờ nếu đang có phiên đo thời gian. Ngược lại, mọi phép đo thời gian phải xin khoá độc quyền `.bench_lock`: trình điều phối xếp hàng tuần tự sau phiên đo trước, đợi toàn bộ khoá `.heavy_lock.*` giải phóng, theo dõi cho tới khi tải CPU toàn hệ thống duy trì dưới ngưỡng rảnh liên tục, kiểm tra máy đang cắm nguồn điện xoay chiều (AC) chứ không chạy pin, và chuyển cấu hình nguồn Windows sang chế độ hiệu năng cao (`SCHEME_MIN`) trong suốt cửa sổ đo trước khi khôi phục trạng thái cũ.

Kiểm định canary đầu–cuối cửa sổ đo. Ngay sau khi khóa độc quyền được thiết lập và ngay trước khi đóng cửa sổ đo, `run_bench_batch.ps1` tự động gọi `scripts/bench_canary.py` trên một tập chuẩn cố định gồm 200 truy vấn rút từ vùng Hà Nội (`seed = 99`, đo 11 lần lặp cho ba thuật toán cơ bản). Phép đo đối chứng này thực hiện hai kiểm tra: nếu trung vị thời gian chạy của bất kỳ thuật toán nào ở cuối cửa sổ lệch quá 10% so với đầu cửa sổ (ngưỡng trôi nội phiên `INTRA_DRIFT_LIMIT = 0,10`, thường xảy ra khi bộ xử lý máy tính xách tay bị hạ xung do tích nhiệt sau nhiều phút chạy liên tục), toàn bộ cửa sổ đo bị gắn cờ không hợp lệ (`valid = false`) trong sổ nhật ký `data/benchmarks/_manifest.jsonl` và bắt buộc phải đo lại sau khi máy nguội; đồng thời nếu số đo lệch quá 15% so với mốc chuẩn lịch sử (`_canary_baseline.json`), hệ thống phát cảnh báo lệch liên phiên. Mỗi dòng nhật ký trong `_manifest.jsonl` lưu kèm mã commit Git, mã băm SHA256 của tệp thực thi, cấu hình nguồn điện và độ trôi canary để phục vụ kiểm toán truy vết.

Phương pháp chẩn đoán lệch phiên đo (session drift). Ở phiên bản v1, tập phát triển `dev` và tập kiểm tra `hold1` được đo ở hai phiên cách nhau nhiều giờ để tránh tinh chỉnh trên cùng phiên chạy. Nhằm kiểm tra xem sự thay đổi trạng thái nhiệt và tải nền giữa hai thời điểm đo có gây dịch chuyển bất đối xứng giữa các thuật toán hay không (chẳng hạn Bidirectional Dijkstra dùng hai hàng đợi và duyệt hai mảng đồ thị nên nhạy với băng thông bộ nhớ đệm L3 hơn A*), nhóm xây dựng giao thức chẩn đoán trong `scripts/session_drift.py` (phương pháp ghi tại `docs/results/session_drift.md`, kết quả định lượng trình bày tại Chương 3). Giao thức này rút cố định 300 truy vấn trên mỗi tập `dev` và `hold1` của vùng nghi vấn cùng các vùng đối chứng, đo lại đồng thời cả hai tập ngay trong cùng một cửa sổ thăm dò S01 có canary vượt ngưỡng, rồi so sánh tỉ số thời gian chạy ghép cặp từng truy vấn, tỉ lệ lật nhãn thuật toán nhanh nhất và thứ tự tổng thời gian của baseline cố định so với dữ liệu gốc. Dựa trên cơ chế này, giao thức thu thập dữ liệu đánh giá cuối quy định các cửa sổ đo dài phải được chia nhỏ theo từng vùng đô thị kèm thời gian nghỉ hạ nhiệt, đồng thời chèn thêm một tập đối chứng gồm 500 truy vấn `dev` (`query_id` chia hết cho 6) đo xen kẽ ngay trong cửa sổ đo `hold2` (`dev500_in_hold2_window`) để giám sát trực tiếp độ ổn định nhãn giữa tập huấn luyện và tập đánh giá cuối.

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

1. Chế độ Z0 không dùng nhãn vùng đích để huấn luyện MLP và bộ ước lượng thuật toán mặc định. Thuật toán mặc định dưới cổng `baseline_hat` được ước lượng bằng cách huấn luyện ba mô hình hồi quy `HistGradientBoostingRegressor` dự đoán $\log(1 + T_a)$ trên `18.000` mẫu gộp của 6 vùng nguồn rồi chọn thuật toán có tổng thời gian dự đoán nhỏ nhất trên bảng đặc trưng của vùng đích; các truy vấn mở cổng do MLP gộp nguồn quyết định. Các chế độ dùng chung cổng G2 đã đóng băng, được học từ dev của cả bảy vùng, kể cả vùng đích.
2. Chế độ `F100` (Headline chuyển giao — mẫu thử 100 truy vấn chỉ chọn mặc định): hoán vị tất định tập `dev` của vùng đích bằng `seed = 5` và chỉ dùng thời gian chạy của `100` truy vấn đầu tiên để tìm thuật toán có tổng thời gian thực tế nhỏ nhất làm `baseline_hat`, trong khi bộ phân loại MLP giữ nguyên trọng số huấn luyện từ 6 vùng nguồn mà không huấn luyện lại.
3. Chế độ `F+(N)` (Hiệu chỉnh gộp bổ sung mẫu đích): sử dụng cùng hoán vị tất định của tập `dev` vùng đích (`seed = 5`), lấy $N \in \{300, 1000, 3000\}$ truy vấn đầu tiên vừa để xác định `baseline_hat` vừa gộp chung vào `18.000` mẫu nguồn để huấn luyện lại MLP (`seed = 42`). Toàn bộ $N$ mẫu bổ sung đều rút từ tập `dev` của vùng đích, giữ nguyên tính độc lập tuyệt đối của các tập kiểm tra cuối `hold2` và `hold2u`.

### 2.7. Baseline và độ đo

Hai mốc baseline cố định và quy tắc headline bảo thủ. Trong bài toán tối ưu tổng thời gian phục vụ của hệ thống định tuyến, mốc so sánh tự nhiên là thuật toán cố định có tổng thời gian chạy nhỏ nhất trên tập truy vấn, không phải thuật toán về nhất ở nhiều truy vấn đơn lẻ nhất (hai tiêu chí này có thể khác nhau khi một thuật toán thắng đa số truy vấn ngắn nhưng chịu đuôi trễ rất nặng ở một số truy vấn dài). Hơn nữa, khi hai thuật toán dẫn đầu có tổng thời gian sát nhau hoặc chịu lệch phiên đo giữa các đợt thu thập dữ liệu, thuật toán có tổng thời gian nhỏ nhất trên tập phát triển `dev` có thể khác với thuật toán có tổng thời gian nhỏ nhất trên tập kiểm tra độc lập. Để loại bỏ hoàn toàn sự mập mờ định nghĩa có thể làm đẹp số liệu, đề tài định nghĩa tường minh và tách biệt hai mốc baseline cố định cho mỗi vùng đô thị:

- `B_dev`: thuật toán cố định $a \in A$ có tổng thời gian thực thi nhỏ nhất trên tập phát triển `dev` của vùng đô thị đó. Đây là thuật toán mặc định khả thi mà hệ thống biết trước và sử dụng ở nhánh đóng cổng khi triển khai thực tế.
- `B_hold`: thuật toán cố định $a \in A$ có tổng thời gian thực thi nhỏ nhất tính trực tiếp trên chính tập kiểm tra đang được chấm điểm (`hold1`, `hold2` hoặc `hold2u`), đại diện cho lựa chọn cố định hậu nghiệm mạnh nhất trên tập đánh giá đó.

Trong khi các bảng kết quả đóng băng v1 (`hold1`) được giữ nguyên làm mốc lịch sử và được bổ sung thêm cột đối chiếu theo `B_hold`, toàn bộ đánh giá xác nhận v2 báo cáo song song tốc độ tăng ròng theo cả hai mốc và áp dụng quy tắc headline bảo thủ đã đăng ký trước trong `ml/freeze_v2.json` — luôn lấy giá trị thấp hơn trong hai số làm kết quả chính thức của mỗi vùng:

$$net_{headline} = \min\big(net(B_{dev}),\ net(B_{hold})\big)$$

Chi phí quyết định thực tế. Thời gian tìm đường của chính sách chọn bắt buộc phải cộng thêm chi phí tính toán mà bộ chọn tiêu tốn trước khi gọi thuật toán tìm đường. Ở cấu hình đóng băng v1 (`hold1`), chi phí quyết định được cố định là $c = 51$ µs cho mỗi lần mở cổng gọi mô hình (gồm 3 µs trích đặc trưng và 48,1 µs suy luận ONNX một dòng trên CPU đơn luồng, lấy trung vị của 7 vòng × 300 lần đo) và chi phí kiểm tra cổng khoảng cách bằng 0. Ở đợt đóng băng v2 (`scripts/measure_overhead_v2.py`, `docs/results/overhead_v2.json`), toàn bộ chi phí được đo lại trong cửa sổ khoá độc quyền khi CPU rảnh trên vùng Hà Nội: độ trễ suy luận ONNX một dòng của biến thể `V2` (23 cột) giảm xuống còn `42,7827` µs, nhưng phép đo v2 tính gộp đầy đủ cả chi phí khởi tạo và sao chép bảng `pandas.DataFrame` của chuỗi `CityContext.features` cộng `add_v2_columns` trên lô 300 truy vấn là `66,0520` µs/truy vấn, đưa tổng chi phí mô hình và đặc trưng lên $c = 108,8347$ µs mỗi lần mở cổng (lệch quá ngưỡng 20% so với 51 µs). Tuân thủ quy tắc đăng ký trước `D8`, toàn bộ đánh giá v2 áp dụng mức phạt bảo thủ $c = 108,8347$ µs cho mỗi truy vấn mở cổng gọi mô hình, cộng thêm chi phí đánh giá cổng tuyến tính `G2` là $c_{gate} = 3,095$ µs tính trên mọi truy vấn (riêng phép kiểm tra tái hiện v1 trên `hold1` vẫn giữ đúng $51$ µs của cấu hình v1). Phí cổng bằng 0 với G0 và G1. Với G2, 3,095 µs là thời gian tính cổng trên vector có sẵn ở S08.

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
- Cổng tuyến tính học từ phân tích hoà vốn (`G2` — được chọn và đóng băng ở v2 dưới cấu hình `G2_pooled`): xuất phát từ điều kiện hoà vốn $\varphi \cdot h > c / T_{base}$, một truy vấn đơn lẻ chỉ kỳ vọng bù đắp được chi phí gọi mô hình $c$ khi thời gian chạy của thuật toán mặc định vượt ngưỡng hoà vốn $θ = c / (\hat\varphi \cdot \hat h)$ (quy ước $θ = +∞$, tức luôn đóng cổng, nếu $\hat\varphi \le 0$ hoặc $\hat h \le 0$). Để tránh gọi thêm một mô hình phức tạp làm triệt tiêu ý nghĩa tiết kiệm của cổng, `G2` sử dụng hồi quy tuyến tính chuẩn hoá Ridge trên đúng 7 đặc trưng rẻ sẵn có trong biến thể `V2` (`log_euclidean`, `lb_over_euclid`, `s_lm1_over_euclid`, `g_log_n`, `g_lbtight`, `g_oneway_share`, `g_mean_edge_len`) nhằm ước lượng $\log T_{base}(x)$ chỉ bằng một phép chuẩn hoá z-score và tích vô hướng thuần NumPy, mở cổng khi và chỉ khi giá trị thời gian dự đoán $\hat T_{base}(x)$ vượt ngưỡng đóng băng $θ = 1,5779$ ms (hiệu chỉnh từ dữ liệu gộp `dev` tại phiên S07 với c = 0,051 ms). Bên cạnh `G2`, nhóm cũng thử nghiệm cổng tuyến tính `G3` hồi quy trực tiếp lượng thời gian tiết kiệm tuyệt đối $g(x) = T_{base}(x) - T_{oracle}(x)$ để so với ngưỡng $c$.

Theo quy tắc chấp nhận đăng ký trước tại `docs/results/decision_gate.md` (ứng viên cổng học được phải có thời gian tính cổng đơn dòng $\le 5,0$ µs, khoảng tin cậy bootstrap ghép cặp 95% của hiệu tốc độ tăng ròng so với `G1` trên tập `dev` gộp hoàn toàn dương và mức tăng trung bình đạt $\ge +0,005$), phép đo thực nghiệm trong khoá độc quyền xác nhận `G2_pooled` chỉ tốn `2,953` µs/truy vấn và đạt đầy đủ tiêu chí chấp nhận, trong khi `G3` (tốn `2,288` µs/truy vấn) không cải thiện so với `G1`. Do đó, `G2_pooled` được đóng băng làm cổng chính thức của cấu hình v2 trong `ml/freeze_v2.json`, đồng thời cả `G0` và `G1` vẫn được chấm đối chứng trên tập kiểm tra cuối. Giới hạn 5 µs được kiểm tra trong phép đo riêng, độc lập với kiểm thử logic.

---

### 2.9. Triển khai, đóng băng thực nghiệm và kiểm thử tự động

Kiến trúc triển khai và bộ kiểm thử tự động (`tests/`). Bốn thành phần phần mềm của hệ thống gồm binary C++17 (`routepick_bench.exe` cho v1 và `routepick_bench_v2.exe` cho mở rộng ALT), gói xử lý dữ liệu và học máy Python (`pipeline/`, `ml/`, `scripts/`), dịch vụ FastAPI (`api/`) và giao diện bản đồ ngoại tuyến React + MapLibre (`web/`). Để bảo đảm tính bất biến của kết quả v1 đồng thời phục vụ cấu hình mới, kịch bản `scripts/deploy_models_v2.py` đọc trực tiếp tệp đóng băng `ml/freeze_v2.json` và xuất mô hình ONNX kèm tệp cấu hình cổng `deploy.json` vào thư mục tách biệt `ml/models/<slug>_deploy_v2/`, giữ nguyên vẹn thư mục `ml/models/<slug>/` của v1. Thay cho việc chỉ kiểm tra thủ công như ở bản đầu, hệ thống đã được bổ sung bộ kiểm thử đơn vị và tích hợp tự động bằng `pytest` trong thư mục `tests/` gồm 8 tệp kiểm thử tự động: kiểm tra đúng 38 cột v1, tính đơn điệu giảm dần của 16 mốc và không rò rỉ cột thời gian hay nhãn (`test_features.py`); kiểm tra cấu trúc 4 biến thể `V0..V2`, tính bất biến vô hướng của `V1` và cơ chế khử giá trị không hữu hạn khi chia cho 0 (`test_features_v2.py`); đối chiếu trực tiếp tính hợp lệ $0 \le h(s, t) \le d(s, t)$ của cận dưới landmark hai chiều với kết quả Dijkstra CSR (`test_lowerbound.py`); bảo vệ các hằng số đóng băng v1 (`test_frozen_constants.py`); kiểm tra độ khớp nhãn 100% giữa mô hình `scikit-learn` và phiên bản xuất `onnxruntime` (`test_onnx_parity.py`); kiểm chứng công thức `net_gated`, trọng số nhạy chi phí và luồng LOGO `Z0`/`F100`/`F+` (`test_pooled.py`); kiểm thử công thức ngưỡng $θ$, phép dự đoán tuyến tính thuần NumPy của cổng `G2`/`G3` (`test_gate.py`); cùng kiểm tra độ khớp trong dung sai $10^{-6}$ giữa vector đặc trưng `V2` trích trực tuyến tại tầng FastAPI và bảng đặc trưng huấn luyện ngoại tuyến (`test_api_features_v2.py`). Bên cạnh đó, phép `verify` cấp độ C++ kiểm tra khớp khoảng cách đường đi ngắn nhất của từng thuật toán được kiểm tra với Dijkstra trong phạm vi Mục 3.1, còn các điểm cuối HTTP (`/query`, `/nearest/{city}`, `/queries/sample/{city}`, `/queries/{city}/{query_id}`, `/benchmark/summary`, `/history`) được kiểm tra cả ca hợp lệ lẫn mã lỗi biên (400, 503); phần chưa bao phủ là kiểm thử chịu tải nhiều luồng truy vấn đồng thời qua mạng.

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

### 3.1. Môi trường thực nghiệm và giao thức kiểm soát đo

Toàn bộ thực nghiệm được thực hiện trên một máy trạm cố định sử dụng bộ xử lý Intel Core i7-9850H (6 nhân vật lý, 12 luồng, xung cơ sở 2,60 GHz), bộ nhớ RAM 32 GB, hệ điều hành Windows 11, trình biên dịch `g++` 16.2 (`w64devkit`), môi trường Python 3.11.9, `scikit-learn` 1.9.1 và `onnxruntime` 1.31.1. Cả hai tệp thực thi C++17 (`routepick_bench.exe` đóng băng ở v1 và `routepick_bench_v2.exe` mở rộng cho thí nghiệm ALT) đều được biên dịch với cờ tối ưu `-O2 -DNDEBUG` và chạy hoàn toàn đơn luồng trên cấu trúc đồ thị CSR nạp sẵn trong bộ nhớ.

Để bảo đảm các phép đo ở thang 0,1–10 ms không bị nhiễu nền hoặc hạ xung nhiệt làm sai lệch nhãn thuật toán nhanh nhất, mọi đợt thu thập dữ liệu của đợt hoàn thiện v2 đều vận hành qua cơ chế khoá đo `scripts/lock.ps1` và trình điều phối `scripts/run_bench_batch.ps1` như đã thiết lập ở Mục 2.4. Trước mỗi cửa sổ đo, hệ thống xác nhận máy đang cắm nguồn điện xoay chiều (AC), chuyển cấu hình nguồn sang chế độ hiệu năng cao (`SCHEME_MIN`), giữ khoá độc quyền `.bench_lock` tách biệt hoàn toàn với các tiến trình nặng giữ `.heavy_lock`, đợi tải CPU toàn máy hạ xuống dưới ngưỡng rảnh liên tục và chạy tập kiểm định canary 200 truy vấn vùng Hà Nội (`seed = 99`, 11 lần lặp) ở cả đầu lẫn cuối cửa sổ. Chỉ những cửa sổ có độ trôi trung vị cuối-so-với-đầu của cả ba thuật toán nằm trong ngưỡng $\le 10\%$ mới được ghi nhận `valid = true` trong sổ nhật ký `data/benchmarks/_manifest.jsonl` (toàn bộ 3 tác vụ `dev` vùng mới ở S03, 6 tác vụ `dev` ALT ở S06 và 27/27 tác vụ đánh giá cuối ở S09 đều đạt `valid = true`). Trước khi dùng `routepick_bench_v2.exe` cho thí nghiệm 5 thuật toán ALT, phép đo đối xứng ABBA 6 lượt xen kẽ với `routepick_bench.exe` v1 trên tập canary (66 lần lặp mỗi truy vấn, nguồn `docs/results/exe_equivalence.md`) ghi nhận độ lệch trung vị ghép cặp chỉ từ `+0,17%` (`astar`) đến `+0,89%` (`dijkstra`) và độ lệch tổng thời gian từ `+0,63%` đến `+1,91%`, nằm sâu trong ngưỡng tương đương $\le 5\%$.

### 3.2. Kiểm chứng chất lượng benchmark và chẩn đoán lệch phiên đo

Trước khi huấn luyện và chấm điểm mô hình, chất lượng dữ liệu đo được kiểm chứng qua ba tiêu chí độc lập gồm tính đúng đắn của đường đi ngắn nhất, độ ổn định của nhãn thời gian chạy và mức độ lệch giữa các phiên đo.

Về tính đúng đắn, chế độ `verify` của binary C++17 đối chiếu độ dài đường đi ngắn nhất trả về bởi các thuật toán được bật trong từng phép thử với Dijkstra trong dung sai số thực $10^{-6}$. Tổng hợp trên toàn bộ hai giai đoạn của đề tài, phép kiểm tra đã bao phủ `20.000` truy vấn trên bốn vùng cũ (`12.000` truy vấn `dev` và `8.000` truy vấn `hold1`), `5.000` truy vấn kiểm định khi dựng năm vùng khảo sát mới (`hai_phong`, `hue`, `ho_chi_minh`, `can_tho`, `nha_trang`, mỗi vùng `1.000` truy vấn đầu của `dev`, nguồn `docs/results/new_graphs_summary.md`), `21.000` truy vấn kiểm tra cuối của bảy vùng hoạt động (`14.000` truy vấn `hold2` và `7.000` truy vấn `hold2u`, với 0 cặp đỉnh không thứ tự trùng lặp giữa `dev`, `hold1`, `hold2` và `hold2u` sau khi thay thế 1 cặp trùng duy nhất tại vùng Huế `query_id = 324` bằng `seed = 3034`, nguồn `docs/results/hold2_integrity.md`), cùng `1.000` truy vấn ALT tĩnh ở `ha_noi_big`, `6.000` lượt kiểm tra 5 thuật toán ALT trên `dev` (6 tổ hợp × `1.000` truy vấn, nguồn `docs/results/time_weights_setup.md`) và `12.000` lượt kiểm tra 5 thuật toán ALT trên `hold2` (6 tổ hợp × `2.000` truy vấn, nguồn `docs/results/hold2_integrity.md`). Trên toàn bộ `65.000` lượt kiểm tra truy vấn–chế độ này, số sai lệch khoảng cách đều bằng `0` (`mismatches = 0`, `unreachable = 0`). Kết quả này chỉ áp dụng cho các lượt kiểm tra nêu trên.

Về độ ổn định nhãn trong cùng phiên đo, kịch bản `scripts/label_quality.py` phân tích toàn bộ 11 tập dữ liệu đã đo trên các vùng hoạt động (7 tập `dev` 3.000 truy vấn và 4 tập `hold1` 2.000 truy vấn; hai vùng `can_tho` và `nha_trang` bị loại ở S02 do dưới ngưỡng 25.000 đỉnh nên không sinh tệp đo thời gian) bằng cách tính hệ số biến thiên (CV, bằng độ lệch chuẩn mẫu chia cho trung bình cộng) qua 11 lần lặp và so sánh nhãn thuật toán nhanh nhất khi chia đôi các lần chạy chẵn (`0, 2, ..., 10`) với các lần chạy lẻ (`1, 3, ..., 9`). Bảng 3.1 cho thấy cả 11 tập dữ liệu đều vượt xa ngưỡng kiểm soát chất lượng (độ trùng nhãn chia đôi $\ge 85\%$ và không có thuật toán đơn lẻ nào chiếm quá $90\%$ nhãn): độ trùng nhãn chia đôi đạt từ `92,30%` (`vn_north dev`) đến `98,07%` (`hai_phong dev`), trong đó ba vùng mới đo dưới giao thức khoá đo v2 đạt trung bình độ trùng nhãn `97,01%` và CV trung vị chỉ `3,92%` (so với `94,53%` và `7,79%` của bốn vùng cũ). Khoảng `70,6%`–`89,0%` số truy vấn có khoảng cách thời gian giữa thuật toán về nhì và thuật toán về nhất vượt trên `10%` (trung vị độ chênh đạt `20,2%`–`66,2%`), chứng tỏ phần nhỏ nhãn dao động giữa hai nửa lần đo chủ yếu rơi vào các truy vấn mà hai thuật toán dẫn đầu có thời gian chạy gần như ngang nhau.

**Bảng 3.1.** Hệ số biến thiên thời gian chạy và độ ổn định nhãn chia đôi trên chín vùng đô thị khảo sát (nguồn: `docs/results/label_quality.md` và `docs/results/label_quality.json`)

| Vùng đô thị (`slug`) | Tập | Số đỉnh | Số truy vấn | CV trung vị / p90 / $>20\%$ | Trùng nhãn chia đôi | Cặp chênh $>10\%$ (trung vị) | Đánh giá ổn định |
|---|---|---:|---:|---|---:|---|---|
| Đà Nẵng (`da_nang`) | `dev` | 24.576 | 3.000 | 4,2% / 9,1% / 2,8% | 95,83% | 75,6% (23,3%) | Đạt |
| Đà Nẵng (`da_nang`) | `hold1` | 24.576 | 2.000 | 8,3% / 23,9% / 14,1% | 94,40% | 74,5% (22,8%) | Đạt |
| Hà Nội (`ha_noi`) | `dev` | 50.909 | 3.000 | 5,5% / 13,3% / 6,2% | 93,93% | 74,8% (22,8%) | Đạt |
| Hà Nội (`ha_noi`) | `hold1` | 50.909 | 2.000 | 8,1% / 25,8% / 14,6% | 94,00% | 75,5% (22,8%) | Đạt |
| Hà Nội mở rộng (`ha_noi_big`) | `dev` | 116.073 | 3.000 | 13,0% / 52,5% / 34,7% | 96,07% | 89,0% (66,2%) | Đạt (CV cao do trôi phiên v1) |
| Hà Nội mở rộng (`ha_noi_big`) | `hold1` | 116.073 | 2.000 | 6,7% / 22,8% / 12,2% | 94,80% | 70,6% (20,2%) | Đạt |
| Bắc Bộ (`vn_north`) | `dev` | 297.114 | 3.000 | 8,4% / 20,7% / 11,0% | 92,30% | 78,4% (29,6%) | Đạt |
| Bắc Bộ (`vn_north`) | `hold1` | 297.114 | 2.000 | 5,5% / 12,1% / 1,6% | 96,25% | 79,3% (27,8%) | Đạt |
| Hải Phòng (`hai_phong`) | `dev` | 30.513 | 3.000 | 3,0% / 10,1% / 3,6% | 98,07% | 82,2% (31,1%) | Đạt |
| Huế (`hue`) | `dev` | 26.075 | 3.000 | 3,4% / 12,3% / 4,7% | 97,10% | 77,7% (25,6%) | Đạt |
| TP. Hồ Chí Minh (`ho_chi_minh`) | `dev` | 82.451 | 3.000 | 5,4% / 15,6% / 5,6% | 95,87% | 77,4% (24,9%) | Đạt |
| Cần Thơ (`can_tho`) | — | 17.204 | — | — | — | — | Loại ở S02 ($< 25.000$ đỉnh) |
| Nha Trang (`nha_trang`) | — | 18.505 | — | — | — | — | Loại ở S02 ($< 25.000$ đỉnh) |

#### 3.2.1. Chẩn đoán lệch phiên đo (session drift)

Độ trùng nhãn chia đôi cao trong Bảng 3.1 đảm bảo tính lặp lại bên trong một cửa sổ chạy, nhưng chưa loại trừ khả năng hai tập dữ liệu đo ở hai thời điểm khác nhau chịu trạng thái nhiệt hoặc băng thông bộ nhớ khác nhau — đặc biệt tại `ha_noi_big`, nơi tệp `dev` gốc của v1 có CV phân vị thứ 90 lên tới `52,5%` và cơ cấu nhãn lệch hẳn so với `hold1` (`82,5%` so với `52,6%` truy vấn `astar` thắng). Để kiểm định giả thuyết này, nhóm thực hiện hai phép đo đối chứng độc lập: (i) ở phiên S01 (`docs/results/session_drift.md`), đo lại đồng thời 300 truy vấn `dev` và 300 truy vấn `hold1` của `ha_noi_big` cùng hai vùng đối chứng (`vn_north`, `ha_noi`) ngay trong cùng một cửa sổ thăm dò `S01_drift_r2`; và (ii) ở phiên S09–S10 (`docs/results/RESULTS_FINAL_V2.json:section8_session_drift`), chèn cố định 500 truy vấn `dev` (`query_id` chia hết cho 6) đo xen kẽ trực tiếp trong cửa sổ thu thập `hold2` của cả 7 vùng hoạt động (`dev500_in_hold2_window`). Cả sáu tác vụ S01_drift_r2 đều bị đánh dấu valid=false vì độ trôi của Dijkstra (+10,05%) và Bidirectional (+11,72%) vượt 10%. Các số đo này chỉ dùng để chẩn đoán, tách biệt với đối chứng dev500 của S09.

**Bảng 3.2.** Độ lệch thời gian chạy ghép cặp `t_mới / t_cũ`, tỉ lệ đổi nhãn và sự dịch chuyển baseline giữa phiên đo mới và tệp `dev` gốc (nguồn: `docs/results/session_drift.md` và `docs/results/RESULTS_FINAL_V2.json`)

| Vùng / phép đo đối chứng | Số mẫu | Trung vị `t_mới/t_cũ` (`dijkstra`) | Trung vị `t_mới/t_cũ` (`astar`) | Trung vị `t_mới/t_cũ` (`bidir`) | Đổi nhãn (%) | Baseline tổng cũ → mới |
|---|---:|---:|---:|---:|---:|---|
| `ha_noi_big dev` (chẩn đoán S01) | 300 | 0,764 (-23,6%) | 1,016 (+1,6%) | 0,644 (-35,6%) | 27,33% | `astar` → `bidir` |
| `ha_noi_big hold1` (đối chứng S01) | 300 | 1,055 (+5,5%) | 1,061 (+6,1%) | 1,061 (+6,1%) | 7,33% | `bidir` → `bidir` |
| `da_nang dev500` (cửa sổ `hold2`) | 500 | 1,055 (+5,5%) | 1,062 (+6,2%) | 1,061 (+6,1%) | 5,0% | `bidir` → `bidir` |
| `ha_noi dev500` (cửa sổ `hold2`) | 500 | 1,312 (+31,2%) | 1,308 (+30,8%) | 1,336 (+33,6%) | 8,4% | `bidir` → `bidir` |
| `ha_noi_big dev500` (cửa sổ `hold2`) | 500 | 0,854 (-14,6%) | 1,017 (+1,7%) | 0,686 (-31,4%) | 30,8% | `astar` → `bidir` |
| `vn_north dev500` (cửa sổ `hold2`) | 500 | 0,746 (-25,4%) | 0,776 (-22,4%) | 0,763 (-23,7%) | 6,6% | `astar` → `astar` |
| `hai_phong dev500` (cửa sổ `hold2`) | 500 | 1,063 (+6,3%) | 1,064 (+6,4%) | 1,059 (+5,9%) | 3,4% | `bidir` → `bidir` |
| `hue dev500` (cửa sổ `hold2`) | 500 | 1,121 (+12,1%) | 1,100 (+10,0%) | 1,127 (+12,7%) | 6,8% | `bidir` → `bidir` |
| `ho_chi_minh dev500` (cửa sổ `hold2`) | 500 | 1,079 (+7,9%) | 1,065 (+6,5%) | 1,098 (+9,8%) | 8,0% | `bidir` → `bidir` |

Kết quả ở Bảng 3.2 khẳng định lệch phiên đo là hiện tượng vật lý có thật và cần được phân tách làm hai dạng. Ở dạng thứ nhất (lệch đồng hướng, xuất hiện trên 6/7 vùng trong cửa sổ `hold2` và cả 5 tập đối chứng của S01), thời gian tuyệt đối của ba thuật toán cùng co giãn theo một hệ số xấp xỉ nhau giữa hai ngày đo khác nhau, nên tỉ lệ truy vấn đổi nhãn giữ ở mức nhiễu nền tự nhiên (`3,4%–8,4% ở S09 và 4,00%–8,67% ở S01`) và thuật toán cố định có tổng thời gian nhỏ nhất hoàn toàn không đổi. Ở dạng thứ hai (lệch bất đối xứng theo thuật toán, xảy ra duy nhất trên tệp `ha_noi_big dev` thu thập từ thời kỳ v1 chưa có khoá đo và canary), `bidir` chạy nhanh hơn `35,6%` ở phép đo S01 (`t_mới/t_cũ = 0,644`, tái lập nhất quán qua cả ba lần chạy độc lập `0,632`, `0,644`, `0,568`) và nhanh hơn `31,4%` trong cửa sổ `hold2` (`0,686`), trong khi `astar` gần như đứng yên (`1,016` và `1,017`). Hạ xung do nhiệt và giới hạn băng thông bộ nhớ đệm L3 là hai giả thuyết cần kiểm tra bằng số đo phần cứng.

Phát hiện này góp phần giải thích nghịch lý giữa `dev` và `hold1` của `ha_noi_big` ở phiên bản v1: trong phiên đo `dev` gốc của v1, `bidir` bị làm chậm bất thường khiến tỉ lệ `astar` thắng trên 300 truy vấn kiểm định vọt từ `53,33%` (số đo thăm dò S01, khớp chặt với `55,67%` của `hold1` đo cùng cửa sổ) lên `80,67%`, đồng thời đẩy tổng thời gian của `bidir` vượt qua `astar` và làm đảo chiều thuật toán cố định tốt nhất từ `bidir` sang `astar`. Hệ quả phương pháp luận cho toàn bộ báo cáo là hai lớp bảo vệ bắt buộc: (i) mọi phép đo mới của v2 phải tách cửa sổ ngắn theo từng vùng có nghỉ hạ nhiệt để canary nội phiên đạt $\le 10\%$, và (ii) mọi kết quả đánh giá trên `hold1`, `hold2` và `hold2u` phải báo cáo minh bạch theo cả hai mốc `B_dev` lẫn `B_hold`, lấy giá trị thấp hơn làm kết quả chính thức để không hưởng lợi nhân tạo từ một `B_dev` bị lệch phiên.

### 3.3. Thời gian thực thi và phân phối nhãn theo quy mô

Bảng 3.3 tổng hợp thời gian thực thi trung vị, tổng thời gian phục vụ 3.000 truy vấn, cơ cấu tỉ lệ thắng theo từng truy vấn, biên lợi ích tối đa `headroom` và thuật toán cố định tốt nhất theo tổng thời gian (`B_dev`) trên tập phát triển `dev` 3.000 truy vấn của bảy vùng hoạt động (trích xuất trực tiếp từ `docs/results/label_quality.json`). So với bảng tương ứng trong bản báo cáo v1, Bảng 3.3 dưới đây đã khắc phục triệt để hai lỗi tổng hợp số liệu cũ: bản cũ đã ghép lẫn trung vị thời gian của đợt thử nghiệm sơ bộ 1.000 truy vấn ở Đà Nẵng và Hà Nội (`0,98 / 0,58 / 0,67` ms và `1,33 / 0,75 / 0,75` ms) vào bảng ghi nhãn 3.000 truy vấn, đồng thời chép nhầm cơ cấu tỉ lệ thắng ở `ha_noi_big` và `vn_north` thành `2% / 55% / 43%` và `4% / 55% / 41%` thay vì số liệu thật trên tệp `dev` 3.000 truy vấn là `1,8% / 82,5% / 15,7%` và `3,9% / 82,1% / 14,1%`.

**Bảng 3.3.** Thời gian chạy trung vị, tổng thời gian, cơ cấu nhãn thắng và thuật toán cố định tốt nhất (`B_dev`) trên tập phát triển `dev` 3.000 truy vấn (nguồn: `docs/results/label_quality.json` và `docs/results/new_graphs_summary.md`)

| Vùng đô thị (`slug`) | Số đỉnh | Trung vị D / A* / B (ms) | Tổng thời gian D / A* / B (s) | Tỉ lệ thắng D / A* / B (%) | Headroom $h$ | `B_dev` (theo tổng) |
|---|---:|---|---|---|---:|---|
| Cần Thơ (`can_tho`) | 17.204 | — | — | — | — | Loại ở S02 ($< 25.000$ đỉnh) |
| Nha Trang (`nha_trang`) | 18.505 | — | — | — | — | Loại ở S02 ($< 25.000$ đỉnh) |
| Đà Nẵng (`da_nang`) | 24.576 | 0,746 / 0,464 / 0,491 | 2,869 / 2,661 / 2,064 | 13,3 / 31,7 / 55,0 | 8,66% | Bidirectional |
| Huế (`hue`) | 26.075 | 0,494 / 0,315 / 0,298 | 2,393 / 2,380 / 1,801 | 20,4 / 26,9 / 52,7 | 11,61% | Bidirectional |
| Hải Phòng (`hai_phong`) | 30.513 | 0,467 / 0,367 / 0,289 | 2,471 / 2,629 / 1,593 | 23,7 / 17,1 / 59,2 | 6,88% | Bidirectional |
| Hà Nội (`ha_noi`) | 50.909 | 0,961 / 0,564 / 0,556 | 5,088 / 3,877 / 3,317 | 15,0 / 39,3 / 45,7 | 9,72% | Bidirectional |
| TP. Hồ Chí Minh (`ho_chi_minh`) | 82.451 | 1,938 / 0,916 / 1,060 | 9,476 / 6,654 / 6,306 | 10,7 / 53,4 / 35,8 | 17,83% | Bidirectional |
| Hà Nội mở rộng (`ha_noi_big`) | 116.073 | 1,422 / 0,692 / 1,128 | 12,148 / 8,011 / 8,554 | 1,8 / 82,5 / 15,7 | 16,20% | A* (lệch phiên `dev` v1) |
| Bắc Bộ (`vn_north`) | 297.114 | 4,890 / 2,571 / 3,780 | 46,577 / 29,954 / 34,087 | 3,9 / 82,1 / 14,1 | 9,86% | A* |

Ba quy luật thực nghiệm nổi bật từ Bảng 3.3. Thứ nhất, trên cả bảy vùng hoạt động, không có thuật toán đơn lẻ nào thống trị tuyệt đối mọi truy vấn: Dijkstra vẫn thắng `10,7%`–`23,7%` số truy vấn trên các vùng đến 82.451 đỉnh (chủ yếu ở cự ly rất ngắn dưới 2 km nơi chi phí khởi tạo hai hàng đợi hoặc tính lượng giác lớn hơn phần đỉnh tiết kiệm được), Bidirectional chiếm ưu thế trên các vùng đô thị nhỏ và vừa (`45,7%`–`59,2%`), còn A* tăng dần tỉ lệ thắng khi hành lang tìm kiếm dài ra (`53,4%` ở TP. Hồ Chí Minh và `82,1%` ở Bắc Bộ). Thứ hai, trường hợp TP. Hồ Chí Minh (`82.451` đỉnh) cung cấp bằng chứng trực quan vì sao `B_dev` phải xác định theo tổng thời gian thay vì đếm số truy vấn thắng: A* về nhất ở `53,4%` số truy vấn (và có trung vị `0,916` ms thấp hơn `1,060` ms của Bidirectional), nhưng trên những truy vấn xuyên các trục đường quanh co hoặc bị sông kênh chia cắt mà heuristic đường chim bay lỏng, A* chịu đuôi trễ nặng làm tổng thời gian lên tới `6,654` s so với `6,306` s của Bidirectional, đồng thời tạo ra biên lợi ích `headroom` lớn nhất trong bảy vùng (`17,83%`). Thứ ba, thuật toán cố định tốt nhất thực sự chuyển dịch theo quy mô mạng đường — từ Bidirectional trên năm vùng từ `24.576` đến `82.451` đỉnh (cũng như trên các phép đo sạch của `ha_noi_big` `116.073` đỉnh như đã chứng minh ở Mục 3.2.1) sang A* trên mạng liên tỉnh Bắc Bộ `297.114` đỉnh (`29,954` s so với `34,087` s của Bidirectional) — xác nhận một luật cố định toàn cục không thể tối ưu trên mọi miền đồ thị. Hình 3.1 và Hình 3.2 minh hoạ trực quan phân bố thời gian thực thi cùng sự dịch chuyển cơ cấu thuật toán nhanh nhất theo ba tầng khoảng cách trên vùng Hà Nội mở rộng.

![Hình 3.1. Phân bố thời gian chạy theo tầng khoảng cách trên vùng Hà Nội mở rộng](figures/runtime_by_bucket_ha_noi_big.png)

![Hình 3.2. Cơ cấu thuật toán nhanh nhất theo tầng khoảng cách trên vùng Hà Nội mở rộng](figures/label_share_ha_noi_big.png)

### 3.4. Kết quả đóng băng v1 trên tập `hold1` (`seed = 2027`)

Bảng 3.4 trình bày kết quả đánh giá đóng băng thế hệ một (`freeze-v1`) trên tập `hold1` gồm 2.000 truy vấn phân tầng độc lập cho mỗi vùng trong bốn vùng cũ, sử dụng cấu hình v1 gồm 38 đặc trưng `V0`, mô hình MLP `64–32`, cổng khoảng cách cố định 10 km (`G1`) và chi phí quyết định $c = 51$ µs cho mỗi lần mở cổng. Trước khi tiến hành đánh giá mở rộng v2, kịch bản `scripts/final_eval_v2.py` đã chạy kiểm tra tái hiện độc lập cấu hình v1 trên `hold1` và thu được độ lệch tuyệt đối `|Δ| = 0,00000` trên cả bốn vùng so với hồ sơ đóng băng gốc `docs/results/holdout_results.json`. Để khắc phục thiếu sót của bản báo cáo v1 chỉ đối chiếu theo thuật toán mặc định chọn trên tập phát triển (`B_dev`), Bảng 3.4 bổ sung cột thuật toán cố định có tổng thời gian nhỏ nhất ngay trên `hold1` (`B_hold1`) cùng tốc độ tăng ròng tương ứng `Net (B_hold1)`.

**Bảng 3.4.** Kết quả đóng băng v1 trên tập `hold1` (2.000 truy vấn/vùng, `V0` 38 cột, MLP + cổng 10 km, trừ 51 µs/lần mở cổng) và đối chiếu hậu nghiệm theo `B_hold1` (nguồn: `docs/results/holdout_results.json` và `docs/results/RESULTS_FINAL_V2.json`)

| Vùng đô thị (`OLD`) | `B_dev` | Net v1 (`B_dev`) | CI 95% (`B_dev`) | `B_hold1` | Net (`B_hold1`) | Tổng giảm (`B_dev`) | Median | p95 | Oracle (`B_dev`) |
|---|---|---:|---|---|---:|---:|---:|---:|---:|
| Đà Nẵng (24.576) | Bidir | 0,991 | [0,984; 0,999] | Bidir | 0,991 | -0,9% | +0,5% | -2,9% | 1,104 |
| Hà Nội (50.909) | Bidir | 1,005 | [0,996; 1,014] | Bidir | 1,005 | +0,5% | +3,0% | -2,2% | 1,104 |
| Hà Nội mở rộng (116.073) | A* | 1,089 | [1,063; 1,115] | Bidir | 1,048 | +8,2% | -0,4% | +12,3% | 1,211 |
| Bắc Bộ (297.114) | A* | 1,066 | [1,046; 1,087] | A* | 1,066 | +6,2% | -0,1% | +9,2% | 1,122 |

Theo quy ước dấu thống nhất từ Mục 2.7, giá trị phần trăm dương biểu thị chính sách nhanh hơn baseline (thời gian giảm) và giá trị âm biểu thị chậm hơn; chẳng hạn ở Bắc Bộ, độ trễ trung vị chỉ chậm đi `0,1%` (`-0,1%`) trong khi phân vị thứ 95 cải thiện `9,2%` (`+9,2%`). Tỉ lệ mở cổng (`coverage`) của `G1` là `30,0%` ở ba vùng đầu và `48,85%` ở Bắc Bộ. Trên ba vùng Đà Nẵng, Hà Nội và Bắc Bộ, `B_dev` trùng khớp với `B_hold1` nên con số đóng băng v1 giữ nguyên (`0,991`, `1,005` và `1,066`).

Riêng tại vùng Hà Nội mở rộng (`116.073` đỉnh), việc đặt cạnh hai cột `B_dev` và `B_hold1` chỉ ra một điều chỉnh nhận định quan trọng cần nêu thẳng thắn. Do tập `dev` gốc của `ha_noi_big` chịu lệch phiên bất đối xứng làm chậm `bidir` như đã chứng minh tại Mục 3.2.1 (`8,554` s so với `8,011` s của `astar`), hệ thống v1 đã chốt `B_dev = astar`; tuy nhiên trên tập `hold1` không bị lệch phiên, tổng thời gian của Bidirectional là `4,386` s, thấp hơn `4,555` s của A* và `6,879` s của Dijkstra (`B_hold1 = bidir`, `oracle` tính theo `B_hold1` là `1,166` thay vì `1,211`). Do đó, mức tăng tốc `1,089` của headline v1 đã hưởng lợi một phần từ việc so với mốc `astar` chậm hơn trên `hold1`. Khi giữ nguyên chính sách v1 đã thực thi (vẫn chạy `astar` cho 70% truy vấn dưới cổng 10 km) nhưng chấm nghiêm ngặt so với `B_hold1 = bidir`, tốc độ tăng ròng giảm xuống còn `1,048` với khoảng tin cậy 95% là `[1,030; 1,068]` (tổng thời gian giảm `4,6%`; còn nếu nhánh dưới cổng cũng dùng `bidir` thì đạt `1,060` `[1,044; 1,077]`). Như vậy, lợi ích thực sự trên `hold1` ở quy mô 116.073 đỉnh khiêm tốn hơn khoảng một nửa so với con số `1,089` báo cáo theo `B_dev`, song cận dưới khoảng tin cậy 95% vẫn vượt rõ ngưỡng `1,00`.

**Bảng 3.5.** Kết quả đóng băng v1 tách riêng trên tầng truy vấn xa ($> 10$ km) của tập `hold1` theo mốc `B_dev` (nguồn: `docs/results/RESULTS_FINAL.md` và `docs/results/holdout_results.json`)

| Vùng đô thị (`OLD`) | Tầng xa: Net (`B_dev`) | Tầng xa: Thời gian giảm | Tầng xa: Median |
|---|---:|---:|---:|
| Đà Nẵng | 0,987 | -1,3% | -2,2% |
| Hà Nội | 1,007 | +0,7% | -0,7% |
| Hà Nội mở rộng | 1,110 | +9,9% | -0,7% |
| Bắc Bộ | 1,073 | +6,8% | -0,7% |

Bảng 3.5 cho thấy dưới cổng cố định 10 km của v1, hai tầng gần và trung bình hoàn toàn không gọi mô hình nên bằng đúng `B_dev`, còn toàn bộ mức cải thiện (hoặc hao hụt chi phí ở Đà Nẵng) tập trung ở tầng truy vấn xa. Khi đọc mức khai thác biên lợi ích của v1 (theo `B_dev`), cần phân biệt rõ ba đại lượng đã định nghĩa tại Mục 2.7: tỉ lệ khoảng cách tốc độ tăng tới oracle đã lấp $(net - 1) / (oracle - 1)$ đạt `42,1%` ở 116.073 đỉnh và `54,2%` ở 297.114 đỉnh (âm ở Đà Nẵng và `4,7%` ở Hà Nội); hệ số khai thác thời gian trước khi trừ chi phí $\varphi$ đạt `50,6%` và `59,9%`; còn phần thời gian tiết kiệm ròng tính trên biên thời gian $\varphi - \rho / h$ đạt `46,8%` và `57,1%`. Đối chiếu với kiểm chứng chéo 5-fold ngoài fold trên tập `dev` 3.000 truy vấn (`0,975 / 1,003 / 1,099 / 1,056`), độ lệch giữa `hold1` và `dev` lần lượt là `+0,016 / +0,002 / -0,010 / +0,010`, đều nằm dưới mức `0,02`, xác nhận kết quả v1 không do tinh chỉnh quá khớp trên tập đánh giá.

### 3.5. Kết quả xác nhận v2 trên tập `hold2` và `hold2u`

Để kiểm chứng xem lợi ích ở quy mô lớn có lặp lại bền vững trên các vùng đô thị mới, trên tập kiểm tra sinh mới hoàn toàn, dưới phân phối truy vấn không phân tầng và dưới mức chi phí quyết định nghiêm ngặt hơn gấp đôi hay không, kịch bản `scripts/final_eval_v2.py` chấm cấu hình đóng băng `freeze-v2` (`ml/freeze_v2.json`: biến thể `V2` 23 cột, MLP `64–32`, cổng tuyến tính `G2_pooled` với $θ = 1,5779$ ms, trừ `108,8347` µs mỗi lần mở cổng cộng `3,095` µs cổng trên mọi truy vấn) đúng một lần duy nhất trên tập phân tầng `hold2` (2.000 truy vấn/vùng, `seed = 3031`) và tập ngẫu nhiên đều tự nhiên `hold2u` (1.000 truy vấn/vùng, `seed = 3032`). Tuân thủ quy tắc `D6`, headline chính thức của mỗi vùng luôn là giá trị nhỏ hơn giữa `Net (B_dev)` và `Net (B_hold)`.

**Bảng 3.6.** Kết quả v2 trên bảy vùng hoạt động với tập phân tầng `hold2` (2.000 truy vấn/vùng, `seed = 3031`) (nguồn: `docs/results/RESULTS_FINAL_V2.json`)

| Vùng đô thị (`slug`) | Số đỉnh | `B_dev` | Net (`B_dev`) | `B_hold2` | Net (`B_hold2`) | Headline bảo thủ | CI 95% (headline) | Median Δ% | p95 Δ% | Oracle | Coverage |
|---|---:|---|---:|---|---:|---:|---|---:|---:|---:|---:|
| Đà Nẵng (`da_nang`) | 24.576 | `bidir` | 0,997 | `bidir` | 0,997 | 0,997 | [0,993; 1,003] | +0,47% | -2,61% | 1,112 | 4,0% |
| Huế (`hue`) | 26.075 | `bidir` | 0,983 | `bidir` | 0,983 | 0,983 | [0,981; 0,985] | -0,94% | -4,44% | 1,140 | 8,2% |
| Hải Phòng (`hai_phong`) | 30.513 | `bidir` | 0,979 | `bidir` | 0,979 | 0,979 | [0,975; 0,982] | -1,11% | -5,15% | 1,090 | 6,3% |
| Hà Nội (`ha_noi`) | 50.909 | `bidir` | 0,994 | `bidir` | 0,994 | 0,994 | [0,988; 1,000] | -0,44% | -1,01% | 1,106 | 20,5% |
| TP. Hồ Chí Minh (`ho_chi_minh`) | 82.451 | `bidir` | 1,041 | `bidir` | 1,041 | 1,041 | [1,020; 1,061] | +4,12% | -1,86% | 1,223 | 38,8% |
| Hà Nội mở rộng (`ha_noi_big`) | 116.073 | `astar` | 1,117 | `bidir` | 1,040 | 1,040 | [1,025; 1,056] | +5,74% | -2,08% | 1,142 | 36,1% |
| Bắc Bộ (`vn_north`) | 297.114 | `astar` | 1,028 | `astar` | 1,028 | 1,028 | [1,012; 1,045] | -5,87% | +4,38% | 1,104 | 73,6% |
| Cần Thơ (`can_tho`) | 17.204 | — | — | — | — | — | — | — | — | — | Loại ở S02 |
| Nha Trang (`nha_trang`) | 18.505 | — | — | — | — | — | — | — | — | — | Loại ở S02 |

Bảng 3.6 xác lập một sự phân tách thực nghiệm sắc nét theo quy mô vùng đô thị trên bảy vùng hoạt động (trung bình cộng headline đạt `1,009`; tính theo `B_dev` đạt `1,020`). Toàn bộ 3/3 vùng đô thị quy mô lớn trên 80.000 đỉnh — bao gồm vùng bổ sung mới hoàn toàn ở miền Nam là TP. Hồ Chí Minh (`82.451` đỉnh, đạt `1,041` `[1,020; 1,061]`, bộ đếm thắng/hoà/thua `380/0/1620`), Hà Nội mở rộng (`116.073` đỉnh, đạt `1,040` `[1,025; 1,056]` theo mốc khắt khe `B_hold2 = bidir`, `1212/0/788`) và Bắc Bộ (`297.114` đỉnh, đạt `1,028` `[1,012; 1,045]`, `135/0/1865`) — đều đạt $net > 1$ với cận dưới của khoảng tin cậy 95% lớn hơn 1, nhỏ nhất xấp xỉ `1,012`. Ngược lại, toàn bộ 4/4 vùng đô thị quy mô nhỏ và vừa từ `50.909` đỉnh trở xuống (`da_nang` `0,997`, `ha_noi` `0,994`, `hue` `0,983`, `hai_phong` `0,979`) đều rơi vào vùng $net \le 1$, dù cổng `G2` đã chủ động nén tỉ lệ gọi mô hình ở ba vùng nhỏ nhất xuống chỉ còn `4,0%`–`8,2%` để giới hạn mức tăng thời gian ở Hải Phòng còn khoảng `2,1%`.

**Bảng 3.7.** Kết quả hold2u (1.000 truy vấn/vùng, seed = 3032) và đối chiếu hold1. Xem Bảng 3.6 cho hold2.

| Vùng đô thị (`ALL`) | Cơ cấu `hold2u` (`near/mid/far`) | `B_dev` / `B_hold2u` | Headline `hold2u` | CI 95% (`hold2u`) | Median Δ% (`hold2u`) | p95 Δ% (`hold2u`) | Oracle (`hold2u`) | Coverage (`hold2u`) | Đối chiếu v1 (`hold1` `B_dev` / `B_hold1`) |
|---|---|---|---|---|---|---:|---:|---:|---|
| `da_nang` | 42 / 525 / 433 | `bidir` / `bidir` | 0,994 | [0,990; 0,999] | -0,54% | -1,08% | 1,102 | 5,9% | 0,991 / 0,991 |
| `hue` | 24 / 279 / 697 | `bidir` / `bidir` | 0,982 | [0,979; 0,985] | -0,84% | -3,56% | 1,156 | 21,2% | — |
| `hai_phong` | 18 / 265 / 717 | `bidir` / `bidir` | 0,982 | [0,981; 0,984] | -0,51% | -3,38% | 1,083 | 15,2% | — |
| `ha_noi` | 25 / 302 / 673 | `bidir` / `bidir` | 0,990 | [0,982; 0,998] | -0,34% | -1,43% | 1,101 | 48,4% | 1,005 / 1,005 |
| `ho_chi_minh` | 19 / 302 / 679 | `bidir` / `bidir` | 1,046 | [1,023; 1,069] | +18,41% | -5,32% | 1,221 | 73,5% | — |
| `ha_noi_big` | 6 / 151 / 843 | `astar` / `bidir` | 1,070 | [1,054; 1,085] | +13,80% | -0,83% | 1,152 | 86,3% | 1,089 / 1,048 |
| `vn_north` | 3 / 57 / 940 | `astar` / `astar` | 1,051 | [1,029; 1,072] | -1,48% | +14,11% | 1,120 | 97,7% | 1,066 / 1,066 |

Đối chiếu giữa hai thế hệ tập kiểm tra trên bốn vùng cũ trong Bảng 3.6 và Bảng 3.7 làm sáng tỏ ba điểm thay đổi số học giữa v1 và v2. Thứ nhất, tại `ha_noi_big` (`116.073` đỉnh), tổng thời gian trên `hold2` (`dijkstra = 7,104` s, `astar = 4,848` s, `bidir = 4,514` s) và `hold2u` (`10,379` s, `6,918` s, `6,707` s) tiếp tục khẳng định `bidir` là baseline cố định nhanh nhất; nếu chấm theo `B_dev = astar` như v1 thì v2 đạt `1,117` trên `hold2` và `1,103` trên `hold2u`, còn khi lấy mốc bảo thủ `B_hold = bidir` thì đạt `1,040` trên `hold2` (khớp sát mức `1,048` của `hold1` theo `B_hold1`) và `1,070` trên phân phối tự nhiên `hold2u`. Thứ hai, tại `ha_noi` (`50.909` đỉnh), kết quả dịch chuyển từ mức hoà biên dương `1,005` `[0,996; 1,014]` ở v1 sang `0,994` `[0,988; 1,000]` trên `hold2` và `0,990` trên `hold2u`; phép chẩn đoán giữ nguyên dự đoán `G2` nhưng thay chi phí quyết định về mức `51` µs của v1 cho `net = 1,002` trên `hold2` (`1,000` ở `da_nang`, `1,128` ở `ha_noi_big`, `1,035` ở `vn_north`), chứng minh việc `ha_noi` tụt xuống dưới `1,00` là hệ quả trực tiếp của mức phạt chi phí thực tế gấp đôi (`108,83 + 3,10` µs). Thứ ba, tại `vn_north` (`297.114` đỉnh), mức tăng tốc trên tập phân tầng giảm từ `1,066` (`hold1`) xuống `1,028` (`hold2`) do đồng thời chịu chi phí `108,83` µs ở độ phủ `73,6%` (lấy đi khoảng `0,007` điểm `net`) và biên `oracle` trên mẫu ngẫu nhiên `hold2` thấp hơn (`1,104` so với `1,122` của `hold1`), nhưng khi chuyển sang tập lấy mẫu đều tự nhiên `hold2u` nơi `94,0%` cặp đỉnh cách nhau trên 10 km (`oracle = 1,120`), `vn_north` phục hồi lên `1,051` `[1,029; 1,072]` với phân vị thứ 95 cải thiện `+14,11%` (trung bình cộng headline 7 vùng trên `hold2u` đạt `1,016`). Trong phân tích phụ hiệu chỉnh nhân hệ số lệch phiên từ Bảng 3.2 (`docs/results/RESULTS_FINAL_V2.md`, Mục 8.2, không thay thế headline chính thức), cả `vn_north` (`1,032` khi hiệu chỉnh `dev`, `1,026` khi quy chuẩn `hold2`) lẫn `ho_chi_minh` (`1,039` và `1,023`) đều giữ vững $net > 1$, trong khi `ha_noi_big` nhạy mạnh với giả định hiệu chỉnh nhân đồng nhất trên toàn tập (`1,000` khi nhân hệ số lên `dev` và `0,940` khi chia ngược `hold2` về mặt bằng `dev` bị nhiễu).

Để kiểm tra xem kết luận trên tập `hold2` có phụ thuộc vào hạn ngạch thiết kế 30/40/30 hay không, mô-đun `scripts/mix_reweight.py` giữ cố định tỉ lệ tương đối `near:mid = 3:4` và quét tỉ lệ truy vấn xa $p$ từ `0%` đến `60%`, nội suy ngưỡng tỉ lệ xa tối thiểu $p^*$ để đạt $net > 1$ (Bảng 3.8 và Hình 3.3). Khác với cấu hình cổng cứng 10 km ở v1 vốn ép toàn bộ truy vấn dưới 10 km có $net = 1,000$, cổng tuyến tính `G2` mở cổng theo thời gian chạy dự đoán nên vẫn khai thác được các truy vấn tầng trung bình (`2`–`10` km) đủ đắt trên đồ thị lớn: nhờ vậy cả ba vùng `ho_chi_minh`, `ha_noi_big` và `vn_north` đều đạt $net > 1$ ngay tại $p = 0\%$ (`1,008`, `1,015` và `1,011`, tức $p^* = 0,0\%$) và tăng đơn điệu lên `1,048`, `1,044`, `1,029` tại $p = 60\%$. Ở chiều ngược lại, cả bốn vùng từ `50.909` đỉnh trở xuống không đạt $net > 1$ ở bất kỳ cơ cấu nào trong dải `[0%, 60%]` ($p^* =$ không đạt), và phép đối chiếu với tập lấy mẫu đều độc lập `hold2u` (có tỉ lệ xa tự nhiên trải từ `43,3%` ở Đà Nẵng đến `94,0%` ở Bắc Bộ) cho kết quả nhất quán hoàn toàn với đường cong gán lại trọng số.

**Bảng 3.8.** Tốc độ tăng ròng bảo thủ trên `hold2` khi biến thiên tỉ lệ truy vấn xa $p \in [0\%, 60\%]$ (`near:mid = 3:4`), ngưỡng hoà vốn $p^*$ và đối chiếu tập tự nhiên `hold2u` (nguồn: `docs/results/RESULTS_FINAL_V2.json`) Tại Bắc Bộ, p = 30% cho net 1,027 sau tái trọng số, còn hold2 thực có p = 49,0% và net 1,028.

| Vùng đô thị (`ALL`) | $p=0\%$ | $p=10\%$ | $p=20\%$ | $p=30\%$ (tái trọng số) | $p=40\%$ | $p=60\%$ | Ngưỡng $p^*$ | Tỉ lệ xa tự nhiên `hold2u` | Net `hold2u` (dự đoán gán lại) |
|---|---:|---:|---:|---:|---:|---:|---|---:|---|
| `da_nang` | 0,992 | 0,995 | 0,996 | 0,997 | 0,998 | 0,999 | Không đạt | 43,3% | 0,994 (0,998) |
| `hue` | 0,988 | 0,985 | 0,984 | 0,983 | 0,983 | 0,982 | Không đạt | 69,7% | 0,982 (0,982) |
| `hai_phong` | 0,984 | 0,981 | 0,980 | 0,979 | 0,979 | 0,978 | Không đạt | 71,7% | 0,982 (0,978) |
| `ha_noi` | 0,994 | 0,994 | 0,994 | 0,994 | 0,994 | 0,994 | Không đạt | 67,3% | 0,990 (0,994) |
| `ho_chi_minh` | 1,008 | 1,027 | 1,036 | 1,041 | 1,044 | 1,048 | 0,0% | 67,9% | 1,046 (1,049) |
| `ha_noi_big` | 1,015 | 1,031 | 1,037 | 1,040 | 1,042 | 1,044 | 0,0% | 84,3% | 1,070 (1,046) |
| `vn_north` | 1,011 | 1,022 | 1,025 | 1,027 | 1,028 | 1,029 | 0,0% | 94,0% | 1,051 (1,030) |

![Hình 3.3. Đường cong tốc độ tăng ròng theo tỉ lệ truy vấn xa p trên hold2 và vị trí thực nghiệm của tập tự nhiên hold2u](figures/net_vs_far_share.png)

### 3.6. Quy mô, headroom và phân tích hoà vốn

![Hình 3.4. Tốc độ tăng ròng, biên lợi ích headroom và tác động chi phí quyết định ở trung vị trên bốn quy mô của tập dev v1](figures/scaling.png)

Hình 3.4 dùng tập dev. Với ngưỡng 10 km, net lần lượt là 0,975, 1,003, 1,099 và 1,056. Trên cả kết quả đóng băng v1 (`0,991 → 1,005 → 1,089 → 1,066`, Bảng 3.4) lẫn kết quả xác nhận v2 trên bảy vùng hoạt động (`0,997`, `0,983`, `0,979`, `0,994` ở bốn vùng $\le 50.909$ đỉnh; `1,041` ở 82.451 đỉnh, `1,040` ở 116.073 đỉnh và `1,028` ở 297.114 đỉnh), tốc độ tăng ròng không tăng đơn điệu theo số đỉnh $|V|$. Ba vùng phía Bắc được cắt theo hộp giới hạn lồng nhau (`ha_noi` ⊂ `ha_noi_big` ⊂ `vn_north`) cho phép tách ảnh hưởng quy mô khỏi hình thái địa lý và chỉ rõ nguyên nhân nằm ở sự tương tác giữa biên lợi ích `headroom`, khả năng khai thác của mô hình và độ đắt của truy vấn: trên các vùng đô thị dày đặc cỡ 82.000–116.000 đỉnh (`ho_chi_minh`, `ha_noi_big`), mạng lưới có nhiều hành lang song song khiến A* và Bidirectional bù trừ mạnh cho nhau (`oracle` trên `hold2` đạt `1,223` và `1,142`), khi mở rộng ra mạng liên tỉnh thưa 297.114 đỉnh (`vn_north`), các trục quốc lộ dài ít nhánh thay thế giúp A* đã gần tối ưu trên đa số truy vấn (`oracle = 1,104` trên `hold2` và `1,122` trên `hold1`), làm biên lợi ích tối đa co lại dù thời gian mỗi truy vấn lớn hơn.

Phân tích hoà vốn giải thích định lượng toàn bộ các quan sát này thông qua đẳng thức phân rã đã xác lập ở Mục 2.7. Gọi $\bar T_{base}$ là thời gian thực thi trung bình của mốc thuật toán cố định, $h = 1 - 1 / oracle$ là biên thời gian tối đa có thể tiết kiệm được, $\varphi$ là tỉ lệ biên thời gian đó mà chính sách thu hồi được trước khi trừ chi phí suy luận, và $\rho = \bar c / \bar T_{base}$ là chi phí quyết định tương đối (với $\bar c = c_{mô hình} \times coverage + c_{cổng}$ là chi phí quyết định trung bình mỗi truy vấn):

$$net = 1 / (1 - \varphi \cdot h + \rho), \qquad net > 1 \iff \varphi \cdot h > \rho$$

Ở giai đoạn đóng băng v1 trên tập `hold1` ($c = 51$ µs, cổng 10 km `G1`), bốn vùng cũ có $(h, \varphi, \rho, net)$ lần lượt là `(9,44%, 0,10, 1,80%, 0,991)` ở Đà Nẵng, `(9,46%, 0,18, 1,24%, 1,005)` ở Hà Nội, `(17,43%, 0,51, 0,67%, 1,089)` ở Hà Nội mở rộng (theo `B_dev`) và `(10,86%, 0,60, 0,31%, 1,066)` ở Bắc Bộ; riêng phần `headroom` nằm trong vùng cổng 10 km ở hai vùng nhỏ vẫn chiếm `58,4%`–`66,6%`, nhưng mô hình chỉ khai thác được `17,1%`–`27,5%` phần đó (so với `63,0%`–`63,1%` trên `80,3%`–`95,0%` ở hai vùng lớn). Bảng 3.9 mở rộng phân tích hoà vốn này sang bảy vùng hoạt động trên tập kiểm tra độc lập `hold2` dưới cấu hình đóng băng v2 ($c = 108,8347$ µs, $c_{gate} = 3,095$ µs, mốc headline bảo thủ).

**Bảng 3.9.** Phân tích hoà vốn ($\bar T_{base}, h, \varphi, \rho, net$) trên tập `hold2` của bảy vùng hoạt động theo mốc headline bảo thủ (nguồn: `docs/results/RESULTS_FINAL_V2.json`)

| Vùng đô thị (`slug`) | Số đỉnh | Mốc headline | $\bar T_{base}$ (ms) | Coverage `G2` | $h$ (%) | $\varphi$ (có cổng / không cổng) | $\varphi \cdot h$ (%) | $\rho$ (%) | Net `hold2` |
|---|---:|---|---:|---:|---:|---|---:|---:|---:|
| Đà Nẵng (`da_nang`) | 24.576 | `bidir` | 0,831 | 3,95% | 10,08% | 0,063 / 0,215 | +0,64% | 0,89% | 0,997 |
| Huế (`hue`) | 26.075 | `bidir` | 0,671 | 8,15% | 12,31% | 0,005 / 0,149 | +0,06% | 1,78% | 0,983 |
| Hải Phòng (`hai_phong`) | 30.513 | `bidir` | 0,500 | 6,30% | 8,28% | -0,016 / -0,016 | -0,13% | 1,99% | 0,979 |
| Hà Nội (`ha_noi`) | 50.909 | `bidir` | 1,372 | 20,55% | 9,56% | 0,127 / 0,319 | +1,22% | 1,86% | 0,994 |
| TP. Hồ Chí Minh (`ho_chi_minh`) | 82.451 | `bidir` | 2,377 | 38,75% | 18,26% | 0,318 / 0,387 | +5,80% | 1,90% | 1,041 |
| Hà Nội mở rộng (`ha_noi_big`) | 116.073 | `bidir` (`B_hold2`) | 2,257 | 36,15% | 12,44% | 0,462 / 0,464 | +5,75% | 1,88% | 1,040 |
| Bắc Bộ (`vn_north`) | 297.114 | `astar` | 6,818 | 73,60% | 9,39% | 0,424 / 0,424 | +3,99% | 1,22% | 1,028 |
| Cần Thơ (`can_tho`) | 17.204 | — | — | — | — | — | — | — | Loại ở S02 |
| Nha Trang (`nha_trang`) | 18.505 | — | — | — | — | — | — | — | Loại ở S02 |

Bảng 3.9 làm rõ hai cơ chế đồng thời phân ranh giới hoà vốn giữa các vùng. Trên bốn vùng từ `50.909` đỉnh trở xuống, thời gian truy vấn trung bình chỉ đạt `0,500`–`1,372` ms nên chi phí quyết định chiếm $\rho = 0,89\%$–$1,99\%$, trong khi tín hiệu hình học–landmark trên hành lang ngắn quá yếu khiến hệ số khai thác có cổng $\varphi$ chỉ đạt `-0,016` đến `0,127`, dẫn tới $\varphi \cdot h$ (`-0,13%` đến `+1,22%`) luôn nhỏ hơn $\rho$. Trên ba vùng vượt quá `80.000` đỉnh (`ho_chi_minh`, `ha_noi_big`, `vn_north`), $\bar T_{base}$ tăng lên `2,257`–`6,818` ms và mô hình khai thác ổn định $\varphi = 0,318$–$0,462$ biên lợi ích, nâng tích số thu hồi thô $\varphi \cdot h$ lên `3,99%`–`5,80%`, cao gấp hơn hai đến ba lần tỉ lệ chi phí $\rho$ (`1,22%`–`1,90%`).

Vì đẳng thức $net = 1 / (1 - \varphi \cdot h + \rho)$ tự bản thân chỉ là một phép phân rã chẩn đoán hậu nghiệm sau khi đã biết $\varphi$, đề tài kiểm định tiếp câu hỏi liệu có thể dự báo trước tốc độ tăng ròng và quyết định triển khai ($net > 1$) cho một vùng mới chỉ từ mẫu thử nhỏ $N \in \{50, 100, 300, 1000\}$ truy vấn rút từ tập `dev` (lặp 50 lần độc lập, `seed = 202607`, Mục 2.9) hay không. Trên tập `dev` ngoài fold của 13 điểm Portfolio 3 (`docs/results/breakeven_dev.md`), bộ dự báo phân rã không cần mô hình `P1` đạt `MAE = 0,0208` và độ chính xác quyết định `100,0%` tại $N = 300$ (vượt cả đối chứng hằng số `net = 1,00` có `MAE = 0,0224`, `Acc = 76,9%` lẫn đối chứng trung bình vùng khác có `MAE = 0,0293`, `Acc = 23,1%`), còn trên 7 vùng chiều dài `P2` đạt `MAE = 0,0145` (`Acc = 95,7%`). Hình 3.5 minh hoạ kết quả trên `dev` theo cỡ mẫu $N$. Bảng 3.10 đối chiếu hai bộ dự báo với giá trị `net` thật trên tập `hold2` (`docs/results/RESULTS_FINAL_V2.json:section6_breakeven`).

**Bảng 3.10.** Sai số tuyệt đối trung bình (MAE) và độ chính xác quyết định nhị phân ($net > 1$) của hai bộ dự báo hoà vốn `P1`, `P2` từ mẫu thử cỡ $N$ khi đối chiếu với `net` thật trên `hold2` (nguồn: `docs/results/RESULTS_FINAL_V2.json`)

| Tập điểm kiểm định (`hold2`) | Cỡ pilot $N$ | MAE `P1` (vs Trong) | MAE `net=1` / `TB khác` (vs Trong) | Acc quyết định `P1` (`net=1` / `TB`) | MAE `P2` (vs Gộp) | MAE `net=1` / `TB khác` (vs Gộp) | Acc quyết định `P2` (`net=1` / `TB`) |
|---|---:|---:|---|---:|---:|---|---:|
| 7 vùng chiều dài (P3) | 50 | 0,0331 | 0,0223 / 0,0307 | 98,9% (57,1% / 28,6%) | 0,0289 | 0,0246 / 0,0322 | 82,0% (57,1% / 28,6%) |
| 7 vùng chiều dài (P3) | 100 | 0,0311 | 0,0223 / 0,0307 | 99,4% (57,1% / 28,6%) | 0,0250 | 0,0246 / 0,0322 | 84,6% (57,1% / 28,6%) |
| 7 vùng chiều dài (P3) | 300 | 0,0320 | 0,0223 / 0,0307 | 100,0% (57,1% / 28,6%) | 0,0200 | 0,0246 / 0,0322 | 92,9% (57,1% / 28,6%) |
| 7 vùng chiều dài (P3) | 1000 | 0,0309 | 0,0223 / 0,0307 | 100,0% (57,1% / 28,6%) | 0,0196 | 0,0246 / 0,0322 | 94,0% (57,1% / 28,6%) |
| 13 điểm P3 (7 dài + 6 động) | 300 | 0,0295 | 0,0182 / 0,0210 | 100,0% (76,9% / 15,4%) | 0,0208 | 0,1489 / 0,2034 | 94,9% (76,9% / 76,9%) |
| 6 điểm ALT P5 (riêng) | 300 | 0,0567 | 0,0343 / 0,0225 | 100,0% (100% / 100%) | — | — | — |

Kết quả trên `hold2` ở Bảng 3.10 cần được ghi nhận trung thực ở cả mặt đạt được lẫn mặt không thắng đối chứng. Đối với bộ dự báo `P2` (chạy trực tiếp mô hình gộp không mẫu đích trên mẫu thử để dự báo hiệu năng mô hình gộp trên `hold2`), từ cỡ mẫu hợp lý $N = 300$ trở đi, `P2` thắng đồng thời cả hai mốc đối chứng ngây thơ trên 7 vùng chiều dài với `MAE = 0,0200` (so với `0,0246` của hằng số `1,00` và `0,0322` của trung bình vùng khác) cùng độ chính xác quyết định `92,9%` (`100,0%` theo trung vị 7/7 vùng; trên 13 điểm P3 đạt `MAE = 0,0208` và độ chính xác quyết định `94,9%`). Đối với bộ dự báo công thức không cần mô hình `P1`, điểm mạnh nhất là độ chính xác phân loại quyết định triển khai ($net > 1$ hay $net \le 1$) đạt `100,0%` tuyệt đối ngay tại $N = 300$ trên cả 7 vùng chiều dài (`7/7`) lẫn 13 điểm Portfolio 3 (`13/13`), bỏ xa hai đối chứng (`57,1%`/`76,9%` và `28,6%`/`15,4%`). Tuy nhiên, xét riêng sai số định lượng `MAE` trên `hold2`, `P1` (`0,0320` trên 7 vùng chiều dài, `0,0295` trên 13 điểm P3 và `0,0567` trên 6 điểm ALT P5) không thắng đối chứng hằng số `net = 1,00` (`0,0223`, `0,0182` và `0,0343`). Nguyên nhân nằm ở cấu trúc hai lớp: cổng `G2` kéo `net` thật của các vùng âm về rất sát `1,00` (`0,979`–`0,997`, tạo lợi thế tự nhiên cho dự báo hằng số `1,00`), trong khi `P1` ước lượng $\hat\rho$ theo độ phủ cứng 10 km và đường hồi quy tuyến tính $\hat\varphi = a + b \cdot \log \bar T_{pilot}$ ngoại suy cao hơn giá trị thực ở `vn_north` cũng như không phản ánh sự lệch phiên `B_dev`–`B_hold2` tại `ha_noi_big`. Tăng cỡ mẫu thử từ $N = 300$ lên $N = 1000$ trên 7 vùng làm MAE giảm khoảng 0,0011 với P1 và 0,0004 với P2, xác nhận $N = 300$ (10% cỡ tập `dev`) là ngưỡng mẫu thử thực dụng để quyết định nhị phân có nên triển khai bộ chọn hay không.

![Hình 3.5. Phân bố sai số dự báo hoà vốn từ mẫu thử theo kích thước pilot N trên tập phát triển](figures/breakeven_pilot_error.png)

### 3.7. Cái giá của việc quyết định và đánh giá cổng chi phí

Ở giai đoạn v1 trên tập `hold1` ($c = 51$ µs), phép so sánh giữa chế độ gọi mô hình cho mọi truy vấn (`G0`) và cổng khoảng cách cố định 10 km (`G1`) đã cho thấy vai trò sống còn của cơ chế cổng đối với độ trễ trung vị: trên vùng `ha_noi_big`, bỏ cổng làm độ trễ trung vị chậm đi `9,3%` (do 51 µs cộng thẳng vào các truy vấn trung vị ~0,55 ms), trong khi đặt cổng 10 km (`coverage = 30%`) giữ trung vị gần như trung tính (`-0,4%`) và bảo toàn `+12,3%` cải thiện ở `p95`; trên vùng `vn_north`, cổng 10 km (`coverage = 49%`) đưa trung vị từ `-2,4%` về `-0,1%` với `net = 1,066`. Tuy nhiên, khi mở rộng sang 7 vùng đa quy mô ở v2 với chi phí quyết định thực tế `108,8347` µs, ngưỡng khoảng cách cố định 10 km bộc lộ nhược điểm kép: trên vùng nhỏ như Hải Phòng hay Đà Nẵng, khoảng cách trên 10 km chưa bảo đảm lợi ích chọn thuật toán bù được chi phí quyết định; ngược lại trên vùng lớn như Bắc Bộ hay TP. Hồ Chí Minh, nhiều truy vấn trong dải `2`–`10` km đã tốn vài mili-giây nhưng bị cổng 10 km bỏ qua.

Trên tập phát triển gộp 21.000 truy vấn của phiên S07 (`docs/results/decision_gate.md`), phép kiểm định quy tắc chấp nhận đăng ký trước giữa cổng tuyến tính dự đoán thời gian mặc định `G2` (`G2_pooled`, $θ = 1,5779$ ms, chi phí đo ở S07 là `2,953` µs và đo đóng băng ở S08 là `3,095` µs/truy vấn) và cổng hồi quy mức tiết kiệm trực tiếp `G3` (`2,288` µs/truy vấn) cho kết quả phân minh: `G2_pooled` tăng tốc độ tăng ròng gộp từ `1,0300` (`G1`) lên `1,0369` (hiệu `+0,0069`, CI 95% `[+0,0056; +0,0084]`, hiệu trung bình theo vùng `+0,0172` `[+0,0151; +0,0193]`, vượt ngưỡng $\ge +0,005$), trong khi `G3` làm giảm kết quả xuống `1,0257` (hiệu `-0,0044`, CI 95% `[-0,0059; -0,0028]`, không đạt quy tắc). Khi đưa cổng đóng băng `G2_pooled` sang chấm độc lập trên tập `hold2` đối chiếu với hai mốc `G0` và `G1` (đã trừ đủ `3,095` µs cổng trên mọi truy vấn và `108,8347` µs mô hình khi mở cổng), kết quả tổng hợp và chi tiết theo từng vùng được trình bày tại Bảng 3.11.

**Bảng 3.11.** Đối chiếu ba cơ chế cổng (`G0` không cổng, `G1` cố định 10 km, `G2` tuyến tính đóng băng) trên tập `hold2` ở cả mô hình nội vùng và mô hình gộp LOGO `F100` (nguồn: `docs/results/RESULTS_FINAL_V2.json`)

| Vùng / chế độ tổng hợp | `G0` không cổng: Net (Cov / Med Δ%) | `G1` 10 km: Net (Cov / Med Δ%) | `G2` đóng băng: Net (Cov / Med Δ% / Chi phí TB) | Hiệu `G2 − G1` (CI 95%) |
|---|---|---|---|---|
| `da_nang` (Nội vùng) | 0,901 (100% / -10,5%) | 0,972 (30,0% / +1,3%) | 0,997 (4,0% / +0,5% / 7,4 µs) | +0,0260 [+0,0217; +0,0300] |
| `hue` (Nội vùng) | 0,874 (100% / -31,3%) | 0,967 (30,0% / -0,6%) | 0,983 (8,2% / -0,9% / 12,0 µs) | +0,0161 [+0,0080; +0,0240] |
| `hai_phong` (Nội vùng) | 0,820 (100% / -38,9%) | 0,938 (30,0% / -0,3%) | 0,979 (6,3% / -1,1% / 10,0 µs) | +0,0417 [+0,0375; +0,0461] |
| `ha_noi` (Nội vùng) | 0,953 (100% / -6,6%) | 0,997 (30,0% / +1,1%) | 0,994 (20,5% / -0,4% / 25,5 µs) | -0,0034 [-0,0095; +0,0029] |
| `ho_chi_minh` (Nội vùng) | 1,026 (100% / +11,4%) | 1,039 (30,0% / +1,9%) | 1,041 (38,8% / +4,1% / 45,3 µs) | +0,0017 [-0,0026; +0,0063] |
| `ha_noi_big` (Nội vùng) | 1,010 (100% / -8,1%) | 1,024 (30,0% / +7,8%) | 1,040 (36,1% / +5,7% / 42,4 µs) | +0,0165 [+0,0095; +0,0244] |
| `vn_north` (Nội vùng) | 1,024 (100% / -5,7%) | 1,027 (49,0% / -1,7%) | 1,028 (73,6% / -5,9% / 83,2 µs) | +0,0012 [-0,0011; +0,0037] |
| Trung bình 7 vùng (Nội vùng) | 0,9441 (100% / -12,81%) | 0,9947 (32,7% / +1,37%) | 1,0089 (26,8% / +0,28% / 32,24 µs) | +0,0142 [+0,0121; +0,0163] |
| Trung bình 7 vùng (LOGO `F100`) | 0,9221 (100% / -16,73%) | 0,9771 (32,7% / +2,82%) | 1,0028 (26,8% / +1,54% / 32,24 µs) | +0,0258 [+0,0225; +0,0289] |

Bảng 3.11 cho thấy G2 có net trung bình cao hơn G0 và cải thiện có ý nghĩa thống kê so với G1 trên hold2. Không dùng cổng (`G0`) làm trung bình `net` tụt xuống `0,9441` và làm độ trễ trung vị xấu đi `-12,81%` (riêng ở Hải Phòng và Huế mất `-38,9%` và `-31,3%` ở trung vị). So với `G1` (`0,9947`, chi phí trung bình `35,60` µs/truy vấn), cổng `G2` tự động thích nghi độ phủ theo quy mô thật của vùng — co độ phủ xuống `4,0%`–`8,2%` ở Đà Nẵng, Hải Phòng, Huế (giúp thu hồi từ `+0,0161` đến `+0,0417` điểm `net`) và mở rộng độ phủ lên `36,1%`–`73,6%` ở ba vùng lớn (tăng thêm `+0,0165` `[+0,0095; +0,0244]` tại `ha_noi_big`) — qua đó đưa trung bình `net` nội vùng qua ngưỡng hoà vốn lên `1,0089` (hiệu `+0,0142`, CI 95% `[+0,0121; +0,0163]`, chi phí quyết định trung bình giảm còn `32,24` µs/truy vấn) và nâng trung bình `net` chuyển giao LOGO `F100` từ mức lỗ `0,9771` lên mức có lãi `1,0028` (hiệu `+0,0258`, CI 95% `[+0,0225; +0,0289]`).

### 3.8. Huấn luyện gộp đa vùng và chuyển giao

Ở giai đoạn v1, khi huấn luyện mô hình đơn nguồn trên 38 đặc trưng gốc `V0` (chứa 26 cột mang đơn vị mét tuyệt đối) của một vùng rồi đem chấm trực tiếp trên vùng khác dưới cổng 10 km và chi phí 51 µs (`docs/results/cross_city_net.json`), chuyển giao thất bại hoàn toàn ở cả bốn hướng thử nghiệm: Đà Nẵng → Hà Nội đạt `net = 0,962` (`[0,956; 0,968]`, độ chính xác phân lớp `0,565`), Hà Nội → Đà Nẵng đạt `0,820` (`[0,806; 0,834]`, `0,470`), Đà Nẵng → Hà Nội mở rộng đạt `0,937` (`[0,912; 0,960]`, `0,316`) và Hà Nội mở rộng → Hà Nội đạt `0,883` (`[0,868; 0,898]`, `0,428`), trung bình chỉ đạt `0,900`. Để kiểm tra xem thất bại đó là giới hạn bản chất của bài toán hay là hệ quả của đặc trưng phụ thuộc quy mô và huấn luyện đơn nguồn, phiên S04b thực hiện lưới kiểm chứng chéo bỏ-một-đồ-thị (LOGO) trên tập `dev` của 7 vùng hoạt động (mỗi lượt gộp 6 vùng = `18.000` mẫu nguồn, chấm trên `3.000` mẫu vùng đích còn lại dưới cổng 10 km, $c = 51$ µs, theo `B_dev`). Bảng 3.12 và Hình 3.6 tóm tắt kết quả chọn biến thể từ `docs/results/logo_dev.md` và `docs/results/decision_variant.md`.

**Bảng 3.12.** Trung bình tốc độ tăng ròng LOGO trên tập `dev` của 7 vùng hoạt động (cổng 10 km, 51 µs, theo `B_dev`) qua bốn biến thể đặc trưng và bốn họ mô hình (nguồn: `docs/results/logo_dev.md`, `docs/results/logo_dev_cs.md` và `docs/results/decision_variant.md`)

| Biến thể | Số cột | `logreg` | `mlp` (không CS) | `histgb` (không CS) | `rf` | `mlp` (có CS) | `histgb` (có CS) | Số vùng `Net > 1` (`mlp` không CS) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `V0` (gốc v1, có mét) | 38 | 0,9064 | 0,9219 | 0,9213 | 0,9250 | 0,9183 | 0,9163 | 2 / 7 |
| `V1` (thuần vô hướng) | 18 | 0,9838 | 0,9760 | 0,9847 | 0,9768 | 0,9654 | 0,9755 | 2 / 7 |
| `V1a` (`V1` + `log_euclidean`) | 19 | 0,9880 | 0,9820 | 0,9796 | 0,9732 | 0,9812 | 0,9716 | 2 / 7 |
| `V2` (`V1a` + 4 cột `g_*`) | 23 | 0,9020 | 0,9987 | 0,9998 | 0,9597 | 0,9970 | 0,9958 | 3 / 7 |

Bảng 3.12 cho thấy ngay cả khi đã huấn luyện gộp 6 vùng nguồn, biến thể `V0` chứa đơn vị mét vẫn sụp đổ với trung bình `net = 0,9219` trên `mlp` (kém mô hình nội vùng `V0` `1,0274` tới `-0,1055`). Việc khử đơn vị mét tuyệt đối ở `V1` kéo trung bình `net` nhảy vọt `+0,0541` điểm lên `0,9760`; thêm tín hiệu độ đắt `log_euclidean` ở `V1a` nâng lên `0,9820`; và bổ sung 4 bất biến ngữ cảnh cấp đồ thị (`g_log_n`, `g_lbtight`, `g_oneway_share`, `g_mean_edge_len`) ở `V2` đưa trung bình `net` lên `0,9987` (`3/7` vùng lớn đạt $net > 1$: `ha_noi_big` `1,111`, `vn_north` `1,035`, `ho_chi_minh` `1,012`), thu hẹp hơn 83% khoảng cách so với mô hình nội vùng `V2` (`1,0158`). Áp dụng đúng quy tắc đăng ký trước, `V2` đứng đầu với khoảng cách `+0,0167 > 0,005` so với `V1a` (Quy tắc 1), `histgb` (`0,9998`) chỉ nhỉnh hơn `mlp` `0,0012 <= 0,01` nên giữ kiến trúc triển khai `mlp` (Quy tắc 3), và gán trọng số nhạy chi phí (`0,9970`) không vượt bản thường nên đặt `cost_sensitive = false` (Quy tắc 4).

![Hình 3.6. So sánh tốc độ tăng ròng LOGO trên tập phát triển giữa bốn biến thể đặc trưng V0..V2 với mô hình huấn luyện nội vùng](figures/logo_net_by_graph.png)

Trên tập kiểm tra độc lập `hold2` và `hold2u` dưới cấu hình đóng băng v2 (`V2 + mlp + G2`, trừ `108,8347` µs mô hình và `3,095` µs cổng, lấy headline bảo thủ), Bảng 3.13 và Hình 3.7 trình bày kết quả của cả năm mức ngân sách dữ liệu vùng đích gồm `Z0` (0 nhãn đích cho MLP và bộ ước lượng, tự đoán baseline mặc định bằng hồi quy log-runtime gộp), `F100` (100 mẫu `dev` đích chỉ dùng để chọn baseline mặc định, giữ nguyên MLP nguồn), và `F+(N)` ($N \in \{300, 1000, 3000\}$ mẫu `dev` đích gộp vào 18.000 mẫu nguồn huấn luyện lại MLP). Các chế độ dùng chung cổng G2 đã đóng băng, được học từ dev của cả bảy vùng, kể cả vùng đích.

**Bảng 3.13.** Kết quả chuyển giao LOGO (`Z0`, `F100`, `F+`) so với mô hình nội vùng trên tập `hold2` và `hold2u` (headline bảo thủ; đối chiếu chuyển giao đơn nguồn v1 `0,820–0,962`, TB `0,900`; nguồn: `docs/results/RESULTS_FINAL_V2.json`)

| Vùng đích / tổng hợp | Nội vùng (`3.000` đích) | `Z0` (0 mẫu, `B̂`) | `F100` (100 mẫu chọn `B̂`) | Hiệu `F100 − Nội vùng` (CI 95%) | `F+(300)` | `F+(1000)` | `F+(3000)` |
|---|---:|---|---|---|---:|---:|---:|
| `da_nang` (`hold2`) | 0,997 | 0,982 (`bidir`) | 0,982 (`bidir`) | -0,016 [-0,027; -0,006] | 0,987 | 0,987 | 0,988 |
| `hue` (`hold2`) | 0,983 | 0,982 (`bidir`) | 0,982 (`bidir`) | -0,001 [-0,002; +0,000] | 0,983 | 0,983 | 0,987 |
| `hai_phong` (`hold2`) | 0,979 | 0,976 (`bidir`) | 0,976 (`bidir`) | -0,003 [-0,007; +0,000] | 0,980 | 0,980 | 0,980 |
| `ha_noi` (`hold2`) | 0,994 | 0,949 (`astar`) | 0,982 (`bidir`) | -0,012 [-0,018; -0,006] | 0,987 | 0,989 | 0,994 |
| `ho_chi_minh` (`hold2`) | 1,041 | 1,031 (`astar`) | 1,031 (`astar`) | -0,010 [-0,023; +0,004] | 1,044 | 1,048 | 1,040 |
| `ha_noi_big` (`hold2`) | 1,040 | 1,047 (`bidir`) | 1,054 (`astar`) | +0,014 [+0,005; +0,023] | 1,045 | 1,030 | 1,035 |
| `vn_north` (`hold2`) | 1,028 | 0,993 (`bidir`) | 1,013 (`astar`) | -0,016 [-0,024; -0,006] | 1,027 | 1,026 | 1,028 |
| TB 7 vùng (`hold2` bảo thủ) | 1,009 | 0,994 (2/7 `>1`) | 1,003 (3/7 `>1`) | -0,006 | 1,008 | 1,006 | 1,008 |
| TB 7 vùng (`hold2u` tự nhiên) | 1,016 | 1,010 (3/7 `>1`) | 1,012 (3/7 `>1`) | -0,004 | 1,016 | 1,014 | 1,018 |

Kết luận mới từ Bảng 3.13 đảo ngược hoàn toàn nhận định "mô hình không chuyển giao được" của giai đoạn v1. Ngay ở chế độ không dùng nhãn đích để khớp hai mô hình chọn thuật toán (`Z0`), mô hình gộp đạt trung bình `0,994` trên `hold2` và `1,010` trên `hold2u` (cao hơn gần 10 điểm phần trăm so với mức trung bình `0,900` của chuyển giao đơn nguồn v1), và nút thắt còn lại của `Z0` không nằm ở bộ phân loại MLP mà nằm ở việc đoán nhầm thuật toán mặc định dưới cổng (`Z0` chỉ đoán đúng `B_dev` trên `3/7` vùng, ví dụ đoán `astar` thay vì `bidir` ở `ha_noi` làm `net` tụt xuống `0,949` và đoán `bidir` thay vì `astar` ở `vn_north` làm `net` còn `0,993`). Chỉ cần đo đúng `100` truy vấn đích để chọn thuật toán mặc định mà không huấn luyện lại một trọng số nào của MLP (`F100`, nhận diện đúng `B_dev` trên `6/7` vùng), tốc độ tăng ròng trung bình vượt ngưỡng hoà vốn lên `1,003` trên `hold2` (`1,012` trên `hold2u`), đạt $net > 1$ trên cả 3/3 vùng lớn (`ha_noi_big` `1,054`, vượt cả mô hình nội vùng `1,040` thêm `+0,014` `[+0,005; +0,023]` nhờ không bị quá khớp vào nhãn `dev` lệch phiên; `ho_chi_minh` `1,031`; `vn_north` `1,013`) và chỉ còn kém mô hình nội vùng `3.000` mẫu trung bình `-0,006`. Khi bổ sung `300` truy vấn đích vào huấn luyện gộp (`F+(300)`), hiệu năng đạt `1,008` trên `hold2` (cả 3/3 vùng lớn đều có cận dưới CI 95% $> 1$, chỉ lệch `-0,001` so với `1,009` của nội vùng) và `1,016` trên `hold2u` (bằng khít mô hình nội vùng), giảm 10 lần số mẫu huấn luyện đích của MLP cho vùng đô thị mới.

![Hình 3.7. Đường cong chuyển giao LOGO theo số lượng truy vấn đích N và đối chiếu từng vùng trên hold2 (ô trái gồm cả hold2 và hold2u)](figures/transfer_hold2.png)

### 3.9. Ablation đặc trưng và mức đóng góp của biến thể chọn

Trong quá trình kiểm toán mã nguồn cho đợt hoàn thiện v2, nhóm phát hiện bảng ablation đặc trưng của báo cáo v1 (chạy bởi tệp đóng băng `ml/ablation.py`) chỉ lọc nhóm landmark theo tiền tố `lb_` và `euclid_over`, vô tình bỏ sót toàn bộ 16 cột cận dưới sắp thứ tự `lm_1..lm_16` nên chỉ đánh giá 6/22 cột landmark và 22/38 cột tổng cộng. Mô-đun `ml/ablation_v2.py` khôi phục đầy đủ phân hoạch 38 cột của `V0` gồm `geometry` (6 cột), `graph` (10 cột) và `landmark` (22 cột: `lm_1..lm_16` cộng 6 cột thống kê tổng hợp) và chạy kiểm chứng chéo phân tầng 5-fold (`HistGradientBoostingClassifier`, `seed = 42`, cổng 10 km, 51 µs) trên tập `dev` của cả 7 vùng hoạt động. Bảng 3.14 tổng hợp kết quả đầy đủ từ `docs/results/ablation_v2.md`.

**Bảng 3.14.** Kết quả cắt bỏ nhóm đặc trưng đầy đủ 38 cột (5-fold CV trên tập `dev` của 7 vùng hoạt động: Độ chính xác phân lớp / Tốc độ tăng ròng có cổng 10 km; bản v1 cũ chỉ dùng 22 cột do thiếu `lm_1..lm_16`; nguồn: `docs/results/ablation_v2.md`)

| Vùng đô thị (`ALL`) | `geometry` (6 cột) | `graph` (10 cột) | `landmark` (22 cột) | `geom+graph` (16 cột) | `geom+lm` (28 cột) | `graph+lm` (32 cột) | `all` (38 cột) |
|---|---|---|---|---|---|---|---|
| `da_nang` | 0,545 / 0,956 | 0,548 / 0,959 | 0,601 / 0,978 | 0,567 / 0,965 | 0,644 / 0,992 | 0,614 / 0,981 | 0,653 / 0,988 |
| `hue` | 0,509 / 0,949 | 0,532 / 0,951 | 0,602 / 0,968 | 0,561 / 0,965 | 0,621 / 0,985 | 0,624 / 0,984 | 0,633 / 0,994 |
| `hai_phong` | 0,615 / 0,923 | 0,651 / 0,943 | 0,700 / 0,975 | 0,667 / 0,945 | 0,719 / 0,983 | 0,718 / 0,980 | 0,732 / 0,984 |
| `ha_noi` | 0,503 / 0,962 | 0,535 / 0,971 | 0,604 / 1,004 | 0,530 / 0,978 | 0,611 / 1,011 | 0,612 / 1,002 | 0,616 / 1,013 |
| `ho_chi_minh` | 0,531 / 1,038 | 0,519 / 0,976 | 0,598 / 1,042 | 0,561 / 1,045 | 0,631 / 1,081 | 0,616 / 1,048 | 0,645 / 1,080 |
| `ha_noi_big` | 0,815 / 1,045 | 0,820 / 1,054 | 0,892 / 1,103 | 0,830 / 1,057 | 0,896 / 1,108 | 0,889 / 1,104 | 0,895 / 1,107 |
| `vn_north` | 0,807 / 1,023 | 0,815 / 1,015 | 0,839 / 1,037 | 0,834 / 1,038 | 0,858 / 1,051 | 0,849 / 1,044 | 0,859 / 1,058 |

Khi khôi phục đủ 16 cột `lm_1..lm_16`, vai trò chủ đạo của thông tin cận dưới landmark càng thể hiện rõ nét và nhất quán trên tất cả 7 vùng: trên `ha_noi_big`, riêng nhóm `landmark` 22 cột nâng độ chính xác lên `0,892` (cao hơn mức `0,874` khi chỉ dùng 6 cột tóm tắt ở bản cũ) và đạt `net = 1,103`, bỏ xa tổ hợp 16 cột không có landmark `geometry+graph` (`0,830 / 1,057`); quy luật tương tự lặp lại trên `vn_north` (`landmark` `1,037` và `geom+lm` `1,051` so với `graph` `1,015`), `ho_chi_minh` (`geom+lm` `1,081` so với `graph` `0,976`) và `ha_noi` (`landmark` `1,004` là nhóm đơn lẻ duy nhất vượt `1,000`). Sự bổ trợ giữa `geometry` và `landmark` (`geom+lm`, 28 cột) nắm giữ hầu hết năng lực phân biệt của toàn bộ 38 cột (`all`), vì tỉ lệ giữa cận dưới đường đi qua mốc và khoảng cách đường chim bay đo trực tiếp mức độ thẳng hay vòng vèo của hành lang tìm kiếm — đúng yếu tố quyết định xem heuristic của A* có cắt giảm đủ số đỉnh mở rộng để thắng Bidirectional hay không.

![Hình 3.8. Mức quan trọng đặc trưng trên vùng Hà Nội mở rộng cho thấy các cận dưới landmark dẫn đầu](figures/importance_ha_noi_big.png)

Hình 3.8 biểu diễn độ quan trọng theo Random Forest, với ba đặc trưng dẫn đầu là lm_1, lb_hops và lb_max. Phân tích mức quan trọng từng đặc trưng bằng phép hoán vị trên HistGradientBoosting nội vùng (phép đo riêng, nguồn `ml/models/ha_noi_big_3k/feature_importance.json`, nơi hai cột dẫn đầu là `lm_1 = 0,1854` và `lb_over_euclid = 0,0526`, tương tự trên `vn_north` là `lm_1 = 0,0556` và `lb_over_euclid = 0,0362`) cùng mức đóng góp biên của các thành phần trong biến thể đóng băng `V2` (23 cột) giải thích vì sao `V2` vừa gọn hơn `V0` 15 cột vừa chuyển giao được qua các vùng. Trong `V2`, nhóm tỉ số landmark vô hướng (`lb_over_euclid`, `euclid_over_lb`, `s_lm1_over_euclid`..`s_lm4_over_euclid`, `s_lbmean_over_euclid`) và số chặng chuẩn hoá (`hops_estimate`, `lb_hops`, `s_log_hops`) bảo toàn thông tin độ chặt hành lang mà không bị lệch thang mét (mang lại bước nhảy `+0,0541` điểm LOGO từ `V0` lên `V1` ở Bảng 3.12); cột `log_euclidean` khôi phục tín hiệu độ đắt theo quy mô truy vấn (`+0,0060` điểm ở `V1a`); còn bốn đặc trưng ngữ cảnh đồ thị (`g_log_n` trải từ `10,110` đến `12,602`, `g_mean_edge_len` từ `81,64` đến `134,92` m, `g_oneway_share` từ `0,0331` đến `0,0855`, và `g_lbtight` trong dải hẹp `1,1609`–`1,2392` với CV ≈ 2,3%, nguồn `S04b_REPORT.md`) đóng góp thêm `+0,0167` điểm LOGO và đồng thời là nhóm biến trụ cột trong phương trình chuẩn hoá của cổng `G2_pooled` (`docs/results/decision_gate.md`), nơi trọng số hồi quy chuẩn hoá lớn nhất thuộc về `log_euclidean` (`+1,4885`), `g_log_n` (`+0,4689`), `g_lbtight` (`-0,1554`) và cặp tỉ số độ chặt landmark `lb_over_euclid` / `s_lm1_over_euclid` (`+0,1096`).

### 3.10. Thuật toán ALT: độ đa dạng portfolio và landmark lỗi thời

Để trả lời bằng số liệu thực nghiệm câu hỏi vì sao không đưa thẳng thuật toán dùng chỉ mục landmark ALT vào tập ứng viên hoặc thay thế hoàn toàn bộ chọn học máy, đề tài khảo sát cả hai kịch bản: trọng số chiều dài tĩnh (giai đoạn v1 trên 3.000 truy vấn `dev` của `ha_noi_big`) và trọng số thời gian biến động khi bảng landmark bị lỗi thời (giai đoạn v2 trên tập độc lập `hold2` với 6 tổ hợp `3 vùng × 2 chế độ`).

Ở chế độ trọng số chiều dài tĩnh trên vùng `ha_noi_big` (`116.073` đỉnh, Bảng 3.15 và Hình 3.9), khi bảng 16 landmark hai chiều khớp chính xác với trọng số cạnh đang tìm đường, ALT hoàn thành 3.000 truy vấn chỉ trong `1.566` ms — nhanh gấp `5,1` lần A* (`8.011` ms) và thắng `97,6%` số truy vấn. Hệ quả trực tiếp là bộ chọn lý tưởng `oracle` của tập bốn thuật toán đạt `1.560` ms (T_ALT / T_oracle = 1,004), làm h giảm từ 16,20% xuống còn `0,41%`. Với $h = 0,41\%$, ngay cả một bộ chọn lý tưởng biết trước tương lai trên bốn thuật toán, nếu phải trả `51` µs mỗi lần gọi mô hình, cũng chỉ đạt $1.566 / (1.560 + 0,051 \times 3.000) = 0,914$ khi không dùng cổng và `0,973` khi dùng cổng 10 km — nghĩa là chắc chắn lỗ ròng.

**Bảng 3.15.** Tổng thời gian chạy 3.000 truy vấn `dev` trên vùng Hà Nội mở rộng (116.073 đỉnh, trọng số chiều dài tĩnh) khi bổ sung ALT vào portfolio (nguồn: `docs/results/RESULTS_FINAL.md`)

| Thuật toán | Tổng thời gian (ms) | Tương quan trong portfolio 4 thuật toán |
|---|---:|---|
| Dijkstra | 12.148 | Không chỉ mục, duyệt rộng làm chuẩn kiểm chứng |
| A* | 8.011 | Mốc `B_dev` của portfolio 3 thuật toán không chỉ mục |
| Bidirectional Dijkstra | 8.554 | Không chỉ mục, tìm kiếm hai phía |
| ALT (16 landmark tĩnh) | 1.566 | Nhanh gấp 5,1× A*, thắng 97,6% truy vấn, làm headroom còn 0,41% |

![Hình 3.9. Bổ sung ALT tĩnh làm biên lợi ích của bài toán chọn thuật toán trên vùng Hà Nội mở rộng sụp từ 16,20% xuống 0,4%](figures/alt_portfolio.png)

Để kiểm tra giả thuyết liệu sự biến động của giao thông thực tế làm bảng landmark thông thoáng (`tfree`) bị lỗi thời có mở lại dư địa có lãi cho bộ chọn học máy hay không, thí nghiệm v2 đo 5 thuật toán (`dijkstra`, `astar`, `bidir`, `alt_stale`, `alt_fresh`) trên 3 vùng (`da_nang`, `ha_noi`, `ha_noi_big`) dưới hai chế độ trọng số thời gian chỉ tăng gồm giờ cao điểm toàn cục (`tpeak`, toàn mạng chậm đi `1,18`–`2,50` lần) và sự cố cục bộ (`tinc`, `2,28%`–`11,74%` số cạnh trong 5 vùng bán kính 1.500 m bị nhân 3 thời gian). Sau khi phân tích trên tập `dev` tại phiên S06 (`docs/results/alt_regimes_dev.md`), toàn bộ 6 tổ hợp được chấm độc lập một lần trên tập `hold2` (2.000 truy vấn/tổ hợp, cấu hình đóng băng `V2 + mlp + G2`, trừ `108,8347` µs và `3,095` µs cổng). Kết quả đầy đủ từ `docs/results/RESULTS_FINAL_V2.json:section7_alt_hold2` và `docs/results/landmark_recompute_time.json` được tổng hợp tại Bảng 3.16 và Hình 3.10.

**Bảng 3.16.** Kết quả 6 tổ hợp ALT với landmark lỗi thời (`alt_stale`) và landmark tính mới (`alt_fresh`) trên tập `hold2` (2.000 truy vấn/tổ hợp; nguồn: `docs/results/RESULTS_FINAL_V2.json` và `docs/results/landmark_recompute_time.json`)

| Vùng / chế độ | Tổng thời gian D / A* / B / Stale / Fresh (s) | `T_A* / T_stale` · `T_A* / T_fresh` | Trung vị `lb/d` stale → fresh | Headroom P3 / P5 | Net P5 `G2` [CI 95%] (`G1` / `G0`) | Tính lại landmark & hoà vốn |
|---|---|---|---|---|---|---|
| `da_nang tpeak` | 2,442 / 3,977 / 1,277 / 2,039 / 0,746 | 1,95× · 5,33× | 0,523 → 0,781 | 4,74% / 7,72% | 0,989 [0,987; 0,990] (0,920 / 0,775) | 1,45 s → 2.236 truy vấn |
| `da_nang tinc` | 2,606 / 3,991 / 1,560 / 1,129 / 0,702 | 3,54× · 5,69× | 0,795 → 0,859 | 4,40% / 6,08% | 0,988 [0,987; 0,990] (0,915 / 0,763) | 1,68 s → 7.890 truy vấn |
| `ha_noi tpeak` | 4,821 / 6,388 / 2,103 / 3,594 / 0,830 | 1,78× · 7,69× | 0,540 → 0,805 | 2,12% / 1,84% | 0,966 [0,963; 0,969] (0,927 / 0,792) | 2,43 s → 1.759 truy vấn |
| `ha_noi tinc` | 4,412 / 5,426 / 2,326 / 0,977 / 0,779 | 5,55× · 6,97× | 0,853 → 0,862 | 2,20% / 13,38% | 0,960 [0,953; 0,966] (0,911 / 0,757) | 2,99 s → 30.207 truy vấn |
| `ha_noi_big tpeak` | 7,150 / 7,861 / 2,787 / 5,206 / 1,227 | 1,51× · 6,40× | 0,500 → 0,763 | 1,96% / 3,84% | 0,949 [0,946; 0,952] (0,949 / 0,849) | 7,09 s → 3.563 truy vấn |
| `ha_noi_big tinc` | 6,343 / 6,925 / 3,106 / 1,588 / 1,073 | 4,36× · 6,45× | 0,814 → 0,838 | 1,56% / 6,86% | 0,942 [0,939; 0,945] (0,943 / 0,831) | 6,99 s → 27.139 truy vấn |

![Hình 3.10. Tổng thời gian thực thi năm thuật toán và biên lợi ích Portfolio 3 so với Portfolio 5 dưới trọng số thời gian động trên hold2](figures/alt_regimes_hold2.png)

Bảng 3.16 cung cấp câu trả lời định lượng trọn vẹn cho bài toán ALT dưới trọng số động qua ba phát hiện rõ ràng:

1. Thứ nhất, khi hệ thống duy trì được bảng landmark cập nhật (`alt_fresh`), thuật toán này thống trị tuyệt đối ở cả 6/6 tổ hợp: nhanh gấp `5,33×`–`7,69×` so với A* (vốn bị suy yếu nặng hơn cả Dijkstra do cận dưới đường chim bay chia cho vận tốc tối đa `76,5`–`90,0` km/h quá lỏng so với vận tốc đô thị thực tế) và nhanh gấp `1,71×`–`2,99×` so với Bidirectional. Vì thời gian trung bình một truy vấn của `alt_fresh` chỉ còn `0,35`–`0,61` ms trong khi `alt_fresh` luôn là cả `B_dev` lẫn `B_hold`, bộ chọn học máy trên Portfolio 5 thuật toán đạt `0/6` tổ hợp có $net > 1$ (`0,942`–`0,989` với cổng `G2`, cận trên CI 95% đều dưới `1,00`; `0,911`–`0,949` với cổng `G1`; `0,757`–`0,849` khi không cổng; trên tập `dev` tại S06 cũng đạt `0/6` với `0,916`–`0,973`).
2. Thứ hai, hiệu năng của ALT dùng landmark lỗi thời (`alt_stale`) phân nhánh mạnh theo bản chất biến động giao thông. Dưới sự cố cục bộ (`tinc`), vì phần lớn mạng đường ngoài 5 vùng sự cố giữ nguyên thời gian đi tự do nên tỉ số độ chặt trung bình của cận dưới `lb/d` giữ ở mức cao `0,795`–`0,853`; nhờ đó `alt_stale` vẫn nhanh gấp `3,54×`–`5,55×` A* và nhanh hơn Bidirectional từ `1,38×` đến `2,38×` trên cả ba vùng, khiến việc tính lại 16 landmark (`1,68`–`6,99` s) cần tới `7.890`–`30.207` truy vấn mới thu hồi đủ thời gian tiền xử lý. Ngược lại, dưới ùn tắc giờ cao điểm toàn cục (`tpeak`), độ chặt `lb/d` của bảng mốc thông thoáng sụt xuống chỉ còn `0,500`–`0,540`: dù vẫn nhanh hơn A* `1,51×`–`1,95×`, `alt_stale` bị chậm hơn ngược lại so với Bidirectional không cần chỉ mục từ `1,59×` đến `1,87×` (`2,039` so với `1,277` s ở Đà Nẵng; `3,594` so với `2,103` s ở Hà Nội; `5,206` so với `2,787` s ở Hà Nội mở rộng), và chi phí tính lại bảng mốc mới (`1,45`–`7,09` s) hoà vốn rất nhanh chỉ sau `1.759`–`3.563` truy vấn.
3. Thứ ba, ngay cả khi loại bỏ cả hai biến thể ALT để chỉ xét Portfolio 3 thuật toán không chỉ mục dưới trọng số thời gian (`Headroom P3` trong Bảng 3.16), việc A* mất hiệu lực heuristic làm Bidirectional thống trị gần như toàn diện và kéo `headroom` sụp xuống chỉ còn `1,56%`–`4,74%` (`net` trên `dev` chỉ đạt `0,977`–`0,990`). Như vậy, nếu hệ thống cho phép tiền xử lý và cập nhật định kỳ chỉ mục landmark vài giây mỗi khi chuyển khung giờ cao điểm thì dùng thẳng `alt_fresh` là lựa chọn tối ưu; bài toán chọn thuật toán không chỉ mục theo truy vấn chỉ đặt ra và sinh lãi ròng trong các môi trường không duy trì chỉ mục tiền xử lý theo bộ trọng số (như hàm truy vấn không trạng thái kiểu pgRouting hoặc đồ thị có trọng số tuỳ biến theo từng yêu cầu) trên quy mô mạng đủ lớn để các thuật toán trong tập ứng viên cân sức.

### 3.11. Chi phí suy luận và chi phí cổng

Chi phí quyết định trên đường phục vụ trực tuyến được đo trực tiếp bằng `onnxruntime` trên CPU đơn luồng (lấy trung vị của 7 vòng × 300 lần lặp sau bước khởi động, trong cửa sổ giữ khoá độc quyền `.bench_lock`). Bảng 3.17 đặt cạnh số đo độ trễ suy luận ONNX của năm cấu hình mô hình ở giai đoạn v1 (`V0` 38 cột, nguồn `docs/PIPELINE_FREEZE.md`) và bảng phân rã đầy đủ toàn chuỗi trích đặc trưng, suy luận ONNX và đánh giá cổng `G2` ở giai đoạn đóng băng v2 (`V2` 23 cột, đo trên vùng Hà Nội tại phiên S08, nguồn `docs/results/overhead_v2.json`).

**Bảng 3.17.** Độ trễ suy luận ONNX đơn dòng, theo lô 256 dòng và phân rã chi phí quyết định đóng băng v1–v2 (nguồn: `docs/PIPELINE_FREEZE.md` và `docs/results/overhead_v2.json`)

| Thành phần / cấu hình đo | Đơn dòng (µs / truy vấn) | Theo lô lớn (µs / dòng) | Ghi chú cấu hình và quy tắc áp dụng |
|---|---:|---:|---|
| Logistic Regression (`V0`, 38 cột, ONNX v1) | 29,1 | 0,9 (lô 256) | Đối chứng tuyến tính giai đoạn v1 |
| Random Forest 50 / 100 / 400 cây (`V0`, ONNX v1) | 28,2 / 31,9 / 43,7 | 1,6 / 2,5 / 6,3 (lô 256) | Chi phí gọi ONNX Runtime (~27–30 µs) chiếm phần chính |
| MLP `64–32` (`V0`, 38 cột, ONNX đóng băng v1) | 48,1 (+3,0 đặc trưng = 51,0) | 1,8 (lô 256) | Hằng số đóng băng $c = 51,0$ µs của `freeze-v1` |
| MLP `64–32` (`V2`, 23 cột, chỉ ONNX tại S08) | 42,78 | 0,68 (lô 256) | Khớp nhãn 100,0% với `scikit-learn`; tệp ONNX 16.414 byte |
| Trích đặc trưng `CityContext` + `add_v2_columns` (S08) | 66,05 (lô 300 dòng) | 8,86 (lô 3.000 dòng) | Gồm `30,31` µs `CityContext.features` + `33,46` µs `add_v2_columns` |
| Tổng `model_and_features` đóng băng v2 (Quy tắc `D8`) | 108,8347 | — | Lệch `+113,40% > 20%` so với 51 µs → áp dụng làm $c$ cho S10 |
| Cổng tuyến tính `G2_pooled` (7 cột, thuần NumPy, S08) | 3,095 | — | Trung vị 7 vòng × 10.000 lần (S07: `2,953` µs), đạt ngưỡng $\le 5,0$ µs |

Ba nhận xét kỹ thuật rút ra từ Bảng 3.17. Thứ nhất, bản thân thời gian suy luận mạng nơ-ron qua ONNX Runtime ở mức đơn dòng chỉ tốn `42,78` µs cho biến thể `V2` 23 cột (nhanh hơn `11,1%` so với `48,1` µs của `V0` 38 cột) và gần như không nhạy với độ lớn mô hình do chi phí chuyển tiếp qua khung gọi Python–C++ của ONNX Runtime (~`27`–`30` µs) chiếm tỷ trọng áp đảo; khi gom truy vấn thành lô 256 dòng, chi phí suy luận mỗi dòng hạ xuống chỉ còn `0,68` µs (`V2`) đến `1,8` µs (`V0`). Thứ hai, việc tổng chi phí `model_and_features` ở v2 tăng lên `108,8347` µs (kích hoạt Quy tắc `D8`) đến từ việc phép đo S08 tính trung thực toàn bộ chi phí khởi tạo và sao chép khung dữ liệu `pandas.DataFrame` trên lô 300 truy vấn (`66,05` µs/truy vấn, trong khi trên lô 3.000 truy vấn chi phí phân bổ này giảm còn `8,86` µs/truy vấn); giữ nguyên mức phạt `108,8347` µs giúp mọi tuyên bố $net > 1$ trên `hold2` và `hold2u` mang tính bảo thủ cao, không giả định hệ thống phải viết lại bước trích đặc trưng sang C++. Thứ ba, phép cổng tuyến tính `G2_pooled` thực thi bằng phép nhân vô hướng NumPy 7 chiều chỉ tiêu tốn `3,095` µs mỗi truy vấn — nhỏ hơn 35 lần chi phí mở cổng gọi mô hình — nên hoàn toàn khả thi để đứng chắn phía trước mọi yêu cầu định tuyến trực tuyến.

### 3.12. Kiểm thử hệ thống và ứng dụng minh hoạ

Toàn bộ ngăn xếp phần mềm sau khi nâng cấp lên cấu hình đóng băng `freeze-v2` được kiểm chứng đồng bộ từ kiểm thử đơn vị tự động đến giao diện bản đồ ngoại tuyến (`docs/sessions/reports/S12_REPORT.md`). Khi thực thi `python -m pytest -q`, toàn bộ `21` bài kiểm thử tự động trong 8 tệp thuộc thư mục `tests/` đều vượt qua hoàn toàn, trong đó bài kiểm thử tích hợp mới `tests/test_api_features_v2.py` đối chiếu trực tiếp vector 23 đặc trưng `V2` trích trực tuyến bởi tầng FastAPI với bảng đặc trưng huấn luyện ngoại tuyến trên 4 vùng (`da_nang`, `ha_noi`, `hue`, `ha_noi_big`, mỗi vùng 20 truy vấn) đạt sai số tuyệt đối dưới $10^{-6}$, và độ khớp dự đoán giữa mô hình `scikit-learn` với tệp xuất ONNX trong `ml/models/<slug>_deploy_v2/` đạt `100,0%` trên cả 7 vùng.

Ở tầng phục vụ và giao diện trực quan, điểm cuối `GET /cities` đã được mở rộng từ hai vùng ban đầu lên đầy đủ `7` vùng đô thị hoạt động trong `ml.graphs.ALL` (`da_nang`, `ha_noi`, `ha_noi_big`, `vn_north`, `hai_phong`, `hue`, `ho_chi_minh`; hai vùng mới dưới ngưỡng 25.000 đỉnh là `can_tho` và `nha_trang` không triển khai). Dữ liệu bản đồ nền ngoại tuyến định dạng GeoJSON có dung lượng từ `4,53` MB (`hue`) đến `20,28` MB (`ha_noi_big`), riêng mạng liên tỉnh `vn_north` áp dụng tham số giản lược hiển thị `--min-edge-m 60` (lọc các đoạn ngắn dưới 60 m chỉ trên lớp vẽ bản đồ, giữ nguyên 100% cạnh khi tìm đường C++) để giảm dung lượng từ `50,78` MB xuống `29,87` MB kèm ghi chú tường minh trên giao diện. Kiểm thử thực thi đầu–cuối điểm cuối `POST /query` trên cả hai nhánh cổng xác nhận các truy vấn ngắn (`0,14`–`0,46` km, thời gian mặc định dự đoán $\hat T_{base} \le 0,06$ ms $< θ = 1,5779$ ms) đóng cổng với chi phí hiển thị `3,1` µs, trong khi các truy vấn dài (`28`–`95` km, $\hat T_{base} = 3$–$42$ ms $> θ$) mở cổng gọi mô hình ONNX với tổng chi phí hiển thị `111,93` µs (`108,83` + `3,095` µs); thời gian phản hồi tổng thể khi bộ đệm ấm đạt `0,22`–`0,27` s ở các vùng nhỏ, `0,59`–`1,11` s ở `ho_chi_minh` và `ha_noi_big`, và `2,22` s ở `vn_north` (dưới ngưỡng 3 giây, trong đó phần lớn thời gian nằm ở thao tác nạp lại tệp đồ thị của tiến trình `solve` C++ độc lập). API chạy các bộ giải để so sánh, tạo đặc trưng rồi chọn kết quả. Chi phí hiển thị là khoản quy ước khi đánh giá, không phải độ trễ HTTP. Hai hình sau minh hoạ giao diện v1 với cổng 10 km.

![Hình 3.11.  Giao diện v1, cổng 10 km đóng, dùng thuật toán mặc định](figures/demo_gated.png)

![Hình 3.12.  Giao diện v1, cổng 10 km mở, dùng lựa chọn của MLP](figures/demo_ha_noi.png)

Tổng kết lại toàn bộ thực nghiệm của Chương 3 trên chín vùng đô thị khảo sát (bảy vùng hoạt động, `65.000` lượt kiểm tra đường đi ngắn nhất 0 sai lệch và hai thế hệ tập kiểm tra đóng băng độc lập), bài toán chọn thuật toán tìm đường không chỉ mục theo từng truy vấn thể hiện một ranh giới thực nghiệm nhất quán và giải thích được bằng phân tích hoà vốn. Dưới mức phạt chi phí quyết định bảo thủ `108,8347` µs cộng `3,095` µs cổng và quy tắc lấy giá trị thấp hơn giữa hai baseline `B_dev`/`B_hold`, toàn bộ 3/3 vùng đô thị quy mô lớn trên 80.000 đỉnh (`ho_chi_minh` `1,041`, `ha_noi_big` `1,040`, `vn_north` `1,028` trên `hold2`; `1,046`, `1,070`, `1,051` trên `hold2u`) đều thu được lợi ích ròng có khoảng tin cậy 95% nằm trọn trên `1,00` và không cần hạn ngạch truy vấn xa ($p^* = 0,0\%$), trong khi cả 4/4 vùng từ `50.909` đỉnh trở xuống đều có $net \le 1$ (`0,979`–`0,997`) do $\varphi \cdot h < \rho$. Chẩn đoán lệch phiên đo làm sáng tỏ nguyên nhân đảo chiều baseline từ `astar` sang `bidir` trên vùng `ha_noi_big`, chứng minh mức tăng tốc thực chất so với `B_hold = bidir` là `1,048` (`hold1`) và `1,040`–`1,070` (`hold2`/`hold2u`) thay vì con số `1,089` tính theo `B_dev` bị lệch phiên ở v1. Cổng chi phí tuyến tính học được `G2` (`3,095` µs) vượt qua cổng cố định 10 km có ý nghĩa thống kê ở cả chế độ nội vùng (`+0,0142`) lẫn chế độ chuyển giao (`+0,0258`). Đặc biệt, biểu diễn đặc trưng vô hướng kết hợp ngữ cảnh đồ thị `V2` cùng huấn luyện gộp LOGO đã khắc phục thất bại chuyển giao đơn nguồn của v1 (`0,820`–`0,962`), đạt trung bình `1,003` chỉ với `100` truy vấn chọn mặc định (`F100`) và đạt `1,008` tại `F+(300)` (sát mức `1,009` của mô hình nội vùng `3.000` truy vấn), đồng thời cho phép dự báo điều kiện hoà vốn từ mẫu thử `300` truy vấn với độ chính xác quyết định `92,9%`–`100,0%` (dù sai số định lượng `MAE` của công thức `P1` chưa thấp hơn hằng số `1,00`). Cuối cùng, thí nghiệm ALT dưới trọng số thời gian động xác nhận `alt_fresh` luôn nhanh gấp `5,33×`–`7,69×` A* khiến bộ chọn trên Portfolio 5 đạt `0/6` tổ hợp có lãi, nhưng cũng chỉ ra `alt_stale` thua ngược Bidirectional `1,59×`–`1,87×` dưới ùn tắc toàn cục, định vị rõ phạm vi ứng dụng thực tế của từng phương pháp.

---

## CHƯƠNG 4. THẢO LUẬN

### 4.1. Chế độ của bài toán chọn thuật toán theo phân tích hoà vốn

Kết quả thực nghiệm trên bốn vùng ở `hold1` và bảy vùng hoạt động ở `hold2` và `hold2u` cho phép phân chia hành vi của bài toán chọn thuật toán tìm đường không chỉ mục thành ba chế độ rõ rệt theo độ đắt thời gian của truy vấn và biên lợi ích tối đa của tập thuật toán (Bảng 3.9). Ở chế độ truy vấn rẻ (thời gian mặc định trung bình $\bar T_{base}$ khoảng `0,50`–`1,37` ms trên bốn vùng từ `24.576` đến `50.909` đỉnh gồm Đà Nẵng, Huế, Hải Phòng và Hà Nội), chi phí quyết định chiếm tỉ trọng đáng kể so với phần thời gian tìm đường có thể rút ngắn, nên mọi cấu hình chọn đều rơi vào vùng $net \le 1$ (`0,979`–`0,997` trên `hold2`) và lựa chọn kỹ thuật đúng là chạy thẳng thuật toán cố định Bidirectional. Ở chế độ truy vấn đắt vừa trên mạng đô thị dày nhiều hành lang song song ($\bar T_{base}$ khoảng `2,26`–`2,38` ms tại TP. Hồ Chí Minh `82.451` đỉnh và Hà Nội mở rộng `116.073` đỉnh), A* và Bidirectional bù trừ mạnh cho nhau tạo ra biên lợi ích lớn ($h = 12,44\%$–$18,26\%$ theo mốc bảo thủ), giúp bộ chọn đạt lãi ròng cao nhất (`1,041` và `1,040` trên `hold2`; `1,046` và `1,070` trên `hold2u`). Ở chế độ truy vấn rất đắt trên mạng liên tỉnh thưa ($\bar T_{base} = 6,82$ ms tại Bắc Bộ `297.114` đỉnh), chi phí quyết định trở nên nhỏ tương đối ($\rho = 1,22\%$) nhưng các hành lang quốc lộ dài ít nhánh thay thế làm biên lợi ích của `oracle` co lại còn $h = 9,39\%$, nên tốc độ tăng ròng vẫn dương vững chắc nhưng nhỏ hơn vùng đô thị dày (`1,028` trên `hold2` và `1,051` trên `hold2u`, với phân vị thứ 95 cải thiện `+4,38%` và `+14,11%`).

Ba chế độ trên được thống nhất về mặt định lượng thông qua phân tích hoà vốn $net = 1 / (1 - \varphi \cdot h + \rho)$, trong đó điều kiện cần và đủ để việc chọn thuật toán sinh lãi ròng ($net > 1$) là $\varphi \cdot h > \rho$. Cần nhấn mạnh đúng bản chất phương pháp luận: đẳng thức này là một phép phân rã đại số chính xác có giá trị chẩn đoán hậu nghiệm (bóc tách rạch ròi lỗi do thiếu biên lợi ích $h$, lỗi do chất lượng phân lớp $\varphi$ thấp, hay lỗi do chi phí suy luận $\rho$ quá đắt), không phải một tiên đề tự thân dự báo được tương lai khi chưa biết $\varphi$. Giá trị dự báo thực sự trước khi huấn luyện đã được kiểm định riêng bằng giao thức mẫu thử ở Mục 3.6 (Bảng 3.10) và phải được kết luận tách bạch theo bằng chứng trên `hold2`: với mẫu thử nhỏ $N = 300$ truy vấn, bộ dự báo `P2` (chấm trực tiếp mô hình huấn luyện gộp không mẫu đích trên mẫu thử) thắng đồng thời cả hai mốc đối chứng ngây thơ về sai số định lượng trên bảy vùng chiều dài (`MAE = 0,0200` so với `0,0246` của hằng số `1,00` và `0,0322` của trung bình vùng khác; độ chính xác quyết định `92,9%`), xác nhận khả năng dự báo định lượng khi kết hợp với mô hình gộp; ngược lại, bộ dự báo công thức không cần mô hình `P1` tuy đạt độ chính xác phân loại quyết định triển khai ($net > 1$) tuyệt đối `100,0%` trên cả `7/7` vùng chiều dài lẫn `13/13` điểm Portfolio 3, nhưng sai số định lượng `MAE` (`0,0320` và `0,0295`) chưa thắng được đối chứng hằng số `net = 1,00` (`0,0223` và `0,0182`). Do đó, công thức `P1` chỉ nên dùng làm bộ sàng lọc quyết định nhị phân có/không triển khai, còn ước lượng biên độ lãi ròng cụ thể trên vùng mới cần dựa vào phép đo thử `P2`.

### 4.2. Vì sao lợi ích khiêm tốn hoặc âm ở quy mô nhỏ và vừa

Việc mở rộng thực nghiệm từ bốn vùng ban đầu lên chín vùng khảo sát (trong đó Cần Thơ `17.204` đỉnh và Nha Trang `18.505` đỉnh bị sàng lọc ngay từ bước dựng đồ thị do dưới ngưỡng 25.000 đỉnh áp dụng cho vùng mới, còn bốn vùng Đà Nẵng `24.576`, Huế `26.075`, Hải Phòng `30.513` và Hà Nội `50.909` đỉnh đều cho $net \le 1$ từ `0,979` đến `0,997` trên `hold2` và `0,982` đến `0,994` trên `hold2u`) khẳng định việc không có lãi ở quy mô nhỏ và vừa là đặc tính mang tính cấu trúc, đến từ ba nguyên nhân cộng hưởng. Thứ nhất, quỹ thời gian tuyệt đối của mỗi truy vấn quá ngắn: trên bốn vùng này, trung vị thời gian chạy của Bidirectional trên tập `dev` chỉ nằm trong khoảng `0,289`–`0,556` ms (Bảng 3.3) và trung bình trên `hold2` chỉ đạt `0,500`–`1,372` ms (Bảng 3.9), khiến một lần gọi mô hình `108,8347` µs cộng `3,095` µs cổng đã tiêu tốn tương đương 8%–22% thời gian trung bình của một truy vấn đơn lẻ. Thứ hai, khả năng phân tách thuật toán từ đặc trưng trước khi chạy rất hạn chế trên hành lang đô thị ngắn: dù biên lợi ích lý tưởng $h$ không bằng không (`8,28%`–`12,31%` trên `hold2`), sự khác biệt giữa A* và Bidirectional trên quãng đường vài kilômét phụ thuộc mạnh vào chi tiết nút giao cục bộ nằm sâu bên trong hành lang mà 16 mốc biên và bậc đỉnh hai đầu không phản ánh hết, làm hệ số khai thác có cổng $\varphi$ chỉ đạt `-0,016` đến `0,127` ($\varphi \cdot h < \rho$ ở từng vùng). Thứ ba, chênh lệch tuyệt đối giữa thuật toán về nhất và về nhì trên các truy vấn ngắn thường dưới `0,1` ms, nằm sát biên độ dao động vi mô của bộ nhớ đệm hệ điều hành (`2,0%`–`6,1%` nhãn đổi khi chia đôi lần chạy ở Bảng 3.1). Khi quy mô vùng vượt ngưỡng 80.000 đỉnh (`ho_chi_minh`, `ha_noi_big`, `vn_north`), cả ba yếu tố cùng đảo chiều: thời gian chạy trung bình tăng lên `2,26`–`6,82` ms, tín hiệu độ thẳng hành lang qua mốc rõ nét đẩy $\varphi$ lên `0,318`–`0,462`, và phần tiết kiệm hàng mili-giây ở đuôi phân phối vượt xa chi phí suy luận.

### 4.3. Bài học từ ALT dưới trọng số tĩnh và trọng số thời gian động

Sự kết hợp giữa thí nghiệm ALT tĩnh ở v1 (Bảng 3.15) và thí nghiệm ALT lỗi thời dưới trọng số thời gian biến động ở v2 (Mục 3.10, Bảng 3.16) mang lại bức tranh hoàn chỉnh về mối quan hệ giữa tiền xử lý chỉ mục đồ thị và học máy chọn thuật toán. Dưới trọng số chiều dài tĩnh trên vùng `116.073` đỉnh, ALT dùng 16 landmark hai chiều nhanh gấp `5,1` lần A* và nén biên lợi ích của tập bốn thuật toán từ `16,20%` xuống `0,41%`, tới mức ngay cả bộ chọn lý tưởng `oracle` sau khi trừ `51` µs cũng lỗ ròng (`0,914` không cổng và `0,973` có cổng 10 km). Sang kịch bản trọng số thời gian động trên tập độc lập `hold2`, câu hỏi "ALT còn áp đảo hay không" có câu trả lời phân nhánh rõ ràng theo trạng thái cập nhật của bảng mốc: nếu hệ thống được phép tính lại bảng landmark khớp với trọng số hiện hành (`alt_fresh`), ALT tiếp tục áp đảo tuyệt đối ở cả `6/6` tổ hợp (nhanh gấp `5,33×`–`7,69×` A* và `1,71×`–`2,99×` Bidirectional), khiến bộ chọn học máy trên Portfolio 5 thuật toán không có bất kỳ tổ hợp nào đạt lãi ròng (`0/6` tổ hợp có $net > 1$, đạt `0,942`–`0,989` dưới cổng `G2`).

Tuy nhiên, khi bảng landmark bị giữ cố định ở trạng thái đường thông thoáng (`alt_stale`) trong lúc giao thông biến động, ALT không còn luôn luôn áp đảo. Dưới sự cố cục bộ (`tinc`, chỉ `2,28%`–`11,74%` số cạnh bị nhân ba thời gian), độ chặt cận dưới `lb/d` giữ ở mức `0,795`–`0,853` nên `alt_stale` vẫn thắng áp đảo (`3,54×`–`5,55×` A* và nhanh hơn Bidirectional trên cả ba vùng) và không cần tính lại bảng mốc thường xuyên (ngưỡng hoà vốn tiền xử lý lên tới `7.890`–`30.207` truy vấn). Ngược lại, dưới ùn tắc giờ cao điểm toàn cục (`tpeak`), độ chặt `lb/d` của bảng mốc thông thoáng rơi xuống `0,500`–`0,540` làm `alt_stale` mở rộng quá nhiều đỉnh và thua ngược Bidirectional Dijkstra không chỉ mục từ `1,59×` đến `1,87×` trên cả ba vùng. Ngay cả trong tình huống `alt_stale` suy biến đó, lời giải kỹ thuật tối ưu vẫn không phải là gắn mô hình phân loại chọn từng truy vấn, mà là chạy lại 32 cây Dijkstra để cập nhật `alt_fresh`: chi phí tính lại chỉ mất `1,45`–`7,09` s và thu hồi vốn chỉ sau `1.759`–`3.563` truy vấn (tương đương vài giây lưu lượng của một máy chủ bản đồ). Kết quả này định vị trung thực rằng học máy chọn giữa các thuật toán cơ bản chỉ có đất dụng võ khi kiến trúc hệ thống không duy trì chỉ mục landmark theo từng hàm trọng số động.

### 4.4. Vai trò thực chất và giới hạn biên của học máy

Một đóng góp nhận thức luận cốt lõi của đề tài — được rút ra từ chính các kết quả dương lẫn kết quả âm trên bảy vùng đô thị — có thể tóm lược trong hai mệnh đề thực nghiệm: *học máy quyết định khi nào đáng gọi học máy*, và *giá trị ròng của bộ chọn học máy luôn bị chặn trên bởi biên lợi ích của tập thuật toán cùng cơ cấu độ đắt của luồng truy vấn*. Ở mệnh đề thứ nhất, việc đặt trực tiếp một mạng phân loại MLP `64–32` (`108,8347` µs) lên toàn bộ luồng yêu cầu (`G0`) gây lỗ nặng trên trung bình bảy vùng (`net = 0,9441`, độ trễ trung vị xấu đi `-12,81%`), và ngay cả quy tắc ngưỡng khoảng cách thủ công 10 km (`G1`) cũng vẫn để trung bình bảy vùng dưới mức hoà vốn (`0,9947` nội vùng và `0,9771` ở chế độ chuyển giao `F100`, Bảng 3.11). Chính tầng học máy thứ nhất — cổng hồi quy tuyến tính `G2` học từ phân tích hoà vốn với chi phí thực thi chỉ `3,095` µs — đã giải bài toán phân bổ ngân sách suy luận khi tự động đóng `79,45%–96,05%` truy vấn ở các vùng nhỏ để triệt tiêu tổn thất chi phí, đồng thời mở `36,1%`–`73,6%` truy vấn đủ đắt (kể cả dưới 10 km) ở các vùng lớn, nâng kết quả độc lập trên `hold2` thêm `+0,0142` điểm (CI 95% `[+0,0121; +0,0163]`) ở nội vùng và `+0,0258` điểm (`[+0,0225; +0,0289]`) ở chuyển giao `F100`. Kết hợp với đặc trưng vô hướng và ngữ cảnh đồ thị `V2` (23 cột), mô hình học máy gộp đã xoá bỏ rào cản không chuyển giao được của v1 (`0,820`–`0,962`), đạt `1,003` chỉ với `100` truy vấn chọn mặc định và đạt `1,008` khi gộp thêm `300` truy vấn đích (ngang mức `1,009` của `3.000` truy vấn nội vùng, Bảng 3.13), đồng thời cho phép bộ dự báo `P2` ước lượng trước hiệu năng từ `300` truy vấn mẫu thử với `MAE = 0,0200`.

Ở mệnh đề thứ hai, việc báo cáo trung thực `4/7` vùng quy mô nhỏ có $net \le 1$ và `6/6` tổ hợp ALT Portfolio 5 có $net < 1$ không phải là thất bại của quá trình huấn luyện, mà là sự xác nhận thực nghiệm đối với cận trên toán học của bài toán chọn thuật toán. Không một kiến trúc phân lớp nào có thể sinh lãi ròng khi biên lợi ích tối đa $h$ của tập ứng viên nhỏ hơn hoặc xấp xỉ tỉ lệ chi phí quyết định $\rho$ — dù sự co hẹp của $h$ đến từ một thuật toán có chỉ mục thống trị toàn cục như `alt_fresh` (Bảng 3.16), từ sự mất hiệu lực của heuristic A* dưới trọng số thời gian không chỉ mục (`h = 1,56%`–`4,74%`), hay từ quy mô đồ thị nhỏ khiến truy vấn kết thúc dưới 1 ms (Bảng 3.9). Tương tự, đường cong cơ cấu truy vấn ở Bảng 3.8 và phép đối chiếu tập tự nhiên `hold2u` chứng minh phân bố độ đắt của luồng truy vấn quyết định biên độ thu hồi thực tế: trên bốn vùng nhỏ, thay đổi tỉ lệ truy vấn xa từ `0%` lên `60%` vẫn không tạo ra điểm hoà vốn ($p^*$ không đạt), trong khi trên ba vùng lớn trên `80.000` đỉnh, cổng `G2` giữ $net > 1$ ngay từ $p = 0\%$ ($p^* = 0,0\%$) và nâng lợi ích ròng từ `1,028`–`1,041` ở cơ cấu phân tầng thực tế lên `1,046`–`1,070` dưới phân phối lấy mẫu đều tự nhiên `hold2u` (nơi `67,9%`–`94,0%` truy vấn có cự ly trên 10 km). Việc xác định chính xác ranh giới nơi học máy có giá trị và nơi một thuật toán cố định hoặc một bước tính lại chỉ mục đơn giản thắng thế chính là câu trả lời khoa học đầy đủ nhất cho đề tài.

### 4.5. Hạn chế

1. Toàn bộ phép đo thời gian mới được thực hiện trên một máy tính duy nhất (`Intel Core i7-9850H`, chạy đơn luồng). Mặc dù các tỉ số tương đối và điều kiện phân tích hoà vốn $\varphi \cdot h > \rho$ gắn với cấu trúc thuật toán, các hằng số thời gian tuyệt đối (như ngưỡng $θ = 1,5779$ ms hay chi phí `108,8347` µs) sẽ thay đổi trên kiến trúc vi xử lý và hệ thống bộ nhớ đệm khác, chưa được kiểm chứng lặp lại trên máy thứ hai.
2. Hiện tượng lệch phiên đo vật lý trên máy tính xách tay có thể liên quan đến nhiệt và bộ nhớ đệm L3, với tác động bất đối xứng mạnh hơn lên Bidirectional Dijkstra so với A* (Bảng 3.2). Giao thức v2 đã kiểm soát hiện tượng này bằng khoá đo độc quyền, kiểm định canary $\le 10\%$, chia nhỏ cửa sổ đo kèm chèn 500 truy vấn `dev` xen kẽ và quy tắc lấy số thấp hơn giữa `B_dev` và `B_hold`, song tệp `dev` gốc của vùng `ha_noi_big` kế thừa từ v1 vẫn mang nhãn bị lệch phiên và độ trôi đồng hướng giữa các ngày đo khác nhau vẫn hiện diện ở mức `5,5%`–`33,6%`.
3. Toàn bộ bài toán chính chỉ xét một họ trọng số là chiều dài đoạn đường tính bằng mét. Hai chế độ trọng số thời gian (`tpeak`, `tinc` ở Mục 3.10 và khảo sát ở Phụ lục C) dựa trên bảng vận tốc giả định theo cấp đường và mô hình nhiễu tổng hợp chứ chưa sử dụng dữ liệu tốc độ giao thông GPS thực tế hoặc khai thác đầy đủ nhãn `maxspeed` trên từng đoạn đường.
4. Đề tài chưa đối chiếu tốc độ tuyệt đối trên cùng tập truy vấn với các động cơ định tuyến công nghiệp sử dụng tiền xử lý phân cấp nặng như OSRM (Contraction Hierarchies, Multi-Level Dijkstra) hoặc GraphHopper.
5. Cơ cấu mục tiêu truy vấn 30/40/30 của các tập `dev`, `hold1` và `hold2` là phân phối phân tầng do nhóm thiết kế để cân bằng ba dải khoảng cách; hạn chế này đã được kiểm soát và bù đắp bằng tập kiểm tra lấy mẫu đều tự nhiên `hold2u` cùng phép phân tích gán lại trọng số liên tục trên dải `p ∈ [0%, 60%]` (Bảng 3.8). Khi thiếu mẫu, trình sinh bù từ phần còn lại. Tại Bắc Bộ, số truy vấn gần/vừa/xa lần lượt là 297/1.222/1.481 trên dev, 208/815/977 trên hold1 và 196/824/980 trên hold2.
6. Mọi mạng đường trong báo cáo đều là vùng đô thị cắt theo hộp giới hạn kinh vĩ độ (bbox) chứ không cắt theo ranh giới hành chính tự nhiên, trong đó ba vùng phía Bắc (`ha_noi`, `ha_noi_big`, `vn_north`) có quan hệ lồng nhau về mặt địa lý. Ngoài ra, quy mô chín vùng khảo sát (với bảy vùng đạt chuẩn hoạt động) vẫn là một cỡ mẫu nhỏ đối với việc học quy luật tổng quát ở tầng bốn đặc trưng ngữ cảnh cấp đồ thị `g_*`.

### 4.6. Hướng phát triển

Bốn hướng phát triển trực tiếp được mở ra từ kết quả và hạn chế của đề tài. Hướng thứ nhất là mở rộng nền tảng benchmark sang các thuật toán tiền xử lý phân cấp công nghiệp gồm Contraction Hierarchies (CH) và Multi-Level Dijkstra (MLD), đồng thời đối chiếu trực tiếp thông lượng và chi phí cập nhật trọng số với OSRM và GraphHopper trên cùng dữ liệu mạng đường Việt Nam. Hướng thứ hai là tích hợp dữ liệu vận tốc giao thông thực tế theo khung giờ kết hợp khai thác thuộc tính `maxspeed` thực trên OpenStreetMap, qua đó thiết kế các hàm cận dưới A* chặt hơn cho trọng số thời gian (chẳng hạn vận tốc cực đại theo vùng hoặc lưới phân vùng) thay vì dùng một vận tốc tối đa toàn cục làm suy yếu A*. Hướng thứ ba là triển khai bộ chọn cho các tác vụ định tuyến theo lô nhiều nguồn–nhiều đích kích thước $k \times m$ như bài toán gợi ý điểm hẹn nhóm công bằng (Mục 1.6): theo số đo ở Bảng 3.17, khi gom lô 256 truy vấn và phân bổ chi phí khởi tạo bảng đặc trưng trên lô lớn, độ trễ suy luận ONNX giảm xuống chỉ còn `0,68`–`1,8` µs/dòng, mở rộng đáng kể vùng có lãi $\varphi \cdot h > \rho$ sang cả các đồ thị quy mô vừa. Hướng thứ tư là chuyển binary giải đường đi C++17 sang chế độ tiến trình dịch vụ giữ đồ thị thường trú trong bộ nhớ để loại bỏ thời gian nạp tệp `0,2`–`2,2` s ở tầng minh hoạ trực tuyến và kiểm chứng chéo toàn bộ ngưỡng hoà vốn trên các thế hệ máy chủ độc lập.

---

## KẾT LUẬN

Đề tài đặt câu hỏi liệu một mô hình học máy gọn nhẹ có thể chọn thuật toán tìm đường ngắn nhất không chỉ mục (Dijkstra, A*, Bidirectional Dijkstra) theo từng truy vấn tốt hơn mọi lựa chọn cố định sau khi đã trừ đầy đủ chi phí trích đặc trưng và suy luận hay không, chính sách đó chuyển giao được tới đâu qua các vùng đô thị khác nhau, và giới hạn của cách tiếp cận này nằm ở đâu khi đối mặt với thuật toán dùng chỉ mục ALT dưới trọng số động. Dựa trên thực nghiệm có kiểm soát nhiễu ở bảy vùng hoạt động trong chín vùng đô thị OpenStreetMap Việt Nam cắt theo bbox (`17.204`–`297.114` đỉnh), `65.000` lượt kiểm tra đường đi ngắn nhất 0 sai lệch và hai thế hệ tập kiểm tra độc lập đóng băng trước khi sinh dữ liệu (`hold1` ở `freeze-v1` và `hold2`, `hold2u` ở `freeze-v2`), câu trả lời là có lợi ích thực chất và chuyển giao được trên các vùng đô thị quy mô lớn, với ranh giới hoà vốn được xác định tường minh bằng số liệu.

Sáu kết quả chính của đề tài được tổng kết như sau:

1. Nền tảng đo và kiểm chứng: Hệ thống benchmark C++17 trên cấu trúc CSR với khoá đo cách ly tiến trình, kiểm soát nguồn AC, kiểm định canary đầu–cuối cửa sổ ($\le 10\%$) và `21` bài kiểm thử tự động `pytest` đạt `0` sai lệch đường đi ngắn nhất trên toàn bộ `65.000` lượt kiểm tra truy vấn–chế độ và độ trùng nhãn chia đôi `92,30%`–`98,07%` trên cả 11 tập đo của các vùng hoạt động.
2. Hiệu năng chọn thuật toán nội vùng (v1 và v2): Ở mốc đóng băng v1 (`hold1`, cổng 10 km, `51` µs), mô hình đạt `1,089` ở `116.073` đỉnh (hoặc `1,048` `[1,030; 1,068]` khi đối chiếu nghiêm ngặt với `B_hold1 = bidir`), `1,066` ở `297.114` đỉnh, Đà Nẵng đạt 0,991 và Hà Nội đạt 1,005 với CI 95% [0,996; 1,014], chưa đủ bằng chứng về lãi ròng tại Hà Nội. Ở đánh giá xác nhận v2 (`hold2` phân tầng và `hold2u` tự nhiên, chi phí bảo thủ `108,8347` + `3,095` µs, lấy giá trị thấp hơn giữa `B_dev` và `B_hold`), toàn bộ `3/3` vùng trên `80.000` đỉnh đều đạt $net > 1$ với cận dưới khoảng tin cậy 95% $> 1$ trên cả hai phân phối (`ho_chi_minh` `1,041` / `1,046`; `ha_noi_big` `1,040` / `1,070`; `vn_north` `1,028` / `1,051`; ngưỡng tỉ lệ truy vấn xa $p^* = 0,0\%$), trong khi cả `4/4` vùng từ `50.909` đỉnh trở xuống đều có $net \le 1$ (`0,979`–`0,997`).
3. Cổng chi phí tuyến tính học được: Thay cổng khoảng cách cố định 10 km (`G1`) bằng cổng hồi quy tuyến tính `G2` (`G2_pooled`, ngưỡng $θ = 1,5779$ ms, chi phí thuần NumPy `3,095` µs/truy vấn) nâng tốc độ tăng ròng trung bình trên `hold2` từ `0,9947` lên `1,0089` ở chế độ nội vùng (hiệu `+0,0142`, CI 95% `[+0,0121; +0,0163]`, vượt xa không cổng `G0` `0,9441`) và từ `0,9771` lên `1,0028` ở chế độ chuyển giao `F100` (`+0,0258`, CI 95% `[+0,0225; +0,0289]`).
4. Huấn luyện gộp đa vùng và chuyển giao: Thay thế đặc trưng mang đơn vị mét tuyệt đối (`V0`, chuyển giao đơn nguồn v1 thất bại ở mức `0,820`–`0,962`) bằng 23 đặc trưng vô hướng kết hợp ngữ cảnh cấp đồ thị (`V2`) trong giao thức LOGO giúp mô hình chuyển giao hiệu quả sang vùng mới: chỉ cần `100` truy vấn đích để chọn thuật toán mặc định dưới cổng mà không huấn luyện lại MLP (`F100`) đã đạt trung bình `1,003` trên `hold2` (`1,012` trên `hold2u`, `3/3` vùng lớn có $net > 1$), và gộp thêm `300` truy vấn đích (`F+(300)`) đạt `1,008` trên `hold2` và `1,016` trên `hold2u` (ngang mô hình nội vùng `3.000` truy vấn `1,009` và `1,016`). Ngân sách mẫu này không tính dữ liệu dev đã dùng để học cổng G2 chung.
5. Phân tích và dự báo hoà vốn từ mẫu thử: Phép phân rã $\varphi \cdot h > \rho$ giải thích nhất quán toàn bộ ranh giới lãi–lỗ qua các quy mô. Khi dự báo trước trên `hold2` từ mẫu thử `N = 300` truy vấn, bộ dự báo dùng mô hình gộp `P2` thắng cả hai đối chứng ngây thơ trên 7 vùng chiều dài (`MAE = 0,0200`, độ chính xác quyết định `92,9%`). P1 phân loại đúng 7/7 vùng chiều dài và 13/13 điểm P3. MAE tương ứng là 0,0320 và 0,0295, cao hơn đối chứng net = 1 (0,0223 và 0,0182).
6. Giới hạn trước thuật toán dùng chỉ mục ALT dưới trọng số động: Trên tập `hold2`, `alt_fresh` luôn nhanh gấp `5,33×`–`7,69×` A* ở cả `6/6` tổ hợp khiến bộ chọn học máy trên Portfolio 5 đạt `0/6` tổ hợp có lãi (`0,942`–`0,989`). Khi landmark bị lỗi thời, `alt_stale` vẫn thắng `3,54×`–`5,55×` A* dưới sự cố cục bộ (`tinc`), nhưng thua ngược Bidirectional `1,59×`–`1,87×` dưới giờ cao điểm toàn cục (`tpeak`), nơi việc tính lại landmark (`1,45`–`7,09` s) hoà vốn chỉ sau `1.759`–`3.563` truy vấn.

Bảng 4.1 tổng hợp kết quả định lượng đạt được đối chiếu trực tiếp với từng mục tiêu nghiên cứu đã đặt ra tại phần Mở đầu.

**Bảng 4.1.** Đối chiếu mục tiêu đề ra ở phần Mở đầu với kết quả thực tế (nguồn: `docs/results/V2_FINDINGS.md` và `docs/results/RESULTS_FINAL_V2.md`)

| Mục tiêu nghiên cứu (Mở đầu, Mục 2) | Kết quả định lượng đạt được | Mức đạt |
|---|---|---|
| Cài đặt CSR và kiểm chứng đúng đắn 3 thuật toán cơ bản + 2 chế độ ALT | Hai bản C++17 lệch tối đa 0,89% theo trung vị ghép cặp và 1,91% theo tổng thời gian. Không có sai lệch khoảng cách trong 65.000 lượt kiểm tra. | ĐẠT |
| Dựng 9 vùng đô thị cắt theo bbox, 4 loại tập truy vấn và giao thức khoá đo + canary | 9 vùng đã dựng (7 vùng hoạt động `24.576`–`297.114` đỉnh, loại 2 vùng mới $< 25$k). Cả 11 cửa sổ đánh giá cuối S09 (27 tác vụ) đều đạt kiểm tra canary. | ĐẠT |
| Đặc trưng vô hướng + ngữ cảnh đồ thị (`V2`) và huấn luyện gộp chuyển giao LOGO | Khắc phục thất bại v1 (`0,820`–`0,962`): trên `hold2`, `F100` đạt TB `1,003` (`hold2u` `1,012`), `F+(300)` đạt `1,008` (`hold2u` `1,016`, sát `1,009` / `1,016` nội vùng) | ĐẠT |
| Đánh giá đóng băng hai thế hệ (`freeze-v1`, `freeze-v2`) với hai mốc `B_dev` và `B_hold` | Tái hiện v1 lệch `0,00000`; trên `hold2`/`hold2u` bảo thủ, `3/3` vùng $> 80$k đỉnh đạt $net > 1$ với CI dưới $> 1$ (`1,028`–`1,041` / `1,046`–`1,070`, $p^* = 0,0\%$), `4/4` vùng $\le 51$k đỉnh có $net \le 1$ | ĐẠT |
| Cổng chi phí tuyến tính học được so với cổng cố định 10 km | Cổng `G2_pooled` (`3,095` µs, $θ = 1,5779$ ms) thắng `G1` 10 km trên `hold2`: `+0,0142` `[+0,0121; +0,0163]` (nội vùng) và `+0,0258` `[+0,0225; +0,0289]` (`F100`) | ĐẠT |
| Dự báo điều kiện hoà vốn từ mẫu thử nhỏ (`P1`, `P2` tại $N = 300$) | `P2` thắng cả 2 đối chứng trên 7 vùng chiều dài (`MAE = 0,0200`, Acc `92,9%`). P1 phân loại đúng 7/7 vùng chiều dài và 13/13 điểm P3. MAE tương ứng là 0,0320 và 0,0295, cao hơn đối chứng net = 1 (0,0223 và 0,0182). | MỘT PHẦN |
| Đo ALT dưới landmark lỗi thời (`tpeak`, `tinc`) và làm rõ giới hạn chọn thuật toán | Chứng minh `alt_stale` thua Bidirectional `1,59×`–`1,87×` ở `tpeak` (tính lại hoà vốn sau `1.759`–`3.563` q), nhưng `alt_fresh` luôn thắng `5,33×`–`7,69×` A* nên bộ chọn P5 đạt `0/6` tổ hợp có lãi | MỘT PHẦN |
| Kiểm thử tự động, FastAPI, bản đồ minh hoạ ngoại tuyến và hồ sơ báo cáo | `21` bài kiểm thử `pytest` xanh, FastAPI + Web phục vụ 7 vùng ngoại tuyến với hai nhánh cổng `G2`, báo cáo VKU kèm slide bảo vệ | ĐẠT |

Xuyên suốt hai giai đoạn thực hiện, quá trình kiểm chứng độc lập đã phát hiện và sửa chữa bảy lỗi phương pháp luận thực nghiệm đáng ghi lại làm bài học kỹ thuật. Ba lỗi đầu tiên được khắc phục ngay từ giai đoạn v1 gồm: (1) dùng trung bình cộng các tỉ số tốc độ từng truy vấn thay vì tỉ số tổng thời gian làm sai lệch thông lượng phục vụ; (2) dùng công thức cận dưới landmark trị tuyệt đối một chiều vốn mất tính hợp lệ trên mạng đường có hướng; và (3) chọn baseline cố định theo số truy vấn về nhất thay vì tổng thời gian nhỏ nhất. Bốn lỗi tiếp theo được phát hiện và xử lý triệt để trong đợt kiểm toán và mở rộng v2 gồm: (4) chỉ báo cáo theo `B_dev` mà thiếu `B_hold`, che khuất việc Bidirectional có tổng thời gian nhỏ hơn A* trên các tập kiểm tra sạch của vùng `116.073` đỉnh (làm mức tăng tốc trên `hold1` thực chất là `1,048` thay vì `1,089`); (5) hiện tượng lệch phiên đo bất đối xứng chưa rõ nguyên nhân giữa các đợt đo chưa có khoá cách ly và canary (`session_drift.md`); (6) kịch bản cắt bỏ nhóm đặc trưng bản v1 bỏ sót 16 cột `lm_1..lm_16` khiến phép ablation cũ chỉ chấm 22/38 cột; và (7) bảng thống kê thời gian chạy bản v1 ghép lẫn số liệu từ bản thử 1.000 truy vấn vào bảng 3.000 truy vấn kèm tỉ lệ thắng chép sai ở hai vùng lớn.

Về ý nghĩa ứng dụng thực tế cho người thiết kế dịch vụ định tuyến không duy trì chỉ mục tiền xử lý nặng theo hàm trọng số, kết quả đồ án cung cấp một quy trình ra quyết định định lượng rõ ràng: đo thử `300` truy vấn đại diện trong cửa sổ cách ly để xác định thuật toán mặc định và chạy kiểm tra hoà vốn (`P1`/`P2`); nếu thời gian mặc định trung bình dưới khoảng `1,5` ms hoặc vùng dưới `50.000` đỉnh thì dùng thẳng Bidirectional không cần học máy, còn nếu vượt ngưỡng trên với biên lợi ích dương thì triển khai mô hình gộp `V2` (hoặc hiệu chỉnh `F+(300)`) đứng sau cổng chi phí tuyến tính `G2` để vừa thu hồi tốc độ ở đuôi phân phối vừa bảo vệ độ trễ của các truy vấn ngắn.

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

[9] OSRM, https://github.com/Project-OSRM/osrm-backend (tra cứu ngày 17/12/2026).

[10] GraphHopper, https://github.com/graphhopper/graphhopper (tra cứu ngày 17/12/2026).

[11] xAI-for-SPP, https://github.com/krminaciv/xAI-for-SPP (tra cứu ngày 17/12/2026).

[12] pgRouting, https://docs.pgrouting.org/latest/en/dijkstra-family.html (tra cứu ngày 17/12/2026).

[13] D. Papadias, Q. Shen, Y. Tao, K. Mouratidis, "Group Nearest Neighbor Queries," ICDE, 2004, tr. 301–312.

[14] OpenStreetMap contributors, OpenStreetMap data, ODbL license, https://www.openstreetmap.org.

[15] P. E. Hart, N. J. Nilsson, B. Raphael, "A formal basis for the heuristic determination of minimum cost paths," *IEEE Transactions on Systems Science and Cybernetics*, vol. 4, no. 2, pp. 100–107, 1968.

[16] K. A. Smith-Miles, L. Lopes, "Measuring instance difficulty for combinatorial optimization problems," *Computers & Operations Research*, vol. 39, no. 5, pp. 875–889, 2012.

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

Các lệnh minh hoạ dưới đây giả định đã có dữ liệu các vùng, kết quả đo dev, tệp thực thi v1, đồ thị theo thời gian, GeoJSON và SQLite. Chỉ chạy trên bản sao tách biệt để tránh ghi đè kết quả đã đóng băng.

```text
# 1. Dựng vùng đô thị cắt theo bbox, sinh 16 landmark hai chiều và tính đặc trưng cấp đồ thị
python pipeline/build_graph.py --pbf data/raw/vietnam-latest.osm.pbf --city hai_phong --bbox 106.50,20.72,106.85,20.98 --out-dir data/processed
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build_bench.ps1 -Out benchmark/build/routepick_bench_v2.exe
./benchmark/build/routepick_bench.exe landmarks --graph data/processed --city hai_phong --k 16 --out data/processed/hai_phong_landmarks.csv
python pipeline/graph_features.py --graphs all

# 2. Sinh dev và chọn mô hình trước khi đóng băng
python pipeline/generate_queries.py --city hai_phong --n 3000 --seed 42 --mode stratified --out data/processed/hai_phong_dev_queries.csv
# Trích đặc trưng, chọn mô hình và cổng trên dev
python pipeline/extract_features.py --city hai_phong --queries data/processed/hai_phong_dev_queries.csv --runs data/benchmarks/hai_phong_dev_runs.csv --out data/processed/hai_phong_dev_features.csv
python pipeline/features_v2.py --graphs all --splits dev
python ml/pooled.py verify-v1
python ml/pooled.py logo --graphs all --variants V0,V1,V1a,V2 --families logreg,mlp,histgb,rf --out docs/results/logo_dev.json
python ml/pooled.py transfer --graphs all --variant V2 --family mlp --out docs/results/logo_dev_transfer.json
python ml/gate.py measure-cost --variant V2 --out docs/results/gate_cost_tmp.json
python ml/gate.py eval --decision-variant docs/results/decision_variant.md --cost-json docs/results/gate_cost_tmp.json --out docs/results/gate_dev.json --decision-out docs/results/decision_gate.md
python ml/breakeven.py --decision-variant docs/results/decision_variant.md --decision-gate docs/results/decision_gate.md --out docs/results/breakeven_dev.json --fig docs/figures/breakeven_pilot_error.png
python scripts/measure_overhead_v2.py

# 3. Sau freeze-v2, sinh hai tập kiểm tra cuối
python pipeline/generate_queries.py --city hai_phong --n 2000 --seed 3031 --mode stratified --out data/processed/hai_phong_hold2_queries.csv
python pipeline/generate_queries.py --city hai_phong --n 1000 --seed 3032 --mode uniform --out data/processed/hai_phong_hold2u_queries.csv
python scripts/s09_hold2_tools.py integrity --out docs/results/hold2_integrity.json
python scripts/s09_hold2_tools.py jobs

# 4. Đo thời gian trong cửa sổ khoá độc quyền có kiểm định canary đầu–cuối và kiểm tra verify
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run_bench_batch.ps1 -Jobs data/benchmarks/_jobs/S09_main.json -Name S09_main -Exe benchmark/build/routepick_bench.exe
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run_bench_batch.ps1 -Jobs data/benchmarks/_jobs/S09_alt.json -Name S09_alt -Exe benchmark/build/routepick_bench_v2.exe
./benchmark/build/routepick_bench_v2.exe verify --graph data/processed --city da_nang_tpeak --queries data/processed/da_nang_hold2_queries.csv --algos dijkstra,astar,bidir,alt_stale,alt_fresh --h-scale 0.047059 --landmarks-stale data/processed/da_nang_tfree_landmarks.csv --landmarks-fresh data/processed/da_nang_tpeak_landmarks.csv

# 5. Đánh giá cuối đúng một lần theo ml/freeze_v2.json, xuất mô hình ONNX v2, chạy pytest và mở demo
python scripts/final_eval_v2.py
python scripts/deploy_models_v2.py
python -m pytest -q
# Cửa sổ 1 (API)
uvicorn api.main:app --port 8000
# Cửa sổ 2 (web, từ thư mục gốc)
cd web; npm run dev
```

## PHỤ LỤC B. DANH SÁCH ĐẶC TRƯNG

Bảng B.1 liệt kê định nghĩa chi tiết toàn bộ các đặc trưng cấp truy vấn và cấp đồ thị được cài đặt trong kho mã, còn Bảng B.2 tổng hợp ma trận thành phần cột của bốn biến thể đặc trưng `V0..V2` cùng tập con đầu vào của cổng tuyến tính `G2`.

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

## PHỤ LỤC C. TRỌNG SỐ THỜI GIAN: THÍ NGHIỆM BỔ SUNG

Phụ lục này ghi lại thí nghiệm thăm dò đầu tiên về trọng số thời gian được thực hiện ngay sau mốc đóng băng v1 (`freeze-v1`) trên tập phát triển `dev` 3.000 truy vấn nhằm kiểm tra sơ bộ giả thuyết liệu khi trọng số cạnh đổi sang thời gian đi giờ cao điểm thì bộ chọn ba thuật toán không chỉ mục có còn dư địa sinh lãi hay không. Trong đợt hoàn thiện v2, toàn bộ quy trình sinh đồ thị trọng số thời gian, kiểm tra tính đơn điệu trọng số, sinh bảng landmark hai chiều và chạy kiểm chứng `verify` đã được đóng gói thành kịch bản tái lập tự động đầu–cuối `scripts/time_weights_experiment.ps1` (xác nhận hai tệp `da_nang_time_edges.csv` và `ha_noi_time_edges.csv` của thí nghiệm thăm dò dưới đây trùng khớp từng byte 100% với bộ `*_tpeak_edges.csv` mới, nguồn `docs/results/time_weights_setup.md`), đồng thời được mở rộng chính thức sang tập kiểm tra độc lập `hold2` với cả hai chế độ biến động (`tpeak`, `tinc`) và hai biến thể ALT (`alt_stale`, `alt_fresh`) trình bày tại Mục 3.10.

Thiết lập của thí nghiệm thăm dò sau đóng băng v1 trên tập `dev`. Giữ nguyên cấu trúc đỉnh và cạnh của hai vùng Đà Nẵng (`24.576` đỉnh) và Hà Nội (`50.909` đỉnh), thí nghiệm đối chiếu hai hàm trọng số cạnh trên cùng 3.000 truy vấn `dev` (11 lần đo mỗi truy vấn): trọng số chiều dài đoạn đường (mét) và trọng số thời gian đi ước lượng ở giờ cao điểm $t = length / (v_{class} \times k_{peak})$ với hệ số cao điểm $k_{peak} \in [0,40;\ 0,85]$ và vận tốc cơ sở theo cấp đường từ 30 đến 90 km/h (bảng tốc độ giả định theo loại đường OpenStreetMap, chưa phải dữ liệu giao thông thực tế). Khác với thí nghiệm ALT v2 ở Mục 3.10 chấm một lần trên tập kiểm tra độc lập `hold2` dưới cấu hình đóng băng `freeze-v2` (`V2` + `G2`, chi phí `108,8347` + `3,095` µs, Portfolio 5 thuật toán), Bảng C.1 dưới đây đánh giá Portfolio 3 thuật toán cơ bản bằng dự đoán kiểm chứng chéo 5-fold ngoài fold ngay trên tập `dev` dưới cấu hình v1 (`V0`, cổng 10 km, `51` µs). Vì trọng số chuyển sang đơn vị giây, hàm ước lượng khoảng cách chim bay của A* bắt buộc phải nhân với hệ số $1 / v_{\max}$ ứng với $v_{\max} = 76,5$ km/h (`0,047059` s/m) để giữ tính không vượt quá đường đi ngắn nhất; trong lượt chạy thử đầu tiên khi thiếu hệ số này, chế độ `verify` đã phát hiện ngay `2.822` trên `3.000` truy vấn trả về đường đi không tối ưu.

**Bảng C.1.** Thí nghiệm thăm dò sau đóng băng v1 trên tập `dev` (3.000 truy vấn, Portfolio 3 thuật toán không chỉ mục, 5-fold ngoài fold, cổng 10 km, 51 µs; nguồn: `docs/results/weight_regime.json`)

| Vùng đô thị | Bộ trọng số | Cố định tốt nhất (`B_dev`) | Oracle | $h$ | $\rho$ | $\varphi$ | Net (`dev` OOF) | CI 95% |
|---|---|---|---:|---:|---:|---:|---:|---|
| Đà Nẵng | Chiều dài (m) | Bidir | 1,095 | 8,7% | 2,22% | 0,07 | 0,984 | [0,977; 0,991] |
| Đà Nẵng | Thời gian cao điểm (s) | Bidir | 1,035 | 3,4% | 2,70% | 0,15 | 0,979 | [0,972; 0,986] |
| Hà Nội | Chiều dài (m) | Bidir | 1,108 | 9,7% | 1,38% | 0,24 | 1,009 | [1,001; 1,018] |
| Hà Nội | Thời gian cao điểm (s) | Bidir | 1,017 | 1,7% | 1,94% | -0,01 | 0,981 | [0,977; 0,985] |

Ba quan sát rút ra từ Bảng C.1 trên Portfolio 3 thuật toán không chỉ mục:

1. A* suy yếu mạnh do độ lỏng của hàm heuristic chứ không phải do bản thân phép đổi đơn vị: dưới trọng số giây, cận dưới đường chim bay chia cho vận tốc tối đa toàn mạng $76,5$ km/h nhỏ hơn nhiều lần thời gian đi thực tế qua các tuyến phố nội đô có vận tốc hiệu dụng 12–20 km/h, khiến A* phải mở rộng vùng đỉnh gần rộng như Dijkstra nhưng chịu thêm chi phí tính toán nên tỉ lệ truy vấn A* về nhất tụt từ `31,7%`–`39,3%` xuống chỉ còn khoảng `1%`.
2. Biên lợi ích `headroom` của tập ba thuật toán sụp xuống dưới ngưỡng chi phí: `oracle` chỉ còn `1,017`–`1,035` ($h = 1,7\%$–$3,4\%$), dẫn đến tốc độ tăng ròng đạt `0,979` ở Đà Nẵng và `0,981` ở Hà Nội với cận trên khoảng tin cậy 95% đều nhỏ hơn `1,00`.
3. Chính sách huấn luyện trên trọng số chiều dài đem áp trực tiếp sang đồ thị trọng số thời gian bị lệch phân phối nhãn nghiêm trọng, chỉ đạt `net = 0,855` ở Đà Nẵng và `0,710` ở Hà Nội (chiều ngược lại đạt `0,983` và `0,987`), xác nhận không thể chuyển giao trực tiếp bộ chọn qua hai hàm trọng số có độ chặt heuristic khác hẳn nhau.

Đối chiếu với kết quả mở rộng sang ALT dưới trọng số thời gian trên tập `hold2` tại Mục 3.10 (Bảng 3.16). Khảo sát trên `dev` ở Bảng C.1 từng để ngỏ câu hỏi điều gì xảy ra khi đưa thuật toán ALT vào các chế độ trọng số thời gian này; thí nghiệm chính thức của đợt v2 trên 3 vùng (`da_nang`, `ha_noi`, `ha_noi_big`) × 2 chế độ (`tpeak`, `tinc`) ở Mục 3.10 đã đo trực tiếp và hoàn tất câu trả lời. Cụ thể, trên tập độc lập `hold2`, ALT với bảng landmark tính mới (`alt_fresh`) khắc phục hoàn toàn điểm yếu cận dưới lỏng của A* hình học (độ chặt `lb/d` đạt `0,763`–`0,862`), chạy nhanh gấp `5,33×`–`7,69×` A* và làm bộ chọn học máy trên Portfolio 5 đạt `0/6` tổ hợp có $net > 1$ (`0,942`–`0,989` dưới cổng `G2`). Khi bảng landmark thông thoáng không được cập nhật (`alt_stale`), thuật toán vẫn giữ ưu thế `3,54×`–`5,55×` A* dưới sự cố cục bộ `tinc`, nhưng rơi xuống chậm hơn Bidirectional `1,59×`–`1,87×` dưới giờ cao điểm toàn cục `tpeak` (nơi việc tính lại landmark tốn `1,45`–`7,09` s và hoà vốn sau `1.759`–`3.563` truy vấn; xem chi tiết tại Mục 3.10).

Hạn chế chung của chuỗi thí nghiệm trọng số thời gian. Cả Bảng C.1 trên tập `dev` lẫn Bảng 3.16 trên tập `hold2` đều dựa trên quy tắc gán tốc độ theo lớp đường OpenStreetMap kết hợp hệ số suy giảm tổng hợp, và phép gộp chuỗi đỉnh bậc hai khi dựng đồ thị chỉ giữ lại một lớp đường đại diện cho mỗi cung gộp nên thời gian hành trình là xấp xỉ mô phỏng, không thay thế cho dữ liệu vận tốc giao thông đo đạc thực tế.

---
