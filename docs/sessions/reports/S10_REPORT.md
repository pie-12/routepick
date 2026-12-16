# S10 — báo cáo

**Trạng thái: DONE**
**Cập nhật lần cuối:** 2026-12-17 00:35 +07:00

## 1. Tóm tắt (3–6 dòng)

Đã hoàn thành đánh giá cuối đợt hoàn thiện v2 trong **đúng một lần chạy tất định** (`python scripts/final_eval_v2.py`, bọc khoá `heavy-start/heavy-end S10`, thời lượng `222,8 s`) đọc nguyên văn cấu hình đóng băng `ml/freeze_v2.json` (thẻ `freeze-v2`, kiểm chứng khớp 100% toàn bộ mã băm SHA256), không chỉnh sửa bất kỳ siêu tham số, tập đặc trưng hay ngưỡng cổng nào sau khi xem `hold2` (`D13`).
Trước khi chấm `hold2`, pipeline v1 đóng băng (`V0` 38 cột, cổng 10 km, `51 µs`) đã được tái hiện chính xác tuyệt đối trên `hold1` của 4 đồ thị cũ (`0,991 / 1,005 / 1,089 / 1,066`, độ lệch `|Δ| = 0,00000` trên cả 4 đồ thị, nằm sâu trong dung sai `±0,002`).
Trên tập `hold2` và `hold2u` dưới cấu hình đóng băng v2 (`V2` 23 cột + `MLP 64–32` + cổng `G2_pooled` $\theta = 1,5779\text{ ms}$, trừ chi phí `108,8347 µs/lần mở cổng` + `3,095 µs/truy vấn`, lấy số thấp hơn giữa `B_dev` và `B_hold`), **cả 3/3 vùng đô thị quy mô lớn (> 80k đỉnh: `ho_chi_minh`, `ha_noi_big`, `vn_north`) đều đạt `net > 1` với cận dưới CI 95% > 1**, trong khi 4/4 vùng nhỏ/vừa (`≤ 51k` đỉnh) có `net ≤ 1`; huấn luyện gộp LOGO chuyển giao đạt trung bình `1,003` chỉ với `100` truy vấn chọn mặc định (`F100`) và `1,008` tại `F+(300)` (ngang mô hình trong-đồ-thị `1,009`). Tất cả tệp đầu ra, 3 biểu đồ PNG, `V2_FINDINGS.md` và `claims.json` (76 mục) đều hoàn tất và đạt đầy đủ tiêu chí hoàn thành.

## 2. Số quan trọng

### 2.1. Bảng headline v2 bảo thủ nhất từng đồ thị (`min(net(B_dev), net(B_hold))`)

| Vùng đô thị | Số đỉnh | v1 (`hold1`, `B_dev`, 51 µs, G1) | `B_dev` / `B_hold2` | Headline `hold2` (bảo thủ) | CI 95% (`hold2`) | Headline `hold2u` (uniform) | CI 95% (`hold2u`) | Phân nhóm `hold2` | Nguồn |
|---|---:|---:|---|---:|---|---:|---|---|---|
| `da_nang` | 24.576 | 0,991 | `bidir` / `bidir` | **0,997** | [0,993; 1,003] | **0,994** | [0,990; 0,999] | `net ≤ 1` | `RESULTS_FINAL_V2.json` |
| `ha_noi` | 50.909 | 1,005 | `bidir` / `bidir` | **0,994** | [0,988; 1,000] | **0,990** | [0,982; 0,998] | `net ≤ 1` | `RESULTS_FINAL_V2.json` |
| `ha_noi_big` | 116.073 | 1,089 | `astar` / `bidir` | **1,040** | [1,025; 1,056] | **1,070** | [1,054; 1,085] | **`net > 1` (CI dưới > 1)** | `RESULTS_FINAL_V2.json` |
| `vn_north` | 297.114 | 1,066 | `astar` / `astar` | **1,028** | [1,012; 1,045] | **1,051** | [1,029; 1,072] | **`net > 1` (CI dưới > 1)** | `RESULTS_FINAL_V2.json` |
| `hai_phong` | 30.513 | — | `bidir` / `bidir` | **0,979** | [0,975; 0,982] | **0,982** | [0,981; 0,984] | `net ≤ 1` | `RESULTS_FINAL_V2.json` |
| `hue` | 26.075 | — | `bidir` / `bidir` | **0,983** | [0,981; 0,985] | **0,982** | [0,979; 0,985] | `net ≤ 1` | `RESULTS_FINAL_V2.json` |
| `ho_chi_minh` | 82.451 | — | `bidir` / `bidir` | **1,041** | [1,020; 1,061] | **1,046** | [1,023; 1,069] | **`net > 1` (CI dưới > 1)** | `RESULTS_FINAL_V2.json` |
| `can_tho` | 17.204 | — | — | — | — | — | — | Loại ở S02 (`< 25k` đỉnh) | `ml/graphs.py` |
| `nha_trang` | 18.505 | — | — | — | — | — | — | Loại ở S02 (`< 25k` đỉnh) | `ml/graphs.py` |

### 2.2. Báo cáo bắt buộc cho phiên điều phối (5 câu trả lời trực tiếp)

| Hạng mục điều phối yêu cầu | Kết quả định lượng trên `hold2` (kèm `hold2u` / CI) | Nguồn (file) |
|---|---|---|
| **1. Đồ thị nào `net ≤ 1` và đồ thị nào `> 1` (CI)?** | **`net > 1` (cả 3 đều có cận dưới CI 95% > 1 trên cả `hold2` và `hold2u`):** `ho_chi_minh` (**1,041** `[1,020; 1,061]`; `hold2u` **1,046** `[1,023; 1,069]`), `ha_noi_big` (**1,040** `[1,025; 1,056]`; theo `B_dev` là `1,117`; `hold2u` **1,070** `[1,054; 1,085]`), `vn_north` (**1,028** `[1,012; 1,045]`; `hold2u` **1,051** `[1,029; 1,072]`).<br>**`net ≤ 1` (4/7 đồ thị, tất cả `≤ 51k` đỉnh):** `da_nang` (**0,997** `[0,993; 1,003]`), `ha_noi` (**0,994** `[0,988; 1,000]`), `hue` (**0,983** `[0,981; 0,985]`), `hai_phong` (**0,979** `[0,975; 0,982]`). | `docs/results/RESULTS_FINAL_V2.md` (Mục 2.1–2.3) |
| **2. Huấn luyện gộp LOGO: net trung bình `Z0`, `F100`, `F+(300)` so với trong-đồ-thị?** | Trên `hold2` (headline bảo thủ 7 đồ thị): **`Z0 = 0,994`** (`-0,015` vs trong-đồ-thị; `2/7` ĐT `net > 1`) · **`F100 = 1,003`** (`-0,006` vs trong-đồ-thị; `3/7` ĐT `net > 1`) · **`F+(300) = 1,008`** (`-0,001` vs trong-đồ-thị; `3/7` ĐT `net > 1` với `3/3` CI dưới > 1) · **Trong-đồ-thị (`3.000` mẫu) = `1,009`** (`3/7` ĐT `net > 1`). Trên `hold2u`: `Z0 = 1,010`, `F100 = 1,012`, `F+(300) = 1,016` vs Trong-đồ-thị `1,016`. | `docs/results/RESULTS_FINAL_V2.md` (Mục 3.1) |
| **3. Chuyển giao còn "không chuyển giao được" hay đã khác?** | **Đã thay đổi căn bản.** Ở v1 (đơn nguồn, 38 cột chứa mét `V0`), chuyển giao thất bại nặng với `net = 0,820–0,962` (TB `0,900`). Ở v2 (huấn luyện gộp LOGO trên đặc trưng vô hướng + ngữ cảnh đồ thị `V2` + cổng `G2`), chỉ cần **100 truy vấn đích để chọn baseline mặc định mà không huấn luyện lại MLP (`F100`)** đã đạt `net > 1` trên cả 3 đồ thị lớn (`ha_noi_big 1,054`, `ho_chi_minh 1,031`, `vn_north 1,013`; TB 7 đồ thị `1,003`), và gộp thêm **300 truy vấn đích (`F+(300)`)** đạt hiệu năng ngang ngửa mô hình trong-đồ-thị `3.000` truy vấn (`1,008` vs `1,009`). | `docs/results/RESULTS_FINAL_V2.md` (Mục 3.1–3.2), `docs/results/V2_FINDINGS.md` |
| **4. ALT lỗi thời: ALT còn thắng không?** | **Phụ thuộc chế độ biến động, nhưng `alt_fresh` luôn thắng và ML không có đất diễn trên Portfolio 5 (`0/6` tổ hợp `net > 1`):**<br>- **`alt_fresh`:** áp đảo tuyệt đối ở cả 6/6 tổ hợp (nhanh gấp **`5,33×–7,69×`** A* và `1,97×–2,89×` Bidirectional).<br>- **`alt_stale` dưới sự cố cục bộ (`tinc`):** **vẫn thắng** rõ rệt (nhanh gấp **`3,54×–5,55×`** A* và nhanh hơn Bidirectional ở cả 3 đồ thị; tính lại landmark cần `7.890–30.207` truy vấn mới hoà vốn).<br>- **`alt_stale` dưới giờ cao điểm toàn cục (`tpeak`):** dù còn nhanh hơn A* `1,51×–1,95×`, **`alt_stale` thua ngược Bidirectional không cần chỉ mục `1,59×–1,87×`** (do độ chặt `lb/d` tụt còn `0,500–0,540`), và việc tính lại landmark (`1,45–7,09 s`) hoà vốn rất nhanh chỉ sau **`1.759–3.563` truy vấn**. Bộ chọn ML trên Portfolio 5 chỉ đạt `0,942–0,989` (cổng `G2`) / `0,911–0,949` (cổng `G1`). | `docs/results/RESULTS_FINAL_V2.md` (Mục 7.1–7.2) |
| **5. Dự báo hoà vốn: MAE tại `N = 300` và độ chính xác quyết định?** | Tại **`N = 300`** (50 lần lặp pilot từ `dev`, chấm với `net` thật trên `hold2`):<br>- **`P1` (không mô hình, đối chiếu Trong-đồ-thị `hold2`):** `MAE = 0,0320` trên 7 đồ thị chiều dài (`0,0295` trên 13 điểm P3; `0,0567` trên 6 điểm ALT P5) — cao hơn đối chứng hằng `1,00` (`0,0223` / `0,0182`), **nhưng đạt độ chính xác quyết định `net > 1` tuyệt đối `100,0%`** (`7/7` và `13/13` điểm, vượt xa hằng `1,00`: `57,1%` / `76,9%` và TB khác: `28,6%` / `15,4%`).<br>- **`P2` (mô hình gộp zero-shot trên pilot, đối chiếu Gộp `hold2`):** **`MAE = 0,0200`** trên 7 đồ thị chiều dài (**thắng cả 2 đối chứng** `0,0246` và `0,0322`), độ chính xác quyết định **`92,9%`** (`7/7 = 100%` theo trung vị); trên 13 điểm P3 đạt **`MAE = 0,0208`**, độ chính xác quyết định **`94,9%`**. | `docs/results/RESULTS_FINAL_V2.md` (Mục 6.1–6.2) |

### 2.3. Mọi điểm mâu thuẫn / điều chỉnh nhận định so với v1 (bắt buộc liệt kê cho S13 & S14)

1. **Đảo chiều baseline cố định tốt nhất ở quy mô 116k (`ha_noi_big`):** Ở v1, báo cáo nêu `A*` là thuật toán cố định tốt nhất trên `ha_noi_big` (`B_dev = astar`: `8,011 s` so với `bidir = 8,554 s` trên `dev`) và báo headline `net = 1,089`. Phép đo xen kẽ 500 truy vấn `dev` trong cửa sổ `hold2` (Mục 8, khớp hoàn toàn với S01 `session_drift.md`) chứng minh tập `dev` gốc của `ha_noi_big` bị lệch phiên bất đối xứng làm chậm `bidir` (`t_mới/t_cũ = 0,686`, tức `-31,4%`, làm `30,8%` truy vấn đổi nhãn). Trên mọi tập đo sạch (`hold1`: `4,386 vs 4,555 s`; `hold2`: `4,514 vs 4,848 s`; `hold2u`: `6,707 vs 6,918 s`), **`Bidirectional` mới là thuật toán cố định có tổng thời gian nhỏ nhất (`B_hold = bidir`)**. Do đó, con số `1,089` của v1 (hay `1,117` trên `hold2` theo `B_dev = astar`) hưởng lợi một phần từ baseline `astar` yếu hơn; khi chấm nghiêm ngặt theo `B_hold = bidir`, mức tăng tốc thực chất còn **`1,048` trên `hold1`**, **`1,040` `[1,025; 1,056]` trên `hold2`**, và **`1,070` `[1,054; 1,085]` trên `hold2u`** — thấp hơn con số `1,089` của v1 nhưng **vẫn dương có ý nghĩa thống kê vững chắc**.
2. **Nhận định "mô hình không chuyển giao được giữa các thành phố" của v1 không còn đúng khi bỏ đặc trưng phụ thuộc quy mô:** Thất bại chuyển giao ở v1 (`0,820–0,962`) là hệ quả của việc đưa đơn vị mét tuyệt đối (`V0` 38 cột) và huấn luyện đơn nguồn, cộng thêm đoán sai baseline dưới cổng, chứ không phải giới hạn bản chất của bài toán. Với đặc trưng vô hướng + ngữ cảnh đồ thị (`V2` 23 cột) và huấn luyện gộp LOGO, `F100` đạt trung bình `1,003` và `F+(300)` đạt `1,008` (sát `1,009` của trong-đồ-thị).
3. **`ha_noi` (51k đỉnh) chuyển từ "lãi biên rất nhỏ `1,005`" sang `net ≤ 1` (`0,994` trên `hold2`, `0,990` trên `hold2u`):** Ở v1 với `51 µs`, `ha_noi` đạt `1,005` `[0,996; 1,014]` (vốn khoảng tin cậy đã cắt `1,00`). Ở v2 khi áp mức chi phí đo thực tế toàn chuỗi DataFrame + ONNX (`108,8347 µs` + `3,095 µs` cổng theo Quy tắc D8; nếu giữ `51 µs` thì `ha_noi` trên `hold2` đạt `1,002`), `ha_noi` rơi xuống dưới ngưỡng hoà vốn (`0,994`). Điều này làm ranh giới thực nghiệm sắc nét hơn v1: vùng `≤ 51k` đỉnh không có lãi ròng, vùng `> 80k` đỉnh (`ho_chi_minh` 82k, `ha_noi_big` 116k, `vn_north` 297k) đều có lãi ròng có ý nghĩa thống kê (`CI dưới > 1`).
4. **Biên độ số của `vn_north` (297k đỉnh) trên tập phân tầng giảm từ `1,066` (`hold1`) xuống `1,028` (`hold2`), nhưng đạt `1,051` trên tập tự nhiên `hold2u`:** Nguyên nhân gồm (i) chi phí quyết định tăng từ `51 µs` lên `108,83 µs` với độ phủ `G2` `73,6%` (lấy đi ~`0,007` net) và (ii) biên lợi ích tối đa `oracle` trên mẫu ngẫu nhiên `hold2` là `1,104` (thấp hơn `1,122` của `hold1`). Trên phân phối tự nhiên `hold2u` (`94,0%` truy vấn `≥ 10 km`, `oracle = 1,120`), `vn_north` đạt `1,051` `[1,029; 1,072]`.
5. **Cổng cố định `10 km` (`G1`) của v1 không tối ưu đa quy mô và đã được thay bằng cổng học được `G2`:** Ở v1, ngưỡng cứng `10 km` mở ~`30%` truy vấn ngay cả trên các đồ thị nhỏ nơi truy vấn 10 km chạy dưới `1 ms` (gây lỗ chi phí quyết định ở `hai_phong 0,938`, `hue 0,967`, `da_nang 0,972`), đồng thời bỏ sót các truy vấn `2–10 km` đắt trên đồ thị lớn. Cổng tuyến tính `G2` (`3,095 µs`) tăng trung bình net trên `hold2` thêm `+0,0142` (trong-đồ-thị) và `+0,0258` (LOGO `F100`), đồng thời giúp 3 đồ thị lớn đạt `p* = 0,0%` (có lãi ngay cả khi không có truy vấn `≥ 10 km`, khác với v1 nơi tầng `near`/`mid` bị đóng băng cứng ở `net = 1,000`).
6. **Bức tranh ALT mở rộng từ tĩnh sang động (`tpeak` vs `tinc`):** Ở v1 (chế độ chiều dài tĩnh), ALT luôn thắng tuyệt đối mọi thuật toán không chỉ mục. Ở v2, kết luận "bộ chọn ML không thắng được khi có `alt_fresh`" vẫn giữ nguyên (`0/6` tổ hợp `net > 1`), nhưng phát hiện mới quan trọng là khi landmark bị lỗi thời dưới **ùn tắc toàn cục (`tpeak`)**, `alt_stale` **thua ngược `Bidirectional` `1,59×–1,87×`**, chỉ ra ngưỡng hoà vốn tính lại landmark (`1,8k–3,6k` truy vấn).

## 3. File đã tạo / sửa

- `scripts/mix_reweight.py` — Mô-đun và CLI gán lại trọng số các tầng `near/mid/far` của `hold2` theo tỷ lệ xa $p \in [0\%, 60\%]$ (`near:mid = 3:4`), nội suy $p^*$, đối chiếu tập tự nhiên `hold2u` và vẽ biểu đồ `net_vs_far_share.png`.
- `scripts/final_eval_v2.py` — Kịch bản đánh giá cuối chạy một lệnh tất định từ `ml/freeze_v2.json` (kiểm tra SHA256, tái hiện v1 `hold1` trước khi đọc `hold2`, đánh giá 8 mục hoàn chỉnh và xuất JSON + Markdown + 3 hình PNG).
- `docs/results/RESULTS_FINAL_V2.json` — Tệp số liệu gốc cấu trúc đầy đủ cho toàn bộ 8 mục đánh giá cuối v2 (được API `/benchmark/summary` và kiểm toán S15 đọc trực tiếp).
- `docs/results/RESULTS_FINAL_V2.md` — Tài liệu bảng biểu chuẩn học thuật tiếng Việt (nguồn số duy nhất cho báo cáo S13/S14; mọi bảng theo đồ thị đều có cột `v1`, nguồn JSON và lệnh sinh).
- `docs/results/V2_FINDINGS.md` — Bản tổng kết 1 trang trả lời thẳng 5 điểm yếu bằng số liệu `hold2`, gắn nhãn **ĐẠT / MỘT PHẦN / KHÔNG ĐẠT** cho từng điểm.
- `docs/results/claims.json` — Mảng **76 mục số liệu chính** (`≥ 40` mục yêu cầu), trích xuất và kiểm chứng đường dẫn tự động từ `RESULTS_FINAL_V2.json` phục vụ kiểm toán tự động ở S15.
- `docs/figures/net_vs_far_share.png` — Biểu đồ đường `net` theo tỷ lệ truy vấn xa $p \in [0\%, 60\%]$ cho 7 đồ thị (cả headline bảo thủ và `B_dev`, kèm dấu sao `hold2u`).
- `docs/figures/transfer_hold2.png` — Biểu đồ 2 khung: đường cong học chuyển giao LOGO (`Z0`, `F100`, `F+` tại $N \in \{300, 1000, 3000\}$) đối chiếu trong-đồ-thị và biểu đồ cột từng vùng trên `hold2`.
- `docs/figures/alt_regimes_hold2.png` — Biểu đồ 2 khung: tổng thời gian 5 thuật toán và headroom Portfolio 3 vs Portfolio 5 trên 6 tổ hợp ALT `hold2`.
- `docs/sessions/S10_danh_gia_cuoi.md` — Đánh dấu hoàn thành tất cả các mục công việc và tiêu chí.
- `docs/sessions/reports/S10_REPORT.md` — Báo cáo tổng kết phiên S10.

## 4. Tiêu chí hoàn thành

- [x] Tái hiện v1 trong `±0,002` (mục 1) — **Đạt:** `da_nang 0,99147`, `ha_noi 1,00494`, `ha_noi_big 1,08878`, `vn_north 1,06609`, độ lệch `|Δ| = 0,00000` trên cả 4 đồ thị (`RESULTS_FINAL_V2.md` Mục 1).
- [x] Mọi bảng ở mục 2–7 (cùng mục 8 lệch phiên) có trong `RESULTS_FINAL_V2.md`; kể cả kết quả âm — **Đạt:** Đầy đủ các bảng Mục 1 đến Mục 8.2, báo cáo nguyên văn cả 4 đồ thị `net ≤ 1`, 6/6 tổ hợp ALT P5 `net < 1`, và sai số MAE âm của `P1` so với hằng `1,00`.
- [x] `V2_FINDINGS.md` có nhãn ĐẠT/MỘT PHẦN/KHÔNG ĐẠT cho 5 điểm yếu, có số — **Đạt:** Điểm yếu 1 `ĐẠT`, Điểm yếu 2 `MỘT PHẦN`, Điểm yếu 3 `MỘT PHẦN`, Điểm yếu 4 `ĐẠT`, Điểm yếu 5 `ĐẠT` (`docs/results/V2_FINDINGS.md`).
- [x] `claims.json` ≥ 40 mục — **Đạt:** **76 mục**, kiểm chứng 100% đường dẫn nguồn trong `RESULTS_FINAL_V2.json` và khớp chuỗi văn bản trong `RESULTS_FINAL_V2.md` (`docs/results/claims.json`).
- [x] `S10_REPORT.md` liệt kê: headline v2 bảo thủ nhất từng đồ thị, và **mọi điểm mâu thuẫn với v1** — **Đạt** (trình bày đầy đủ tại Mục 2.1, 2.2 và 2.3).

## 5. Lệch so với kế hoạch / quyết định đã tự đưa ra

- **Số đồ thị hoạt động được chấm là 7 (trong tổng số 9 vùng khảo sát):** Tuân thủ đúng danh sách đóng băng `ml/freeze_v2.json["graphs"]` (`ml.graphs.ALL`), gồm 7 vùng đạt ngưỡng `≥ 25.000` đỉnh; 2 vùng `can_tho` (17.204 đỉnh) và `nha_trang` (18.505 đỉnh) đã bị S02 loại trước đóng băng và vẫn được liệt kê minh bạch trong Bảng 2.1 của `RESULTS_FINAL_V2.md` và `S10_REPORT.md`.
- **Thực thi chính xác cổng đóng băng `G2` trong đánh giá chuyển giao LOGO (Mục 3):** Hàm tiện ích `ml.pooled.transfer_logo` viết ở S04a mặc định dùng cổng khoảng cách `G1` (`gate_km=10.0`); để tuân thủ tuyệt đối Quy tắc D13 ("mọi cấu hình đọc từ `ml/freeze_v2.json`") và đảm bảo so sánh đồng nhất với mô hình trong-đồ-thị ở Mục 2 mà không sửa file đóng băng `ml/pooled.py`, `scripts/final_eval_v2.py` gọi trực tiếp các hàm nền của `ml.pooled` kết hợp mặt nạ cổng `ml.gate.apply_gate(..., freeze["gate"])` và chi phí đóng băng (`108,8347 µs` + `3,095 µs`).
- **Tách bạch đối chứng của `P1` và `P2` ở Mục 6 theo đúng mục tiêu dự báo:** Thực hiện đúng chỉ dẫn S10 dòng 45 (*"mô hình trong cùng đồ thị cho P1; mô hình gộp zero-shot cho P2"*), đồng thời lưu kèm cả sai số chéo `P2_vs_within_hold2` và `P2_vs_Z0_hold2` trong `RESULTS_FINAL_V2.json` cùng bảng tách riêng 7 điểm chiều dài, 13 điểm Portfolio 3 và 6 điểm ALT Portfolio 5.
- **Không phát sinh lỗi mã nào sau khi chạy `hold2`:** Lệnh `python scripts/final_eval_v2.py` hoàn tất ngay ở lần chạy đầu tiên và duy nhất trên `hold2`/`hold2u`.

## 6. Vấn đề cho phiên điều phối

- Không có vấn đề chặn.
- **Thông báo cho S12 (đang `PARTIAL` chờ S10):** Tệp `docs/results/RESULTS_FINAL_V2.json` đã sẵn sàng; endpoint `GET /benchmark/summary` của `api/main.py` có thể đọc ngay lập tức, và các con số headline bảo thủ từng đồ thị nằm tại `section2_within_graph.hold2[*].headline.net`.
- **Thông báo cho S13b, S13c, S14 và S15:** Mọi số liệu báo cáo chương 3–4 và slide cần trích dẫn thống nhất từ `docs/results/RESULTS_FINAL_V2.md` và `docs/results/claims.json` (76 mục), đặc biệt lưu ý 6 điểm đối chiếu/điều chỉnh so với v1 tại Mục 2.3 của báo cáo này.

## 7. Việc người dùng cần làm (nếu có)

- Không có. Có thể chuyển sang hoàn tất S12, S13b, S13c, S14 và kiểm toán cuối S15.

## 8. Nếu được gọi tiếp (chỉ khi PARTIAL)

- Không áp dụng (`DONE`).

## 9. Nhật ký

| Ngày giờ | Việc |
|---|---|
| 2026-12-17 00:12–00:18 | Đọc `_COMMON.md`, `S10_danh_gia_cuoi.md`, kiểm tra điều kiện đầu vào (`S09_REPORT.md` DONE, `hold2_integrity.md` xác nhận chưa chấm `hold2`, `ml/freeze_v2.json`, tag `freeze-v2`, `S04a/S06/S07/S08_REPORT.md`) và rà giao diện `ml/pooled.py`, `ml/gate.py`, `ml/breakeven.py`. |
| 2026-12-17 00:18–00:24 | Cài đặt `scripts/mix_reweight.py` và `scripts/final_eval_v2.py`; kiểm tra cú pháp và `--help` thành công trước khi chạm dữ liệu `hold2`. |
| 2026-12-17 00:24–00:28 | Giữ khoá `lock.ps1 heavy-start S10`, chạy đúng một lần `python scripts/final_eval_v2.py` (`222,8 s`), xác nhận tái hiện v1 `hold1` (`diff = 0,00000`), sinh `RESULTS_FINAL_V2.json/.md` và 3 hình PNG, nhả khoá `heavy-end S10`. |
| 2026-12-17 00:29–00:35 | Kiểm tra trực quan 3 biểu đồ PNG và bảng số liệu; biên soạn `docs/results/V2_FINDINGS.md`, sinh & kiểm chứng đường dẫn 76 mục `docs/results/claims.json`, hoàn tất `S10_REPORT.md`. |
