# BỘ CÂU HỎI – ĐÁP ÁN BẢO VỆ (v2, chuẩn bị cho diễn tập)

Mục đích: tập trả lời miệng, không đọc lại báo cáo. Mỗi câu trả lời dưới **45 giây**, luôn kèm **ít nhất một con số** từ `docs/results/RESULTS_FINAL_V2.md` và `docs/results/RESULTS_FINAL.md`.

---

## Ba câu khó nhất (phản biện cốt lõi)

### 1. "Có ALT rồi thì bộ chọn của nhóm có nghĩa gì?"

> Trong portfolio có `alt_fresh`, bộ chọn ML **không có đất diễn**: trên `hold2` động (6 tổ hợp), `alt_fresh` nhanh gấp **5,33×–7,69×** A\*, và bộ chọn ML trên Portfolio 5 chỉ đạt **0/6** tổ hợp `net > 1` (`0,942–0,989` với cổng `G2`). Ở v1 tĩnh (116k), thêm ALT làm headroom sụp từ **19,3%** xuống **0,4%**, ngay cả oracle hoàn hảo chịu 51 µs cũng lỗ (**0,973**).
> Giá trị của RoutePick nằm ở chế độ **không duy trì chỉ mục landmark (Portfolio 3)** và đóng góp cốt lõi là xác định ranh giới thực nghiệm: khi một thuật toán thống trị, headroom sụp nhỏ hơn chi phí quyết định nên lợi ích ròng chắc chắn âm.
>
> **Nếu hỏi tiếp "sao không bỏ ML, dùng thẳng ALT?"**: ALT đòi hỏi bảng landmark còn tươi trên đúng bộ trọng số đang dùng. Dưới giờ cao điểm toàn cục (`tpeak`), `alt_stale` mất độ chặt cận dưới (`lb/d` tụt còn `0,500–0,540`) và **chậm hơn Bidirectional 1,59×–1,87×**. Nếu hệ thống cập nhật lại được landmark (mất `1,45–7,09 s`, hoà vốn sau `1.759–3.563` truy vấn) thì nên dùng ALT; còn nếu chạy không chỉ mục thì dùng bộ chọn ML có cổng.

### 2. "Vậy đóng góp là gì khi đồ thị nhỏ thì lỗ?"

> Đóng góp là **xác định định lượng điều kiện sử dụng bộ chọn**: `net > 1 ⇔ φh > ρ`, với `h` là headroom, `φ` là phần mô hình khai thác, `ρ` là tỉ lệ chi phí quyết định trên thời gian truy vấn.
> Trên `hold2` v2 với 7 vùng hoạt động (chi phí nghiêm ngặt `108,8 + 3,1 µs` và headline bảo thủ), ranh giới quy mô lộ rất rõ: **4/4 vùng ≤ 51k đỉnh** đều `net ≤ 1` (`0,979–0,997`), còn **3/3 vùng > 80k đỉnh** đều đạt **`net > 1` với cận dưới CI 95% > 1** (`ho_chi_minh 1,041`, `ha_noi_big 1,040`, `vn_north 1,028`). Hệ thống thực tế có thể chạy 300 truy vấn mẫu thử (`P2`, độ chính xác quyết định **92,9%**) để biết trước có nên bật bộ chọn hay không.

### 3. "φ thay đổi theo quy mô thì khác gì phát biểu lại net?"

> Khác ở chỗ nó **tách được hai nguyên nhân**: chất lượng cổng và chất lượng mô hình. Ở v1, khi tách `φ` thành phần headroom nằm trong vùng cổng và phần mô hình khai thác được trong vùng đó: ở 24k–51k, 58–67% headroom vẫn nằm trong cổng nhưng mô hình chỉ lấy được **17–27%**; ở 116k–297k là **63%** với 80–95% headroom nằm trong cổng.
> Nhờ tách bạch này, sang v2 nhóm thay cổng cứng 10 km (`G1`) bằng cổng tuyến tính dự đoán chi phí (`G2`, `3,1 µs`), nâng trung bình `net` trên 7 đồ thị từ `0,9947` lên **`1,0089`** (hiệu **`+0,0142`**, CI `[+0,0121; +0,0163]`).

---

## Các câu chắc chắn bị hỏi (đã cập nhật v2)

### 4. "Vì sao baseline không phải Bidirectional?"

> Quy tắc chọn baseline `B_dev` là thuật toán cố định có **tổng thời gian nhỏ nhất trên tập `dev`** để cùng đơn vị với metric tổng thời gian và tránh chọn hậu nghiệm trên tập test. Trên 5/7 đồ thị (gồm Đà Nẵng, Hà Nội, Hải Phòng, Huế, TP.HCM), `B_dev` chính là **Bidirectional**.
> Riêng ở `ha_noi_big` (116k), tập `dev` v1 có lệch phiên đo bất đối xứng làm chậm `bidir` (`-31,4%` khi đo lại), khiến `B_dev = A*`, trong khi trên các tập đo sạch (`hold1`, `hold2`, `hold2u`) **`B_hold` thực tế là `Bidirectional`** (`4,514 s` vs `4,848 s` trên `hold2`). Do đó ở v2 (Quy tắc D6), nhóm công bố **cả hai baseline** và lấy số thấp hơn làm headline bảo thủ: trên `ha_noi_big`, net của v2 là **`1,117`** theo `B_dev (A*)` và **`1,040`** `[1,025; 1,056]` theo `B_hold (Bidirectional)` (v1 `hold1`: `1,089` vs `1,048`; `hold2u`: `1,070`).

### 5. "Vì sao không dùng trung bình tỉ số như các bài khác?"

> Vì trung bình tỉ số cho trọng số bằng nhau giữa truy vấn 50 µs và truy vấn 50 ms, đồng thời bỏ qua chi phí quyết định. Một mô hình cải thiện nhiều truy vấn ngắn nhưng làm chậm vài truy vấn dài vẫn có thể có trung bình tỉ số > 1 dù tổng thời gian máy chủ tăng lên. Metric chính của đề tài là **net speedup theo tổng thời gian** đã trừ đủ chi phí quyết định, kèm median và p95 để kiểm soát đuôi.

### 6. "Sao không dùng thuật toán công nghiệp (CH, MLD)?"

> Mục tiêu đề tài là nghiên cứu *khi nào bộ chọn theo truy vấn có lợi* trên một portfolio ngang sức không chỉ mục, không phải xây routing engine nhanh nhất. Thí nghiệm ALT là minh chứng trực tiếp cho giới hạn đó: khi có chỉ mục `alt_fresh` nhanh hơn A\* **5,33×–7,69×**, headroom sụp và bộ chọn ML lỗ ở **6/6** tổ hợp. CH/MLD còn thống trị mạnh hơn nữa và nằm ngoài phạm vi bộ chọn không chỉ mục.

### 7. "Mô hình có chuyển giao chéo thành phố được không?"

> Ở v1 thì **không** (`net = 0,820–0,962`, trung bình `0,900`), nhưng nguyên nhân là dùng 38 đặc trưng chứa đơn vị mét tuyệt đối (`V0`) và huấn luyện trên duy nhất một đồ thị nguồn.
> Sang v2, khi bỏ đơn vị mét tuyệt đối sang đặc trưng vô hướng + 4 đặc trưng ngữ cảnh đồ thị (`V2`, 23 cột), huấn luyện gộp LOGO trên 6 vùng nguồn và dùng cổng `G2`, kết quả đảo chiều: **`Z0`** đạt trung bình `0,994` (`hold2u: 1,010`), **`F100`** (100 truy vấn đích chỉ để chọn baseline mặc định, không huấn luyện lại MLP) đạt **`1,003`** (`hold2u: 1,012`), và **`F+(300)`** đạt **`1,008`** — gần như ngang khít mô hình trong-đồ-thị 3.000 truy vấn (`1,009`).

### 8. "Số liệu có bị chọn mô hình trên tập đánh giá không?"

> Không. Đề tài áp dụng quy trình đóng băng hai vòng độc lập:
> - **v1:** đóng băng `PIPELINE_FREEZE.md` + tag git `freeze-v1` + SHA256 trước khi sinh `hold1` (2.000 truy vấn, seed 2027); tái hiện lại ở v2 có độ lệch **`0,00000`** trên cả 4 đồ thị.
> - **v2:** toàn bộ lựa chọn đặc trưng (`V2`), họ mô hình (`MLP 64–32`), cổng (`G2`), chi phí (`108,83 + 3,10 µs`) chốt chỉ trên `dev`, đóng băng vào `ml/freeze_v2.json` và gắn tag **`freeze-v2`** khi chưa có bất kỳ file `hold2` nào trên đĩa; `hold2` (seed 3031) và `hold2u` (seed 3032) được chấm **đúng một lần duy nhất** bằng `scripts/final_eval_v2.py`.

### 9. "Cận dưới landmark có đúng trên đồ thị có hướng không?"

> Trên đồ thị có hướng phải dùng bất đẳng thức tam giác **hai chiều**: `max(0, d(L,t) − d(L,s), d(s,L) − d(t,L))`, không dùng trị tuyệt đối một chiều `|d(L,s) − d(L,t)|` vì có thể vượt khoảng cách thật và phá tính admissible. Kiểm chứng cho `max(lb/d) = 1,0000` và `verify` đạt **0 sai lệch** trên toàn bộ các truy vấn kiểm tra.

### 10. "Trọng số cạnh có admissible không?"

> Với trọng số chiều dài (`length` từ pyrosm), tỉ số `length / haversine` trên toàn bộ cạnh có giá trị nhỏ nhất **0,9994** (lệch dưới 0,06% do sai khác ellipsoid và hình cầu); `verify` cho **0 sai lệch** trên **20.000** truy vấn.
> Với trọng số thời gian động (`tpeak`, `tinc`) ở v2, `h-scale = 1 / v_max` (`0,047059 s/m` cho `tpeak` với `v_max = 76,5 km/h`; `0,04 s/m` cho `tinc` với `v_max = 90 km/h`) và kiểm tra `verify` cho **0 sai lệch** trên cả **6 tổ hợp** (1.000 truy vấn/tổ hợp × 5 thuật toán, dung sai `1e-6`).

### 11. "Chi phí quyết định 51 µs (v1) và 108,8 µs (v2) đo thế nào?"

> Đo thực tế trên CPU đơn luồng bằng ONNX Runtime (trung vị 7 vòng × 300 lần sau 50 warm-up). Ở v1: 48,1 µs ONNX + 3 µs trích đặc trưng = **51 µs**.
> Sang v2, theo Quy tắc D8 nhóm đo lại toàn bộ chuỗi `CityContext.features + add_v2_columns` + ONNX: bản thân ONNX `V2` (23 cột) **nhanh hơn** v1, chỉ còn **42,78 µs** (batch 256: **0,68 µs/dòng**), nhưng chi phí khởi tạo DataFrame Python trên lô 300 truy vấn mất **66,05 µs/truy vấn**, nâng tổng lên **108,83 µs** (cộng **3,10 µs** cho cổng `G2` thuần NumPy). Vì lệch > 20%, nhóm giữ nguyên con số nghiêm ngặt `108,83 µs` để đánh giá `hold2`.

### 12. "Vì sao đổi từ cổng 10 km (`G1`) sang cổng tuyến tính (`G2`)?"

> Cổng cứng 10 km (`G1`) mở ~30% truy vấn ngay cả trên đồ thị nhỏ nơi truy vấn 10 km chạy dưới 1 ms (gây lỗ ở Hải Phòng `0,938`, Huế `0,967`, Đà Nẵng `0,972`), đồng thời bỏ sót truy vấn 2–10 km đắt trên đồ thị lớn. Cổng `G2` là hồi quy Ridge 7 cột dự đoán `log T_base` thuần NumPy tốn chỉ **3,10 µs/truy vấn**, mở khi `T̂_base > 1,578 ms`. Trên `hold2`, `G2` thắng `G1` **`+0,0142`** (CI `[+0,0121; +0,0163]`) ở trong-đồ-thị và **`+0,0258`** ở chuyển giao `F100`.

### 13. "Nếu lưu lượng thực toàn truy vấn ngắn thì sao?"

> Trên đồ thị nhỏ (`≤ 51k`), bộ chọn không có lãi (`p* = không đạt`). Tuy nhiên trên cả **3 đồ thị lớn (> 80k)**, nhờ cổng `G2` mở chọn lọc ngay từ tầng trung bình khi `T̂_base > 1,578 ms`, đường cong `mix_reweight` cho **`p* = 0,0%`** — tức vẫn đạt `net > 1` trên toàn dải tỉ lệ truy vấn xa từ `0%` đến `60%` (`ha_noi_big: 1,015–1,044`; `ho_chi_minh: 1,008–1,048`; `vn_north: 1,011–1,029`).

### 14. "Vì sao median chậm hơn ở bản không cổng?"

> Vì trả `108,8 µs` (v2) hoặc `51 µs` (v1) cho mọi truy vấn khiến truy vấn ngắn dưới 0,5 ms chịu thuế 10–20%: trên `hold2`, trung bình 7 đồ thị của không cổng `G0` bị lỗ nặng với `net = 0,9441` và median giảm **−12,81%**. Cổng `G2` đưa `net` trung bình lên **`1,0089`** và median về **`+0,28%`** (chi phí trung bình chỉ `32,24 µs/truy vấn`).

### 15. "Khi trọng số đổi theo giờ cao điểm hoặc sự cố thì sao? (ALT lỗi thời)"

> Trên `hold2` (3 đồ thị × 2 chế độ trọng số thời gian động), kết quả tách làm hai thái cực rõ rệt:
> - **Sự cố cục bộ (`tinc`):** độ chặt `lb/d` giữ mức `0,795–0,853`, nên `alt_stale` vẫn nhanh gấp **3,54×–5,55×** A\* và thắng Bidirectional; tính lại landmark cần **7.890–30.207** truy vấn mới hoà vốn.
> - **Giờ cao điểm toàn cục (`tpeak`):** `lb/d` của landmark `tfree` sụt xuống `0,500–0,540`, khiến **`alt_stale` chậm hơn Bidirectional không chỉ mục `1,59×–1,87×`** (`5,206 s` vs `2,787 s` ở `ha_noi_big`). Tính lại landmark chỉ mất `1,45–7,09 s` và hoà vốn sau **`1.759–3.563`** truy vấn. Trong cả hai chế độ, `alt_fresh` áp đảo và bộ chọn ML trên Portfolio 5 đạt **0/6** tổ hợp `net > 1` (`0,942–0,989`).

---

## Tám câu hỏi mới (trọng tâm đợt hoàn thiện v2)

### 16. "Sao `hold2` khác `holdout` v1 (`hold1`)?"

> Có ba nguyên nhân đo được: (1) chi phí quyết định ở v2 nghiêm ngặt hơn gấp đôi (`108,83 + 3,10 µs` thay vì `51 µs`, riêng chênh lệch này lấy đi ~0,007–0,011 net ở `ha_noi` và `vn_north`); (2) quy tắc baseline bảo thủ lấy `min(B_dev, B_hold)` hạ `ha_noi_big` từ `1,117` (theo `A*`) xuống **`1,040`** (theo `Bidirectional`); và (3) `hold2` là 2.000 truy vấn độc lập mới (seed 3031) có biên oracle khác nhẹ so với `hold1` (`vn_north`: `1,104` vs `1,122`). Quy trình v1 cũ vẫn được tái hiện chính xác `0,00000` trên `hold1`.

### 17. "Huấn luyện gộp có chuyển giao được không?"

> **Có**, khi bỏ đặc trưng mét tuyệt đối sang `V2` (23 cột) và kết hợp cổng `G2`. Trên `hold2` (7 vùng, LOGO huấn luyện trên 6 vùng khác), trung bình headline tăng từ `0,900` (v1 đơn nguồn) lên **`1,003`** ở `F100` (chỉ 100 mẫu đích chọn baseline, không huấn luyện lại MLP) và **`1,008`** ở `F+(300)` — chỉ kém mô hình trong-đồ-thị 3.000 mẫu (`1,009`) đúng **`-0,001`**, giảm **10 lần** chi phí thu thập dữ liệu đích. Riêng trên `ha_noi_big`, `F100` (`1,054`) còn vượt trong-đồ-thị (`1,040`, CI `[+0,005; +0,023]`).

### 18. "`F100` nghĩa là gì, có đáng dùng không?"

> `F100` là chạy đúng **100 truy vấn đích** chỉ để xác định thuật toán mặc định dưới cổng (`B̂`), **không huấn luyện lại trọng số MLP**. Nó rất đáng dùng vì: so với `Z0` (0 mẫu đích, chọn đúng `B_dev` chỉ `3/7` đồ thị, `net = 0,994`), `F100` chọn đúng `B_dev` trên **`6/7`** đồ thị, nâng `net` trung bình lên **`1,003`** (`hold2u: 1,012`) và đạt `net > 1` trên cả 3 đồ thị lớn (`ha_noi_big 1,054`, `ho_chi_minh 1,031`, `vn_north 1,013`) với chi phí chuẩn bị chỉ vài giây benchmark.

### 19. "Mẫu thử `N` truy vấn dự báo được gì?"

> Tại **`N = 300`** truy vấn pilot (50 lần lặp từ `dev`, chấm với `net` thật trên `hold2`):
> - **`P2`** (chấm mô hình gộp zero-shot trên pilot) **thắng cả hai đối chứng** trên 7 vùng chiều dài với **`MAE = 0,0200`** (vs `0,0246` của hằng `1,00` và `0,0322` của TB vùng khác) và độ chính xác quyết định `net > 1` đạt **`92,9%`** (`7/7` theo trung vị).
> - **`P1`** (công thức phân rã không cần mô hình) đạt độ chính xác quyết định **`100,0%`** (`7/7` và `13/13` điểm P3), nhưng `MAE = 0,0320` **chưa thắng** đối chứng hằng `1,00` (`0,0223`). Vì vậy `P2` dùng tốt cho quyết định cài đặt, còn `P1` chỉ dừng ở mức sàng lọc nhị phân.

### 20. "ALT lỗi thời còn dùng được không?"

> Phụ thuộc bản chất biến động giao thông. Dưới **sự cố cục bộ (`tinc`)**, `alt_stale` vẫn dùng rất tốt: nhanh hơn A\* **3,54×–5,55×** và nhanh hơn Bidirectional ở cả 3 đồ thị, không cần vội tính lại landmark (hoà vốn tới `7,9k–30,2k` truy vấn). Nhưng dưới **ùn tắc toàn cục (`tpeak`)**, `alt_stale` **không nên dùng** vì chậm hơn Bidirectional không chỉ mục tới **1,59×–1,87×**; lúc đó nên tính lại landmark (`1,45–7,09 s`, hoà vốn sau `1,8k–3,6k` truy vấn) hoặc chuyển về Bidirectional.

### 21. "Có hơn trên cơ cấu truy vấn tự nhiên (`uniform`) không?"

> **Còn tốt hơn** trên các đồ thị lớn. Trên tập `hold2u` (1.000 truy vấn chọn đỉnh nguồn–đích ngẫu nhiên đều tự nhiên, seed 3032), tỉ lệ truy vấn xa tự nhiên cao hơn mức 30% phân tầng (`68%–94%` ở 3 vùng lớn), nên cả 3 vùng `> 80k` đều tăng tốc mạnh hơn `hold2`: `ha_noi_big` **`1,070`** `[1,054; 1,085]`, `vn_north` **`1,051`** `[1,029; 1,072]`, `ho_chi_minh` **`1,046`** `[1,023; 1,069]` (trung bình 7 đồ thị: **`1,016`** vs `1,009` trên `hold2`).

### 22. "Chín đồ thị có đủ để kết luận đặc trưng cấp đồ thị không?"

> **Chưa đủ** để rút ra quy luật hồi quy phức tạp theo đặc trưng cấp đồ thị — thực tế sau khi áp dụng ngưỡng `≥ 25k` đỉnh cho 5 vùng mới (loại Cần Thơ `17,2k` và Nha Trang `18,5k`), chỉ còn **7 vùng hoạt động**. Nhóm báo cáo thẳng đây là hạn chế và dùng 7 đồ thị ở mức mô tả ranh giới thực nghiệm (`≤ 51k` vs `> 80k`) cùng kiểm chứng LOGO (6 nguồn → 1 đích), tuyệt đối không suy diễn thành quy luật phổ quát theo quy mô đỉnh.

### 23. "Lệch phiên đo có làm sai kết quả không? (và máy khác thì sao?)"

> Có ảnh hưởng và nhóm đã **đo định lượng trực tiếp** bằng 500 truy vấn `dev` chạy xen kẽ trong cửa sổ `hold2`: hầu hết đồ thị dịch chuyển đồng đều cả 3 thuật toán (`+6%` đến `+33,6%` ở `ha_noi`, đổi nhãn `3,4%–8,4%`, không đổi baseline), **ngoại trừ `ha_noi_big`** bị lệch bất đối xứng ở `dev` gốc (`bidir` nhanh hơn `-31,4%` khi đo lại, đổi `30,8%` nhãn, đảo `B_dev` từ `astar` sang `bidir`). Quy tắc hai baseline `D6` đã bảo vệ kết luận: so với `B_hold = bidir`, `ha_noi_big` vẫn dương chắc chắn (`1,040` trên `hold2`, `1,070` trên `hold2u`).
> *(Lưu ý về máy thứ hai: thí nghiệm S11 kiểm chứng trên phần cứng khác chưa thực hiện trong đợt này, nên nhóm giữ tuyên bố rõ ràng rằng các trị số tuyệt đối gắn với cấu hình i7-9850H đơn luồng.)*

---

## Những câu KHÔNG NÊN NÓI khi bảo vệ

- **Không nói:** *"Mô hình của nhóm nhanh hơn ALT"* → **Sai.** `alt_fresh` nhanh gấp `5,33×–7,69×` A\*, và ML trên Portfolio 5 đạt `0/6` tổ hợp `net > 1`. Chỉ nói: *ALT thắng tuyệt đối khi có landmark tươi; `alt_stale` thua Bidirectional dưới `tpeak`; bộ chọn ML có giá trị trong chế độ không chỉ mục (Portfolio 3).*
- **Không nói:** *"Bộ chọn luôn có lợi trên mọi mạng đường"* → **Sai.** 4/7 đồ thị hoạt động (`≤ 51k` đỉnh) có `net ≤ 1` (`0,979–0,997`).
- **Không nói:** *"Mô hình chuyển giao zero-shot hoàn hảo"* → **Sai.** `Z0` đạt trung bình `0,994` trên `hold2` (chọn sai baseline trên `4/7` đồ thị). Cần nói chính xác: *`F100` (100 truy vấn chọn baseline) đạt `1,003` và `F+(300)` đạt `1,008`.*
- **Không nói:** *"Nhóm phát hiện quy luật bất biến về hoà vốn"* → **Quá mức.** `net > 1 ⇔ φh > ρ` là đồng nhất thức phân rã; còn bộ dự báo `P1` chỉ đạt `MỘT PHẦN` (độ chính xác quyết định `100%` nhưng MAE `0,0320` chưa thắng hằng `1,00`).
- **Không nói:** *"Mạng đường trọn vẹn toàn địa giới Hà Nội / TP.HCM"* → **Không chính xác.** Gọi đúng là *"vùng đô thị cắt theo khung toạ độ (bbox) từ OSM"*.
- **Không nói:** *"Baseline của Hà Nội mở rộng là A\* và tăng tốc 8,9%"* mà bỏ qua `B_hold` → **Dễ bị bắt bẻ.** Luôn nêu song song: *v1 `hold1` là `1,089` theo `B_dev (A*)` và `1,048` theo `B_hold1 (Bidirectional)`; v2 `hold2` bảo thủ là `1,040` theo `Bidirectional` (`1,117` theo `A*`).*

---

## Tờ số cố định (in ra để trước mặt khi bảo vệ)

### Bảng 1 — Headline v2 bảo thủ (`hold2` & `hold2u`, `V2` + `G2`, `108,8 + 3,1 µs`) đối chiếu v1 (`hold1`, `51 µs`)

| Vùng đô thị | Đỉnh | v1 (`hold1`) | `B_dev` / `B_hold2` | **Headline `hold2`** | CI 95% (`hold2`) | **`hold2u` (uniform)** | Oracle (`hold2`) |
|---|---:|---:|---|---:|---|---:|---:|
| `da_nang` | 24.576 | 0,991 | `bidir` / `bidir` | **0,997** | [0,993; 1,003] | 0,994 | 1,112 |
| `hue` *(mới)* | 26.075 | — | `bidir` / `bidir` | **0,983** | [0,981; 0,985] | 0,982 | 1,140 |
| `hai_phong` *(mới)* | 30.513 | — | `bidir` / `bidir` | **0,979** | [0,975; 0,982] | 0,982 | 1,090 |
| `ha_noi` | 50.909 | 1,005 | `bidir` / `bidir` | **0,994** | [0,988; 1,000] | 0,990 | 1,106 |
| **`ho_chi_minh`** *(mới)* | **82.451** | — | `bidir` / `bidir` | **1,041** | [1,020; 1,061] | **1,046** | 1,223 |
| **`ha_noi_big`** | **116.073** | 1,089 *(1,048 vs bidir)* | `astar` / `bidir` | **1,040** *(1,117 vs astar)* | [1,025; 1,056] | **1,070** | 1,142 |
| **`vn_north`** | **297.114** | 1,066 | `astar` / `astar` | **1,028** | [1,012; 1,045] | **1,051** | 1,104 |
| *TB 7 vùng* | — | — | — | **1,009** | — | **1,016** | — |

*(Hai vùng mới bị loại ở S02 do có `< 25k` đỉnh là `can_tho` 17.204, `nha_trang` 18.505.)*

### Bảng 2 — Các mốc v2 phải nhớ nhanh

- **Chi phí quyết định v2:** ONNX `42,78 µs` (batch 256: `0,68 µs/dòng`) + trích đặc trưng `66,05 µs` = **`108,83 µs/lần mở cổng`**; cổng `G2` NumPy = **`3,10 µs/truy vấn`** (`θ = 1,578 ms`).
- **Cổng trên `hold2` (TB 7 vùng):** `G0 = 0,9441` · `G1 (10 km) = 0,9947` · **`G2 = 1,0089`** (hiệu `G2 − G1 = +0,0142` `[+0,0121; +0,0163]`; LOGO `F100`: `+0,0258`).
- **Chuyển giao LOGO (`hold2` / `hold2u`):** v1 đơn nguồn `0,820–0,962` (TB `0,900`) → v2 `Z0 = 0,994 / 1,010` · **`F100 = 1,003 / 1,012`** · **`F+(300) = 1,008 / 1,016`** vs trong-đồ-thị `1,009 / 1,016`.
- **Dự báo hoà vốn (`N = 300` → `hold2`, 7 vùng):** `P2`: `MAE = 0,0200` (thắng hằng `1,00`: `0,0246`), Acc **`92,9%`** (`7/7` trung vị); `P1`: Acc **`100,0%`** (`7/7`), `MAE = 0,0320` (chưa thắng hằng `1,00`: `0,0223`).
- **ALT động (`hold2`, 3 ĐT × 2 chế độ):** `alt_fresh = 5,33×–7,69×` A\*; ML P5 đạt **`0/6`** `net > 1` (`0,942–0,989`); `alt_stale` dưới `tinc` = `3,54×–5,55×` A\* (hoà vốn tính lại `7,9k–30,2k` q); `alt_stale` dưới `tpeak` **thua Bidirectional `1,59×–1,87×`** (`lb/d = 0,500–0,540`, tính lại `1,45–7,09 s` hoà vốn `1,8k–3,6k` q).
- **Lệch phiên đo (500 q `dev` xen kẽ):** `ha_noi_big` `bidir` `-31,4%`, đổi `30,8%` nhãn (`B_500: astar → bidir`); 6 vùng còn lại không đổi baseline.

---

## Phiên diễn tập 20 phút (10 câu khó nhất)

Cách tập: bấm đồng hồ đúng 20 phút, một người đóng vai hội đồng hỏi dồn theo đúng thứ tự bên dưới, người trả lời không nhìn giấy (chỉ được liếc Tờ số cố định).

| Thứ tự | Mốc thời gian | Câu hỏi | Thời lượng | Câu hỏi nối tiếp thường gặp |
|---:|---|---|---:|---|
| 1 | 00:00–02:00 | **Câu 1:** Có ALT rồi thì bộ chọn ML có nghĩa gì? | 120 s | *"Nếu ALT mạnh thế sao không bỏ luôn ML?"* → Nêu `tpeak` (`alt_stale` thua Bidir `1,59×–1,87×`) và ranh giới không chỉ mục. |
| 2 | 02:00–04:00 | **Câu 4:** Vì sao baseline ở 116k là A\* trong khi holdout Bidirectional nhanh hơn? | 120 s | *"Vậy con số 1,089 ở v1 là ảo à?"* → Trả lời thẳng: có phần lệch phiên `-31,4%` trên `dev`, nhưng so với chính `Bidirectional` vẫn đạt `1,048` (`hold1`), `1,040` (`hold2`), `1,070` (`hold2u`). |
| 3 | 04:00–06:00 | **Câu 2:** 4/7 đồ thị lỗ thì đóng góp của đề tài là gì? | 120 s | *"Tại sao không chỉ báo 3 đồ thị thắng?"* → Quy tắc D14: báo kết quả âm mới xác định được ranh giới quy mô (`≤ 51k` vs `> 80k`). |
| 4 | 06:00–08:00 | **Câu 17:** Huấn luyện gộp có chuyển giao được không? | 120 s | *"Z0 vẫn dưới 1 (0,994), sao dám nói chuyển giao được?"* → Nhấn mạnh vai trò `F100` (`1,003`, không retrain MLP) và `F+(300)` (`1,008`, giảm 10× dữ liệu đích). |
| 5 | 08:00–10:00 | **Câu 12:** Cổng `G2` học được hơn gì cổng cứng 10 km? | 120 s | *"Trừ chi phí cổng 3,1 µs rồi có còn lời không?"* → Đã trừ đủ `3,10 µs/q` + `108,83 µs/call`, vẫn thắng `+0,0142` (`[+0,0121; +0,0163]`). |
| 6 | 10:00–12:00 | **Câu 19:** Mẫu thử 300 truy vấn dự báo được gì, sao `P1` thua hằng `1,00`? | 120 s | *"Thế công thức φh > ρ vô dụng à?"* → Không: `P1` đạt `100%` quyết định nhị phân (`7/7`, `13/13`), chỉ sai số lượng do ngoại suy tuyến tính; còn `P2` thắng cả MAE (`0,0200`) lẫn Acc (`92,9%`). |
| 7 | 12:00–14:00 | **Câu 15 & 20:** ALT lỗi thời dưới giờ cao điểm và sự cố khác nhau thế nào? | 120 s | *"Sao không dùng ML để chọn giữa `alt_stale` và `bidir`?"* → Trong P5 có `alt_fresh` thì ML lỗ (`0/6`); còn nếu không có `alt_fresh`, tính lại landmark chỉ mất `1,45–7,09 s` (hoà vốn `1,8k–3,6k` q), rẻ hơn cài ML. |
| 8 | 14:00–16:00 | **Câu 8:** Làm sao chắc chắn không tinh chỉnh trên tập đánh giá? | 120 s | *"Nếu kết quả `hold2` xấu thì nhóm có sửa không?"* → Nêu 2 tag `freeze-v1`/`freeze-v2`, SHA256 đóng băng trước khi sinh `hold2`, và chính việc báo 4/7 đồ thị lỗ + `P1` MAE kém hơn `1,00` là bằng chứng không chọn lọc. |
| 9 | 16:00–18:00 | **Câu 21 & 23:** Cơ cấu uniform tự nhiên và lệch phiên đo ảnh hưởng ra sao? | 120 s | *"Nếu chạy trên máy chủ khác thì kết quả còn đúng không?"* → Thừa nhận thẳng S11 máy thứ hai chưa chạy; kết luận tuyệt đối gắn i7-9850H đơn luồng, còn phương pháp đo kiểm và cổng `G2` độc lập phần cứng. |
| 10 | 18:00–20:00 | **Câu 11 & 22:** Tại sao chi phí v2 tăng lên 108,8 µs và 7 đồ thị có đủ không? | 120 s | *"Có giảm được 108,8 µs không?"* → ONNX thực chất giảm còn `42,8 µs`, phần lớn (`66,1 µs`) là DataFrame Python; chuyển sang C++/NumPy sẽ kéo về ~`45 µs`. 7 đồ thị đủ cho ranh giới thực nghiệm nhưng chưa đủ hồi quy quy luật cấp đồ thị. |
