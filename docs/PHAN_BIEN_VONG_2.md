# ROUTEPICK — PHẢN BIỆN VÒNG 2 (dành cho hai reviewer AI tranh luận)

> **Cách dùng file này.** Đây là vòng phản biện thứ hai của cùng một đồ án. Bạn (reviewer) đã
> từng cho ý kiến ở vòng 1; một AI khác cũng đã cho ý kiến độc lập. File này:
> (1) tóm tắt **cả hai** ý kiến vòng 1 để bạn thấy bên kia đã nói gì,
> (2) cập nhật **dữ kiện mới** sau khi nhóm sửa theo phản biện,
> (3) nêu **6 nghi ngờ** của người thực hiện,
> (4) đặt **8 câu hỏi** cần hai bên tranh luận và chốt.
>
> Ngày: 23/11/2026. Hạn nộp: 30/11/2026 (còn 7 ngày). Đề cương đã được duyệt, không đổi đề tài.
> **AI4Life đã bị loại — không còn là ràng buộc, đừng nhắc lại.**

---

## PHẦN 0. Tóm tắt trong 12 dòng

1. Đề tài: chọn thuật toán tìm đường **theo từng truy vấn** (Dijkstra / A* / Bidirectional) trên mạng OSM Việt Nam.
2. Bản v1 báo cáo speedup 1,123× / 1,166×. **Hai reviewer độc lập đều chỉ ra con số này sai cách tính** (baseline chọn theo tổng thời gian nhưng metric lại là trung bình tỉ số; chưa trừ chi phí suy luận).
3. Nhóm đã sửa: metric mới (tổng thời gian, net, median, p95, CI bootstrap theo cặp), landmark hợp lệ trên đồ thị có hướng, đặc trưng bất biến hoán vị, và làm **scaling study**.
4. Kết quả đúng: net speedup **0,992×** (24k đỉnh), **1,017×** (51k), **1,130×** (116k). Oracle 1,095 / 1,108 / 1,193.
5. Nghĩa là: bộ chọn **không có lãi ở đồ thị nhỏ**, hoà ở trung bình, **có lãi rõ ở 116k** (CI không chứa 1,0), ăn **67%** khoảng cách tới oracle.
6. Ở 116k: median chậm hơn A* 3,2% nhưng **p95 nhanh hơn 18,6%** và tổng nhanh hơn 13,0%.
7. Thuật toán cố định tốt nhất **đổi theo quy mô**: Bidirectional ở 24–51k, A* ở 116k — bằng chứng cho tiền đề của đề tài.
8. Chi phí quyết định ~**30 µs/lần gọi single** (ONNX Runtime floor, gần như không phụ thuộc số cây), **0,6–9 µs/dòng khi chạy lô**.
9. Đang dựng thêm **đồ thị 297k đỉnh** (Bắc Bộ) để kiểm chứng xu hướng ở mốc tiếp theo.
10. Đang cài **ALT** (A* + landmark) làm thuật toán thứ tư — nhưng đây là chỗ nhóm nghi ngờ nhất.
11. Mọi thứ đã commit; pipeline tái lập được bằng script.
12. Cần hai reviewer chốt: **có nên thêm ALT không, có nên đẩy lên 300–500k không, và nên lấy metric nào làm headline**.

---

## PHẦN 1. Ý KIẾN VÒNG 1 — HAI BÊN ĐÃ NÓI GÌ

> Hai file gốc được đính kèm. Dưới đây là bản tóm tắt trung thực, giữ nguyên các con số và
> khuyến nghị, để bên này đọc được bên kia. Ký hiệu: **R1** = file “đánh giá phản biện và kế
> hoạch 8 ngày”; **R2** = file “đánh giá phản biện & kế hoạch cải thiện 6 ngày”.

### 1.1. R1 (kế hoạch 8 ngày) — các điểm chính

**Đánh giá.** “Đạt thì chắc. Tốt thì có nếu số liệu được sửa. Ấn tượng không cần thêm thuật toán,
chỉ cần số liệu không bị bắt bẻ và có bằng chứng rằng lợi ích tăng theo kích thước đồ thị.”

**Hai vấn đề lớn.**
- (a) **Baseline bị chọn nhầm**: bảng lấy Bidirectional = 1,000 làm mốc, nhưng “luôn A*” đạt
  1,056 / 1,109, nên A* mới là đối thủ mạnh. Tính lại: RF so với A* chỉ còn **+6,3% / +5,1%**;
  khoảng cách tới oracle đã lấp so với A* là **36% / 36%** (không phải 50–55%).
- (b) **Chưa trừ chi phí mô hình**: 40 µs ≈ 5–6% runtime; ước lượng thô Đà Nẵng còn **~0,6%**
  lợi ích ròng so với A*.

**Kế hoạch đề xuất (mốc cứng: đóng băng thí nghiệm sau 27/11, nộp 30/11).** Bốn việc:
tính lại bảng với baseline A* + speedup ròng + CI theo cặp; **phiên đo thứ 2 + 2.000 truy vấn mới
làm tập kiểm tra độc lập**; **scaling study** với đồ thị 100–150k đỉnh; **hybrid** (dưới 0,8 km
dùng Dijkstra, không gọi model) + demo tăng 5 → 9 lần đo.

**Không nên làm (theo R1).** Thêm ALT (đổi mọi bảng, có thể làm co lợi ích ngay trước hạn);
calibration isotonic (không đổi bản chất xác suất “mềm”); hyperparameter search; thêm thành phố.

**Tám lỗi phương pháp có thể bị bắt.** (1) chọn model và báo cáo trên cùng CV; (2) trung bình tỉ số
cho trọng số bằng nhau giữa truy vấn 50 µs và 5 ms; (3) cross-city chưa hơn A* (ĐN→HN 1,118 so với
A* ở HN 1,109; HN→ĐN 1,073 so với 1,056 — CI chứa mức của A*); (4) **“cận dưới” landmark sai trên
đồ thị có hướng** — chỉ `max(0, d(L,t)−d(L,s))` là hợp lệ, cần Dijkstra trên đồ thị đảo; (5) trọng
số haversine là đúng, nhưng phải kiểm tra **gộp chuỗi bậc 2 có cộng dồn hay không**; (6) chia đôi
11 lần đo chỉ bắt nhiễu ngẫu nhiên, không bắt trôi theo phiên; (7) đừng đưa fallback Dijkstra
(1,493) lên headline; (8) Wilcoxon với N = 1.000 ít thông tin, CI theo cặp tốt hơn.

**Cách kể chuyện.** Dùng “per-query algorithm selection”, không dùng “workload-aware routing”.
Accuracy 60% không đặt ở slide đầu; nhấn regret. Câu trả lời “1 ms thì tiết kiệm gì” phải trung
thực: “ở quy mô 25–50k đỉnh, chênh lệch tuyệt đối chỉ trăm micro-giây… lợi ích ròng tăng theo
kích thước đồ thị”.

### 1.2. R2 (kế hoạch 6 ngày) — các điểm chính

**Đánh giá.** “Tốt (8,0–8,5/10) về kỹ thuật, chưa chạm 9,0+ vì còn vết nứt khoa học.” Khen:
benchmark C++17 CSR, 0 sai lệch đường đi, đặc trưng không rò rỉ dùng chung train/API, ONNX kéo
28–70 ms xuống 40 µs, hệ sinh thái sản phẩm hoàn chỉnh.

**Sáu lỗ hổng.**
1. **Mâu thuẫn baseline/công thức speedup** — giống R1, và chỉ thêm: trung bình tỉ số bị méo bởi
   ngoại lệ; đề xuất **Total-time speedup**, **Geometric-mean speedup**, và định nghĩa baseline
   theo đúng metric đó.
2. **Chưa có Net Speedup** — cộng 43 µs vào thời gian; cảnh báo net có thể tiệm cận 1,00 hoặc âm;
   đề xuất **giảm RF 400 → 50–100 cây** để hạ latency ONNX.
3. **Bất đẳng thức tam giác sai trên đồ thị có hướng** — giống R1, kèm công thức đề xuất và
   gợi ý thêm 8 lần Dijkstra ngược.
4. **Landmark mất bất biến hoán vị khi cross-city** — `lb_0..lb_7` ở hai thành phố không tương ứng;
   đề xuất **sắp xếp giảm dần** hoặc chỉ giữ thống kê bất biến. Dự đoán “nhiều khả năng sửa nhỏ này
   đẩy cross-city tăng đáng kể”.
5. **Rủi ro Haversine sau gộp bậc 2** — nếu tính haversine giữa hai đầu mút cuối thì sai hình học;
   nếu cộng dồn từng đoạn thì an toàn.
6. **Thiếu kiểm định cặp** — đề xuất **Wilcoxon signed-rank** + p-value + tỉ lệ thắng/hoà/thua;
   và chứng minh nhân quả cross-city bằng cách so HN lõi vs HN mở rộng.

**Kế hoạch ưu tiên (6 ngày).** Ngày 1 sáng: chốt thủ tục + kiểm tra Haversine; Ngày 1 chiều: sửa
metric + Net Speedup + giảm cây + sửa landmark; Ngày 2: mở rộng Hà Nội 100–150k; Ngày 3: tăng mẫu
1.000 → 3.000 + learning curve; Ngày 3 chiều: Wilcoxon + cost-sensitive + demo 5 → 9 lần; Ngày 4–5:
xuất lại hình/bảng/báo cáo/slide; Ngày 6: đóng băng + diễn tập.

**Không nên làm (theo R2).** ALT (rủi ro vỡ tiến độ); bỏ học sâu; không thêm thành phố.

**Kể chuyện.** Ba slide: (1) “No single algorithm wins” theo dải khoảng cách; (2) “End-to-end
speedup & inference cost” với Net Speedup + p-value; (3) “What drives performance & generalization”
ghép ablation với cross-city.

### 1.3. Hai bên đồng thuận gì

| Điểm | R1 | R2 |
|---|---|---|
| Baseline/metric sai, phải tính lại | ✓ | ✓ |
| Phải có net speedup (trừ chi phí) | ✓ | ✓ |
| Landmark sai toán trên đồ thị có hướng | ✓ | ✓ |
| Sửa bất biến hoán vị landmark | (ngụ ý) | ✓ (nhấn mạnh) |
| Scaling study là việc quan trọng nhất | ✓ | ✓ |
| Hybrid Dijkstra cho truy vấn ngắn | ✓ | (không nhắc) |
| **Không** thêm ALT | ✓ | ✓ |
| **Không** calibration isotonic | ✓ | (lại đề xuất calibration!) |
| Tăng mẫu lên 3.000 | (không nhắc) | ✓ |
| Tập kiểm tra độc lập / phiên đo 2 | ✓ | (ngụ ý qua Wilcoxon) |
| Accuracy không lên slide đầu | ✓ | ✓ |
| AI4Life là rủi ro | ✓ | ✓ (đã hết hiệu lực) |

### 1.4. Hai bên khác nhau gì

| Điểm | R1 | R2 |
|---|---|---|
| Kiểm định | CI bootstrap theo cặp (Wilcoxon ít thông tin) | **Wilcoxon** + p-value |
| Selective | bỏ calibration, dùng hybrid | **isotonic calibration** + cost-sensitive |
| Cross-city | chỉ nói “giữ lợi ích so với Bidirectional”, đừng claim hơn A* | chứng minh nhân quả bằng HN lõi vs HN mở rộng |
| Thời lượng kế hoạch | 8 ngày, đóng băng sau 27/11 | 6 ngày, chia theo buổi |
| ALT | không | không |

---

## PHẦN 2. NHỮNG GÌ ĐÃ LÀM SAU VÒNG 1

| Việc | Trạng thái | Ghi chú |
|---|---|---|
| Sửa công thức/baseline | **Xong** | `ml/policy_report.py`: tổng thời gian, geometric mean, trung bình tỉ số (để đối chiếu), CI bootstrap theo cặp, W/T/L |
| Net speedup (trừ 30 µs) | **Xong** | đo ONNX thật, không ước lượng |
| Landmark hợp lệ | **Xong** | 16 landmark, tính **cả hai chiều**; `max(lb/d) = 1,0000`, độ chặt trung vị 95% |
| Bất biến hoán vị | **Xong** | sắp giảm dần từng truy vấn + aggregate |
| Giảm số cây | **Xong** | quét 50/100/200/400 cây + đo latency: **không khác biệt đáng kể** (xem §3.3) |
| Tăng mẫu 3.000 | **Xong** | cả ba dataset đều 3.000 truy vấn, cùng giao thức |
| Scaling study | **Xong một phần** | 24k / 51k / 116k đã có; **297k đang chạy** |
| Tập kiểm tra độc lập / phiên 2 | **Chưa** | dự kiến làm nếu chốt hướng |
| Wilcoxon | **Chưa** | đang dùng CI bootstrap theo cặp |
| ALT | **Đang cài** | code đã viết, chưa benchmark; đây là điểm nghi ngờ D1 |
| AI4Life | **Đã bỏ** | đội bị loại, không còn ràng buộc |

---

## PHẦN 3. DỮ KIỆN MỚI (quan trọng nhất — hai bên cần đọc kỹ)

### 3.1. Kết quả đúng, cùng giao thức 3.000 truy vấn

| Dataset | Đỉnh | Cố định tốt nhất (theo tổng thời gian) | Policy | **Net speedup** | CI 95% | Median Δ | p95 | Oracle | Ăn oracle |
|---|---:|---|---|---:|---|---:|---:|---:|---:|
| Đà Nẵng | 24.576 | Bidirectional | MLP + hybrid | 0,992 | [0,985; 1,001] | **+6,8%** | 2,12 vs 2,09 ms | 1,095 | âm |
| Hà Nội | 50.909 | Bidirectional | MLP + hybrid | 1,017 | [1,008; 1,026] | **+1,9%** | 3,87 vs 3,84 ms | 1,108 | 16% |
| Hà Nội mở rộng | 116.073 | **A\*** | HistGB/MLP | **1,130** | [1,108; 1,152] | −3,2% | **9,70 vs 11,91 ms (−18,6%)** | 1,193 | **67%** |

Ghi chú: “Median Δ” dương = nhanh hơn baseline; p95 là của policy so với baseline.

### 3.2. Bốn quan sát có thể đổi cách kể chuyện

1. **Lợi ích là hàm của quy mô**, không phải hằng số: −0,8% → +1,7% → +13,0%.
2. **Thuật toán cố định tốt nhất đổi theo quy mô**: Bidirectional ở 24–51k, A* ở 116k. Đây là
   bằng chứng thực nghiệm cho tiền đề “không lựa chọn cố định nào đúng mọi nơi”.
3. **Đánh đổi median ↔ đuôi**: ở 116k median chậm hơn 3,2% nhưng p95 nhanh hơn 18,6%.
4. **Chi phí quyết định là hằng số ~30 µs** ở chế độ single (ONNX Runtime overhead), gần như
   không phụ thuộc kích thước mô hình: RF 50 cây 29 µs, RF 400 cây 46 µs, logistic 27 µs.
   Khi chạy lô 256 dòng: **0,6–9 µs/dòng**, đẩy net lên ~1,10 ở 116k.

### 3.3. Quét mô hình (116k, 3.000 truy vấn)

| Mô hình | Accuracy | ONNX single | Net single | Net batch 256 | Median Δ |
|---|---:|---:|---:|---:|---:|
| Logistic | 0,752 | 24 µs | 0,973 | 0,981 | −13,2% |
| RF 50 | 0,861 | 27 µs | **1,086** | **1,097** | −5,6% |
| RF 100 | 0,861 | 30 µs | 1,083 | 1,095 | −5,5% |
| RF 400 | 0,864 | 36 µs | 1,085 | 1,098 | −6,4% |
| HistGB (không export ONNX được) | 0,864 | — | **1,130** | — | −3,2% |
| Ensemble HGB+MLP+RF | — | — | 1,1296 | — | — |

Hai điều đáng chú ý: (a) ensemble không cải thiện; (b) HistGB tốt hơn RF ~4 điểm phần trăm net
nhưng **không xuất được ONNX** với phiên bản skl2onnx hiện tại (lỗi `boolean in ints`), nên chỉ
dùng offline; MLP là lựa chọn triển khai (1,122, xuất được).

### 3.4. Những gì đã bị bác bỏ bằng số

- **Luật khoảng cách** (xa → A*, gần → Bidirectional): 1,001 / 0,988 — vô dụng.
- **Hồi quy chi phí** (dự đoán log runtime rồi argmin): 0,930–1,108 — kém hơn phân loại.
- **Luật 3 điều kiện tune grid** (Dijkstra < 0,8 km; A* khi `lb/euclid` đủ chặt): trần ~1,005–1,017.
- **Giảm số cây**: không cải thiện net vì latency bị chi phối bởi overhead gọi ONNX, không phải tính toán.

---

## PHẦN 4. NGHI NGỜ CỦA NGƯỜI THỰC HIỆN (cần hai bên phán)

**D1. Có nên đưa ALT vào portfolio chính không?**
Code ALT đã viết (A* với heuristic landmark hai chiều). Rủi ro: ALT thường thắng 60–80% truy vấn
dài, làm **khoảng cách oracle co lại** → giá trị của bộ chọn giảm, đúng như cả hai reviewer cảnh báo.
Nhưng nếu không có ALT, portfolio bị coi là “ba thuật toán giáo trình”. Câu hỏi: đưa ALT vào
**portfolio chính** (và chấp nhận rủi ro kể chuyện), hay chỉ làm **thí nghiệm phụ lục** để chứng
minh “khi portfolio mạnh hơn, headroom giảm”, hay **bỏ hẳn**?

**D2. Có nên đẩy lên 300–500k đỉnh không?**
Đồ thị 297k đang benchmark. Nếu xu hướng tiếp tục (+15–20% net), đây là kết quả mạnh nhất của đồ án.
Nếu A* mất lợi thế và Bidirectional thắng lại, con số có thể xấu hơn 116k. Khi đó có nên **báo cáo
trung thực cả 4 mốc** hay chỉ giữ 116k làm headline và đưa 297k vào phụ lục?

**D3. Câu chuyện “lợi ích phụ thuộc quy mô” có đủ mạnh cho một đồ án chuyên ngành không?**
Nó trung thực và có số, nhưng nghĩa là ở quy mô “một thành phố bình thường” (25–50k đỉnh) bộ chọn
gần như hoà. Hội đồng có thể coi đó là thất bại. Có nên bổ sung một trục thứ hai — **chế độ batch**
(ma trận k × m cho bài toán tìm điểm hẹn) — để có trường hợp lợi ích rõ ngay ở quy mô nhỏ không?

**D4. Dữ liệu: bao nhiêu là đủ?**
Người dùng sẵn sàng treo máy chạy hàng triệu truy vấn. Nhưng đường cong học đã bão hoà ở ~3.000
mẫu. Tăng lên 10k–100k có làm thay đổi kết luận không, hay chỉ nên dùng thêm dữ liệu để ước lượng
**p99/đuôi** và các **vùng hiếm** (truy vấn rất dài, vùng ven)?

**D5. Kết quả âm ở đồ thị nhỏ nên xử lý thế nào?**
Coi nó là **phát hiện chính** (“bộ chọn chỉ có lãi khi đồ thị đủ lớn — bọn em xác định điểm giao”),
hay đẩy vào limitations và chỉ nói về 116k?

**D6. Metric nào làm headline?**
Tổng thời gian (throughput), p95 (trải nghiệm), hay median? Ba cái cho ba câu chuyện khác nhau,
và ở 116k chúng **ngược chiều nhau** (median −3,2%, p95 +18,6%, tổng +13,0%).

---

## PHẦN 5. TÁM CÂU HỎI CẦN HAI BÊN TRANH LUẬN VÀ CHỐT

Trả lời ngắn, có ưu tiên, và **nói rõ chỗ nào bạn phản đối reviewer kia**.

1. Với bộ số mới (0,992 / 1,017 / 1,130), mức đạt bây giờ là gì (thang 10)? Còn thiếu gì để lên
   9,0+ mà **không** phải thêm thuật toán?
2. **D1 — ALT**: đưa vào portfolio chính, chỉ phụ lục, hay bỏ? Nêu tiêu chí quyết định (ví dụ:
   ALT phải thắng dưới X% truy vấn thì mới giữ headroom).
3. **D2 — 297k/500k**: nếu kết quả xấu hơn 116k thì báo cáo thế nào? Có nên đặt cược vào scaling
   hay dừng ở 116k?
4. **D3/D6 — cách kể**: nên lấy tổng thời gian, p95, hay một **cặp metric** làm headline? Viết
   giúp 1 câu mở đầu cho phần kết quả, dùng đúng bộ số này.
5. **D5 — kết quả âm ở 25–51k**: nên đặt ở đâu trong báo cáo và trả lời thế nào khi bị hỏi
   “vậy với thành phố bình thường thì sao?”.
6. **Kiểm định**: chốt dùng CI bootstrap theo cặp hay Wilcoxon (hai bên đang khác nhau)? Có cần
   thêm tập kiểm tra độc lập 2.000 truy vấn không, hay dùng cross-validation lặp lại?
7. **Rủi ro Haversine sau gộp bậc 2**: code hiện dùng `length` do pyrosm trả về (đã cộng dồn theo
   chuỗi) chứ không tính lại haversine giữa hai đầu mút. Như vậy có đúng là admissible và đúng
   hình học không? Cần ghi gì trong báo cáo để không bị bắt lỗi?
8. **Bất đồng calibration**: R1 nói bỏ calibration, R2 nói làm isotonic. Với dữ liệu này (RF/MLP
   “mềm”, coverage tụt nhanh khi τ tăng), bên nào đúng và vì sao? Nếu làm, làm ở mức nào (chỉ
   đường cong risk–coverage, hay dùng trong demo)?

---

## PHẦN 6. RÀNG BUỘC VÀ ĐIỀU KHÔNG MUỐN ĐỀ XUẤT LẠI

- Còn **7 ngày**; đóng băng thí nghiệm **27/11**, nộp **30/11**. Sau 27/11 chỉ được sửa chữ.
- Không đổi đề tài, không thu thập dữ liệu mới, không API trả tiền, không LLM/học sâu.
- Không cần cải thiện UI (đã chốt, font tiếng Việt tự host, chạy offline).
- AI4Life đã bị loại — **đừng nhắc lại**.
- Nếu đề xuất thêm thuật toán, phải nêu rõ **chi phí cài đặt + benchmark lại + rủi ro làm co
  headroom**, và ước lượng giờ.
- Ưu tiên đề xuất **tính lại từ dữ liệu đã có** hơn là chạy thí nghiệm mới.

---

## PHẦN 7. PHỤ LỤC — nơi tra số

| Nội dung | Đường dẫn |
|---|---|
| Kết quả chốt + diễn giải | `docs/results/RESULTS_FINAL.md` |
| Bảng scaling | `docs/results/scaling_summary.md`, `docs/figures/scaling.png` |
| Policy từng dataset | `docs/results/policy_{da_nang,ha_noi,ha_noi_big}_3k.json` |
| Quét mô hình | `docs/results/sweep_*.json` |
| Nhật ký thí nghiệm | `docs/experiments.md` |
| Báo cáo (bản cũ, sẽ viết lại) | `docs/BAO_CAO_RoutePick.md` |

*Hết file. Hai reviewer trả lời theo thứ tự 8 câu ở Phần 5, càng cụ thể càng tốt; chỗ nào bất đồng
thì nói thẳng.*
