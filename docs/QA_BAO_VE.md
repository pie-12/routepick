# BỘ CÂU HỎI – ĐÁP ÁN BẢO VỆ (chuẩn bị cho diễn tập)

Mục đích: tập trả lời miệng, không đọc lại báo cáo. Mỗi câu trả lời dưới 45 giây, luôn kèm **một con số**.

## Ba câu khó nhất (theo phản biện vòng 3)

### 1. "Có ALT rồi thì bộ chọn của em có nghĩa gì?"

> Có, nhưng chỉ trong portfolio ba thuật toán cơ bản. Bọn em đo ALT ở 116k: nó nhanh hơn A* **5,1 lần**,
> thắng **97,6%** truy vấn. Khi thêm ALT, headroom của portfolio sụp từ **19,3%** xuống **0,4%**.
> Và vì mỗi lần quyết định tốn **51 µs**, ngay cả một oracle hoàn hảo trên bốn thuật toán cũng chỉ đạt
> **0,914** (không cổng) hoặc **0,973** (có cổng) so với luôn-ALT — tức lỗ.
> Kết luận của bọn em không phải "bộ chọn luôn tốt", mà là **giá trị của bộ chọn bị chặn bởi headroom**:
> khi có một thuật toán thống trị, headroom sụp về 0,41%, nhỏ hơn xa 51 µs, nên lợi ích ròng chắc chắn âm.
>
> **Nếu hỏi tiếp "sao không bỏ ML, dùng thẳng ALT?"**: ALT chỉ đảm bảo đúng khi cận dưới landmark
> admissible trên đúng bộ trọng số đang dùng. Trọng số đổi theo giờ cao điểm hay lệnh cấm là bảng tĩnh
> mất hiệu lực; còn đặc trưng landmark cho ML vẫn dùng được như tín hiệu xấp xỉ, không cần admissible.
> ALT mạnh khi trọng số tĩnh; bộ chọn còn đất khi trọng số động.

### 2. "Vậy đóng góp của em là gì khi đồ thị nhỏ thì lỗ?"

> Đóng góp là **xác định được khi nào bộ chọn có lãi, bằng một bất đẳng thức đo được**:
> `net > 1 ⇔ φh > ρ`, với `h` là headroom, `φ` là phần mô hình khai thác, `ρ` là chi phí quyết định
> tính theo tỉ lệ thời gian. Bọn em đo cả bốn mốc: 24k lỗ 0,9%, 51k hoà, 116k lãi 8,2%, 297k lãi 6,2%.
> Một hệ thống thật chỉ cần đo `h` và thời gian truy vấn trung bình là biết ngay có nên cài hay không —
> ngưỡng tương ứng 1,62 / 0,90 / 0,17 / 0,38 ms. Bọn em không bán một mô hình, bọn em đưa ra
> **điều kiện sử dụng**.

### 3. "φ thay đổi theo quy mô thì khác gì phát biểu lại net?"

> Khác ở chỗ nó **tách được hai nguyên nhân**: cái cổng và chất lượng mô hình. Bọn em tách `φ` thành
> "phần headroom nằm trong vùng cổng" và "phần khai thác được trong vùng đó". Kết quả: ở 24k–51k,
> 58–67% headroom vẫn nằm trong vùng cổng, nhưng mô hình chỉ lấy được 17–27% — nút thắt là **chất lượng
> mô hình**, không phải cổng. Ở 116k–297k, tỉ lệ đó là 63% với 80–95% headroom nằm trong vùng cổng.
> Nếu chỉ nhìn net thì không phân biệt được hai nguyên nhân này.

## Các câu chắc chắn bị hỏi

### 4. "Vì sao baseline không phải Bidirectional?"

> Vì baseline phải cùng đơn vị với metric. Bọn em dùng **tổng thời gian**, và thuật toán có tổng nhỏ nhất
> ở 116k là **A\***, không phải Bidirectional. Nếu chọn baseline theo "thắng nhiều truy vấn nhất" thì
> baseline và metric lệch nhau — đó chính là lỗi bản đầu và bọn em đã sửa.

### 5. "Vì sao không dùng trung bình tỉ số như các bài khác?"

> Vì nó cho trọng số bằng nhau giữa một truy vấn 50 µs và một truy vấn 50 ms, và bỏ qua chi phí quyết định.
> Bọn em báo nó ở phụ lục để đối chiếu, nhưng metric chính là tổng thời gian net.

### 6. "Sao không dùng thuật toán công nghiệp (CH, MLD)?"

> Vì mục tiêu là nghiên cứu *khi nào việc chọn có lợi* trên một portfolio ngang sức, không phải xây engine
> nhanh nhất. ALT là ví dụ cho điều ngược lại: càng mạnh thì càng ít đất cho việc chọn. CH/MLD sẽ còn
> lấn át hơn nữa, và đó là hướng phát triển, không phải phạm vi đồ án.

### 7. "Sao không chuyển giao được?"

> Vì nhãn phụ thuộc hình thái mạng: A\* thắng 55% ở 116k nhưng chỉ ngang Bidirectional ở 24k.
> Bọn em đo bốn hướng, đều dưới 1,0 (0,962 / 0,820 / 0,937 / 0,883). Vì vậy khuyến nghị là **huấn luyện
> lại theo từng đồ thị**, chi phí khoảng 10–25 phút benchmark mỗi đồ thị.

### 8. "Số liệu có bị chọn mô hình trên tập đánh giá không?"

> Không. Pipeline được đóng băng trong file riêng, có git tag `freeze-v1` và sha256, **trước khi** sinh
> 2.000 truy vấn holdout. Tập holdout không trùng cặp nào với tập huấn luyện. Chênh lệch CV–holdout
> tối đa 0,016, dưới ngưỡng 0,02 đặt trước.

### 9. "Cận dưới landmark có đúng không?"

> Trên đồ thị có hướng phải dùng **hai chiều**: `max(d(L,t) − d(L,s), d(s,L) − d(t,L), 0)`.
> Bọn em kiểm chứng `max(lb/d) = 1,0000` trên 12.000 truy vấn, độ chặt trung vị 95%.
> Công thức một chiều `|d(L,s) − d(L,t)|` có thể vượt khoảng cách thật và làm A\* sai — đó là lỗi bản đầu.

### 10. "Trọng số có admissible không?"

> Trọng số là `length` của pyrosm (cộng dồn theo chuỗi). Bọn em kiểm tra `r = length/haversine` trên
> **toàn bộ** cạnh: nhỏ nhất 0,9994, tức lệch dưới 0,06% do ellipsoid vs mặt cầu. `verify` cho
> **0 sai lệch** trên 20.000 truy vấn.

### 11. "51 µs có thật không, hay em tự chọn?"

> Đo thật, ONNX Runtime, CPU đơn luồng, trung vị 7 vòng × 300 lần: MLP 48,1 µs, RF 400 cây 43,7 µs,
> RF 50 cây 28,2 µs, logistic 29,1 µs. Cộng 3 µs trích đặc trưng. Điều đáng nói là chi phí gần như
> **không phụ thuộc kích thước mô hình** vì overhead gọi runtime chiếm phần lớn.

### 12. "Vì sao cổng 10 km?"

> Vì chi phí quyết định là hằng số còn thời gian truy vấn biến thiên ba bậc. Cổng 10 km là xấp xỉ O(1)
> của điều kiện `T_base > c/φh`, chốt trước holdout và không đổi sau đó. Cổng theo chi phí dự đoán
> để ở hướng phát triển vì nó thêm một mô hình và một bậc tự do.

### 13. "Nếu lưu lượng thật toàn truy vấn ngắn thì sao?"

> Thì bộ chọn **không có lãi**, và báo cáo nói rõ: lợi ích tập trung ở tầng > 10 km (1,110× ở 116k).
> Cơ cấu 30/40/30 là do nhóm thiết kế; nếu tỉ lệ truy vấn xa thấp hơn, net sẽ giảm gần về 1,0.
> Đó chính là lý do bọn em đưa ra ngưỡng ms thay vì một con số speedup duy nhất.

### 14. "Vì sao median chậm hơn ở bản không cổng?"

> Vì 51 µs trên truy vấn median 0,54 ms là 9,5%. Cổng 10 km đưa median về −0,4%. Đây là đánh đổi có chủ ý:
> trả chi phí quyết định ở nơi có khả năng thu hồi, không bắt truy vấn phổ biến trả.

### 15. "Nếu trọng số đổi theo giờ cao điểm thì sao?"

> Bọn em đã thử (Phụ lục C): cùng topology, đổi sang trọng số thời gian giờ cao điểm, 3.000 truy vấn dev.
> Kết quả không ủng hộ giả thuyết ban đầu: A* chỉ còn thắng 1% (trước đó 32–39%) vì heuristic hav/v_max
> lỏng hơn nhiều so với tốc độ đô thị; Bidirectional thắng 83–87%; headroom sụp còn 1,7–3,4%, nhỏ hơn
> chi phí quyết định, nên net 0,979–0,981 với CI không chứa 1. Mô hình học theo trọng số chiều dài chạy
> trên trọng số thời gian chỉ đạt 0,855 và 0,710 — đó là dịch chuyển nhãn, không phải lỗi huấn luyện.
> Kết luận: trong thiết lập này, đổi hàm trọng số không cứu bộ chọn mà còn làm headroom co lại; phải đo
> lại headroom cho từng chế độ. Cái chuyển được là quy trình, không phải trọng số mô hình.

## Tờ số cố định (in ra để trước mặt)

| | 24k | 51k | 116k | 297k |
|---|---:|---:|---:|---:|
| Net speedup | 0,991 | 1,005 | **1,089** | **1,066** |
| CI 95% | 0,984–0,999 | 0,996–1,014 | 1,063–1,115 | 1,046–1,087 |
| Tổng thời gian | −0,9% | +0,5% | **+8,2%** | +6,2% |
| p95 | −2,9% | −2,2% | **+12,3%** | +9,2% |
| Median | +0,5% | +3,0% | −0,4% | −0,1% |
| Oracle | 1,104 | 1,104 | 1,211 | 1,122 |
| h | 9,44% | 9,46% | 17,43% | 10,86% |
| φ | 0,10 | 0,18 | 0,51 | 0,60 |
| ρ | 1,80% | 1,24% | 0,67% | 0,31% |
| Ngưỡng (ms) | 1,62 | 0,90 | 0,17 | 0,38 |
| Thời gian TB (ms) | 0,85 | 1,23 | 2,28 | 8,08 |

- Chi phí quyết định: **51 µs** (3 + 48,1). Batch 256 dòng: 1,8 µs/dòng.
- ALT: 1.566 ms vs A* 8.011 ms (5,1×), thắng 97,6%; oracle4/luôn-ALT = 1,004; oracle+51 µs = 0,914 / 0,973.
- Cross-city: 0,962 / 0,820 / 0,937 / 0,883.
- Holdout: 2.000 truy vấn/đồ thị, seed 2027; CV lệch tối đa 0,016.
