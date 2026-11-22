### 3.3. Dữ liệu

**Nguồn.** Dữ liệu OpenStreetMap tải từ Geofabrik dưới dạng `.osm.pbf` của Việt Nam (ODbL) [14]. Các endpoint Overpass/Nominatim bị chặn trong môi trường thực hiện, nên nhóm dùng pyrosm đọc trực tiếp PBF và cắt theo bounding box thay cho `graph_from_place` của OSMnx.

**Tiền xử lý.** Với mỗi đồ thị:

1. Lọc mạng đường phù hợp xe cơ giới (`network_type="driving"`), áp dụng quy tắc `oneway`, gộp chuỗi đỉnh bậc 2.
2. Chỉ giữ **thành phần liên thông mạnh lớn nhất**, bảo đảm mọi cặp truy vấn đều có đường. Với đồ thị trên 150.000 đỉnh, bước này dùng `scipy.sparse.csgraph` thay cho NetworkX để giữ thời gian dựng dưới một phút.
3. Đánh lại chỉ số đỉnh về $0..n-1$, lưu `nodes.csv`, `edges.csv` và `graph.json`.

**Trọng số cạnh.** Trọng số là thuộc tính `length` do pyrosm trả về, **đã cộng dồn theo chuỗi đường sau khi gộp đỉnh bậc 2**; nhóm không tính lại bằng haversine giữa hai đầu mút. Để bảo đảm heuristic đường chim bay của A* vẫn admissible, nhóm kiểm tra tỉ số $r = \text{length} / \text{haversine}$ trên **toàn bộ** cạnh của cả bốn đồ thị: $r_{\min} = 0{,}9994$–$0{,}9997$, tức `length` có thể nhỏ hơn haversine tối đa 0,06% (do `length` tính trên ellipsoid WGS84 còn heuristic tính trên mặt cầu $R = 6.371$ km). Sai lệch này nhỏ hơn nhiều so với sai số đo, và phép `verify` trên 20.000 truy vấn cho **0 sai lệch khoảng cách** giữa ba thuật toán.

**Bảng 3.1.** Bốn đồ thị, xếp theo quy mô. Ba đồ thị Hà Nội lồng nhau: Hà Nội ⊂ Hà Nội mở rộng ⊂ Bắc Bộ, nhờ đó có thể tách ảnh hưởng của quy mô khỏi ảnh hưởng của vùng địa lý.

| Đồ thị | Kinh độ – vĩ độ | Đỉnh | Cạnh có hướng | Bậc ra TB | SCC |
|---|---|---:|---:|---:|---:|
| Đà Nẵng | 107,90–108,35 ; 15,95–16,15 | 24.576 | 64.210 | 2,61 | 1 |
| Hà Nội | 105,70–105,95 ; 20,90–21,15 | 50.909 | 124.787 | 2,45 | 1 |
| Hà Nội mở rộng | 105,62–106,02 ; 20,82–21,22 | 116.073 | 288.443 | 2,49 | 1 |
| Bắc Bộ | 105,40–106,21 ; 20,50–21,30 | 297.114 | 733.879 | 2,47 | 1 |

**Sinh truy vấn.** Mỗi đồ thị có hai tập truy vấn độc lập:

- **Tập huấn luyện:** 3.000 cặp nguồn–đích, phân tầng 900 gần (< 2 km) / 1.200 trung bình (2–10 km) / 900 xa (> 10 km), seed 42.
- **Tập holdout:** 2.000 cặp, cùng tỉ lệ phân tầng, seed 2027, sinh **sau khi** cấu hình đã được đóng băng (Mục 3.8).

Cả hai loại bỏ cặp trùng đỉnh hoặc gần hơn 100 m. Ở đồ thị Bắc Bộ, mật độ đường thưa hơn nên tỉ lệ truy vấn rơi vào tầng xa cao hơn thiết kế (49% thay vì 30%); báo cáo ghi nhận điều này khi đọc kết quả theo tầng.

### 3.4. Giao thức benchmark

Benchmark viết bằng C++17, biểu diễn đồ thị dạng CSR cho cả hai chiều, đo bằng `std::chrono::steady_clock`:

- Nạp đồ thị một lần cho cả file truy vấn; thời gian nạp không tính vào runtime.
- Mỗi thuật toán chạy **một lần warm-up** (bỏ) trước khi đo.
- Mỗi truy vấn đo **11 lần** cho mỗi thuật toán, lấy **median**.
- **Xoay vòng thứ tự** thuật toán sau mỗi lần lặp để tránh thiên lệch cache lạnh.
- Ghi `runtime_ms`, `nodes_expanded`, `path_length_m`.
- **Kiểm tra chéo:** khoảng cách của A*, Bidirectional (và ALT khi bật) phải bằng Dijkstra. Kết quả: **0 sai lệch trên 20.000 truy vấn** (12.000 huấn luyện + 8.000 holdout).

Tập huấn luyện và tập holdout được đo ở **hai phiên riêng**, cách nhau vài giờ, để tránh việc tinh chỉnh trên cùng phiên đo.

### 3.5. Đặc trưng

Đặc trưng phải tính được **trước khi** chạy thuật toán, nếu không mô hình sẽ rò rỉ đáp án. Ba nhóm, tổng 38 chiều:

**Bảng 3.2.** Các nhóm đặc trưng

| Nhóm | Số chiều | Nội dung |
|---|---:|---|
| Hình học | 6 | khoảng cách chim bay, hiệu tọa độ đông–tây và bắc–nam, trị tuyệt đối, log khoảng cách |
| Cấu trúc cục bộ | 10 | bậc ra của nguồn và đích, min/max/tỉ số, bậc trung bình lân cận, độ dài cạnh trung bình quanh hai đỉnh, ước lượng số chặng |
| Landmark (ALT) | 22 | 16 cận dưới đã sắp xếp giảm dần, cộng max / mean / std, tỉ lệ cận dưới trên khoảng cách chim bay, tỉ lệ nghịch, cận dưới chia độ dài cạnh trung bình |

**Cận dưới landmark trên đồ thị có hướng.** Với landmark $L$, gọi $d(s,t)$ là khoảng cách thật. Từ bất đẳng thức tam giác:

$$d(L,t) \le d(L,s) + d(s,t) \;\Rightarrow\; d(s,t) \ge d(L,t) - d(L,s)$$

$$d(s,L) \le d(s,t) + d(t,L) \;\Rightarrow\; d(s,t) \ge d(s,L) - d(t,L)$$

Vì vậy

$$h(s,t) = \max\Big(0,\ \max_k \max\big(d(L_k,t) - d(L_k,s),\ d(s,L_k) - d(t,L_k)\big)\Big)$$

là **cận dưới hợp lệ** trên đồ thị có hướng. Công thức một chiều $|d(L,s) - d(L,t)|$ thường được dùng trong tài liệu chỉ đúng trên đồ thị vô hướng; trên mạng đường một chiều nó có thể **vượt** khoảng cách thật và làm A* trả lời sai. Nhóm tính cả khoảng cách xuôi $d(L,\cdot)$ và ngược $d(\cdot,L)$ cho 16 landmark chọn bằng farthest-point sampling, rồi kiểm chứng: $\max(h/d) = 1{,}0000$ và độ chặt trung vị $h/d = 0{,}95$.

**Bất biến hoán vị.** Ở phiên bản đầu, 8 landmark được đặt tên `lb_0..lb_7` theo thứ tự chọn; khi áp mô hình của thành phố này sang thành phố khác, `lb_0` của Đà Nẵng không tương ứng với `lb_0` của Hà Nội. Nhóm sửa bằng cách **sắp xếp 16 giá trị giảm dần trong từng truy vấn** và chỉ giữ thêm các thống kê bất biến hoán vị. Nhờ vậy vector đặc trưng có cùng ngữ nghĩa ở mọi thành phố.

### 3.6. Mô hình

Năm họ mô hình được so sánh: Logistic Regression (chuẩn hóa đặc trưng, `class_weight="balanced"`), Random Forest (50–400 cây), HistGradientBoosting (300 vòng), MLP (64–32, early stopping) và một **phương án hồi quy chi phí** (một HistGradientBoostingRegressor cho mỗi thuật toán, dự đoán $\log(1+T)$ rồi chọn $\arg\min$).

Đánh giá bằng **5-fold stratified cross-validation**; mọi metric chính sách tính trên dự đoán ngoài fold.

**Mô hình triển khai là MLP 64–32**, một lựa chọn cố định cho cả bốn quy mô, vì ba lý do:

1. Chất lượng chính sách tốt nhất ở hai đồ thị lớn (1,122× ở 116k và 1,060× ở 297k trên dự đoán ngoài fold, so với 1,080× và 1,027× của Random Forest).
2. Xuất được ONNX và chạy ổn định với onnxruntime.
3. HistGradientBoosting nhỉnh hơn MLP khoảng 0,007× ở 116k nhưng **không xuất được ONNX** với phiên bản skl2onnx hiện tại (lỗi chuyển đổi thuộc tính), nên chỉ dùng làm mốc tham chiếu offline; chênh lệch này nằm trong nửa độ rộng khoảng tin cậy.

Việc chốt một họ mô hình cho mọi quy mô là để tránh bậc tự do "chọn mô hình theo dataset sau khi đã xem kết quả".

### 3.7. Baseline và độ đo

**Baseline** là thuật toán cố định có **tổng thời gian nhỏ nhất trên chính tập đang xét** – không phải thuật toán thắng nhiều truy vấn nhất. Hai tiêu chí này khác nhau: ở 116k, A* thắng 55% truy vấn nhưng Bidirectional lại có tổng thời gian gần bằng; ở Đà Nẵng, Bidirectional thắng cả hai. Baseline được chốt trên **tập huấn luyện** rồi áp nguyên sang holdout, không chọn lại trên holdout.

**Chi phí quyết định** được trừ vào mọi truy vấn có gọi mô hình: 3 µs trích đặc trưng cộng 48,1 µs suy luận ONNX (trung vị của 7 vòng × 300 lần đo), tổng **51 µs**.

Các độ đo chính:

- **Net speedup** $= \dfrac{\sum_x T_{\text{base}}(x)}{\sum_x \big(T_{\text{policy}}(x) + c(x)\big)}$, với $c(x)$ là chi phí quyết định.
- **Phần trăm thời gian giảm** $= 1 - 1/\text{net speedup}$ – dùng thống nhất cho tổng, median và p95, tránh trộn hai quy ước phần trăm.
- **Khoảng tin cậy 95%** theo bootstrap ghép cặp 2.000 lần.
- **Oracle**: tổng thời gian nếu luôn chọn thuật toán nhanh nhất; **headroom** $= \text{oracle}/\text{baseline} - 1$.
- **Tỉ lệ headroom khai thác** $= (\text{net} - 1)/(\text{oracle} - 1)$.

Nhóm **không** dùng trung bình tỉ số làm metric chính: nó cho trọng số bằng nhau giữa một truy vấn 50 µs và một truy vấn 50 ms, và không phản ánh chi phí hệ thống.

### 3.8. Cổng quyết định

Chi phí 51 µs là hằng số, trong khi thời gian tìm đường biến thiên ba bậc độ lớn. Với một truy vấn 0,5 ms, quyết định chiếm hơn 10% ngân sách; với truy vấn 10 ms, nó chỉ còn 0,5%. Vì vậy nhóm đóng băng một **cổng theo chi phí**:

- Nếu khoảng cách chim bay $< 10$ km: chạy luôn thuật toán cố định tốt nhất của đồ thị, **không gọi mô hình** (chỉ trả 3 µs trích đặc trưng).
- Nếu $\ge 10$ km: gọi MLP và chạy thuật toán nó chọn.

Ngưỡng 10 km cố định cho mọi đồ thị, trùng ranh giới tầng "xa" của thiết kế truy vấn, và **được chốt trước khi sinh tập holdout**. Bản không cổng (gọi mô hình mọi truy vấn) được báo cáo như hàng đối chứng để thấy đúng giá của 51 µs. Selective prediction theo ngưỡng xác suất được giữ ở mức phụ lục, không dùng trong kết quả chính.

---

## CHƯƠNG 4. THỰC NGHIỆM VÀ KẾT QUẢ

### 4.1. Môi trường thực nghiệm

Toàn bộ thí nghiệm chạy trên một máy: Intel Core i7-9850H (6 nhân, 12 luồng), 32 GB RAM, Windows 11, g++ 16.2 (w64devkit), Python 3.11.9, scikit-learn 1.9.1, onnxruntime 1.31.1. Benchmark C++ biên dịch với `-O2 -DNDEBUG`; mọi phép đo chạy đơn luồng, không có tiến trình nặng khác.

### 4.2. Kiểm chứng chất lượng benchmark

Ba kiểm tra độc lập trước khi dùng số liệu:

1. **Đúng đắn:** 20.000 truy vấn, ba thuật toán cho cùng khoảng cách, **0 sai lệch**.
2. **Ổn định nhãn:** chia đôi 11 lần đo thành hai nhóm, nhãn "thuật toán nhanh nhất" trùng nhau **92,3%** (Đà Nẵng) và **93,4%** (Hà Nội) – phần không trùng rơi vào các cặp có chênh lệch dưới 5%.
3. **Trọng số:** $r_{\min} = 0{,}9994$ trên toàn bộ cạnh của bốn đồ thị, như đã nêu ở Mục 3.3.

### 4.3. Runtime và nhãn theo quy mô

**Bảng 4.1.** Trung vị runtime (ms) trên tập huấn luyện 3.000 truy vấn, và tỉ lệ truy vấn mà mỗi thuật toán là nhanh nhất.

| Đồ thị | Dijkstra | A* | Bidirectional | Dijkstra thắng | A* thắng | Bidir thắng | Cố định tốt nhất |
|---|---:|---:|---:|---:|---:|---:|---|
| Đà Nẵng (24k) | 0,98 | 0,58 | 0,67 | 15% | 35% | 50% | Bidirectional |
| Hà Nội (51k) | 1,33 | 0,75 | 0,75 | 15% | 41% | 44% | Bidirectional |
| Hà Nội mở rộng (116k) | 1,42 | 0,69 | 1,13 | 2% | 55% | 43% | **A\*** |
| Bắc Bộ (297k) | 4,89 | 2,57 | 3,78 | 4% | 55% | 41% | **A\*** |

Hai điều đáng chú ý. Thứ nhất, **không thuật toán nào thắng mọi truy vấn**: tỉ lệ thắng trải từ 2% đến 55% và thay đổi theo quy mô. Thứ hai, **thuật toán cố định tốt nhất tự nó đổi theo quy mô**: Bidirectional ở hai đồ thị nhỏ, A* ở hai đồ thị lớn. Đây là bằng chứng thực nghiệm trực tiếp cho tiền đề của đề tài: một lựa chọn cố định không thể đúng cho mọi quy mô.

![Hình 4.1. Phân bố runtime theo nhóm khoảng cách, Hà Nội mở rộng](figures/runtime_by_bucket_ha_noi_big.png)

![Hình 4.2. Tỉ lệ thuật toán nhanh nhất theo nhóm khoảng cách, Hà Nội mở rộng](figures/label_share_ha_noi_big.png)

### 4.4. Kết quả trên tập holdout

Đây là bảng chính của báo cáo. Cấu hình được đóng băng trước khi sinh truy vấn holdout, mỗi đồ thị chỉ chấm **một lần**, không tune lại.

**Bảng 4.2.** Holdout 2.000 truy vấn mỗi đồ thị, cấu hình MLP + cổng 10 km, trừ 51 µs mỗi lần gọi mô hình.

| Đồ thị | Baseline | Coverage | **Net speedup** | CI 95% | Tổng thời gian giảm | Median | p95 | Oracle | Headroom khai thác |
|---|---|---:|---:|---|---:|---:|---:|---:|---:|
| Đà Nẵng (24k) | Bidirectional | 30% | 0,991 | [0,984; 0,999] | −0,9% | +0,5% | −2,9% | 1,104 | âm |
| Hà Nội (51k) | Bidirectional | 30% | 1,005 | [0,996; 1,014] | +0,5% | +3,0% | −2,2% | 1,104 | 5% |
| Hà Nội mở rộng (116k) | A* | 30% | **1,089** | [1,063; 1,115] | **+8,2%** | −0,4% | **+12,3%** | 1,211 | **42%** |
| Bắc Bộ (297k) | A* | 49% | **1,066** | [1,046; 1,087] | **+6,2%** | −0,1% | **+9,2%** | 1,122 | **54%** |

**Bảng 4.3.** Cùng cấu hình, tách theo tầng khoảng cách. Tầng gần và trung bình không gọi mô hình nên bằng đúng baseline; toàn bộ lợi ích nằm ở tầng xa.

| Đồ thị | Tầng xa: net | Tầng xa: thời gian giảm | Tầng xa: median |
|---|---:|---:|---:|
| Đà Nẵng | 0,987 | −1,3% | −2,2% |
| Hà Nội | 1,007 | +0,7% | −0,7% |
| Hà Nội mở rộng | **1,110** | **+9,9%** | −0,7% |
| Bắc Bộ | **1,073** | **+6,8%** | −0,7% |

**Đối chiếu với cross-validation.** Cùng pipeline, chấm trên tập huấn luyện 3.000 truy vấn: 0,975 / 1,003 / 1,099 / 1,056. Lệch so với holdout lần lượt +0,016 / +0,002 / −0,010 / +0,010 – **mọi lệch đều dưới ngưỡng 0,02 đặt trước**, nên không có dấu hiệu chọn mô hình trên chính dữ liệu đánh giá.

### 4.5. Quy mô, headroom và vì sao không đơn điệu

![Hình 4.3. Net speedup và headroom theo bốn quy mô; cột phải là cái giá của việc quyết định ở median](figures/scaling.png)

Kết quả **không tăng đơn điệu** theo số đỉnh: 0,991 → 1,005 → 1,089 → 1,066. Nguyên nhân nằm ở **headroom**, không nằm ở số đỉnh:

- Ở 116k, oracle là 1,211: A* thắng 55% nhưng thua rất đậm ở một số truy vấn, nên còn nhiều đất để chọn.
- Ở 297k, oracle chỉ còn 1,122: mạng liên tỉnh có đường dài, ít lựa chọn thay thế, A* đã gần tối ưu. Bộ chọn vẫn khai thác 54% headroom nhưng headroom nhỏ hơn nên lợi ích tuyệt đối nhỏ hơn.

Nói cách khác, giá trị của việc chọn phụ thuộc **headroom × độ đắt của truy vấn**, không phải riêng $|V|$. Ở hai đồ thị nhỏ, truy vấn chỉ tốn ~1 ms nên 51 µs chi phí quyết định ăn hết phần lợi; ở hai đồ thị lớn, truy vấn đắt hơn nhiều lần nên chi phí đó không đáng kể.

Một điểm cần nói rõ: giữa bốn đồ thị không chỉ khác số đỉnh mà còn khác vùng địa lý và độ dài truy vấn. Ba đồ thị Hà Nội lồng nhau nên chuỗi 51k → 116k → 297k tách được phần nào ảnh hưởng quy mô; Đà Nẵng là thành phố khác nên chỉ dùng làm bản lặp, không nối vào cùng một đường xu hướng.

### 4.6. Cái giá của việc quyết định và cổng 10 km

**Bảng 4.4.** Cùng mô hình, cùng dữ liệu, khác nhau ở chỗ có gọi mô hình cho mọi truy vấn hay không.

| Đồ thị | Chế độ | Coverage | Net speedup | Median | p95 |
|---|---|---:|---:|---:|---:|
| Hà Nội mở rộng | Không cổng | 94% | 1,107 | −9,5% | +16,4% |
| Hà Nội mở rộng | **Có cổng 10 km** | 30% | **1,089** | **−0,4%** | **+12,3%** |
| Bắc Bộ | Không cổng | 98% | 1,057 | −2,7% | +9,5% |
| Bắc Bộ | **Có cổng 10 km** | 49% | **1,066** | **−0,1%** | **+9,2%** |

Ở 116k, bản không cổng mất **9,5% median** – đúng bằng 51 µs trên một truy vấn median 0,54 ms. Cổng 10 km đưa median về gần như trung tính (−0,4%) mà chỉ giảm 1,8 điểm phần trăm net speedup, và vẫn giữ +12,3% ở p95. Đây là đánh đổi đúng cho một dịch vụ định tuyến: không làm chậm ca phổ biến, chỉ trả chi phí quyết định ở nơi có khả năng thu hồi.

### 4.7. Chuyển giao giữa các thành phố

**Bảng 4.5.** Huấn luyện trên một đồ thị, chấm trên đồ thị khác, cùng giao thức net và 51 µs.

| Hướng | Accuracy | Net speedup | CI 95% | Tổng thời gian giảm |
|---|---:|---:|---|---:|
| Đà Nẵng → Hà Nội | 0,565 | 0,962 | [0,956; 0,968] | −3,9% |
| Hà Nội → Đà Nẵng | 0,470 | 0,820 | [0,806; 0,834] | −22,0% |
| Đà Nẵng → Hà Nội mở rộng | 0,316 | 0,937 | [0,912; 0,960] | −6,7% |
| Hà Nội mở rộng → Hà Nội | 0,428 | 0,883 | [0,868; 0,898] | −13,3% |

**Kết quả trung thực là: mô hình không chuyển giao được.** Ở mọi hướng, net speedup dưới 1,0; hướng tệ nhất mất 22% tổng thời gian. Nguyên nhân là phân bố nhãn và độ trễ tương đối giữa các thuật toán khác nhau theo thành phố: A* chiếm ưu thế ở Hà Nội mở rộng nhưng chỉ ngang Bidirectional ở Đà Nẵng, nên mô hình học "thiên vị" của thành phố nguồn sẽ chọn sai ở thành phố đích.

Đây là lý do nhóm **không** đưa chuyển giao vào kết quả chính. Bộ chọn phải được huấn luyện lại cho từng đồ thị; cái chuyển giao được là **quy trình**, không phải trọng số mô hình.

### 4.8. Ablation đặc trưng

**Bảng 4.6.** Bỏ bớt nhóm đặc trưng, 5-fold CV trên 116k (metric speedup trung bình so với baseline).

| Nhóm đặc trưng | Số chiều | Accuracy | Speedup |
|---|---:|---:|---:|
| Hình học | 6 | 0,815 | 1,005 |
| Cấu trúc cục bộ | 10 | 0,820 | 1,008 |
| Landmark | 6 | 0,874 | 1,033 |
| Hình học + cấu trúc | 16 | 0,830 | 1,012 |
| Hình học + landmark | 12 | 0,896 | 1,040 |
| Tất cả | 22 | 0,894 | 1,041 |

Nhóm landmark đóng góp nhiều nhất: chỉ 6 chiều landmark đã cho speedup 1,033, trong khi 16 chiều hình học cộng cấu trúc chỉ đạt 1,012. Kết quả này hợp lý về mặt cơ chế: cận dưới landmark đo trực tiếp mức độ "thẳng" của hành lang tìm kiếm, đúng đại lượng quyết định A* có lợi hay không.

![Hình 4.4. Mức quan trọng đặc trưng (random forest, Hà Nội mở rộng)](figures/importance_ha_noi_big.png)

### 4.9. Phụ lục: ALT và bài học về độ đa dạng portfolio

Nhóm cài thêm **ALT** (A* với heuristic landmark hai chiều ở Mục 3.5) để trả lời câu hỏi "sao không dùng thuật toán mạnh hơn?". ALT được kiểm chứng đúng đắn (0 sai lệch trên 1.000 truy vấn) và đo trên 116k.

**Bảng 4.7.** Tổng thời gian 3.000 truy vấn ở 116k khi thêm ALT.

| Thuật toán | Tổng thời gian | Ghi chú |
|---|---:|---|
| Dijkstra | 12.148 ms | |
| A* | 8.011 ms | baseline của portfolio 3 thuật toán |
| Bidirectional | 8.554 ms | |
| **ALT** | **1.566 ms** | nhanh 5,1× so với A*, thắng 97,6% truy vấn |

![Hình 4.5. Thêm ALT làm headroom của bài toán chọn sụp từ 19,3% xuống 0,4%](figures/alt_portfolio.png)

Khi thêm ALT, oracle của portfolio 4 thuật toán là 1.560 ms, tức **oracle / luôn-ALT = 1,004**: headroom sụp từ **19,3% xuống 0,4%**. Một thuật toán áp đảo làm bài toán chọn gần như biến mất.

Đây không phải thất bại mà là **kết luận có cơ chế**: giá trị của algorithm selection tỉ lệ với **độ đa dạng** của portfolio. Ba thuật toán giáo trình tuy yếu hơn ALT nhưng tương đối ngang sức, nên chọn đúng giữa chúng có ý nghĩa; thêm một thuật toán vượt trội thì câu hỏi "chọn cái nào" trở nên tầm thường. Hệ quả thực tiễn: nếu mục tiêu là tốc độ tuyệt đối, hãy cài ALT; nếu mục tiêu là nghiên cứu *khi nào việc chọn có lợi*, portfolio phải được thiết kế để không có thuật toán nào áp đảo.

### 4.10. Chi phí suy luận

Chi phí quyết định đo trực tiếp trên ONNX Runtime, một dòng, CPU đơn luồng, trung vị của 7 vòng × 300 lần:

**Bảng 4.8.** Độ trễ suy luận một dòng (µs).

| Mô hình | ONNX một dòng | Batch 256 dòng / dòng |
|---|---:|---:|
| Logistic Regression | 29,1 | 0,9 |
| Random Forest 50 cây | 28,2 | 1,6 |
| Random Forest 100 cây | 31,9 | 2,5 |
| Random Forest 400 cây | 43,7 | 6,3 |
| **MLP 64–32 (triển khai)** | **48,1** | **1,8** |

Hai quan sát. Thứ nhất, **độ trễ gần như không phụ thuộc kích thước mô hình**: RF 50 cây và RF 400 cây chỉ chênh 15 µs, vì chi phí gọi ONNX Runtime (~27–30 µs) chiếm phần lớn. Vì vậy giảm số cây – khuyến nghị ban đầu của một reviewer – **không** cải thiện đáng kể net speedup; nhóm đã kiểm chứng và báo cáo lại. Thứ hai, chạy theo lô hạ chi phí xuống 1–6 µs/dòng, tức gần như miễn phí so với thời gian tìm đường.

### 4.11. Demo

Demo chạy thật ba thuật toán trên bản đồ offline, gọi đúng binary benchmark, và áp đúng cấu hình đóng băng: MLP ONNX, cổng 10 km, 51 µs.

![Hình 4.6. Truy vấn dưới cổng: không gọi mô hình, dùng thuật toán cố định tốt nhất](figures/demo_gated.png)

![Hình 4.7. Truy vấn trên cổng: MLP chọn A* với độ tin cậy 77%](figures/demo_ha_noi.png)

Hai ảnh cho thấy đúng hai nhánh của chính sách. Ở truy vấn 8,30 km (dưới cổng), hệ thống không gọi mô hình, chạy Bidirectional và ghi rõ chi phí quyết định ~3 µs. Ở truy vấn 18,58 km, hệ thống gọi MLP, mô hình chọn A* với 77% và A* thắng thật (1,16 ms so với 10,6 ms của Dijkstra).

---

## CHƯƠNG 5. THẢO LUẬN

### 5.1. Ba chế độ của bài toán chọn thuật toán

Kết quả cho phép phát biểu một quy tắc định lượng:

1. **Truy vấn rẻ (dưới ~1 ms):** chi phí quyết định lớn hơn phần lợi tiềm năng. Chọn thuật toán không có lãi; nên dùng luật cố định. Đây là trường hợp của Đà Nẵng và Hà Nội.
2. **Truy vấn đắt vừa (2–10 ms):** headroom lớn, chi phí quyết định nhỏ tương đối. Chọn thuật toán có lãi rõ. Đây là trường hợp của Hà Nội mở rộng: +8,2% tổng thời gian, +12,3% p95.
3. **Truy vấn rất đắt nhưng ít lựa chọn (>10 ms):** chi phí quyết định không đáng kể, nhưng headroom co lại vì một thuật toán đã gần tối ưu. Vẫn có lãi nhưng ít hơn: Bắc Bộ +6,2%.

Quy tắc này giải thích vì sao đường cong không đơn điệu, và cho người thiết kế hệ thống một tiêu chí đo được trước khi quyết định có cài bộ chọn hay không: **đo headroom và thời gian truy vấn trung bình trước, rồi so với chi phí quyết định**.

### 5.2. Vì sao lợi ích khiêm tốn ở quy mô nhỏ

Ba nguyên nhân cộng lại:

- **Thời gian tìm đường nhỏ.** Ở 24k đỉnh, median chỉ 0,67 ms; 51 µs là 7,6%.
- **Headroom nhỏ.** Oracle chỉ 1,104 vì ba thuật toán tương đối ngang nhau trên mạng đô thị nhỏ.
- **Nhiễu đo cùng bậc với tín hiệu.** Chênh lệch giữa các thuật toán ở nhiều truy vấn dưới 0,1 ms, trong khi nhãn có thể đổi khi chia đôi số lần đo (7–8%).

Ở quy mô lớn, cả ba nguyên nhân đảo chiều: truy vấn đắt hơn, headroom lớn hơn, và nhiễu tương đối nhỏ hơn.

### 5.3. Bài học từ ALT: portfolio quyết định giá trị của bộ chọn

Kết quả ALT (Mục 4.9) là bài học quan trọng nhất về mặt phương pháp. Một bộ chọn chỉ có ý nghĩa khi các lựa chọn **so kè được với nhau**. Nếu portfolio có một thuật toán áp đảo, câu hỏi "chọn cái nào" trở nên tầm thường và mọi công sức mô hình hoá đều vô nghĩa. Điều này đúng cả với portfolio thương mại: khi một engine đã dùng CH/MLD, việc chọn giữa các biến thể gần như không còn đất.

### 5.4. Hạn chế

1. **Không chuyển giao giữa các thành phố.** Mô hình phải huấn luyện lại theo đồ thị; net speedup khi chuyển giao dưới 1,0 ở mọi hướng.
2. **Portfolio chỉ gồm ba thuật toán cơ bản.** ALT nhanh hơn 5,1× nhưng làm headroom sụp còn 0,4%, nên không thể vừa có ALT vừa có bài toán chọn. Các thuật toán công nghiệp (CH, MLD, CRP) không nằm trong phạm vi.
3. **Chỉ đo trên một máy, đơn luồng.** Số tuyệt đối sẽ khác trên CPU khác; kết luận định tính (chi phí quyết định là hằng số, lợi ích phụ thuộc headroom) giữ nguyên.
4. **Trọng số là chiều dài, chưa phải thời gian đi.** Chưa mô hình hoá giờ cao điểm, tốc độ theo loại đường; đây là hướng mở rộng tự nhiên và sẽ làm phân bố nhãn thay đổi.
5. **Cơ cấu truy vấn do nhóm thiết kế (30/40/30).** Tỉ lệ này ảnh hưởng trực tiếp đến net speedup tổng; báo cáo có tách theo tầng để người đọc tự cân lại.
6. **Chưa có baseline thương mại.** So sánh với OSRM/GraphHopper theo cùng bộ truy vấn là việc nên làm nhưng vượt phạm vi một đồ án 2 tín chỉ.

### 5.5. Hướng phát triển

- **Trọng số theo thời gian** (giờ cao điểm, loại đường) và kiểm tra liệu kết luận về headroom có giữ nguyên.
- **Bộ chọn theo chi phí dự đoán** thay vì cổng khoảng cách: dự đoán thời gian của thuật toán cố định rồi chỉ gọi mô hình khi vượt ngưỡng ms.
- **Portfolio có ALT nhưng giới hạn**: ví dụ chỉ bật ALT cho truy vấn rất dài, giữ A*/Bidirectional cho phần còn lại — bài toán chọn trở lại có nghĩa.
- **Batch serving** cho bài toán $k$ nguồn × $m$ đích (điểm hẹn nhóm), nơi chi phí quyết định trên mỗi truy vấn giảm xuống 1–2 µs.

---

## KẾT LUẬN

Đề tài đặt câu hỏi: liệu một mô hình học máy nhẹ có thể chọn thuật toán tìm đường nhanh nhất cho từng truy vấn, và lợi ích đó có bền không. Câu trả lời, dựa trên 20.000 truy vấn và bốn đồ thị từ 24.576 đến 297.114 đỉnh, là **có, nhưng có điều kiện**.

**Kết quả chính.**

1. **Bộ benchmark tái lập** cho ba thuật toán trên bốn đồ thị OSM Việt Nam, 3.000 truy vấn huấn luyện và 2.000 truy vấn holdout mỗi đồ thị, 11 lần đo, 0 sai lệch khoảng cách trên 20.000 truy vấn.
2. **Mô hình chọn thuật toán** (MLP 64–32, 38 đặc trưng) đạt net speedup **1,089×** ở 116k và **1,066×** ở 297k trên tập holdout độc lập, tương ứng giảm **8,2%** và **6,2%** tổng thời gian, cải thiện p95 **12,3%** và **9,2%**, khai thác **42%** và **54%** headroom oracle.
3. **Ở quy mô nhỏ, bộ chọn hoà** (0,991× và 1,005×), không có lãi – và báo cáo nói thẳng điều đó.
4. **Cổng quyết định 10 km** là cơ chế then chốt: nó giữ median gần như không đổi (−0,4% thay vì −9,5%) trong khi vẫn giữ phần lớn lợi ích ở đuôi.
5. **Chuyển giao thất bại** (0,82–0,96×), nên mô hình phải huấn luyện theo từng đồ thị; đóng góp có thể chuyển giao là quy trình, không phải trọng số.
6. **ALT nhanh hơn 5,1×** nhưng làm headroom sụp từ 19,3% xuống 0,4% – bằng chứng định lượng rằng giá trị của algorithm selection tỉ lệ với độ đa dạng của portfolio.

**Bài học phương pháp.** Ba lỗi đã được sửa trong quá trình làm và đều đáng ghi lại: (i) trung bình tỉ số không phải thước đo chi phí hệ thống; (ii) cận dưới landmark một chiều sai trên đồ thị có hướng; (iii) chọn baseline theo "thắng nhiều truy vấn" khác với chọn theo tổng thời gian, và hai lựa chọn này dẫn tới kết luận khác nhau. Mỗi lỗi đều được phát hiện bằng kiểm chứng độc lập chứ không bằng cảm nhận.

**Giá trị thực tiễn.** Với một hệ thống định tuyến, kết quả cho một quy tắc ra quyết định: đo thời gian truy vấn trung bình và headroom trước; nếu truy vấn dưới ~1 ms, đừng cài bộ chọn học máy; nếu trên ~2 ms và headroom lớn, bộ chọn có lãi và nên dùng cổng theo chi phí để bảo vệ median. Quy tắc này không phụ thuộc vào thành phố cụ thể.
