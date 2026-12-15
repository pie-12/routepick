## CHƯƠNG 4. THẢO LUẬN

### 4.1. Ba chế độ của bài toán chọn thuật toán

Kết quả cho phép phát biểu một quy tắc định lượng:

Truy vấn rẻ (dưới ~1 ms): chi phí quyết định lớn hơn phần lợi tiềm năng. Chọn thuật toán không có lãi; nên dùng luật cố định. Đây là trường hợp của Đà Nẵng và Hà Nội.
Truy vấn đắt vừa (2–10 ms): headroom lớn, chi phí quyết định nhỏ tương đối. Chọn thuật toán có lãi rõ. Đây là trường hợp của Hà Nội mở rộng: +8,2% tổng thời gian, +12,3% p95.
Truy vấn rất đắt nhưng ít lựa chọn (>10 ms): chi phí quyết định không đáng kể, nhưng headroom co lại vì một thuật toán đã gần tối ưu. Vẫn có lãi nhưng ít hơn: Bắc Bộ +6,2%.

Quy tắc này giải thích vì sao đường cong không đơn điệu, và cho người thiết kế hệ thống một tiêu chí đo được trước khi quyết định có cài bộ chọn hay không: đo headroom $h$ và chi phí quyết định tương đối $\rho$ trước; chỉ cài bộ chọn nếu $\varphi h > \rho$, với $\varphi \approx 0{,}5$ là mức khai thác thực nghiệm trên dữ liệu này. Ở 297k, $\varphi h = 6{,}5\%$ vẫn lớn hơn $\rho = 0{,}31\%$ nên vẫn có lãi.

### 4.2. Vì sao lợi ích khiêm tốn ở quy mô nhỏ

Ba nguyên nhân cộng lại:

Thời gian tìm đường nhỏ. Ở 24k đỉnh, median chỉ 0,67 ms; 51 µs là 7,6%.
Headroom nhỏ. Oracle chỉ 1,104 vì ba thuật toán tương đối ngang nhau trên mạng đô thị nhỏ.
Nhiễu đo cùng bậc với tín hiệu. Chênh lệch giữa các thuật toán ở nhiều truy vấn dưới 0,1 ms, trong khi nhãn có thể đổi khi chia đôi số lần đo (7–8%).

Ở quy mô lớn, cả ba nguyên nhân đảo chiều: truy vấn đắt hơn, headroom lớn hơn, và nhiễu tương đối nhỏ hơn.

### 4.3. Bài học từ ALT: portfolio quyết định giá trị của bộ chọn

Kết quả ALT (Mục 3.9) là bài học quan trọng nhất về mặt phương pháp. Một bộ chọn chỉ có ý nghĩa khi các lựa chọn so kè được với nhau. Nếu portfolio có một thuật toán áp đảo, headroom về 0 và ngay cả oracle cũng không trả nổi chi phí quyết định — ở đây là 0,972 sau khi trừ 51 µs. Điều này đúng cả với portfolio thương mại: khi một engine đã dùng CH/MLD, việc chọn giữa các biến thể gần như không còn đất.

### 4.4. Hạn chế

Không chuyển giao giữa các thành phố. Mô hình phải huấn luyện lại theo đồ thị; net speedup khi chuyển giao dưới 1,0 ở mọi hướng.
Portfolio chỉ gồm ba thuật toán cơ bản. ALT nhanh hơn 5,1× nhưng làm headroom sụp còn 0,4%, nên không thể vừa có ALT vừa có bài toán chọn. Các thuật toán công nghiệp (CH, MLD, CRP) không nằm trong phạm vi.
Chỉ đo trên một máy, đơn luồng. Số tuyệt đối sẽ khác trên CPU khác; kết luận định tính (chi phí quyết định là hằng số, lợi ích phụ thuộc headroom) giữ nguyên.
Trọng số chính là chiều dài. Thí nghiệm trọng số thời gian ở Phụ lục C cho thấy khi đổi sang giờ cao điểm thì A* gần như biến mất, headroom sụp còn 1,7–3,4% và bộ chọn không còn lãi; nhưng bảng tốc độ ở đó là giả định, chưa phải dữ liệu giao thông thật.
Cơ cấu truy vấn do nhóm thiết kế (30/40/30). Tỉ lệ này ảnh hưởng trực tiếp đến net speedup tổng; báo cáo có tách theo tầng để người đọc tự cân lại.
Chưa có baseline thương mại. So sánh với OSRM/GraphHopper theo cùng bộ truy vấn là việc nên làm nhưng vượt phạm vi một đồ án 2 tín chỉ.

### 4.5. Hướng phát triển

Trọng số theo thời gian với dữ liệu tốc độ thật (giờ cao điểm, loại đường) thay cho bảng giả định ở Phụ lục C.
Bộ chọn theo chi phí dự đoán thay vì cổng khoảng cách: dự đoán thời gian của thuật toán cố định rồi chỉ gọi mô hình khi vượt ngưỡng ms.
Portfolio có ALT nhưng giới hạn: ví dụ chỉ bật ALT cho truy vấn rất dài, giữ A*/Bidirectional cho phần còn lại — bài toán chọn trở lại có nghĩa.
Batch serving cho bài toán $k$ nguồn × $m$ đích (điểm hẹn nhóm), nơi chi phí quyết định trên mỗi truy vấn giảm xuống 1–2 µs.

---

## KẾT LUẬN

Đề tài đặt câu hỏi: liệu một mô hình học máy nhẹ có thể chọn thuật toán tìm đường nhanh nhất cho từng truy vấn, và lợi ích đó có bền không. Câu trả lời, dựa trên 20.000 truy vấn và bốn đồ thị từ 24.576 đến 297.114 đỉnh, là có, nhưng có điều kiện.

Kết quả chính.

Bộ benchmark tái lập cho ba thuật toán trên bốn đồ thị OSM Việt Nam, 3.000 truy vấn huấn luyện và 2.000 truy vấn holdout mỗi đồ thị, 11 lần đo, 0 sai lệch khoảng cách trên 20.000 truy vấn.
Mô hình chọn thuật toán (MLP 64–32, 38 đặc trưng) đạt net speedup 1,089× ở 116k và 1,066× ở 297k trên tập holdout độc lập, tương ứng giảm 8,2% và 6,2% tổng thời gian, cải thiện p95 12,3% và 9,2%, khai thác 42% và 54% headroom oracle. Lợi ích này gắn với cơ cấu truy vấn do nhóm thiết kế (30/40/30) và tập trung ở tầng xa: riêng tầng > 10 km đạt 1,110× ở 116k.
Ở quy mô nhỏ, bộ chọn không có lãi: lỗ nhỏ 0,9% ở 24k (CI 95% [0,984; 0,999] không chứa 1,0, nên đây là lỗ thật chứ không phải hoà) và hoà ở 51k ([0,996; 1,014]). Báo cáo nói thẳng điều đó.
Cổng quyết định 10 km là cơ chế then chốt: nó giữ median gần như không đổi (−0,4% thay vì −9,5%) trong khi vẫn giữ phần lớn lợi ích ở đuôi.
Chuyển giao thất bại (0,82–0,96×), nên mô hình phải huấn luyện theo từng đồ thị; đóng góp có thể chuyển giao là quy trình, không phải trọng số.
ALT nhanh hơn 5,1× nhưng làm headroom sụp từ 19,3% xuống 0,4%; ngay cả oracle bốn thuật toán, trả 51 µs mỗi lần gọi, cũng chỉ đạt 0,914 (không cổng) hoặc 0,973 (có cổng). Giá trị của algorithm selection bị chặn bởi headroom: khi có một thuật toán thống trị, headroom sụp về 0,41% và lợi ích ròng chắc chắn âm.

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

Message collapsed
Show more
4 minutes ago



Đang viết lại đoạn về bài học từ ALT và portfolio

Đang viết lại đoạn về bài học từ ALT và portfolio

markdown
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