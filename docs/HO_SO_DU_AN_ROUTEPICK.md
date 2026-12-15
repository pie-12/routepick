> **LỖI THỜI (từ 23/11/2026).** Số liệu hiện hành nằm ở docs/results/RESULTS_FINAL.md (v1) và docs/results/RESULTS_FINAL_V2.md (v2, khi có). File này chỉ còn giá trị tham khảo cấu trúc.

# HỒ SƠ DỰ ÁN ROUTEPICK — bản giao cho reviewer AI

> **Mục đích của file này.** Đây là bản mô tả đầy đủ, tự chứa, về một đồ án chuyên ngành
> đã hoàn thành phần lớn. Người dùng sẽ dán file này cho một AI khác (Claude/Gemini) để xin
> (1) đánh giá phản biện, (2) kế hoạch cải thiện trong 6 ngày còn lại, (3) cách kể chuyện
> khi bảo vệ. Mọi con số dưới đây là số đo thật, không phải số dự kiến.
>
> **Ngày viết:** 22/11/2026. **Hạn nộp kết quả:** 30/11/2026. **Bảo vệ:** 03/12/2026–03/01/2027.
> **Còn lại:** 8 ngày, trong đó khoảng 6 ngày làm việc thực tế.

---

## 0. TL;DR cho reviewer

- **Sản phẩm:** RoutePick — nền tảng benchmark + chọn thuật toán tìm đường **theo từng truy vấn**
  trên mạng đường OpenStreetMap của Đà Nẵng và Hà Nội. Ba thuật toán trong portfolio:
  Dijkstra, A*, Bidirectional Dijkstra.
- **Kết quả chính (5-fold CV, dự đoán ngoài fold):** mô hình Random Forest đạt speedup
  **1,123×** (Đà Nẵng) và **1,166×** (Hà Nội) so với thuật toán cố định tốt nhất
  (Bidirectional). Oracle (cận trên) là **1,244×** và **1,266×** → mô hình khai thác
  **50–55%** khoảng cách tới oracle.
- **Cross-city:** ĐN→HN **1,118×** (CI 95%: 1,097–1,140); HN→ĐN **1,073×** (1,043–1,106).
- **Đặc trưng quyết định:** nhóm landmark (cận dưới ALT) mạnh nhất; chỉ cần 8 lần Dijkstra offline.
- **Chi phí suy luận:** 40 µs/truy vấn với ONNX (5,5% của runtime tìm đường ~0,7 ms).
- **Sản phẩm kèm theo:** web demo chạy thật (React + MapLibre, bản đồ offline), API FastAPI,
  SQLite, báo cáo 31 trang (DOCX/PDF), 15 slide tiếng Anh.
- **Điểm yếu lớn nhất:** runtime tuyệt đối nhỏ (~1 ms) nên lợi ích cảm nhận thấp; portfolio chỉ
  có 3 thuật toán cơ bản; accuracy chỉ 60–64% (nhưng metric chính là speedup, không phải accuracy).
- **Câu hỏi chính gửi reviewer:** với 6 ngày còn lại, nên dùng thời gian vào đâu để điểm bảo vệ
  cao nhất? (xem §16)

---

## 1. Bối cảnh và ràng buộc

| Hạng mục | Nội dung |
|---|---|
| Học phần | Đồ án Chuyên ngành 2, HK1 2026–2027, VKU (ĐH CNTT&TT Việt–Hàn, Đà Nẵng) |
| Nhóm | 2 người: Nguyễn Tùng Lâm (23IT138), Đàm Thanh Phượng (23IT219), lớp 23JIT |
| GVHD | TS. Đặng Đại Thọ |
| Yêu cầu của khoa | Đề tài **bắt buộc có AI/ML thực chất**; báo cáo **≥ 20 trang**; slide **tiếng Anh** |
| Điểm | GVHD 30% – Hội đồng 70% |
| Thủ tục AI4Life | Đã đăng ký với ý tưởng **TrafficWave** (dự đoán ùn tắc) từ 09/2026, **không khớp** với RoutePick — rủi ro thủ tục, chưa xử lý xong |
| Đề cương | Đã nộp bản về game (10/2026), sau đó đổi sang RoutePick; theo người dùng, việc đổi đã được duyệt, hạn giữ 30/11 |
| Năng lực nhóm | Lập trình mạnh (ICPC), ML cơ bản; máy laptop i7-9850H, GPU MX150 (không dùng GPU) |
| Ngân sách | Gần bằng 0, chạy hoàn toàn local |
| Ràng buộc dữ liệu | Không tự thu thập/gán nhãn tay; phải dùng dữ liệu công khai hoặc tự sinh |
| Hạn chế môi trường | Overpass/Nominatim bị chặn → dùng Geofabrik `.osm.pbf` + pyrosm |

---

## 2. Bài toán và phát biểu hình thức

Cho đồ thị mạng đường có hướng $G=(V,E)$, trọng số không âm $w$ (mét), và portfolio
$A=\{$Dijkstra, A*, Bidirectional$\}$. Với mỗi truy vấn $x=(s,t)$:

1. Trích vector đặc trưng $\phi(x)$ **chỉ từ thông tin tính nhanh** (không chạy tìm kiếm).
2. Mô hình dự đoán phân phối $p(a\mid\phi(x))$.
3. Chọn $\hat a=\arg\max_a p$; nếu $\max_a p<\tau$ thì fallback về thuật toán an toàn.
4. Chạy $\hat a$ và trả về đường đi + bằng chứng thời gian.

Nhãn huấn luyện: $a^*(x)=\arg\min_a T(a,x)$ với $T$ là **median** thời gian chạy qua 11 lần đo.

**Khác biệt so với per-graph selection:** cùng một đồ thị nhưng truy vấn ngắn, trung bình, dài
cần thuật toán khác nhau; đặc trưng của truy vấn (không chỉ của đồ thị) quyết định.

**Điểm quan trọng:** cả ba thuật toán đều trả **cùng một đường đi tối ưu** (đã kiểm chứng 0 sai
lệch trên 2.000 truy vấn). "Tối ưu" ở đây là chi phí đường đi; bài toán là tối ưu **thời gian**.

---

## 3. Hệ thống và kiến trúc

```
OSM .osm.pbf (Geofabrik)
   │  pyrosm: lọc driving, áp oneway, gộp chuỗi bậc 2
   ▼
Graph (largest SCC) ──► nodes.csv / edges.csv / graph.json
   │
   ├──► generate_queries.py  → 1.000 truy vấn phân tầng (gần/trung bình/xa)
   │
   ├──► routepick_bench.exe (C++17, CSR)
   │      bench      → runs.csv (runtime_ms, nodes_expanded, path_length)
   │      verify     → kiểm chứng khoảng cách 3 thuật toán
   │      landmarks  → SSSP từ 8 landmark (offline)
   │      solve      → JSON cho API (chạy live 3 thuật toán)
   │      nearest    → map lat/lon → node id
   │
   ├──► features.py (dùng chung cho train và API) → features.csv (46 cột)
   │
   ├──► ml/train.py (5-fold CV, 5 họ mô hình) → model.joblib / model.onnx
   ├──► ml/evaluate.py (cross-city) · ml/selective.py (risk–coverage)
   ├──► ml/ablation.py (theo nhóm đặc trưng)
   │
   └──► FastAPI (/query, /nearest, /benchmark/summary, /history, /queries/{city}/{id})
          └──► React + MapLibre (bản đồ offline từ GeoJSON) + SQLite log
```

**Quy mô mã nguồn:** 2.025 dòng Python (pipeline + ML + API + scripts), 790 dòng C++17
(benchmark), 947 dòng JS/JSX/CSS (web). Toàn bộ pipeline tái lập được bằng script, xem §17.

**Vì sao C++ cho benchmark:** cần đo thời gian chính xác và chạy 33.000 lần/tành phố; Python
không đủ ổn định. API gọi lại đúng binary này khi demo → số trên demo và số huấn luyện cùng
một cài đặt.

---

## 4. Dữ liệu

| | Đà Nẵng | Hà Nội |
|---|---:|---:|
| Bounding box (lon, lat) | 107,90–108,35; 15,95–16,15 | 105,70–105,95; 20,90–21,15 |
| Đỉnh | 24.576 | 50.909 |
| Cạnh có hướng | 64.210 | 124.787 |
| Bậc ra trung bình | 2,61 | 2,45 |
| Thành phần liên thông mạnh | 1 (toàn bộ) | 1 (toàn bộ) |
| Độ dài cạnh: trung vị / p95 | 66,7 m / 266 m | 61,7 m / 278 m |

- Nguồn: `vietnam-latest.osm.pbf` (Geofabrik, 332.779.297 byte, cập nhật 18/11/2026), giấy phép ODbL.
- Trọng số: **độ dài haversine** giữa hai đầu mút (không dùng `length` của OSM) để heuristic
  đường chim bay của A* là admissible **theo đúng trọng số**.
- Truy vấn: 1.000/thành phố, phân tầng 300 gần (<2 km) / 400 trung bình (2–10 km) /
  300 xa (>10 km); loại cặp < 100 m và cặp trùng đỉnh; seed 42; khoảng cách trung bình
  7,25 km (ĐN) và 8,24 km (HN).

**Hàm ý của việc chọn vùng:** Đà Nẵng có bbox rộng (gồm cả ven đô, đường nối dài) nên đa dạng
truy vấn; Hà Nội là lõi đô thị dày đặc. Đây là lý do khiến kết quả cross-city bất đối xứng (§9.3).

---

## 5. Giao thức benchmark

- Binary C++17, đồ thị CSR cho cả hai chiều, `std::chrono::steady_clock`.
- Nạp đồ thị một lần cho cả file truy vấn (không tính vào runtime).
- Mỗi thuật toán: **1 lần warm-up** (bỏ) + **11 lần đo**, lấy **median**.
- **Xoay vòng thứ tự** ba thuật toán sau mỗi lần lặp để tránh thiên lệch cache lạnh.
- Ghi `runtime_ms`, `nodes_expanded`, `path_length_m` cho từng lần → 33.000 dòng/thành phố.
- Máy đo: i7-9850H (6 nhân/12 luồng, 2,6 GHz), 32 GB RAM, Windows 11; g++ 16.2.0 `-O2 -static`.

**Kiểm chứng:** `verify` chạy cả ba thuật toán trên toàn bộ 2.000 truy vấn →
**0 sai lệch khoảng cách, 0 truy vấn không có đường**.

---

## 6. Chất lượng nhãn (phần quan trọng để đánh giá độ tin cậy)

| Chỉ số | Đà Nẵng | Hà Nội |
|---|---:|---:|
| CV của runtime theo từng cặp (truy vấn, thuật toán): trung vị | 7,2% | 7,5% |
| CV: phân vị 90 | 16,5% | 18,8% |
| Tỉ lệ cặp có CV > 20% | 6,1% | 9,0% |
| **Chia đôi 11 lần đo → hai nhãn độc lập đồng ý** | **92,3%** | **93,4%** |
| Chênh lệch best-vs-second: trung vị | 22,3% | 24,9% |
| Tỉ lệ truy vấn có chênh lệch > 10% | 73,2% | 76,8% |

**Diễn giải:** nhãn không phải nhiễu (đo lại vẫn giữ nguyên ~92–93% truy vấn), nhưng khoảng
25% truy vấn có chênh lệch dưới 10% — đó là **trần thực tế** của accuracy, không phải mô hình kém.

**Phân bố nhãn:** ĐN: Bidirectional 49,6% · A* 35,4% · Dijkstra 15,0%.
HN: Bidirectional 43,9% · A* 40,7% · Dijkstra 15,4%.

**Thuật toán thắng theo dải khoảng cách (ĐN, %):**

| Dải | Dijkstra | A* | Bidirectional |
|---|---:|---:|---:|
| < 0,8 km | 74,6 | 9,0 | 16,4 |
| 0,8–1,5 km | 18,8 | 33,3 | 47,9 |
| 1,5–3 km | 4,9 | 35,2 | 59,9 |
| 3–6 km | 3,5 | 47,2 | 49,3 |
| 6–12 km | 8,9 | 46,8 | 44,3 |
| > 12 km | 18,0 | 19,0 | 62,9 |

(Hà Nội: dưới 0,8 km Dijkstra thắng 94,2%; trên 12 km Bidirectional thắng 57,1%.)

**Cơ chế:** Dijkstra thắng truy vấn rất ngắn vì không tốn chi phí heuristic. A* chỉ thắng khi
đường chim bay sát đường thật. Bidirectional chia đôi bán kính tìm kiếm nên vẫn thắng khi
heuristic yếu (đường bao, sông, cầu).

---

## 7. Đặc trưng (30 đặc trưng, không rò rỉ nhãn)

| Nhóm | Đặc trưng | Chi phí |
|---|---|---|
| Hình học | khoảng cách chim bay, thành phần đông–tây/bắc–nam, log khoảng cách (6) | O(1) |
| Cấu trúc cục bộ | bậc nguồn/đích, min/max/ratio, bậc trung bình lân cận, độ dài cạnh trung bình, ước lượng số chặng (10) | tra cứu O(1) |
| Landmark (ALT) | $\lvert d(L_k,s)-d(L_k,t)\rvert$ cho 8 landmark + max/mean/std + 3 tỉ lệ (14) | tra cứu O(1) |

- Landmark chọn bằng **farthest-point sampling**: bắt đầu từ đỉnh 0, lặp chạy Dijkstra và chọn
  đỉnh xa nhất theo khoảng cách ngắn nhất tới tập landmark; 8 lần Dijkstra offline cho mỗi thành phố.
- $\max_k\lvert d(L_k,s)-d(L_k,t)\rvert$ là **cận dưới** của khoảng cách thật (bất đẳng thức tam giác);
  tỉ lệ cận dưới / khoảng cách chim bay phản ánh độ quanh co → chất lượng heuristic của A*.
- **Kiểm soát rò rỉ:** không dùng `path_length`, `t_*`, `nodes_*`, `detour_ratio` làm đặc trưng;
  `pipeline/features.py` là **một** cài đặt dùng chung cho cả lúc train và lúc API trả lời.

---

## 8. Mô hình và baseline

| Thành phần | Cấu hình |
|---|---|
| Logistic Regression | chuẩn hóa đặc trưng, `class_weight=balanced`, C=1,0 |
| Random Forest | 400 cây, `min_samples_leaf=3`, balanced |
| HistGradientBoosting | 300 vòng, lr 0,08, 31 lá |
| MLP | 64–32, early stopping |
| Hồi quy chi phí | HistGBRegressor cho từng thuật toán, dự đoán log(1+T), chọn argmin |
| Baseline | luôn Dijkstra / A* / Bidirectional; luật khoảng cách (tune ngưỡng theo fold); oracle |
| Đánh giá | 5-fold stratified, **mọi metric chính sách tính trên dự đoán ngoài fold** |
| Chọn mô hình triển khai | theo **speedup** (không theo accuracy), ưu tiên mô hình có `predict_proba` |

---

## 9. Kết quả

### 9.1. Trong cùng thành phố (5-fold CV, ngoài fold)

| Mô hình | ĐN acc | ĐN F1 | ĐN speedup | ĐN regret | HN acc | HN F1 | HN speedup | HN regret |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Luôn Dijkstra | – | – | 0,833 | 64,6% | – | – | 0,826 | 75,6% |
| Luôn A* | – | – | 1,056 | 27,8% | – | – | 1,109 | 22,6% |
| Luôn Bidirectional | – | – | 1,000 | 24,4% | – | – | 1,000 | 26,6% |
| Luật khoảng cách | 47,1% | 0,223 | 1,001 | 26,2% | 40,7% | 0,204 | 0,988 | 28,9% |
| Logistic Regression | 53,8% | 0,530 | 1,106 | 17,4% | 56,6% | 0,567 | 1,131 | 17,0% |
| **Random Forest** | 60,4% | 0,592 | **1,123** | 14,1% | **64,5%** | **0,651** | **1,166** | **11,5%** |
| HistGradientBoosting | **62,5%** | **0,596** | 1,120 | **13,8%** | 60,4% | 0,606 | 1,149 | 13,2% |
| MLP | 54,3% | 0,425 | 1,071 | 18,9% | 55,6% | 0,544 | 1,127 | 15,7% |
| Hồi quy chi phí | 59,2% | 0,559 | 1,110 | 15,3% | 57,1% | 0,558 | 1,132 | 14,9% |
| **Oracle (cận trên)** | 100% | 1,000 | **1,244** | 0% | 100% | 1,000 | **1,266** | 0% |

Ghi chú: đánh giá **trên dữ liệu huấn luyện** cho speedup 1,226 / 1,178 — báo cáo không dùng.

### 9.2. Ablation đặc trưng (HistGB, speedup)

| Nhóm | ĐN | HN |
|---|---:|---:|
| Hình học | 1,072 | 1,106 |
| Cấu trúc cục bộ | 1,073 | 1,102 |
| Landmark | 1,089 | 1,141 |
| Hình học + cấu trúc | 1,082 | 1,102 |
| **Hình học + landmark** | **1,121** | **1,158** |
| Tất cả 30 | 1,120 | 1,149 |

→ Landmark là tín hiệu mạnh nhất; thêm cấu trúc **không** giúp (thậm chí nhiễu).

### 9.3. Cross-city

| Hướng | Accuracy | F1 | Speedup | CI 95% | Regret | Thắng baseline |
|---|---:|---:|---:|---|---:|---:|
| ĐN → HN | 58,5% | 0,581 | 1,118 | 1,097–1,140 | 16,3% | 27,9% |
| HN → ĐN | 45,6% | 0,441 | 1,073 | 1,043–1,106 | 23,0% | 36,2% |

Theo dải (speedup): ĐN→HN far 1,027 / mid 1,090 / near 1,092;
HN→ĐN far 1,012 / mid 1,126 / near 1,062.

**Giải thích bất đối xứng:** tập ĐN bao phủ nhiều dải (kể cả ven đô, đường dài) nên chuyển sang
HN gần như không giảm; tập HN chỉ là lõi đô thị nên mô hình "chuyên môn hóa" truy vấn ngắn/trung
bình và hụt ở nhóm xa của ĐN. Đây là **giả thuyết**, chưa có thí nghiệm chứng minh nhân quả.

### 9.4. Selective prediction (ĐN, xác suất ngoài fold)

| Fallback | τ | Coverage | Speedup vs fallback | Regret | p95 chậm thêm |
|---|---:|---:|---:|---:|---:|
| Dijkstra | 0,40 | 96,0% | 1,493 | 15,3% | 0,064 ms |
| Dijkstra | 0,50 | 65,5% | 1,366 | 26,9% | 0,000 ms |
| Bidirectional | 0,40 | 96,0% | 1,122 | 14,0% | 0,338 ms |
| Bidirectional | 0,50 | 65,5% | 1,115 | 13,8% | 0,121 ms |

Quan sát: Random Forest cho xác suất "mềm" (hiếm khi > 0,9) nên coverage tụt nhanh khi τ tăng;
fallback Dijkstra cho con số speedup đẹp nhưng thực chất đắt vì Dijkstra chậm hơn Bidirectional
17–21%.

### 9.5. Chi phí suy luận

| Đường | Đo được |
|---|---|
| Trích đặc trưng | ~3 µs/truy vấn |
| scikit-learn `predict_proba` 1 dòng | 28–70 ms (overhead gọi hàm, không phải tính toán cây) |
| scikit-learn theo lô 1.000 dòng | 36 µs/dòng |
| **ONNX Runtime 1 dòng** | **39,8 µs (ĐN) / 41,6 µs (HN)**, trùng khớp 100% với sklearn |
| Overhead ONNX / runtime tìm đường | 5,7% / 4,7% |

Demo: một truy vấn trọn vẹn ~150–180 ms khi cache ấm, ~0,9 s lần đầu (nạp đồ thị + model).

---

## 10. Sản phẩm đã có

| Hạng mục | Trạng thái |
|---|---|
| Pipeline dữ liệu (PBF → graph → queries → benchmark → features) | Chạy được, tái lập bằng script |
| Benchmark C++ (bench / verify / landmarks / solve / nearest) | 790 dòng, 0 sai lệch khoảng cách |
| Mô hình + ONNX + metrics | 2 thành phố, 5 họ mô hình, ablation, selective |
| API FastAPI + SQLite | `/query`, `/nearest`, `/benchmarks/summary`, `/history`, `/queries/{city}/{id}` |
| Web demo | React + MapLibre, bản đồ offline, giao diện light editorial, font tự host (tiếng Việt) |
| Báo cáo | `docs/BAO_CAO_RoutePick.md` → DOCX/PDF **31 trang** (bìa, mục lục, 7 hình, 9 bảng) |
| Slide | `docs/SLIDES_RoutePick.html`, **15 slide tiếng Anh**, tự chứa, chạy offline |
| Nhật ký thí nghiệm | `docs/experiments.md` (E1–E7, có lệnh và cấu hình) |
| Git | 4 commit sạch trên `main` |

---

## 11. Điểm yếu và threats to validity (liệt kê thẳng)

1. **Runtime tuyệt đối nhỏ (~1 ms).** Lợi ích 12–17% chỉ là 0,1–0,2 ms/truy vấn; hội đồng có thể
   hỏi "vậy để làm gì?". Lợi ích chỉ rõ khi đồ thị lớn hơn hoặc khi nhân lên theo workload
   (ví dụ tìm điểm hẹn: k người × m địa điểm = hàng trăm truy vấn/lần bấm).
2. **Chỉ 3 thuật toán cơ bản.** Không có ALT, CH, MLD — những thứ engine thật dùng. Portfolio hẹp
   làm bài toán chọn dễ và ít ý nghĩa hơn.
3. **Accuracy 60–64%** trông thấp nếu bị đọc như bài toán phân loại thuần; cần nhấn mạnh metric
   là speedup/regret và trần nhiễu ~25% truy vấn chênh <10%.
4. **Trọng số là độ dài**, chưa dùng travel-time/thời gian thực; kết quả có thể khác nếu đổi trọng số.
5. **Bbox là lựa chọn chủ quan**, đặc biệt Hà Nội chỉ là lõi 0,25°×0,25°; cross-city phụ thuộc lựa chọn này.
6. **Nhiễu đo ~7%**, dù đã 11 lần + median + xoay vòng; nhãn vẫn có thể đổi ở ~8% truy vấn.
7. **1.000 mẫu/thành phố** là ít cho ML; MLP đã bị ảnh hưởng rõ.
8. **RF "under-confident"** làm selective prediction khó chọn ngưỡng; chưa calibration.
9. **Chưa có kiểm định thống kê theo cặp** (Wilcoxon signed-rank) cho "model vs best fixed";
   hiện chỉ có bootstrap CI trên trung bình.
10. **Demo live chỉ 5 lần đo** nên đôi khi thuật toán "nhanh nhất live" lệch so với benchmark
    (người xem dễ nhận ra).
11. **Rủi ro thủ tục AI4Life** (TrafficWave ≠ RoutePick) chưa được xử lý — rủi ro điểm, không phải kỹ thuật.
12. **Một máy đo duy nhất**, chưa kiểm tra trên CPU khác.

---

## 12. Những gì đã cân nhắc và loại bỏ

| Phương án | Lý do loại |
|---|---|
| Contraction Hierarchies / MLD | Tiền xử lý nặng, dễ vượt thời gian; không cần cho MVP |
| Travel-time weights | Cần chuẩn hóa maxspeed, làm phức tạp benchmark; để hướng phát triển |
| Học sâu / LLM | 1.000 mẫu, không có GPU, không cần thiết cho bài toán bảng |
| Thêm thành phố thứ 3 (TP.HCM) | Thời gian; cross-city 2 chiều đã đủ trả lời câu hỏi |
| Online learning | Không có luồng truy vấn thật; khó đánh giá trong 6 ngày |
| Chọn theo per-graph (như xAI-for-SPP) | Đã có người làm; nhóm đi vào per-query |
| Dùng Google Maps API làm baseline | Black box, không cho thay đổi thuật toán để đo |

---

## 13. Các phương án cải thiện còn lại (đánh giá ROI)

| # | Phương án | Công sức | Kỳ vọng | Rủi ro |
|---|---|---|---|---|
| A | **Tăng dữ liệu 1.000 → 3.000 truy vấn/thành phố**, thêm learning curve (100/300/1.000/3.000) | ~3–4 h (bench ~2 phút/thành phố, train ~2 phút, regenerate report/slide tự động) | +0,005–0,015 speedup; CI hẹp hơn; trả lời được "nếu có thêm dữ liệu" | Thấp |
| B | **Mở rộng đồ thị Hà Nội** lên 100–150k đỉnh (bbox 0,35°) để runtime 5–15 ms, lợi ích tuyệt đối rõ hơn | ~2–3 h | Speedup có thể tăng; demo ấn tượng hơn nhiều; trả lời được "1 ms là trivial" | Thấp–trung bình (thời gian bench tăng) |
| C | **Thêm ALT làm thuật toán thứ 4** (A* + landmark) | ~6–8 h | Portfolio khó hơn → oracle headroom lớn hơn; bài toán chọn có ý nghĩa hơn | Trung bình (cài đặt + đo lại toàn bộ) |
| D | **Calibration (isotonic) + cost-sensitive abstention + Wilcoxon** | ~2 h | Selective curve đẹp hơn; luận điểm thống kê chắc hơn | Thấp |
| E | **Hyperparameter search nhỏ** (RF/HistGB), thêm 5–8 đặc trưng | ~2 h | +0,005–0,01 speedup | Trung bình (overfit CV) |
| F | Giảm nhiễu demo: tăng repeat 5 → 9, hiển thị median | ~30 phút | Demo nhất quán hơn | Thấp |

**Khuyến nghị của người thực hiện:** làm **A + B + D** (khoảng 1,5 ngày), giữ C làm phương án dự
phòng nếu còn ≥ 3 ngày buffer. Lý do: A và D làm phần "khoa học" chắc hơn; B xử lý đúng điểm yếu
cảm nhận lớn nhất (thời gian quá nhỏ) mà rủi ro thấp.

---

## 14. Câu hỏi cụ thể gửi reviewer

1. **Đủ chưa?** Với một đồ án chuyên ngành 2 ở VKU, kết quả 1,12–1,17× so với baseline tốt nhất
   và 50–55% khoảng cách tới oracle có được coi là "đạt" hay "tốt"? Nếu muốn mức "ấn tượng",
   cần thêm gì tối thiểu?
2. **Chọn đòn nào trong 6 ngày?** Giữa A (thêm dữ liệu), B (đồ thị lớn hơn), C (thêm ALT),
   D (calibration + thống kê), đâu là 2 việc đáng làm nhất? Vì sao?
3. **Lỗ hổng phương pháp:** với thiết kế benchmark hiện tại (11 lần, median, xoay vòng thứ tự,
   cùng một máy), hội đồng có thể bắt lỗi gì nữa? Cần bổ sung kiểm định gì?
4. **Định vị độ mới:** nên gọi đây là "per-query algorithm selection" hay "workload-aware routing"?
   Cách nói nào trung thực và ít bị hỏi "khác gì xAI-for-SPP" nhất?
5. **Selective prediction:** nên calibration xác suất (isotonic/Platt) rồi ngưỡng τ, hay bỏ xác
   suất và dùng ngưỡng theo **chênh lệch thời gian kỳ vọng** (cost-sensitive)? Cách nào thuyết
   phục hội đồng hơn với dữ liệu hiện có?
6. **Accuracy 60%** có nên đưa lên slide đầu không, hay chỉ để trong bảng phụ? Cách trình bày nào
   tránh bị hiểu là "mô hình yếu"?
7. **Cross-city bất đối xứng:** giải thích "độ đa dạng tập huấn luyện" có đứng vững không? Cần
   thí nghiệm gì để chứng minh (ví dụ: huấn luyện trên subset HN chỉ gồm truy vấn ngắn rồi test
   trên ĐN xa)?
8. **Nếu bị hỏi "1 ms thì tiết kiệm được gì":** phương án trả lời/experiment nào mạnh nhất trong
   thời gian cho phép (scaling study trên đồ thị lớn? workload nhóm k×m? mô phỏng 1 triệu truy vấn/ngày)?
9. **Trọng số haversine thay vì length của OSM** có phải là điểm yếu bị bắt lỗi? Nó ảnh hưởng
   gì đến tính admissible và đến nhãn?
10. **Kể chuyện 3 slide:** với bộ số hiện tại, 3 slide nào là mạnh nhất để mở đầu phần kết quả?

**Định dạng trả lời mong muốn:** (a) đánh giá thẳng thắn mức độ đạt, (b) danh sách việc nên làm
đã ưu tiên kèm lý do và ước lượng thời gian, (c) cảnh báo các lỗi phương pháp cụ thể, (d) gợi ý
cách diễn đạt khi bảo vệ.

---

## 15. Điều KHÔNG muốn reviewer đề xuất

- Không đề xuất thu thập dữ liệu mới, gán nhãn tay, hoặc dùng API trả tiền.
- Không đề xuất deep learning/LLM (1.000 mẫu, không GPU, không hợp bài toán bảng).
- Không đề xuất triển khai Contraction Hierarchies trong 6 ngày (rủi ro quá cao).
- Không đề xuất đổi đề tài; đề cương đã nộp và đã được duyệt.
- Không cần cải thiện UI/UX — giao diện đã chốt (light editorial, font tiếng Việt tự host).

---

## 16. Phụ lục: tái lập

```powershell
# 0) Môi trường
pip install -r requirements.txt
python -m pip install onnxruntime skl2onnx

# 1) Dữ liệu
python pipeline/build_graph.py --pbf data/raw/vietnam-latest.osm.pbf --city da_nang `
  --bbox 107.90,15.95,108.35,16.15 --out-dir data/processed
python pipeline/generate_queries.py --city da_nang `
  --out data/processed/da_nang_queries.csv --n 1000

# 2) Benchmark
.\scripts\build_bench.ps1
.\benchmark\build\routepick_bench.exe verify --city da_nang --queries data/processed/da_nang_queries.csv
.\benchmark\build\routepick_bench.exe bench --city da_nang `
  --queries data/processed/da_nang_queries.csv --out data/benchmarks/da_nang_runs.csv --repeat 11
.\benchmark\build\routepick_bench.exe landmarks --city da_nang --k 8 `
  --out data/processed/da_nang_landmarks.csv

# 3) Đặc trưng + huấn luyện + đánh giá
python pipeline/extract_features.py --city da_nang `
  --queries data/processed/da_nang_queries.csv --runs data/benchmarks/da_nang_runs.csv `
  --out data/processed/da_nang_features.csv
python ml/train.py --features data/processed/da_nang_features.csv --out-dir ml/models/da_nang
python ml/ablation.py --features data/processed/da_nang_features.csv --out docs/results/ablation_da_nang.json
python scripts/export_onnx.py --city da_nang

# 4) Demo
.\scripts\run_demo.ps1        # API :8000 + web :5173
.\scripts\run_demo.ps1 -Stop
```

**Phiên bản:** Python 3.11.9, scikit-learn 1.9.1, onnxruntime 1.31.1, g++ 16.2.0, Node 24,
MapLibre GL 5, React 19.

**Seed:** 42 cho mọi bước chia dữ liệu và lấy mẫu.

**Bản đồ file:**

```
pipeline/   build_graph.py · generate_queries.py · features.py · extract_features.py
            export_web_geojson.py · build_db.py
benchmark/  src/{graph,algorithms,main}.cpp · build/routepick_bench.exe
ml/         train.py · evaluate.py · selective.py · ablation.py · policy.py
api/        main.py · schemas.py
web/        src/{App.jsx,styles.css} · public/{da_nang,ha_noi}.geojson · public/fonts/
scripts/    build_bench.ps1 · run_demo.ps1 · make_figures.py · build_slides.py
            build_report_docx.py · export_onnx.py · measure_overhead.py · fetch_fonts.py
docs/       BAO_CAO_RoutePick.md/.docx/.pdf · SLIDES_RoutePick.html · experiments.md
            figures/ · results/
```

---

## 17. Glossary

| Thuật ngữ | Nghĩa trong báo cáo |
|---|---|
| Per-query selection | Chọn thuật toán cho từng cặp (s,t), không phải cho cả đồ thị |
| Oracle | Luôn chọn thuật toán nhanh nhất; cận trên không đạt được |
| Regret | (thời gian đã chọn − thời gian tốt nhất) / thời gian tốt nhất |
| Coverage | Tỉ lệ truy vấn mô hình dám quyết định (không fallback) |
| Selective prediction | Mô hình được quyền từ chối khi không đủ tin cậy |
| ALT | A* dùng landmark để có cận dưới chặt hơn |
| SCC | Thành phần liên thông mạnh; giữ lại để mọi cặp đều có đường |
| Speedup | trung bình(t_baseline / t_đã_chọn) |

---

*Hết hồ sơ.*
