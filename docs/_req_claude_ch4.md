Yêu cầu lại, vì bản vừa rồi bị lỗi khi chép từ chat.

BẮT BUỘC:
1. Trả lời bằng MỘT khối mã duy nhất, mở đầu bằng ```markdown và kết thúc bằng ```. Không viết gì ngoài khối mã.
2. Giữ NGUYÊN VĂN, không sửa một ký tự: mọi dòng bắt đầu bằng "|", mọi dòng bắt đầu bằng "**Bảng", mọi dòng bắt đầu bằng "![Hình", mọi đoạn LaTeX trong cặp $...$ (ví dụ $G=(V,E)$, $\sum_i$, $\varphi$). Chép đúng thứ tự, đúng vị trí.
3. Chỉ viết lại các đoạn văn xuôi tiếng Việt. Không đổi số, không đổi tiêu đề mục, không thêm/bớt mục.
4. Không dùng bảng biểu mới, không dùng MathML, không chèn ký tự lạ.

Văn phong: học thuật tiếng Việt, khách quan ("nhóm" hoặc câu không chủ ngữ), đoạn 3–6 câu, giải thích thuật ngữ ngay trong câu khi xuất hiện lần đầu, không in đậm, không sáo ngữ, không thêm dữ kiện.

Dưới đây là Chương 2 hiện tại. Hãy trả về Chương 2 đã viết lại, giữ đúng mọi bảng và hình.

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

