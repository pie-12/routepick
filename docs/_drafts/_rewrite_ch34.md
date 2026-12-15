Viết lại văn phong cho phần dưới đây của đồ án. Giữ NGUYÊN: mọi con số, trích dẫn [n], tiêu đề mục, thứ tự mục, toàn bộ bảng markdown và dòng hình ảnh (chép y nguyên từng dòng bảng/hình). Chỉ viết lại các đoạn văn xuôi.

Luật: văn học thuật tiếng Việt, khách quan, không "em/chúng em/mình/tôi"; đoạn 3–6 câu; giải thích thuật ngữ ngay trong câu khi xuất hiện lần đầu; không in đậm; không sáo ngữ; không thêm dữ kiện hay khẳng định mới; mỗi khẳng định kỹ thuật phải có căn cứ ngay trong câu.

Trả về đúng phần markdown đã viết lại, không giải thích gì thêm.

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


Kết quả cho phép phát biểu một quy tắc định lượng:

1. Truy vấn rẻ (dưới ~1 ms): chi phí quyết định lớn hơn phần lợi tiềm năng. Chọn thuật toán không có lãi; nên dùng luật cố định. Đây là trường hợp của Đà Nẵng và Hà Nội.
2. Truy vấn đắt vừa (2–10 ms): headroom lớn, chi phí quyết định nhỏ tương đối. Chọn thuật toán có lãi rõ. Đây là trường hợp của Hà Nội mở rộng: +8,2% tổng thời gian, +12,3% p95.
3. Truy vấn rất đắt nhưng ít lựa chọn (>10 ms): chi phí quyết định không đáng kể, nhưng headroom co lại vì một thuật toán đã gần tối ưu. Vẫn có lãi nhưng ít hơn: Bắc Bộ +6,2%.

Quy tắc này giải thích vì sao đường cong không đơn điệu, và cho người thiết kế hệ thống một tiêu chí đo được trước khi quyết định có cài bộ chọn hay không: đo headroom $h$ và chi phí quyết định tương đối $\rho$ trước; chỉ cài bộ chọn nếu $\varphi h > \rho$, với $\varphi \approx 0{,}5$ là mức khai thác thực nghiệm trên dữ liệu này. Ở 297k, $\varphi h = 6{,}5\%$ vẫn lớn hơn $\rho = 0{,}31\%$ nên vẫn có lãi.

### 4.2. Vì sao lợi ích khiêm tốn ở quy mô nhỏ


Ba nguyên nhân cộng lại:

- Thời gian tìm đường nhỏ. Ở 24k đỉnh, median chỉ 0,67 ms; 51 µs là 7,6%.
- Headroom nhỏ. Oracle chỉ 1,104 vì ba thuật toán tương đối ngang nhau trên mạng đô thị nhỏ.
- Nhiễu đo cùng bậc với tín hiệu. Chênh lệch giữa các thuật toán ở nhiều truy vấn dưới 0,1 ms, trong khi nhãn có thể đổi khi chia đôi số lần đo (7–8%).

Ở quy mô lớn, cả ba nguyên nhân đảo chiều: truy vấn đắt hơn, headroom lớn hơn, và nhiễu tương đối nhỏ hơn.

### 4.3. Bài học từ ALT: portfolio quyết định giá trị của bộ chọn


Kết quả ALT (Mục 3.9) là bài học quan trọng nhất về mặt phương pháp. Một bộ chọn chỉ có ý nghĩa khi các lựa chọn so kè được với nhau. Nếu portfolio có một thuật toán áp đảo, headroom về 0 và ngay cả oracle cũng không trả nổi chi phí quyết định — ở đây là 0,972 sau khi trừ 51 µs. Điều này đúng cả với portfolio thương mại: khi một engine đã dùng CH/MLD, việc chọn giữa các biến thể gần như không còn đất.

### 4.4. Hạn chế


1. Không chuyển giao giữa các thành phố. Mô hình phải huấn luyện lại theo đồ thị; net speedup khi chuyển giao dưới 1,0 ở mọi hướng.
2. Portfolio chỉ gồm ba thuật toán cơ bản. ALT nhanh hơn 5,1× nhưng làm headroom sụp còn 0,4%, nên không thể vừa có ALT vừa có bài toán chọn. Các thuật toán công nghiệp (CH, MLD, CRP) không nằm trong phạm vi.
3. Chỉ đo trên một máy, đơn luồng. Số tuyệt đối sẽ khác trên CPU khác; kết luận định tính (chi phí quyết định là hằng số, lợi ích phụ thuộc headroom) giữ nguyên.
4. Trọng số chính là chiều dài. Thí nghiệm trọng số thời gian ở Phụ lục C cho thấy khi đổi sang giờ cao điểm thì A* gần như biến mất, headroom sụp còn 1,7–3,4% và bộ chọn không còn lãi; nhưng bảng tốc độ ở đó là giả định, chưa phải dữ liệu giao thông thật.
5. Cơ cấu truy vấn do nhóm thiết kế (30/40/30). Tỉ lệ này ảnh hưởng trực tiếp đến net speedup tổng; báo cáo có tách theo tầng để người đọc tự cân lại.
6. Chưa có baseline thương mại. So sánh với OSRM/GraphHopper theo cùng bộ truy vấn là việc nên làm nhưng vượt phạm vi một đồ án 2 tín chỉ.

### 4.5. Hướng phát triển


- Trọng số theo thời gian với dữ liệu tốc độ thật (giờ cao điểm, loại đường) thay cho bảng giả định ở Phụ lục C.
- Bộ chọn theo chi phí dự đoán thay vì cổng khoảng cách: dự đoán thời gian của thuật toán cố định rồi chỉ gọi mô hình khi vượt ngưỡng ms.
- Portfolio có ALT nhưng giới hạn: ví dụ chỉ bật ALT cho truy vấn rất dài, giữ A*/Bidirectional cho phần còn lại — bài toán chọn trở lại có nghĩa.
- Batch serving cho bài toán $k$ nguồn × $m$ đích (điểm hẹn nhóm), nơi chi phí quyết định trên mỗi truy vấn giảm xuống 1–2 µs.

---

## KẾT LUẬN

Đề tài đặt câu hỏi: liệu một mô hình học máy nhẹ có thể chọn thuật toán tìm đường nhanh nhất cho từng truy vấn, và lợi ích đó có bền không. Câu trả lời, dựa trên 20.000 truy vấn và bốn đồ thị từ 24.576 đến 297.114 đỉnh, là có, nhưng có điều kiện.

Kết quả chính.

1. Bộ benchmark tái lập cho ba thuật toán trên bốn đồ thị OSM Việt Nam, 3.000 truy vấn huấn luyện và 2.000 truy vấn holdout mỗi đồ thị, 11 lần đo, 0 sai lệch khoảng cách trên 20.000 truy vấn.
2. Mô hình chọn thuật toán (MLP 64–32, 38 đặc trưng) đạt net speedup 1,089× ở 116k và 1,066× ở 297k trên tập holdout độc lập, tương ứng giảm 8,2% và 6,2% tổng thời gian, cải thiện p95 12,3% và 9,2%, khai thác 42% và 54% headroom oracle. Lợi ích này gắn với cơ cấu truy vấn do nhóm thiết kế (30/40/30) và tập trung ở tầng xa: riêng tầng > 10 km đạt 1,110× ở 116k.
3. Ở quy mô nhỏ, bộ chọn không có lãi: lỗ nhỏ 0,9% ở 24k (CI 95% [0,984; 0,999] không chứa 1,0, nên đây là lỗ thật chứ không phải hoà) và hoà ở 51k ([0,996; 1,014]). Báo cáo nói thẳng điều đó.
4. Cổng quyết định 10 km là cơ chế then chốt: nó giữ median gần như không đổi (−0,4% thay vì −9,5%) trong khi vẫn giữ phần lớn lợi ích ở đuôi.
5. Chuyển giao thất bại (0,82–0,96×), nên mô hình phải huấn luyện theo từng đồ thị; đóng góp có thể chuyển giao là quy trình, không phải trọng số.
6. ALT nhanh hơn 5,1× nhưng làm headroom sụp từ 19,3% xuống 0,4%; ngay cả oracle bốn thuật toán, trả 51 µs mỗi lần gọi, cũng chỉ đạt 0,914 (không cổng) hoặc 0,973 (có cổng). Giá trị của algorithm selection bị chặn bởi headroom: khi có một thuật toán thống trị, headroom sụp về 0,41% và lợi ích ròng chắc chắn âm.

**Bảng 4.1.** Đối chiếu mục tiêu ở phần Mở đầu với kết quả thực tế.

| Mục tiêu | Kết quả | Mức đạt |
|---|---|---|
| Bộ benchmark tái lập cho ba thuật toán trên bốn đồ thị | 20.000 truy vấn, 11 lần đo mỗi truy vấn, 0 sai lệch khoảng cách | Đạt |
| Mô hình chọn thuật toán theo từng truy vấn | MLP, holdout 1,089× ở 116k và 1,066× ở 297k; 0,991× và 1,005× ở hai đồ thị nhỏ | Đạt một phần: chỉ có lãi ở hai đồ thị lớn |
| Đánh giá chuyển giao giữa các thành phố | 0,962 / 0,820 / 0,937 / 0,883 ở bốn hướng | Không đạt, và đây là kết quả được báo cáo |
| Cơ chế hạn chế rủi ro khi mô hình sai | Cổng 10 km giữ median −0,4% thay vì −9,5% | Đạt |
| Demo, báo cáo và slide | API + web chạy offline, báo cáo 38 trang, 15 slide | Đạt |

Bài học phương pháp. Ba lỗi đã được sửa trong quá trình làm và đều đáng ghi lại: (i) trung bình tỉ số không phải thước đo chi phí hệ thống; (ii) cận dưới landmark một chiều sai trên đồ thị có hướng; (iii) chọn baseline theo "thắng nhiều truy vấn" khác với chọn theo tổng thời gian, và hai lựa chọn này dẫn tới kết luận khác nhau. Mỗi lỗi đều được phát hiện bằng kiểm chứng độc lập chứ không bằng cảm nhận.

Giá trị thực tiễn. Với một hệ thống định tuyến, kết quả cho một quy tắc ra quyết định: đo thời gian truy vấn trung bình và headroom trước; nếu truy vấn dưới ~1 ms, đừng cài bộ chọn học máy; nếu trên ~2 ms và headroom lớn, bộ chọn có lãi và nên dùng cổng theo chi phí để bảo vệ median. Quy tắc này không phụ thuộc vào thành phố cụ thể.

---

## KẾT LUẬN

Đề tài đặt câu hỏi: liệu một mô hình học máy nhẹ có thể chọn thuật toán tìm đường nhanh nhất cho từng truy vấn, và lợi ích đó có bền không. Câu trả lời, dựa trên 20.000 truy vấn và bốn đồ thị từ 24.576 đến 297.114 đỉnh, là có, nhưng có điều kiện.

Kết quả chính.

1. Bộ benchmark tái lập cho ba thuật toán trên bốn đồ thị OSM Việt Nam, 3.000 truy vấn huấn luyện và 2.000 truy vấn holdout mỗi đồ thị, 11 lần đo, 0 sai lệch khoảng cách trên 20.000 truy vấn.
2. Mô hình chọn thuật toán (MLP 64–32, 38 đặc trưng) đạt net speedup 1,089× ở 116k và 1,066× ở 297k trên tập holdout độc lập, tương ứng giảm 8,2% và 6,2% tổng thời gian, cải thiện p95 12,3% và 9,2%, khai thác 42% và 54% headroom oracle. Lợi ích này gắn với cơ cấu truy vấn do nhóm thiết kế (30/40/30) và tập trung ở tầng xa: riêng tầng > 10 km đạt 1,110× ở 116k.
3. Ở quy mô nhỏ, bộ chọn không có lãi: lỗ nhỏ 0,9% ở 24k (CI 95% [0,984; 0,999] không chứa 1,0, nên đây là lỗ thật chứ không phải hoà) và hoà ở 51k ([0,996; 1,014]). Báo cáo nói thẳng điều đó.
4. Cổng quyết định 10 km là cơ chế then chốt: nó giữ median gần như không đổi (−0,4% thay vì −9,5%) trong khi vẫn giữ phần lớn lợi ích ở đuôi.
5. Chuyển giao thất bại (0,82–0,96×), nên mô hình phải huấn luyện theo từng đồ thị; đóng góp có thể chuyển giao là quy trình, không phải trọng số.
6. ALT nhanh hơn 5,1× nhưng làm headroom sụp từ 19,3% xuống 0,4%; ngay cả oracle bốn thuật toán, trả 51 µs mỗi lần gọi, cũng chỉ đạt 0,914 (không cổng) hoặc 0,973 (có cổng). Giá trị của algorithm selection bị chặn bởi headroom: khi có một thuật toán thống trị, headroom sụp về 0,41% và lợi ích ròng chắc chắn âm.

**Bảng 4.1.** Đối chiếu mục tiêu ở phần Mở đầu với kết quả thực tế.

| Mục tiêu | Kết quả | Mức đạt |
|---|---|---|
| Bộ benchmark tái lập cho ba thuật toán trên bốn đồ thị | 20.000 truy vấn, 11 lần đo mỗi truy vấn, 0 sai lệch khoảng cách | Đạt |
| Mô hình chọn thuật toán theo từng truy vấn | MLP, holdout 1,089× ở 116k và 1,066× ở 297k; 0,991× và 1,005× ở hai đồ thị nhỏ | Đạt một phần: chỉ có lãi ở hai đồ thị lớn |
| Đánh giá chuyển giao giữa các thành phố | 0,962 / 0,820 / 0,937 / 0,883 ở bốn hướng | Không đạt, và đây là kết quả được báo cáo |
| Cơ chế hạn chế rủi ro khi mô hình sai | Cổng 10 km giữ median −0,4% thay vì −9,5% | Đạt |
| Demo, báo cáo và slide | API + web chạy offline, báo cáo 38 trang, 15 slide | Đạt |

Bài học phương pháp. Ba lỗi đã được sửa trong quá trình làm và đều đáng ghi lại: (i) trung bình tỉ số không phải thước đo chi phí hệ thống; (ii) cận dưới landmark một chiều sai trên đồ thị có hướng; (iii) chọn baseline theo "thắng nhiều truy vấn" khác với chọn theo tổng thời gian, và hai lựa chọn này dẫn tới kết luận khác nhau. Mỗi lỗi đều được phát hiện bằng kiểm chứng độc lập chứ không bằng cảm nhận.

Giá trị thực tiễn. Với một hệ thống định tuyến, kết quả cho một quy tắc ra quyết định: đo thời gian truy vấn trung bình và headroom trước; nếu truy vấn dưới ~1 ms, đừng cài bộ chọn học máy; nếu trên ~2 ms và headroom lớn, bộ chọn có lãi và nên dùng cổng theo chi phí để bảo vệ median. Quy tắc này không phụ thuộc vào thành phố cụ thể.

---

