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

Đề tài RoutePick đặt câu hỏi này trên dữ liệu Việt Nam: một mô hình học máy nhẹ, huấn luyện trên mạng đường của một thành phố, có chọn được thuật toán nhanh nhất cho từng cặp điểm đi–đến hay không, và mô hình đó có áp dụng được cho thành phố khác hay không. Sản phẩm của đề tài không phải ứng dụng dẫn đường cho người dùng cuối. Đó là một nền tảng benchmark và chọn thuật toán, cho ra số liệu đo được kèm phân tích nguyên nhân của kết quả, cùng một cơ chế cổng quyết định chỉ gọi mô hình ở những truy vấn mà chi phí suy luận còn đáng trả.

### 2. Mục tiêu

- Cài đặt và kiểm chứng ba thuật toán Dijkstra, A*, Bidirectional Dijkstra trên cùng một biểu diễn đồ thị.
- Xây dựng pipeline chuyển dữ liệu OpenStreetMap thành đồ thị có trọng số cho bốn quy mô (24k, 51k, 116k, 297k đỉnh), sinh truy vấn phân tầng và đo thời gian chạy có thể tái lập.
- Trích xuất đặc trưng của truy vấn và đồ thị, huấn luyện mô hình phân loại chọn thuật toán nhanh nhất, với cận dưới landmark hợp lệ trên đồ thị có hướng.
- Đánh giá bằng tập holdout độc lập đóng băng trước khi sinh dữ liệu, tách bạch lợi ích theo quy mô và theo tầng khoảng cách.
- Lượng hoá cái giá của việc quyết định và thiết kế cổng quyết định theo chi phí truy vấn.
- Kiểm tra chuyển giao giữa các thành phố và đo ảnh hưởng của việc thêm ALT vào portfolio.
- Xây dựng web demo, cơ sở dữ liệu benchmark, báo cáo và slide.

### 3. Đối tượng và phạm vi nghiên cứu

Đối tượng nghiên cứu là ba thuật toán tìm đường một nguồn–một đích (Dijkstra, A*, Bidirectional Dijkstra) và bài toán chọn thuật toán theo từng truy vấn trên đồ thị đường bộ. Phạm vi dữ liệu gồm bốn đồ thị OpenStreetMap của Việt Nam, từ 24.576 đến 297.114 đỉnh, với trọng số là chiều dài cạnh; thời gian đi theo giờ cao điểm chỉ được khảo sát trong một thí nghiệm
phụ lục (Phụ lục C), không nằm trong kết quả chính. Phạm vi hệ thống gồm benchmark C++17, pipeline đặc trưng và huấn luyện bằng Python, API FastAPI và demo web; ALT chỉ dùng cho thí nghiệm phụ lục. Các thuật toán tiền xử lý nặng như CH, MLD hay CRP và so sánh với engine thương mại nằm ngoài phạm vi.

### 4. Đóng góp

Đề tài có sáu đóng góp chính.

Một bộ benchmark có thể tái lập cho ba thuật toán tìm đường trên bốn đồ thị OSM Việt Nam, có từ 24.576 đến 297.114 đỉnh. Mỗi đồ thị có 3.000 truy vấn huấn luyện và 2.000 truy vấn holdout (tập truy vấn kiểm tra tách riêng khỏi dữ liệu huấn luyện), và mỗi truy vấn được đo 11 lần. Khoảng cách do ba thuật toán trả về được đối chiếu chéo trên 20.000 truy vấn và không ghi nhận sai lệch nào.

Một mô hình chọn thuật toán cho từng truy vấn, dựa trên đặc trưng hình học của cặp điểm đi–đến, đặc trưng cấu trúc cục bộ của mạng quanh hai điểm này, và đặc trưng suy ra từ 16 landmark hai chiều, tức các đỉnh mốc chọn trước dùng để ước lượng nhanh cận dưới của khoảng cách giữa hai điểm. Năm họ mô hình và một phương án hồi quy chi phí được so sánh với nhau, và một pipeline duy nhất được chốt cho mọi quy mô.

Bằng chứng định lượng rằng lợi ích của bộ chọn phụ thuộc vào headroom (phần thời gian có thể tiết kiệm nếu luôn chọn đúng thuật toán nhanh nhất) và độ đắt của truy vấn, chứ không phải số đỉnh. Net speedup (tỉ lệ giữa thời gian của thuật toán cố định tốt nhất và thời gian của bộ chọn, đã tính chi phí suy luận) lần lượt là 0,991×, 1,005×, 1,089× và 1,066× trên bốn quy mô. Đường cong không đơn điệu vì mức lý tưởng khi luôn chọn đúng (oracle) chỉ đạt 1,122× ở mốc 297 nghìn đỉnh, so với 1,211× ở mốc 116 nghìn đỉnh.

Cơ chế cổng quyết định 10 km, chỉ gọi mô hình cho truy vấn dài hơn 10 km tính theo đường chim bay. Nhờ cổng này, median (trung vị thời gian truy vấn) chỉ chậm đi 0,4% thay vì 9,5% khi gọi mô hình cho mọi truy vấn, trong khi p95 (phân vị 95 của thời gian truy vấn) vẫn giảm 12,3% ở đồ thị 116 nghìn đỉnh.

Kết quả chuyển giao giữa các đồ thị được báo cáo đầy đủ, kể cả khi âm: net chỉ đạt từ 0,82× đến 0,96×, nghĩa là mô hình huấn luyện trên một đồ thị không chuyển giao được sang đồ thị khác. Thí nghiệm ALT (A* dùng landmark) cho thấy khi portfolio có thêm ALT, headroom giảm từ 19,3% xuống 0,4% ở đồ thị 116 nghìn đỉnh, do đó giá trị của algorithm selection bị giới hạn bởi headroom mà portfolio để lại.

Một nền tảng demo chạy thật cả ba thuật toán trên bản đồ offline. Demo áp dụng đúng cấu hình đã đóng băng (mô hình MLP xuất sang ONNX, cổng 10 km, chi phí quyết định 51 µs mỗi lần gọi) và hiển thị cả hai nhánh quyết định, tức nhánh gọi mô hình và nhánh bỏ qua mô hình.

### 5. Bố cục báo cáo

Báo cáo gồm bốn chương. Chương 1 trình bày tổng quan và cơ sở lý thuyết, bao gồm cả công trình liên quan. Chương 2 mô tả bài toán, dữ liệu, phương pháp, cùng phần triển khai và kiểm thử hệ thống. Chương 3 trình bày thực nghiệm và kết quả. Chương 4 thảo luận, hạn chế và hướng phát triển.

---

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

```
routepick/
├─ pipeline/     build_graph.py, generate_queries.py, extract_features.py,
│               features.py, export_web_geojson.py, build_db.py
├─ benchmark/    src/{graph,algorithms,main}.cpp – CLI C++17
│                modes: bench, verify, landmarks, solve, nearest
├─ ml/           train.py, evaluate.py, selective.py, ablation.py, policy.py
├─ api/          main.py, schemas.py – FastAPI
├─ web/          React + MapLibre, bản đồ offline từ GeoJSON
├─ scripts/      build_bench.ps1, deploy_models.py, final_tables.py,
│                holdout_eval.py, hybrid_sweep.py, scaling_figure.py
└─ data/         raw/ (PBF), processed/ (graph, queries, features)
                 benchmarks/ (runs)
```

Toàn bộ pipeline chạy lại được từ đầu:

```text
# 1. graph
python pipeline/build_graph.py --pbf data/raw/vietnam-latest.osm.pbf `
  --city da_nang --bbox 107.90,15.95,108.35,16.15 --out-dir data/processed

# 2. training queries, then the independent holdout set
python pipeline/generate_queries.py --city da_nang --n 3000 `
  --out data/processed/da_nang_queries_3k.csv
python pipeline/generate_queries.py --city da_nang --n 2000 --seed 2027 `
  --out data/processed/da_nang_holdout_queries.csv

# 3. benchmark (11 repeats, median, rotated order)
.\scripts\build_bench.ps1
.\benchmark\build\routepick_bench.exe bench --city da_nang `
  --queries data/processed/da_nang_queries_3k.csv `
  --out data/benchmarks/da_nang_runs_3k.csv --repeat 11
.\benchmark\build\routepick_bench.exe landmarks --city da_nang --k 16 `
  --out data/processed/da_nang_landmarks.csv

# 4. features, model, ONNX, frozen policy
python pipeline/extract_features.py --city da_nang `
  --queries data/processed/da_nang_queries_3k.csv `
  --runs data/benchmarks/da_nang_runs_3k.csv `
  --out data/processed/da_nang_features_3k.csv
python scripts/deploy_models.py
python scripts/final_tables.py
python scripts/holdout_eval.py

# 5. serve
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

| Nhóm | Tên | Ý nghĩa |
|---|---|---|
| Hình học | `euclidean_m`, `dx_m`, `dy_m`, `abs_dx`, `abs_dy`, `log_euclidean` | khoảng cách chim bay và thành phần đông–tây, bắc–nam |
| Cấu trúc | `degree_src`, `degree_dst`, `deg_min`, `deg_max`, `deg_ratio` | bậc ra của hai đầu |
| Cấu trúc | `nb_deg_src`, `nb_deg_dst` | bậc trung bình của lân cận |
| Cấu trúc | `edge_len_src`, `edge_len_dst` | độ dài cạnh trung bình quanh đỉnh |
| Cấu trúc | `hops_estimate` | khoảng cách chim bay / độ dài cạnh trung bình |
| Landmark | `lm_1` … `lm_16` | $\max\big(d(L_k,t)-d(L_k,s),\ d(s,L_k)-d(t,L_k),\ 0\big)$, sắp giảm dần |
| Landmark (tổng hợp) | `lb_max`, `lb_mean`, `lb_std`, `lb_over_euclid`, `euclid_over_lb`, `lb_hops` | thống kê bất biến hoán vị: cận dưới lớn nhất/trung bình/độ lệch, độ sát so với chim bay, số chặng |

---
