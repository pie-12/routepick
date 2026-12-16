# PIPELINE FREEZE V2 — 16/12/2026

Tài liệu này đóng băng toàn bộ cấu hình thực nghiệm đợt hoàn thiện v2 (`ml/freeze_v2.json`, tag `freeze-v2`) **trước khi** sinh bất kỳ tập truy vấn đánh giá cuối `hold2` hay `hold2u` nào. Mọi phép đánh giá ở S10 và triển khai ở S12 đọc trực tiếp cấu hình từ `ml/freeze_v2.json`, không điều chỉnh thêm bất kỳ siêu tham số, tập đặc trưng, quy tắc cổng hay ngưỡng nào sau thời điểm đóng băng.

---

## 1. Tập đồ thị và tập truy vấn (D1, D2)

### 1.1. Tập đồ thị (vùng đô thị cắt theo bbox)

Registry `ml/graphs.py` quản lý 9 vùng đô thị cắt theo hộp giới hạn kinh vĩ độ (`lon_min, lat_min, lon_max, lat_max`) từ `data/raw/vietnam-latest.osm.pbf` (giữ thành phần liên thông mạnh lớn nhất, landmark hai chiều $k = 16$). Theo quy tắc sàng lọc đăng ký trước ở S02 (ngưỡng tối thiểu 25.000 đỉnh, mở rộng bbox tối đa một lần $+0{,}05^\circ$ mỗi phía), **7 đồ thị đạt chuẩn** tạo thành danh sách đóng băng `ml.graphs.ALL`, còn 2 đồ thị nhỏ (`can_tho`, `nha_trang`) được đánh dấu `excluded = True`:

| STT | Slug | Phân nhóm | Trạng thái `ALL` | Bbox cuối (`lon_min, lat_min, lon_max, lat_max`) | Số đỉnh | Số cạnh có hướng |
|---:|---|---|---|---|---:|---:|
| 1 | `da_nang` | Đồ thị cũ (`OLD`) | Đưa vào `ALL` | `(107.90, 15.95, 108.35, 16.15)` | 24.576 | 64.210 |
| 2 | `ha_noi` | Đồ thị cũ (`OLD`) | Đưa vào `ALL` | `(105.70, 20.90, 105.95, 21.15)` | 50.909 | 124.787 |
| 3 | `ha_noi_big` | Đồ thị cũ (`OLD`) | Đưa vào `ALL` | `(105.62, 20.82, 106.02, 21.22)` | 116.073 | 288.443 |
| 4 | `vn_north` | Đồ thị cũ (`OLD`) | Đưa vào `ALL` | `(105.40, 20.50, 106.21, 21.30)` | 297.114 | 733.879 |
| 5 | `hai_phong` | Đồ thị mới (`NEW`) | Đưa vào `ALL` | `(106.50, 20.72, 106.85, 20.98)` | 30.513 | 70.777 |
| 6 | `hue` | Đồ thị mới (`NEW`) | Đưa vào `ALL` (mở rộng bbox 1 lần) | `(107.35, 16.23, 107.80, 16.63)` | 26.075 | 65.495 |
| 7 | `ho_chi_minh` | Đồ thị mới (`NEW`) | Đưa vào `ALL` | `(106.60, 10.68, 106.90, 10.92)` | 82.451 | 189.995 |
| 8 | `can_tho` | Khảo sát S02 | Loại (`< 25.000` đỉnh sau mở rộng $+0{,}05^\circ$) | `(105.55, 9.85, 106.00, 10.25)` | 17.204 | 42.870 |
| 9 | `nha_trang` | Khảo sát S02 | Loại (`< 25.000` đỉnh sau mở rộng $+0{,}05^\circ$) | `(109.00, 12.05, 109.40, 12.50)` | 18.505 | 44.103 |

Mọi mô tả trong báo cáo sử dụng thuật ngữ chính xác là *"vùng đô thị cắt theo bbox"*, không đồng nhất với địa giới hành chính toàn thành phố.

### 1.2. Các tập truy vấn và quy tắc sinh

| Tập truy vấn | Kích thước / đồ thị | Seed | Quy tắc sinh | Vai trò sử dụng |
|---|---:|---:|---|---|
| `dev` | 3.000 | `42` | Phân tầng khoảng cách chim bay `30% / 40% / 30%`: `near` ($< 2\text{ km}$), `mid` ($2\text{–}10\text{ km}$), `far` ($\ge 10\text{ km}$); đồ thị cũ giữ nguyên tệp `*_3k` / `vn_north` | Huấn luyện mô hình, LOGO chọn biến thể (S04b), chọn cổng và hiệu chỉnh dự báo hoà vốn (S07) |
| `hold1` | 2.000 (chỉ 4 đồ thị `OLD`) | `2027` | Phân tầng `30% / 40% / 30%`, đã đóng băng ở `freeze-v1` | Chỉ dùng để kiểm tra tái hiện kết quả v1 ($\pm 0{,}002$) và đối chiếu lịch sử |
| `hold2` | 2.000 | `3031` | Phân tầng `30% / 40% / 30%` (`--mode stratified`), kiểm tra 0 cặp trùng với `dev`, `hold1`, `hold2u` | Tập đánh giá cuối chính thức (chỉ sinh ở S09 **sau** `freeze-v2`, chấm một lần ở S10) |
| `hold2u` | 1.000 | `3032` | Ngẫu nhiên đều hai đỉnh khác nhau (`--mode uniform`), kiểm tra 0 cặp trùng với `dev`, `hold1`, `hold2` | Tập đánh giá cuối phân phối tự nhiên, kiểm định độc lập với cơ cấu thiết kế `30/40/30` |

Giao thức đo thời gian thực thi (S01, S09): 1 lần warm-up + 11 lần đo xoay vòng thứ tự thuật toán, lấy trung vị theo từng truy vấn, chạy độc quyền qua `scripts/run_bench_batch.ps1` có kiểm định canary đầu/cuối cửa sổ (`valid: true` trong `_manifest.jsonl`) và `verify` đạt `mismatches = 0`.

---

## 2. Biến thể đặc trưng được chọn và lý do (D5, S04b)

- **Biến thể đóng băng:** **`V2`** (**23 đặc trưng**), sinh bởi `pipeline.features_v2.add_v2_columns(df, graphfeat)` và trích theo thứ tự `variant_columns("V2")`:
  1. *11 đặc trưng cục bộ và tỉ số landmark không phụ thuộc quy mô gốc (`V1_BASE`):* `degree_src`, `degree_dst`, `deg_min`, `deg_max`, `deg_ratio`, `nb_deg_src`, `nb_deg_dst`, `hops_estimate`, `lb_over_euclid`, `euclid_over_lb`, `lb_hops`.
  2. *7 đặc trưng chuẩn hoá vô hướng mới (`S_COLUMNS`):* `s_euclid_over_diam`, `s_log_hops`, `s_lm1_over_euclid`, `s_lm2_over_euclid`, `s_lm3_over_euclid`, `s_lm4_over_euclid`, `s_lbmean_over_euclid`.
  3. *1 đặc trưng quy mô logarit (`V1a`):* `log_euclidean`.
  4. *4 đặc trưng ngữ cảnh cấp đồ thị (`G_MODEL_COLUMNS`, tính từ đồ thị tĩnh với `seed = 7`, 500 cặp cách nhau $\ge 100\text{ m}$):* `g_log_n`, `g_lbtight`, `g_oneway_share`, `g_mean_edge_len`.
- **Lý do chọn (nguồn: `docs/results/decision_variant.md`, `docs/results/logo_dev.json`):**
  - Tiêu chí đăng ký trước: trung bình net speedup có cổng 10 km theo `B_dev` dưới giao thức Leave-One-Graph-Out (LOGO) trên 7 đồ thị `dev`, họ `mlp`, không cost-sensitive.
  - Kết quả LOGO trên 7 đồ thị: `V0` (38 cột gốc chứa mét tuyệt đối) = `0,9219`; `V1` (18 cột) = `0,9760`; `V1a` (19 cột) = `0,9820`; **`V2` (23 cột) = `0,9987`** (`0,99866`).
  - Theo **Quy tắc 1** ở S04b, `V2` đứng đầu và hơn biến thể kế tiếp (`V1a`) tới `+0,0167` ($\ge 0{,}005$, nên Quy tắc 2 ưu tiên biến thể gọn hơn không kích hoạt).

---

## 3. Mô hình triển khai và siêu tham số (D3, D4, S04b)

- **Portfolio chính (3 thuật toán không cần tiền xử lý chỉ mục nặng):** `dijkstra`, `astar`, `bidir`.
- **Cấu hình mô hình đóng băng:** `Pipeline([("scale", StandardScaler()), ("model", MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=1500, early_stopping=True, random_state=42))])`.
- **Trọng số mẫu theo chi phí (`cost_sensitive`):** **`false`**.
- **Đường suy luận triển khai:** xuất sang ONNX bằng `skl2onnx` với tuỳ chọn `zipmap=False`, thực thi trên `onnxruntime` (`CPUExecutionProvider`, đơn luồng).
- **Lý do giữ MLP không cost-sensitive (nguồn: `docs/results/decision_variant.md`, `docs/results/logo_dev_cs.json`):**
  - Trên biến thể `V2`, họ mô hình có trung bình LOGO cao nhất là `histgb` (`0,9998`), trong khi `mlp` đạt `0,9987` (chênh `0,0012` $\le 0{,}01$); theo **Quy tắc 3**, giữ `mlp` để nhất quán với đường triển khai ONNX nhẹ từ v1 (`logreg` chỉ đạt `0,9020`, `rf` đạt `0,9597`).
  - Huấn luyện `mlp` có trọng số chi phí (`cost_sensitive = true`) trên `V2` đạt `0,9970`, thấp hơn bản không trọng số `-0,0016` (không đạt ngưỡng `+0,005` của **Quy tắc 4**), do đó chốt `cost_sensitive = false`.

---

## 4. Cổng chi phí và chi phí quyết định (D8, D10, S07, S08)

### 4.1. Cổng chi phí được chọn: `G2` (`G2_pooled`)

- **Quyết định từ S07 (`docs/results/decision_gate.md`, `docs/results/gate_dev.json`):** Thay cổng khoảng cách cố định `G1` (10 km) bằng cổng hồi quy tuyến tính dự đoán thời gian chạy baseline **`G2` (`G2_pooled`)**.
- **Bằng chứng kiểm định quy tắc chấp nhận đăng ký trước:**
  - Trên toàn bộ 21.000 truy vấn `dev` gộp của 7 đồ thị dưới mô hình LOGO `V2 + mlp`, `G2_pooled` đạt `net = 1,0369` so với `G1` đạt `1,0300`; hiệu ghép cặp **`net_G2 − net_G1 = +0,0069`**, khoảng tin cậy bootstrap 95% (2.000 lần, `seed = 7`) là **`[+0,0056; +0,0084]`** (cận dưới $> 0$ và hiệu trung bình $\ge +0{,}005$). Tính trung bình đều theo 7 đồ thị, net LOGO tăng từ `0,9987` (`G1`) lên **`1,0158`** (`G2_pooled`, hiệu `+0,0172`, CI 95% `[+0,0151; +0,0193]`). Cổng `G3` không đạt (`-0,0044`, CI `[-0,0059; -0,0028]`).
- **Công thức thực thi thuần NumPy (không gọi ONNX):**
  - Vector 7 đặc trưng cổng (tập con trực tiếp của `V2`): `columns = ["log_euclidean", "lb_over_euclid", "s_lm1_over_euclid", "g_log_n", "g_lbtight", "g_oneway_share", "g_mean_edge_len"]`.
  - Dự đoán thời gian chạy baseline (ms):
    $$\widehat{\log T}_{\text{base}}(x) = \sum_{j=1}^{7} w_j \frac{x_j - \mu_j}{\sigma_j} + b, \qquad \widehat{T}_{\text{base}}(x) = \exp\!\big(\operatorname{clip}(\widehat{\log T}_{\text{base}}(x), -50, 50)\big).$$
  - Quy tắc mở cổng: gọi bộ chọn MLP khi và chỉ khi $\widehat{T}_{\text{base}}(x) > \theta$, với ngưỡng đóng băng từ `decision_gate.md` là $\theta = c_{\text{S07}} / (\hat{\varphi}_{\text{pool}} \cdot \hat{h}_{\text{pool}}) = 0{,}051 / (0{,}280168 \times 0{,}115366) = 1{,}577884\text{ ms}$; ngược lại bỏ qua mô hình và chạy thẳng thuật toán mặc định (`B_dev` hoặc `baseline_hat`). Toàn bộ vector `coef`, `intercept`, `mean`, `scale` và `theta_rule` được lưu nguyên văn trong `ml/freeze_v2.json`.

### 4.2. Phép đo lại chi phí quyết định ở S08 và áp dụng Quy tắc D8

Phép đo thực hiện một lần trong cửa sổ khoá độc quyền `lock.ps1 bench-start S08` → `bench-end S08` khi CPU nền rảnh (`< 12%` liên tục 30 giây), nguồn `scripts/measure_overhead_v2.py` và `docs/results/overhead_v2.json`:

| Thành phần đo | Giao thức đo | Trung vị đo được (µs/truy vấn) | Ghi chú |
|---|---|---:|---|
| Suy luận ONNX một dòng (`V2`, 23 cột) | MLP 64–32, `zipmap=False`, CPU đơn luồng (`intra_op=1, inter_op=1`), 50 warm-up + trung vị 7 vòng × 300 lần | `42,7827` | Khớp dự đoán sklearn `100,0%`; chế độ lô 256 dòng tham khảo: `0,6833 µs/dòng` (v1 38 cột: `48,1 µs` đơn dòng) |
| `CityContext.features` (`ha_noi`) | 300 truy vấn đầu của `dev_q` / 300, trung vị 7 vòng | `30,3137` | Bao gồm chi phí khởi tạo bảng `pandas.DataFrame` cho lô 300 dòng (trên lô 3.000 dòng: `4,6004 µs/truy vấn`) |
| `add_v2_columns` (`ha_noi`, `V2`) | Biến đổi sang đặc trưng `s_*` và `g_*` trên 300 truy vấn / 300, trung vị 7 vòng | `33,4620` | Bao gồm `df.copy(deep=True)` và kiểm tra hữu hạn từng cột DataFrame (trên lô 3.000 dòng: `4,2633 µs/truy vấn`) |
| **Tổng trích đặc trưng (`n = 300`)** | Trung vị 7 vòng của `(CityContext.features + add_v2_columns) / 300` | **`66,0520`** | Trên lô 3.000 dòng tham khảo: `8,8637 µs/truy vấn` |
| **Tổng mô hình + đặc trưng đo mới** | `single_row_median_us + total_features_median_us_per_query` | **`108,8347`** | Lệch `+57,8347 µs` (**`+113,40%` > `20%`**) so với mốc `51,0 µs` của v1 |
| **Phép cổng tuyến tính `G2`** | `gate_g2_single_fast` thuần NumPy, 200 warm-up + trung vị 7 vòng × 10.000 lần | **`3,0950`** | Đạt ngưỡng $\le 5{,}0\text{ µs}$ (tương thích số đo S07 `2,9532 µs`) |

- **Áp dụng Quy tắc D8 (ghi đậm cho S10):** Vì tổng chi phí mô hình và trích đặc trưng đo theo đúng giao thức lô 300 truy vấn (`108,8347 µs`) lệch **`+113,40%` (> `20%`)** so với `51,0 µs` (nguyên nhân vật lý: ONNX một dòng giảm từ `48,1 µs` xuống `42,78 µs`, nhưng phép đo v2 cộng đầy đủ thời gian tạo và sao chép `pandas.DataFrame` của `CityContext.features` + `add_v2_columns` trên 300 dòng thay vì hằng số xấp xỉ `3,0 µs` thời kỳ tiền landmark của v1), **toàn bộ đánh giá v2 ở S10 sử dụng chi phí quyết định mới `c = 108,8347 µs` (`0,1088347 ms`) cho mỗi truy vấn mở cổng gọi mô hình, cộng thêm chi phí cổng `gate = 3,095 µs` (`0,003095 ms`) tính trên mọi truy vấn khi dùng `G2`**. Riêng bước kiểm tra tái hiện v1 trên `hold1` (S10 Mục 1) vẫn giữ nguyên cấu hình đóng băng v1 (`V0`, cổng 10 km, `51,0 µs`).

---

## 5. Hai baseline, quy tắc headline và độ đo (D6, D7)

- **Hai baseline cố định:**
  1. `B_dev`: thuật toán cố định trong portfolio đang xét có tổng thời gian chạy nhỏ nhất trên tập `dev` của đồ thị đó (không nhìn tập đánh giá).
  2. `B_hold`: thuật toán cố định có tổng thời gian chạy nhỏ nhất trực tiếp trên chính tập đang chấm (`hold2` hoặc `hold2u`).
- **Quy tắc headline v2 bảo thủ:** Báo cáo đầy đủ `net` theo cả `B_dev` và `B_hold`; **con số headline của mỗi đồ thị là giá trị thấp hơn trong hai số**:
  $$\text{net}_{\text{headline}} = \min\!\big(\text{net}(B_{\text{dev}}),\ \text{net}(B_{\text{hold}})\big).$$
- **Độ đo chính và phụ:**
  - *Độ đo chính:* `net_speedup` theo tổng thời gian $\sum T_{\text{base}} / \sum (T_{\text{policy}} + \text{cost})$, kèm khoảng tin cậy 95% từ bootstrap ghép cặp 2.000 lần với **`seed = 7`**.
  - *Độ đo phụ:* phần trăm thời gian giảm $100 \times (1 - 1/\text{net})$, độ thay đổi trung vị (`median_delta_pct`), độ thay đổi phân vị 95 (`p95_delta_pct`), thống kê thắng/hoà/thua (`W/T/L`), `oracle`, tỷ lệ khai thác headroom, và tỷ lệ mở cổng (`coverage`). Giữa các đồ thị chỉ tổng hợp mô tả (số đồ thị có `net > 1`, trung bình cộng), không chạy kiểm định giả thuyết trên cỡ mẫu 7 đồ thị.

---

## 6. Giao thức chuyển giao và huấn luyện gộp LOGO (D9)

Với mỗi đồ thị đích $g$ trong 7 đồ thị `ml.graphs.ALL`, tập huấn luyện nguồn gộp lấy `3.000` truy vấn `dev` từ mỗi đồ thị trong 6 đồ thị còn lại (`18.000` dòng, `seed = 42`), huấn luyện `V2 + mlp` (`cost_sensitive = false`), rồi chấm trên toàn bộ `hold2` và `hold2u` của $g$ theo 3 chế độ chọn/bổ sung dữ liệu đích:

1. **`Z0` (Zero-shot hoàn toàn):** Không dùng bất kỳ thời gian chạy nào của đồ thị đích; thuật toán mặc định dưới cổng `baseline_hat` được suy ra từ 3 mô hình hồi quy `HistGradientBoostingRegressor` dự đoán $\log(1 + T_a)$ huấn luyện trên dữ liệu gộp nguồn (`seed = 42`).
2. **`F100` (Headline chuyển giao, 100 truy vấn pilot chỉ chọn baseline):** Hoán vị tất định tập `dev` của đồ thị đích bằng **`seed = 5`**, lấy `n = 100` truy vấn đầu tiên chỉ để tìm thuật toán có tổng thời gian nhỏ nhất làm `baseline_hat`; bộ phân loại MLP giữ nguyên mô hình gộp nguồn không huấn luyện lại.
3. **`F+(N)` (Bổ sung truy vấn đích vào tập huấn luyện gộp):** Dùng cùng hoán vị `dev` của đồ thị đích với **`seed = 5`**, lấy $N \in \{300, 1000, 3000\}$ truy vấn đầu của `dev` đích để vừa chọn `baseline_hat` vừa gộp thêm vào tập huấn luyện nguồn rồi huấn luyện lại MLP (`seed = 42`). Toàn bộ mẫu bổ sung lấy từ `dev` của đồ thị đích, tuyệt đối không trích từ `hold2` hay `hold2u`.

---

## 7. Giao thức dự báo hoà vốn từ mẫu thử pilot (D11)

- **Kích thước mẫu thử pilot:** $N \in \{50, 100, 300, 1000\}$ truy vấn rút ngẫu nhiên không hoàn lại từ tập **`dev`** của từng điểm `(đồ thị, chế độ)`, lặp **`50` lần/điểm** với `SeedSequence` gốc **`master_seed = 202607`**.
- **Hai bộ dự báo:**
  1. `P1` (không cần mô hình chọn): đo $\bar{T}_{\text{pilot}}$, headroom $h_{\text{pilot}}$ và tỷ lệ truy vấn $\ge 10\text{ km}$ trên mẫu pilot; ước lượng $\hat{\varphi} = a + b \log \bar{T}_{\text{pilot}}$ bằng OLS khớp trên `dev` của các đồ thị khác (loại bỏ toàn bộ điểm cùng đồ thị — *leave-one-graph-group-out*); dự báo $\widehat{\text{net}} = 1 / (1 - \hat{\varphi} h_{\text{pilot}} + \hat{\rho})$. Đối chiếu với `net` thật của mô hình trong-đồ-thị đo trên `hold2`.
  2. `P2` (dùng mô hình gộp zero-shot trên pilot): chấm trực tiếp bộ phân loại gộp LOGO kèm cổng đã chọn trên $N$ truy vấn pilot để ước lượng $\widehat{\text{net}}$, đối chiếu với `net` thật trên `hold2`.
- **Hai đối chứng ngây thơ (controls):** (i) hằng số `naive_one` ($\widehat{\text{net}} \equiv 1{,}00$); (ii) hằng số `naive_mean` (trung bình `net` trên `dev` của các đồ thị khác theo *leave-one-graph-group-out*). Báo cáo MAE và độ chính xác quyết định nhị phân `net > 1` (tổng hợp chung và tách riêng nhóm đồ thị chiều dài / nhóm chế độ thời gian động).

---

## 8. Giao thức ALT với landmark lỗi thời dưới trọng số động (D12)

- **Phạm vi:** 3 đồ thị (`da_nang`, `ha_noi`, `ha_noi_big`) $\times$ 2 chế độ trọng số thời gian (`tpeak` — ùn tắc giờ cao điểm toàn cục; `tinc` — sự cố cục bộ nhân 3 trọng số trong 5 vùng bán kính $1.500\text{ m}$, `seed = 11`) = **6 tổ hợp**, đo trên tập truy vấn `hold2` (2.000 truy vấn/đồ thị, 11 lần lặp/truy vấn).
- **Binary và portfolio 5 thuật toán:** `benchmark/build/routepick_bench_v2.exe` (đã kiểm chứng tương đương thời gian thực thi $\le 5\%$ so với `routepick_bench.exe` v1 trong `docs/results/exe_equivalence.md`, độ lệch thực tế $+0{,}17\%$ đến $+0{,}89\%$), chạy 5 thuật toán `dijkstra, astar, bidir, alt_stale, alt_fresh`.
- **Tham số chuẩn hoá heuristic và landmark:**
  - Chế độ `tpeak` ($v_{\max} = 76{,}5\text{ km/h} = 21{,}25\text{ m/s}$): `--h-scale 0.047059`, `--landmarks-stale data/processed/<g>_tfree_landmarks.csv`, `--landmarks-fresh data/processed/<g>_tpeak_landmarks.csv`.
  - Chế độ `tinc` ($v_{\max} = 90{,}0\text{ km/h} = 25{,}00\text{ m/s}$): `--h-scale 0.04`, `--landmarks-stale data/processed/<g>_tfree_landmarks.csv`, `--landmarks-fresh data/processed/<g>_tinc_landmarks.csv`.
  - Bảng đặc trưng của bộ chọn được trích xuất trong ngữ cảnh `<g>_tfree` (dùng đúng landmark `stale` sẵn có trước khi biến động giao thông xảy ra). Mọi tệp truy vấn `hold2` phải qua bước `verify` đạt `mismatches = 0` trước khi đo.

---

## 9. Danh sách kết quả bắt buộc báo cáo kể cả khi âm (D14)

Để ngăn thiên lệch chọn lọc kết quả có lợi (*cherry-picking*), báo cáo cuối S10 và luận văn S13 bắt buộc công bố nguyên văn tất cả các hạng mục sau dù `net <= 1` hay giả thuyết ban đầu bị bác bỏ:

1. **Toàn bộ 7 đồ thị hoạt động trong `ml.graphs.ALL`** trên cả hai tập `hold2` (phân tầng) và `hold2u` (ngẫu nhiên đều), theo cả hai baseline `B_dev` và `B_hold`, lấy số thấp hơn làm headline — bao gồm đầy đủ các đồ thị quy mô nhỏ/vừa có `net < 1`.
2. **Đối chiếu song song v1 (`hold1`) và v2 (`hold2`, `hold2u`)** trên 4 đồ thị cũ, chỉ rõ mọi thay đổi về baseline cố định tốt nhất (đặc biệt giữa `astar` và `bidir` trên `ha_noi_big`) và tác động của chi phí quyết định mới `108,8347 µs`.
3. **Kết quả chuyển giao LOGO (`Z0`, `F100`, `F+` tại $N \in \{300, 1000, 3000\}$)** đối chiếu trực tiếp với mô hình trong-đồ-thị, kể cả khi mô hình gộp thua mô hình trong-đồ-thị (`net_gộp - net_trong < 0`) hoặc `Z0` chọn sai baseline.
4. **Đường cong cơ cấu truy vấn (`mix_reweight`) và ngưỡng tỷ lệ truy vấn xa tối thiểu $p^*$** để đạt `net > 1` cho từng đồ thị, ghi rõ `"không đạt"` đối với mọi đồ thị không vượt nổi `1,000` ở bất kỳ tỷ lệ $p \in [0\%, 60\%]$ nào.
5. **Đối chiếu cổng đóng băng `G2` với hai mốc đối chứng `G0` (không cổng) và `G1` (10 km)** trên `hold2` (độ phủ, trung vị, p95, net sau khi trừ chi phí cổng `3,095 µs`), kể cả trường hợp `G2` không thắng `G1` trên tập kiểm tra độc lập.
6. **Sai số MAE và độ chính xác quyết định của cả `P1` và `P2`** so với hai đối chứng ngây thơ ở mọi kích thước pilot $N \in \{50, 100, 300, 1000\}$, kể cả sự suy giảm MAE của `P2` khi áp chéo miền từ trọng số chiều dài (mét) sang trọng số thời gian (giây).
7. **Đầy đủ cả 6 tổ hợp ALT (`3 đồ thị × 2 chế độ`)** trong portfolio 5 thuật toán, kể cả khi `alt_fresh` (hoặc `alt_stale` dưới `tinc`) áp đảo hoàn toàn làm bộ chọn ML đạt `net < 1` ở cả 6/6 tổ hợp.

---

## 10. Cam kết tính trung thực của đánh giá cuối (D13)

1. Tại thời điểm lập và gắn thẻ `freeze-v2`, **chưa tồn tại bất kỳ tệp dữ liệu `*hold2*` nào** trong thư mục `data/` (đã kiểm chứng bằng `Get-ChildItem data -Recurse -Filter "*hold2*"` trả về rỗng).
2. Tập `hold2` (seed `3031`) và `hold2u` (seed `3032`) chỉ được sinh và đo ở phiên S09 **sau** khi commit đóng băng này và thẻ `freeze-v2` đã được ghi nhận trong lịch sử Git; S09 tuyệt đối không chạy mô hình hay tính `net`.
3. Phiên S10 chạy đánh giá cuối **đúng một lần** bằng cấu hình cố định đọc từ `ml/freeze_v2.json`. Không một tham số, biến thể đặc trưng, cổng hay quy tắc tính baseline nào được phép thay đổi sau khi nhìn thấy kết quả `hold2`.
4. Trong trường hợp phát hiện lỗi mã nguồn làm sai lệch tính toán kỹ thuật ở S10, chỉ được phép sửa lỗi kỹ thuật đó, chạy lại toàn bộ kịch bản tất định, và bắt buộc lập biên bản minh bạch nêu rõ bản chất lỗi, phạm vi ảnh hưởng cùng bảng đối chiếu số trước/sau khi sửa lỗi; tuyệt đối không dùng lý do sửa lỗi để thử cấu hình mô hình khác.

---

## 11. Mã băm toàn vẹn SHA256 (từ `ml/freeze_v2.json`)

Mã băm SHA256 tính tại commit nền `c91eccf4ff3965511e1c7c2fd521d73cb4149ba6` (riêng mục `columns` là SHA256 UTF-8 của chuỗi nối 23 tên cột `V2` bằng dấu phẩy `","`):

| Thành phần | SHA256 |
|---|---|
| `columns` (23 cột `V2`) | `57560DD90F3BDBC6651FE3E20B9528EEECA07833190450B08B1C1AB9C98E8E3E` |
| `ml/pooled.py` | `7F296B46A123C37190FFC66231E3C2F93A6D4115FB56AA78EAB7EC67D909660D` |
| `ml/gate.py` | `A0E20429E6CF30CFB20D3A0C8394D11BF951B9A6168798B07C8A7999330936A2` |
| `ml/breakeven.py` | `D6C876D218C23010F23E2FB1204DB2910290D02FA5D0AA22593B2347CB4D592A` |
| `pipeline/features_v2.py` | `40071223D531AD6D2FB8DEA94D838F159756746E7B64B92D90DE87673E3A066E` |
| `pipeline/graph_features.py` | `24E0662D7A57FDAAD94C3946FBF3404E7F4F037B6FD88199672D83A40AEB9AAD` |
| `benchmark/src/main.cpp` | `6E6FC8F90F22CDAB980F79E2CCD349682637E4A5DC6E5B97336621596C2E6036` |
| `routepick_bench_v2.exe` | `626EDC6D6C1B7897E267C9B783E4A89ABD43DBADD689FA836951E3916EC9A887` |
