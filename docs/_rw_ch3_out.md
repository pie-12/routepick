i chiếu với cross-validation. Cùng pipeline, chấm trên tập huấn luyện 3.000 truy vấn: 0,975 / 1,003 / 1,099 / 1,056. Lệch so với holdout lần lượt +0,016 / +0,002 / −0,010 / +0,010 – mọi lệch đều dưới ngưỡng 0,02 đặt trước, nên không có dấu hiệu chọn mô hình trên chính dữ liệu đánh giá.

### 3.5. Quy mô, headroom và vì sao không đơn điệu

![Hình 3.3. Net speedup và headroom theo bốn quy mô; cột phải là cái giá của việc quyết định ở median](figures/scaling.png)

Kết quả không tăng đơn điệu theo số đỉnh: 0,991 → 1,005 → 1,089 → 1,066. Nguyên nhân nằm ở headroom, không nằm ở số đỉnh:

Ở 116k, oracle là 1,211: A* thắng 55% nhưng thua rất đậm ở một số truy vấn, nên còn nhiều đất để chọn.
Ở 297k, oracle chỉ còn 1,122: mạng liên tỉnh có đường dài, ít lựa chọn thay thế, A* đã gần tối ưu. Bộ chọn vẫn khai thác 54% headroom nhưng headroom nhỏ hơn nên lợi ích tuyệt đối nhỏ hơn.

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

Message collapsed
Show more
7 minutes ago



Claude responded: CHƯƠNG 3.
Đang rà soát cách trình bày đoạn về cận dưới landmark

Đang rà soát cách trình bày đoạn về cận dưới landmark
CHƯƠNG 3. THỰC NGHIỆM VÀ KẾT QUẢ
3.1. Môi trường thực nghiệm

Toàn bộ thí nghiệm được thực hiện trên một máy tính duy nhất, gồm bộ xử lý Intel Core i7-9850H (6 nhân, 12 luồng), 32 GB RAM và hệ điều hành Windows 11. Phần mềm sử dụng gồm g++ 16.2 (w64devkit), Python 3.11.9, scikit-learn 1.9.1 và onnxruntime 1.31.1. Mã benchmark viết bằng C++ được biên dịch với các tuỳ chọn -O2 -DNDEBUG. Mọi phép đo chạy trên một luồng, và không có tiến trình nặng nào khác hoạt động trong lúc đo.

3.2. Kiểm chứng chất lượng benchmark

Số liệu benchmark được kiểm tra bằng ba phép kiểm chứng độc lập trước khi sử dụng. Phép kiểm tra tính đúng đắn chạy ba thuật toán trên 20.000 truy vấn, và cả ba cho cùng một khoảng cách ở mọi truy vấn, tức 0 sai lệch. Phép kiểm tra độ ổn định của nhãn chia 11 lần đo thành hai nhóm; nhãn “thuật toán nhanh nhất” xác định từ hai nhóm trùng nhau ở 92,3% truy vấn (Đà Nẵng) và 93,4% (Hà Nội), và phần không trùng rơi vào các cặp có chênh lệch dưới 5%. Phép kiểm tra trọng số dùng 
𝑟
min
⁡
r
min
	​

, tỉ số nhỏ nhất giữa trọng số của một cạnh và khoảng cách đường chim bay giữa hai đầu mút của cạnh đó, và cho 
𝑟
min
⁡
=
0,9994
r
min
	​

=0,9994 trên toàn bộ cạnh của bốn đồ thị, như đã nêu ở Mục 2.3. Như vậy trọng số của mọi cạnh nhỏ hơn khoảng cách đường chim bay tương ứng không quá 0,06%.

3.3. Runtime và nhãn theo quy mô

Bảng 3.1. Trung vị runtime (ms) trên tập huấn luyện 3.000 truy vấn, và tỉ lệ truy vấn mà mỗi thuật toán là nhanh nhất.

Đồ thị	Dijkstra	A*	Bidir	Dijkstra thắng	A* thắng	Bidir thắng	Cố định tốt nhất
Đà Nẵng (24k)	0,98	0,58	0,67	15%	35%	50%	Bidirectional
Hà Nội (51k)	1,33	0,75	0,75	15%	41%	44%	Bidirectional
Hà Nội mở rộng (116k)	1,42	0,69	1,13	2%	55%	43%	A*
Bắc Bộ (297k)	4,89	2,57	3,78	4%	55%	41%	A*

Bảng 3.1 cho thấy không thuật toán nào nhanh nhất ở mọi truy vấn. Tỉ lệ truy vấn mà mỗi thuật toán thắng dao động từ 2% đến 55% và thay đổi theo quy mô đồ thị; chẳng hạn Dijkstra thắng 15% truy vấn ở Đà Nẵng nhưng chỉ 2% ở Hà Nội mở rộng.

Thuật toán cố định tốt nhất, tức thuật toán có tổng thời gian nhỏ nhất khi được dùng cho mọi truy vấn của một đồ thị, cũng thay đổi theo quy mô và được xác định theo tổng thời gian chứ không theo trung vị trong bảng. Đó là Bidirectional ở hai đồ thị nhỏ và A* ở hai đồ thị lớn. Đây là bằng chứng thực nghiệm trực tiếp cho tiền đề của đề tài, rằng một lựa chọn cố định không thể đúng cho mọi quy mô.

Hình 3.1. Phân bố runtime theo nhóm khoảng cách, Hà Nội mở rộng
Hình 3.2. Tỉ lệ thuật toán nhanh nhất theo nhóm khoảng cách, Hà Nội mở rộng
3.4. Kết quả trên tập holdout

Bảng 3.2 là bảng kết quả chính của báo cáo. Kết quả được đo trên tập holdout, tức tập truy vấn sinh riêng, không tham gia huấn luyện hay chọn mô hình. Cấu hình gồm mô hình MLP, cổng 10 km (chỉ gọi mô hình khi khoảng cách đường chim bay giữa hai điểm vượt 10 km) và chi phí 51 µs mỗi lần gọi mô hình. Cấu hình này được đóng băng trước khi sinh truy vấn holdout, và mỗi đồ thị chỉ được chấm một lần, không điều chỉnh lại sau khi có kết quả.

Net speedup là tỉ lệ giữa tổng thời gian của baseline, tức thuật toán cố định tốt nhất của đồ thị đó, và tổng thời gian của chính sách đã cộng chi phí gọi mô hình. Chính sách là quy tắc quyết định có gọi mô hình hay không và chọn thuật toán nào. Oracle là giá trị speedup của bộ chọn lý tưởng, luôn chọn đúng thuật toán nhanh nhất cho từng truy vấn và không phải trả chi phí quyết định.

Bảng 3.2. Holdout 2.000 truy vấn mỗi đồ thị, cấu hình MLP + cổng 10 km, trừ 51 µs mỗi lần gọi mô hình.

Đồ thị	Baseline	Net speedup	CI 95%	Tổng giảm	Median	p95	Oracle
Đà Nẵng (24k)	Bidir	0,991	[0,984; 0,999]	−0,9%	+0,5%	−2,9%	1,104
Hà Nội (51k)	Bidir	1,005	[0,996; 1,014]	+0,5%	+3,0%	−2,2%	1,104
Hà Nội mở rộng (116k)	A*	1,089	[1,063; 1,115]	+8,2%	−0,4%	+12,3%	1,211
Bắc Bộ (297k)	A*	1,066	[1,046; 1,087]	+6,2%	−0,1%	+9,2%	1,122

Quy ước dấu trong bảng là dương nếu nhanh hơn (thời gian giảm) và âm nếu chậm hơn. Median là trung vị của thời gian truy vấn và p95 là phân vị 95 của thời gian truy vấn. Vì vậy median −0,4% nghĩa là chậm hơn 0,4%, còn p95 +12,3% nghĩa là nhanh hơn 12,3%.

Headroom là khoảng cách giữa baseline và oracle, tức mức tiết kiệm tối đa mà việc chọn thuật toán có thể mang lại. Tỉ lệ headroom khai thác được ở bốn đồ thị lần lượt là âm, 5%, 42% và 54%. Coverage, tức tỉ lệ truy vấn thực sự gọi mô hình, là 30% ở ba đồ thị đầu và 49% ở Bắc Bộ.

Bảng 3.3. Cùng cấu hình, tách theo tầng khoảng cách. Tầng gần và trung bình không gọi mô hình nên bằng đúng baseline; toàn bộ lợi ích nằm ở tầng xa.

Đồ thị	Tầng xa: net	Tầng xa: thời gian giảm	Tầng xa: median
Đà Nẵng	0,987	−1,3%	−2,2%
Hà Nội	1,007	+0,7%	−0,7%
Hà Nội mở rộng	1,110	+9,9%	−0,7%
Bắc Bộ	1,073	+6,8%	−0,7%

Ba con số khác nhau cùng được gọi là mức khai thác headroom, và cần phân biệt. Trong báo cáo, tuyên bố chính chỉ dùng một định nghĩa là khoảng cách tới oracle đã lấp, bằng 
(
net
−
1
)
/
(
oracle
−
1
)
(net−1)/(oracle−1), tức 42% ở 116k và 54% ở 297k. Hệ số 
𝜑
φ trong Bảng 3.4 là tỉ lệ trước khi trừ chi phí (50,6% và 59,9%), cao hơn vì chưa trừ 51 µs. Sau khi trừ chi phí, phần headroom khai thác được là 46,8% và 57,1%. Ba số này khác nhau do khác mẫu số và khác việc đã trừ chi phí hay chưa, nên không được dùng lẫn với nhau.

Để đối chiếu, cùng pipeline được đánh giá chéo (cross-validation) trên tập huấn luyện 3.000 truy vấn và cho net speedup 0,975, 1,003, 1,099 và 1,056 ở bốn đồ thị. Chênh lệch so với holdout lần lượt là +0,016, +0,002, −0,010 và +0,010. Mọi chênh lệch đều dưới ngưỡng 0,02 đặt trước, nên không có dấu hiệu mô hình được chọn trên chính dữ liệu dùng để đánh giá.

3.5. Quy mô, headroom và vì sao không đơn điệu
Hình 3.3. Net speedup và headroom theo bốn quy mô; cột phải là cái giá của việc quyết định ở median

Net speedup không tăng đơn điệu theo số đỉnh mà đi theo chuỗi 0,991, 1,005, 1,089 và 1,066. Nguyên nhân nằm ở headroom chứ không nằm ở số đỉnh. Ở 116k, oracle đạt 1,211: A* thắng 55% truy vấn nhưng thua rất đậm ở một số truy vấn, nên còn nhiều chỗ để chọn thuật toán tốt hơn. Ở 297k, oracle chỉ còn 1,122; một cách giải thích là mạng liên tỉnh có nhiều đường dài và ít lựa chọn thay thế nên A* đã gần tối ưu. Bộ chọn vẫn khai thác 54% headroom ở 297k, nhưng headroom nhỏ hơn nên lợi ích tuyệt đối thấp hơn.

Để định lượng, gọi 
ℎ
=
1
−
oracle
/
baseline
h=1−oracle/baseline là headroom tính theo thời gian, 
𝜑
φ là tỉ lệ headroom mà chính sách lấy được, và 
𝜌
=
𝑐
⋅
coverage
/
𝑇
ˉ
base
ρ=c⋅coverage/
T
ˉ
base
	​

 là chi phí quyết định tính theo tỉ lệ so với thời gian trung bình của baseline, với 
𝑐
c là chi phí của một lần gọi mô hình. Khi đó net speedup được xác định bởi công thức sau.

net
=
1
1
−
𝜑
ℎ
+
𝜌
,
net
>
1
  
⟺
  
𝜑
ℎ
>
𝜌
.
net=
1−φh+ρ
1
	​

,net>1⟺φh>ρ.

Chính sách chỉ có lãi khi tích 
𝜑
ℎ
φh lớn hơn 
𝜌
ρ, tức khi phần thời gian tiết kiệm được vượt chi phí quyết định.

Bảng 3.4. Phân rã trên tập holdout (
𝑐
=
51
c=51 µs). 
𝜑
φ là tỉ lệ headroom trước khi trừ chi phí; phần headroom khai thác được sau khi trừ chi phí bằng 
𝜑
−
𝜌
/
ℎ
φ−ρ/h.

Đồ thị	
ℎ
h	Phần 
ℎ
h nằm trong vùng cổng	Khai thác trong vùng cổng	
𝜑
φ	
𝜌
ρ	net
Đà Nẵng (24k)	9,44%	58,4%	17,1%	0,10	1,80%	0,991
Hà Nội (51k)	9,46%	66,6%	27,5%	0,18	1,24%	1,005
Hà Nội mở rộng (116k)	17,43%	80,3%	63,0%	0,51	0,67%	1,089
Bắc Bộ (297k)	10,86%	95,0%	63,1%	0,60	0,31%	1,066

Việc tách hai cột giữa cho thấy cổng không phải nút thắt ở các đồ thị nhỏ. Ở 24k và 51k, 58–67% headroom vẫn nằm trong vùng cổng, nhưng trong vùng đó mô hình chỉ lấy được 17–27%. Vì vậy nguyên nhân chính ở hai đồ thị này là chất lượng mô hình chứ không phải cổng. Ở 116k và 297k, mô hình lấy được 63% headroom trong vùng cổng và phần lớn headroom, 80–95%, nằm trong vùng đó, nên kết quả tốt hơn.

Từ phân rã trên suy ra một ngưỡng cho từng đồ thị: bộ chọn chỉ đáng cài khi thời gian truy vấn trung bình của baseline thoả 
𝑇
ˉ
base
>
𝑐
⋅
coverage
𝜑
ℎ
T
ˉ
base
	​

>
φh
c⋅coverage
	​

. Đây là cách phát biểu lại điều kiện 
𝜑
ℎ
>
𝜌
φh>ρ theo mili giây. Ngưỡng này không phải quy tắc chung cho đồ thị chưa biết, vì 
𝜑
φ và 
ℎ
h chỉ xác định được sau khi đo.

Với 
𝑐
=
51
c=51 µs và 
𝜑
≈
0,1
φ≈0,1–
0,6
0,6 đo được, ngưỡng của Đà Nẵng là 1,62 ms trong khi thời gian thực tế là 0,85 ms, nên bộ chọn lỗ. Ngưỡng của Hà Nội là 0,90 ms so với thực tế 1,23 ms, nên lãi nhẹ. Ở 116k, ngưỡng là 0,17 ms so với thực tế 2,28 ms, nên lãi rõ. Ở 297k, ngưỡng là 0,38 ms (coverage 49%) so với thực tế 8,08 ms, nên cũng có lãi.

Với ALT, 
ℎ
=
0,41
%
h=0,41% nên ngưỡng là 12,4 ms nếu gọi mô hình cho mọi truy vấn, gấp 24 lần thời gian ALT thực tế 0,52 ms, và là 3,7 ms nếu dùng cổng 10 km, vẫn gấp 7 lần. Các ngưỡng này tính với giả định mô hình khai thác trọn vẹn headroom (
𝜑
=
1
φ=1), vì vậy ALT không thể hoà vốn ở cả hai chế độ.

Hệ số 
𝜑
φ tăng theo quy mô (0,10, 0,18, 0,51 rồi 0,60), còn 
𝜌
ρ giảm vì chi phí 51 µs được chia cho thời gian truy vấn ngày càng lớn. Một lý giải phù hợp với xu hướng của 
𝜑
φ là mô hình dự đoán tốt hơn khi truy vấn đắt và tín hiệu landmark rõ hơn. Ở 24k, 
𝜑
ℎ
=
0,94
%
φh=0,94% nhỏ hơn 
𝜌
=
1,80
%
ρ=1,80% nên bộ chọn lỗ; ở 116k, 
𝜑
ℎ
=
8,9
%
φh=8,9% lớn hơn nhiều lần 
𝜌
=
0,67
%
ρ=0,67% nên bộ chọn lãi. Phân rã này mang tính giải thích, không phải định luật, vì 
𝜑
φ chỉ đo được sau khi huấn luyện chứ chưa dự đoán được trước đó.

Nói cách khác, giá trị của việc chọn phụ thuộc đồng thời vào headroom và độ đắt của truy vấn, chứ không phải riêng số đỉnh 
∣
𝑉
∣
∣V∣. Ở hai đồ thị nhỏ, một truy vấn chỉ tốn khoảng 1 ms và chi phí quyết định chiếm 1,80% và 1,24% thời gian, cùng bậc với phần thời gian tiết kiệm được, nên net speedup chỉ quanh mức 1,0. Ở hai đồ thị lớn, truy vấn đắt hơn nhiều lần nên chi phí quyết định chỉ còn 0,67% và 0,31%.

Cần lưu ý rằng bốn đồ thị không chỉ khác nhau về số đỉnh mà còn khác về vùng địa lý và độ dài truy vấn. Ba đồ thị Hà Nội lồng nhau nên chuỗi 51k, 116k, 297k phần nào tách được ảnh hưởng của quy mô. Đà Nẵng là một thành phố khác nên chỉ được dùng làm bản lặp, không nối vào cùng một đường xu hướng.

3.6. Cái giá của việc quyết định và cổng 10 km

Bảng 3.5. Cùng mô hình, cùng dữ liệu, khác nhau ở chỗ có gọi mô hình cho mọi truy vấn hay không.

Đồ thị	Chế độ	Coverage	Net speedup	Median	p95
Hà Nội mở rộng	Không cổng	94%	1,107	−9,5%	+16,4%
Hà Nội mở rộng	Có cổng 10 km	30%	1,089	−0,4%	+12,3%
Bắc Bộ	Không cổng	98%	1,057	−2,7%	+9,5%
Bắc Bộ	Có cổng 10 km	49%	1,066	−0,1%	+9,2%

Ở 116k, bản không cổng làm median xấu đi 9,5%, đúng bằng 51 µs trên một truy vấn median 0,54 ms. Cổng 10 km đưa median về gần như trung tính (−0,4%) và chỉ làm net speedup giảm 1,8 điểm phần trăm, đồng thời vẫn giữ +12,3% ở p95. Đây là đánh đổi phù hợp với một dịch vụ định tuyến, vì cổng không làm chậm truy vấn điển hình và chỉ trả chi phí quyết định ở những truy vấn có khả năng thu hồi chi phí đó.

3.7. Chuyển giao giữa các thành phố

Bảng 3.6. Huấn luyện trên một đồ thị, chấm trên đồ thị khác, cùng giao thức net và 51 µs.

Hướng	Accuracy	Net speedup	CI 95%	Tổng thời gian giảm
Đà Nẵng → Hà Nội	0,565	0,962	[0,956; 0,968]	−3,9%
Hà Nội → Đà Nẵng	0,470	0,820	[0,806; 0,834]	−22,0%
Đà Nẵng → Hà Nội mở rộng	0,316	0,937	[0,912; 0,960]	−6,7%
Hà Nội mở rộng → Hà Nội	0,428	0,883	[0,868; 0,898]	−13,3%

Mô hình không chuyển giao được giữa các đồ thị: huấn luyện trên một đồ thị rồi chấm trên đồ thị khác cho net speedup dưới 1,0 ở cả bốn hướng. Hướng kém nhất, Hà Nội → Đà Nẵng, làm tổng thời gian tăng 22,0%. Một cách giải thích là phân bố nhãn và độ trễ tương đối giữa các thuật toán khác nhau theo thành phố: A* nhanh nhất ở 55% truy vấn trên Hà Nội mở rộng nhưng chỉ ở 35% truy vấn trên Đà Nẵng, nơi Bidirectional dẫn đầu với 50% (Bảng 3.1). Do đó mô hình học theo thiên vị của thành phố nguồn có thể chọn sai ở thành phố đích.

Vì vậy kết quả chuyển giao không được đưa vào kết quả chính. Bộ chọn cần được huấn luyện lại cho từng đồ thị: thứ có thể áp dụng lại là quy trình, không phải trọng số mô hình. Chi phí trọn gói cho một đồ thị mới gồm ba phần: tính 16 landmark hai chiều (32 lần Dijkstra, vài giây), chạy benchmark sinh nhãn cho 3.000 truy vấn × 11 lần × 3 thuật toán (khoảng 10 phút ở 116k và 25 phút ở 297k trên máy thực nghiệm), và huấn luyện MLP (vài giây). Tổng cộng khoảng 15–30 phút cho một đồ thị mới. Đây là chi phí ngoại tuyến, phát sinh một lần cho mỗi đồ thị và không nằm trên đường phục vụ truy vấn.

3.8. Ablation đặc trưng

Bảng 3.7. Bỏ bớt nhóm đặc trưng, 5-fold CV trên 116k (metric speedup trung bình so với baseline).

Nhóm đặc trưng	Số chiều	Accuracy	Speedup
Hình học	6	0,815	1,005
Cấu trúc cục bộ	10	0,820	1,008
Landmark	6	0,874	1,033
Hình học + cấu trúc	16	0,830	1,012
Hình học + landmark	12	0,896	1,040
Tất cả	22	0,894	1,041

Nhóm đặc trưng landmark đóng góp nhiều nhất: chỉ 6 chiều landmark đã cho speedup 1,033, trong khi 16 chiều hình học và cấu trúc cộng lại chỉ đạt 1,012. Kết quả này hợp lý về mặt cơ chế. Cận dưới landmark là giá trị chặn dưới của khoảng cách thật giữa hai điểm, suy ra từ khoảng cách tới các landmark. Tỉ lệ giữa cận dưới đó và khoảng cách đường chim bay phản ánh mức độ quanh co của đường đi, vốn quyết định chất lượng heuristic của A* và do đó quyết định A* có lợi hay không.

Hình 3.4. Mức quan trọng đặc trưng (random forest, Hà Nội mở rộng)
3.9. Phụ lục: ALT và bài học về độ đa dạng portfolio

Để trả lời câu hỏi vì sao không dùng một thuật toán mạnh hơn, đề tài bổ sung ALT, tức A* dùng heuristic landmark hai chiều như mô tả ở Mục 2.5. ALT được kiểm chứng tính đúng đắn với 0 sai lệch trên 1.000 truy vấn và được đo trên đồ thị 116k.

Bảng 3.8. Tổng thời gian 3.000 truy vấn ở 116k khi thêm ALT.

Thuật toán	Tổng thời gian	Ghi chú
Dijkstra	12.148 ms	
A*	8.011 ms	baseline của portfolio 3 thuật toán
Bidirectional	8.554 ms	
ALT	1.566 ms	nhanh 5,1× so với A*, thắng 97,6% truy vấn
Hình 3.5. Thêm ALT làm headroom của bài toán chọn sụp từ 19,3% xuống 0,4%

Khi portfolio có thêm ALT, oracle của bốn thuật toán đạt tổng 1.560 ms, nên tỉ số oracle / luôn-ALT (1.566 ms) là 1,004 và headroom giảm từ 19,3% xuống 0,4%. Oracle chọn giá trị nhỏ nhất trên các lần đo vốn có nhiễu nên hơi lạc quan; headroom thật thấp hơn 0,4%.

Hệ quả là trên portfolio có ALT, bộ chọn không thể có lãi, thay vì chỉ có headroom nhỏ hơn. Ngay cả một oracle hoàn hảo trên bốn thuật toán, nếu phải trả 51 µs cho mỗi lần gọi, cũng chỉ đạt 
1.566
/
(
1.560
+
0,051
×
3.000
)
=
0,914
1.566/(1.560+0,051×3.000)=0,914 khi gọi mô hình cho mọi truy vấn và 
0,973
0,973 khi dùng cổng 10 km, tức đều thấp hơn 1. Vì vậy không mô hình nào, kể cả mô hình hoàn hảo, có thể mang lại lãi trong trường hợp này.

Bài học rút ra là giá trị của algorithm selection (chọn thuật toán theo từng bài toán) bị chặn bởi headroom của portfolio. Khi một thuật toán thống trị, headroom không bằng không mà giảm xuống 0,41%, nhỏ hơn chi phí quyết định, nên lợi ích ròng âm, phù hợp với các ngưỡng 12,4 ms và 3,7 ms đã nêu ở Mục 3.5. Một portfolio có nhiều thuật toán khác nhau nhưng chứa ALT vẫn gần như không còn headroom. Ngược lại, ba thuật toán cơ bản yếu hơn ALT nhưng có sức mạnh tương đối ngang nhau (tỉ lệ thắng từ 2% đến 55%, Bảng 3.1), nên việc chọn đúng giữa chúng có ý nghĩa.

Kết quả này nhất quán với phân tích ablation (loại bớt từng nhóm đặc trưng) ở Mục 3.8: nhóm đặc trưng landmark mạnh nhất (speedup 1,033 khi chỉ dùng 6 chiều) chính là thông tin mà ALT khai thác trực tiếp. Bộ chọn học được giá trị của landmark, còn ALT biến giá trị đó thành một thuật toán nhanh hơn việc chọn giữa ba thuật toán yếu hơn.

Một câu hỏi tự nhiên là vì sao không bỏ học máy để dùng thẳng ALT. ALT chỉ đảm bảo đáp án đúng khi cận dưới tính từ landmark là hợp lệ (không vượt khoảng cách thật) trên đúng bộ trọng số đang dùng. Khi trọng số thay đổi, bảng landmark cần được tính lại cho bộ trọng số mới; nếu trọng số chỉ tăng, chẳng hạn do kẹt xe, bảng tính cho trạng thái thông thoáng (free-flow) vẫn cho cận dưới hợp lệ nhưng kém chặt hơn. Đặc trưng landmark trong bộ chọn không chịu ràng buộc hợp lệ này, vì chúng chỉ là tín hiệu xấp xỉ đưa vào mô hình học. Thí nghiệm trọng số thời gian ở Phụ lục C, thực hiện với ba thuật toán cơ bản, cho thấy khi hàm trọng số đổi, headroom có thể giảm xuống dưới chi phí quyết định và khi đó bộ chọn không còn giá trị. Vì vậy cả ALT lẫn bộ chọn đều phải đo lại headroom cho từng chế độ trọng số.

Về mặt thực tiễn, nếu mục tiêu là tốc độ tuyệt đối trên trọng số tĩnh thì nên cài đặt ALT; nếu mục tiêu là nghiên cứu khi nào việc chọn có lợi thì portfolio cần được thiết kế sao cho không có thuật toán nào áp đảo.

3.10. Chi phí suy luận

Chi phí quyết định được đo trực tiếp trên ONNX Runtime (thư viện chạy mô hình đã xuất sang định dạng ONNX), với một dòng dữ liệu mỗi lần gọi, trên CPU đơn luồng; giá trị báo cáo là trung vị của 7 vòng × 300 lần.

Bảng 3.9. Độ trễ suy luận một dòng (µs).

Mô hình	ONNX một dòng	Batch 256 dòng / dòng
Logistic Regression	29,1	0,9
Random Forest 50 cây	28,2	1,6
Random Forest 100 cây	31,9	2,5
Random Forest 400 cây	43,7	6,3
MLP 64–32 (triển khai)	48,1	1,8

Độ trễ gần như không phụ thuộc kích thước mô hình: Random Forest 50 cây và 400 cây chỉ chênh nhau 15 µs, vì chi phí gọi ONNX Runtime (khoảng 27–30 µs) chiếm phần lớn. Do đó giảm số cây, một khuyến nghị đưa ra ở giai đoạn phản biện ban đầu, không cải thiện đáng kể net speedup; điều này đã được kiểm chứng bằng các phép đo ở trên.

Khi chạy theo lô 256 dòng, chi phí giảm xuống còn 1–6 µs mỗi dòng. Mức này nhỏ hơn rất nhiều so với thời gian tìm đường cỡ mili giây ở các đồ thị đã đo.

3.11. Kiểm thử hệ thống và demo

Hệ thống demo chạy thật cả ba thuật toán trên bản đồ offline, gọi đúng tệp thực thi (binary) của benchmark và áp dụng đúng cấu hình đã đóng băng gồm MLP xuất sang ONNX, cổng 10 km và chi phí quyết định 51 µs.

Hình 3.6. Truy vấn dưới cổng: không gọi mô hình, dùng thuật toán cố định tốt nhất
Hình 3.7. Truy vấn trên cổng: MLP chọn A* với độ tin cậy 77%

Hai ảnh minh hoạ đúng hai nhánh của chính sách. Ở truy vấn 8,30 km, dưới cổng, hệ thống không gọi mô hình, chạy Bidirectional và ghi nhận chi phí quyết định khoảng 3 µs. Ở truy vấn 18,58 km, hệ thống gọi MLP, mô hình chọn A* với độ tin cậy 77% và A* nhanh nhất thật (1,16 ms so với 10,6 ms của Dijkstra).

