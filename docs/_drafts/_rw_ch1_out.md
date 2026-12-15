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

Gemini đã nói
CHƯƠNG 1. TỔNG QUAN VÀ CƠ SỞ LÝ THUYẾT
1.1. Bài toán tìm đường ngắn nhất

Cho đồ thị có hướng 
𝐺
=
(
𝑉
,
𝐸
)
G=(V,E) đi kèm hàm trọng số không âm 
𝑤
:
𝐸
→
𝑅
≥
0
w:E→R
≥0
	​

. Với hai đỉnh nguồn và đích 
𝑠
,
𝑡
∈
𝑉
s,t∈V, bài toán tìm đường ngắn nhất yêu cầu xác định một đường đi 
𝑃
=
(
𝑠
=
𝑣
0
,
𝑣
1
,
…
,
𝑣
𝑘
=
𝑡
)
P=(s=v
0
	​

,v
1
	​

,…,v
k
	​

=t) sao cho tổng trọng số 
∑
𝑖
=
0
𝑘
−
1
𝑤
(
𝑣
𝑖
,
𝑣
𝑖
+
1
)
∑
i=0
k−1
	​

w(v
i
	​

,v
i+1
	​

) đạt giá trị nhỏ nhất. Trong mô hình mạng đường giao thông, mỗi đỉnh đại diện cho một giao lộ hoặc điểm trên tuyến, mỗi cạnh biểu diễn một đoạn đường, còn trọng số thể hiện chiều dài tính bằng mét hoặc thời gian di chuyển. Trong phạm vi đề tài, nghiên cứu tập trung vào truy vấn một nguồn – một đích, vốn là đơn vị cơ bản dùng để đo thời gian phản hồi của các dịch vụ chỉ đường.

1.2. Các thuật toán trong phạm vi

Thuật toán Dijkstra vận hành bằng cách duy trì tập đỉnh đã chốt cùng một hàng đợi ưu tiên sắp xếp theo khoảng cách tạm thời; tại mỗi bước, thuật toán lấy đỉnh có khoảng cách nhỏ nhất để chốt và nới lỏng các cạnh đi ra từ đỉnh đó. Khi triển khai bằng cấu trúc heap nhị phân (cấu trúc cây hỗ trợ lấy phần tử nhỏ nhất nhanh), độ phức tạp tính toán của thuật toán là 
𝑂
(
(
∣
𝑉
∣
+
∣
𝐸
∣
)
log
⁡
∣
𝑉
∣
)
O((∣V∣+∣E∣)log∣V∣). Vì chỉ đòi hỏi trọng số không âm mà không phụ thuộc vào hàm ước lượng khoảng cách, Dijkstra luôn bảo đảm lời giải đúng, song cơ chế mở rộng đều theo hình tròn khiến thuật toán có thể duyệt nhiều đỉnh không cần thiết.

Thuật toán A* mở rộng Dijkstra bằng cách bổ sung hàm ước lượng khoảng cách (heuristic) 
ℎ
(
𝑣
)
h(v) từ đỉnh đang xét 
𝑣
v đến đích 
𝑡
t và sắp xếp hàng đợi ưu tiên theo giá trị 
𝑓
(
𝑣
)
=
𝑔
(
𝑣
)
+
ℎ
(
𝑣
)
f(v)=g(v)+h(v), trong đó 
𝑔
(
𝑣
)
g(v) là khoảng cách đã đi từ nguồn. Nếu hàm 
ℎ
h thỏa mãn tính chất không vượt quá khoảng cách thật (admissible) và tính nhất quán (consistent), thuật toán vẫn bảo đảm trả về lời giải tối ưu. Trên mạng đường, hàm ước lượng tự nhiên nhất là khoảng cách đường chim bay, và giá trị này càng bám sát khoảng cách thực tế thì số đỉnh cần mở rộng càng ít. Tuy nhiên, lợi thế của phương pháp này bị thu hẹp do chi phí tính 
ℎ
h phát sinh ở mỗi lần nới lỏng cạnh, kết hợp với đặc điểm mạng đường Việt Nam có nhiều tuyến bao quanh dẫn đến độ vòng vèo (detour) lớn.

Bidirectional Dijkstra thực hiện đồng thời hai quá trình tìm kiếm từ nguồn 
𝑠
s trên đồ thị gốc và từ đích 
𝑡
t trên đồ thị đảo chiều cạnh, rồi dừng lại khi hai vùng tìm kiếm gặp nhau. Điều kiện dừng chính xác xảy ra khi tổng khóa nhỏ nhất của hai hàng đợi ưu tiên không nhỏ hơn độ dài đường đi tốt nhất đã tìm thấy, trong đó ứng viên tối ưu có thể đi qua một đỉnh chung hoặc qua một cạnh nối trực tiếp giữa hai phía. Về lý thuyết, việc tìm kiếm từ hai đầu giúp giảm số đỉnh mở rộng so với Dijkstra một phía, nhưng buộc hệ thống gánh thêm chi phí quản lý hai hàng đợi ưu tiên và hai mảng lưu khoảng cách. Các đặc điểm chính của ba thuật toán được tổng hợp đối chiếu trong Bảng 1.1.

Bảng 1.1. So sánh ba thuật toán trong phạm vi đề tài

Tiêu chí	Dijkstra	A*	Bidirectional Dijkstra
Ý tưởng	Mở rộng từ nguồn theo khoảng cách nhỏ nhất	Mở rộng có định hướng nhờ heuristic	Tìm từ hai phía, gặp ở giữa
Điều kiện tối ưu	Trọng số không âm	Heuristic admissible/consistent	Trọng số không âm
Chi phí bộ nhớ	Trung bình	Trung bình	Cao hơn (hai phía)
Phụ thuộc dữ liệu	Thấp	Cao (chất lượng heuristic)	Trung bình
Điểm yếu	Duyệt rộng	Heuristic kém làm mất lợi thế	Overhead hai hàng đợi

Sự đánh đổi giữa phạm vi duyệt và chi phí vận hành cho thấy không có thuật toán đơn lẻ nào tối ưu cho mọi truy vấn. Đối với các truy vấn rất ngắn, vùng tìm kiếm nhỏ nên chi phí khởi tạo trở thành yếu tố quyết định tốc độ thực thi. Ngược lại, A* chiếm ưu thế trên các truy vấn dài đi qua mạng đường thẳng nhờ heuristic bám sát khoảng cách thật, trong khi tìm kiếm hai phía thường thắng ở cự ly trung bình trên mạng đường đô thị dày nhờ thu hẹp vùng mở rộng. Chính sự phân hóa hiệu năng theo từng cặp điểm đi–đến này tạo ra động lực trực tiếp cho bài toán chọn thuật toán theo từng truy vấn.

1.3. Bài toán chọn thuật toán

Bài toán chọn thuật toán (algorithm selection) được Rice đặt nền tảng lý thuyết vào năm 1976 [1] và được hệ thống hóa trong khảo sát của Kerschke và cộng sự [2]. Về mặt hình thức, với một tập thuật toán ứng viên (portfolio) 
𝐴
A, một phân bố bài toán 
𝑋
X và một độ đo hiệu năng 
𝑚
m, bài toán yêu cầu tìm hàm chọn 
𝑆
:
𝑋
→
𝐴
S:X→A sao cho kỳ vọng 
𝑚
(
𝑆
(
𝑥
)
,
𝑥
)
m(S(x),x) đạt giá trị nhỏ nhất. Một hệ thống chọn thuật toán thường gồm bốn thành phần là tập thuật toán, bộ trích xuất đặc trưng, mô hình dự đoán và chiến lược chọn. Điểm chung của các hệ thống thuộc lĩnh vực này là quá trình đánh giá dựa trên chi phí thực tế thay vì chỉ dựa vào độ chính xác phân loại.

Hai họ tiếp cận phổ biến được phân biệt dựa trên đơn vị mà hệ thống đưa ra lựa chọn. Ở họ chọn theo từng bài toán độc lập (per-instance selection), mỗi thực thể đầu vào (instance) là một bài toán tách biệt như một công thức SAT, tiêu biểu là hệ thống SATzilla [4] khai thác đặc trưng của từng bài toán để chọn bộ giải (solver) phù hợp và thư viện ASlib [5] chuẩn hóa quy trình đánh giá cho bài toán chọn thuật toán. Ở họ chọn theo từng truy vấn (per-query selection), mỗi thực thể lại là một truy vấn trên cùng một đồ thị nền. Nhờ kết hợp đặc trưng của đồ thị với thông tin từ cặp nguồn–đích, hướng tiếp cận theo truy vấn cho phép mô hình học được rằng trên cùng một thành phố, truy vấn ngắn và truy vấn dài cần những thuật toán khác nhau.

Đề tài này đi theo họ chọn thuật toán theo từng truy vấn để phản ánh đúng sự biến thiên hiệu năng trên từng cặp điểm. Với mỗi truy vấn 
𝑥
=
(
𝐺
,
𝑠
,
𝑡
)
x=(G,s,t), đặt 
𝑇
(
𝑎
,
𝑥
)
T(a,x) là thời gian chạy của thuật toán 
𝑎
a, khi đó nhãn huấn luyện được xác định là 
𝑎
∗
=
arg
⁡
min
⁡
𝑎
∈
𝐴
𝑇
(
𝑎
,
𝑥
)
a
∗
=argmin
a∈A
	​

T(a,x). Mục tiêu của mô hình học máy là dự đoán 
𝑎
∗
a
∗
 chỉ từ các đặc trưng tính được trước khi chạy bất kỳ thuật toán tìm đường nào.

1.4. Học máy cho bài toán tìm đường

Các nghiên cứu ứng dụng học máy cho bài toán tìm đường được chia thành hai nhánh chính là chọn thuật toán trong một portfolio có sẵn hoặc thay đổi cơ chế bên trong thuật toán. Ở nhánh chọn từ portfolio, công trình xAI-for-SPP (2025) thực hiện đánh giá thực nghiệm (benchmark) chín thuật toán tìm đường trên các đồ thị ngẫu nhiên, hình học và thực tế, rồi dùng kỹ thuật giải thích mô hình SHAP cùng học máy để chọn thuật toán cho cả đồ thị dựa trên đặc trưng ở mức đồ thị [11]. Cùng tinh thần chọn thuật toán nhưng trên một bài toán và hệ đặc trưng khác, hệ thống MAPFAST sử dụng học máy để chọn thuật toán cho bài toán tìm đường đa tác tử (Multi-Agent Path Finding). Ở nhánh còn lại, một số nghiên cứu tìm cách tăng tốc trực tiếp Dijkstra bằng cách dùng mô hình học để dự đoán khoảng cách hoặc cắt tỉa cạnh, tức can thiệp vào cấu trúc bên trong thuật toán thay vì chọn trong portfolio. Trong hai hướng tiếp cận này, đề tài đi theo nhánh thứ nhất.

1.5. Engine định tuyến trong công nghiệp

Trong môi trường công nghiệp, các bộ máy định tuyến (routing engine) phổ biến vận hành bằng các kỹ thuật tiền xử lý đồ thị chuyên biệt hoặc cung cấp sẵn tập thuật toán tìm đường chuẩn. Cụ thể, OSRM sử dụng Contraction Hierarchies (phân cấp rút gọn đồ thị) hoặc Multi-Level Dijkstra (Dijkstra đa tầng), GraphHopper sử dụng CH/ALT (Contraction Hierarchies hoặc tìm kiếm định hướng dùng mốc landmark), còn pgRouting cung cấp Dijkstra, A* và Bidirectional Dijkstra dưới dạng các hàm SQL [9][10][12]. Điểm chung của các hệ thống này là cố định một cấu hình duy nhất cho toàn dịch vụ, không sử dụng mô hình học máy để chọn thuật toán theo từng truy vấn và chưa công bố bộ benchmark chọn theo truy vấn trên dữ liệu Việt Nam.

1.6. Truy vấn nhóm và điểm hẹn

Bài toán tìm điểm hẹn cho nhiều người là một dạng của bài toán láng giềng gần nhất theo nhóm (group nearest neighbor – GNN) được nghiên cứu từ đầu những năm 2000, trong đó đầu vào gồm một tập điểm truy vấn thể hiện vị trí của từng người cùng một tập địa điểm ứng viên nhằm tìm ứng viên tối thiểu hóa tổng khoảng cách hoặc khoảng cách cực đại [13]. Bên cạnh mục tiêu tổng quát này, biến thể hướng tới tính công bằng tập trung tối thiểu hóa thời gian di chuyển của người thiệt nhất. Với 
𝑘
k người và 
𝑚
m ứng viên, mỗi lần gợi ý đòi hỏi thực thi 
𝑘
×
𝑚
k×m truy vấn tìm đường, hình thành một khối lượng công việc (workload) mà cơ chế chọn thuật toán theo từng truy vấn có thể mang lại lợi ích và đồng thời là hướng mở rộng của hệ thống demo.

1.7. Chi phí quyết định và cổng gọi mô hình

Mọi mô hình dự đoán đều có xác suất sai, và tuy một lựa chọn sai trong định tuyến không làm sai kết quả do cả ba thuật toán đều tìm đúng đường ngắn nhất, sai sót này vẫn làm truy vấn chạy chậm hơn. Để giới hạn rủi ro suy giảm tốc độ, có hai hướng kiểm soát khác nhau có thể áp dụng. Cách thứ nhất là dự đoán có chọn lọc hay từ chối theo độ tin cậy (selective prediction), theo đó nếu xác suất cao nhất mà mô hình gán cho một thuật toán nhỏ hơn ngưỡng 
𝜏
τ thì hệ thống không dùng lựa chọn đó mà quay về thuật toán dự phòng (fallback) [6][7]. Sự đánh đổi của cơ chế này được biểu diễn qua đường cong rủi ro – độ bao phủ (risk–coverage), bởi việc tăng 
𝜏
τ làm giảm tỷ lệ truy vấn được mô hình tự quyết định (coverage) nhưng hạ rủi ro trên phần đã quyết định. Tuy nhiên, cách tiếp cận này chỉ phù hợp khi mô hình có xác suất được hiệu chuẩn tốt; với các mô hình cho phân phối xác suất mềm như Random Forest trên dữ liệu của đề tài, đường cong đánh đổi gãy sớm nên nội dung này chỉ được giữ ở phần phụ lục.

Cách thứ hai, cũng là cơ chế được dùng trong các kết quả chính của đồ án, là thiết lập cổng gọi mô hình theo chi phí. Theo cơ chế này, hệ thống chỉ kích hoạt mô hình dự đoán đối với các truy vấn đủ đắt để việc chi trả 51 µs chi phí quyết định là hợp lý. Nhờ không đòi hỏi xác suất được hiệu chuẩn mà chỉ dựa vào một đại lượng đo được trước khi chạy là khoảng cách đường chim bay, cổng chi phí trực tiếp bảo vệ độ trễ của các truy vấn phổ biến.

1.8. Khoảng trống

Qua khảo sát 28 đề tài đăng ký của cộng đồng AWAD-FIT-HCMUS, chưa có đề tài nào nghiên cứu về bài toán chọn thuật toán hay benchmark hiệu năng định tuyến. Trong các tài liệu đã công bố, hướng chọn theo từng bài toán độc lập đã phổ biến và hướng chọn theo từng đồ thị (per-graph selection) cho bài toán tìm đường ngắn nhất cũng đã được thực hiện, nhưng tổ hợp gồm chọn theo từng truy vấn trên mạng đường Việt Nam, kiểm tra chuyển giao giữa hai thành phố và cơ chế từ chối quyết định chưa được tìm thấy trong các công trình đã khảo sát. Báo cáo không khẳng định đây là hướng nghiên cứu chưa từng có ai thực hiện, mà xác định đây là khoảng trống trong phạm vi khảo sát của đồ án.

Neon
Cao