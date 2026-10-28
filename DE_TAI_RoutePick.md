# ĐỀ TÀI ĐỒ ÁN CHUYÊN NGÀNH 2 – HƯỚNG B

## RoutePick – Học cách chọn thuật toán tìm đường theo từng truy vấn trên bản đồ Việt Nam

**Pitch 1 câu:** Không chọn một thuật toán cố định cho cả bản đồ; với mỗi truy vấn (điểm đi → điểm đến), hệ thống dự đoán thuật toán nào sẽ trả lời nhanh nhất, chạy thử và chứng minh bằng số.

**Tên tiếng Anh (dùng trong slide):** RoutePick: Query-Level Algorithm Selection for Shortest Path on Vietnamese Road Networks.

---

## 0. Lấy gì từ group AWAD-FIT-HCMUS?

Group có 28 bài đăng ký đề tài; đa số là **LLM + một workflow hẹp**, chưa có bài nào về **algorithm selection** hay hệ thống/hiệu năng. Mình không copy tên hay chủ đề, chỉ mượn 3 thứ:

1. **Công thức “AI quyết định + code chạy thử + bằng chứng số”** — giống LoadGraph (AI chỉ ra node nghẽn, có số liệu) và LeeTKOB (chấm bài phải có dòng code làm bằng chứng).
2. **Cách kể chuyện “chi phí khi AI sai”** — nếu chọn sai thuật toán, truy vấn chậm hơn; hệ thống phải có fallback và đo regret.
3. **Demo trực quan, có before/after** — không chỉ notebook; phải có bản đồ, thanh thời gian, nút chạy.

Đổi domain sang **thuật toán/hệ thống**, giữ tinh thần “AI hỗ trợ quyết định, con người thấy bằng chứng”.

---

## 1. Vấn đề và động lực

Trong một ứng dụng bản đồ, cùng một bản đồ đường nhưng không có thuật toán tìm đường nào nhanh nhất cho mọi truy vấn:

- **Dijkstra** ổn định, nhưng duyệt rộng, chậm với truy vấn dài.
- **A\*** nhanh khi heuristic (khoảng cách đường chim bay) sát với đường đi thật; kém khi heuristic "lệch".
- **Bidirectional Dijkstra** nhanh với truy vấn trung bình, nhưng có overhead và tùy cấu trúc đồ thị.

Hiện nay các thư viện định tuyến thường chọn một thuật toán mặc định, hoặc dùng luật đơn giản (khoảng cách Euclidean). Điều đó bỏ phí sự khác biệt về hiệu năng giữa các thuật toán trên từng truy vấn.

**Câu hỏi thực tế:** Có thể huấn luyện một mô hình nhẹ, nhìn vào đặc điểm của đồ thị và truy vấn, để chọn thuật toán nhanh nhất cho truy vấn đó — và mô hình đó có chuyển được sang thành phố khác không?

**Đối tượng dùng:** lập trình viên bản đồ/định tuyến, sinh viên học thuật toán, nhóm làm ứng dụng giao thông. Sản phẩm là một **nền tảng benchmark + chọn thuật toán**, không phải app chỉ đường cho người dùng cuối.

---

## 2. Câu hỏi nghiên cứu

**RQ chính:** Một mô hình học máy nhẹ, huấn luyện trên mạng đường của một thành phố, có thể chọn thuật toán tìm đường nhanh nhất cho từng truy vấn ở một thành phố khác — và nhanh hơn thuật toán cố định tốt nhất — hay không?

**Câu hỏi phụ:**

1. Đặc điểm nào của đồ thị và truy vấn quyết định thuật toán nhanh nhất? (khoảng cách, độ thưa, bậc đỉnh, chất lượng heuristic A\*…)
2. Mô hình per-query tốt hơn luật đơn giản (ví dụ: "xa thì A\*, gần thì bidirectional") bao nhiêu?
3. Khi train ở Đà Nẵng và test ở Hà Nội, hiệu năng giảm bao nhiêu? Có cần dữ liệu từ thành phố đích không?
4. Chi phí suy luận của mô hình có nhỏ hơn lợi ích thời gian mà nó mang lại không?
5. Nếu mô hình **từ chối quyết định** khi không chắc (abstention) và fallback về Dijkstra, có giữ được phần lớn speedup mà vẫn giới hạn được worst-case slowdown không?

---

## 3. Phạm vi

### 3.1. MVP (bắt buộc)

- **3 thuật toán:** Dijkstra, A\*, Bidirectional Dijkstra.
- **2 thành phố:** Đà Nẵng (train + demo), Hà Nội (test cross-city).
- **1.000 truy vấn/thành phố**, chia theo khoảng cách: gần (<2 km), trung bình (2–10 km), xa (>10 km).
- **Đồ thị:** mạng đường OSM (drive), lấy thành phần liên thông lớn nhất; trọng số = độ dài hoặc thời gian đi.
- **Mô hình:** Logistic Regression, Random Forest, HistGradientBoosting, MLP; chọn mô hình tốt nhất theo cross-validation.
- **Demo:** bản đồ chọn điểm đi/đến, chạy 3 thuật toán, hiện thời gian và lựa chọn của mô hình.
- **Cơ sở dữ liệu:** SQLite/PostgreSQL lưu graph metadata, truy vấn, kết quả benchmark, prediction và cấu hình model (đáp ứng yêu cầu “mã nguồn + cơ sở dữ liệu + sản phẩm”).

### 3.2. Mở rộng (nếu còn thời gian)

- Thêm **ALT** (A\* với landmarks) hoặc **Contraction Hierarchies** (không khuyến khích vì quá nặng).
- Thêm **TP.HCM** để test cross-city thứ hai.
- Thêm chế độ **online learning**: mô hình cập nhật khi có truy vấn mới.
- Thêm **multi-objective**: thời gian vs bộ nhớ/preprocessing.

### 3.3. Không làm

- Không làm app chỉ đường cho người dùng cuối.
- Không làm giao thông thời gian thực, không cần API Google Maps.
- Không train deep learning nặng; không cần GPU mạnh.
- Không làm thêm bài toán MST/string matching trong cùng đồ án (để tránh loãng).

---

## 4. Công thức AI/ML

### 4.1. Bài toán học

- **Nhãn:** với mỗi truy vấn, chạy 3 thuật toán, đo thời gian (median của 3–5 lần), nhãn = thuật toán nhanh nhất.
- **Mô hình:** phân loại 3 lớp (Dijkstra / A\* / Bidirectional), có thể kèm hồi quy dự đoán runtime cho từng thuật toán rồi chọn argmin.
- **Mất cân bằng lớp:** dùng class_weight hoặc cost-sensitive; báo cáo cả accuracy và speedup.

### 4.2. Đặc trưng

**Đồ thị:**
- số đỉnh, số cạnh, mật độ, bậc trung bình, độ lệch chuẩn bậc;
- hệ số clustering, số thành phần liên thông, đường kính ước lượng;
- phân phối trọng số cạnh (trung bình, độ lệch chuẩn).

**Truy vấn:**
- khoảng cách Euclidean giữa source/target;
- ước lượng độ dài đường đi (lower bound, ví dụ đường chim bay);
- bậc của source/target, centrality (degree/betweenness xấp xỉ);
- khoảng cách landmark gần nhất (nếu dùng ALT);
- tỉ lệ Euclidean / khoảng cách đường đi ước lượng (chất lượng heuristic A\*).

**Thuật toán:**
- chi phí preprocessing (nếu có);
- số node được mở rộng (nếu đo được) — đây là feature mạnh nhưng cần thêm instrumentation.

### 4.3. Baseline

- Luôn dùng Dijkstra.
- Luôn dùng A\*.
- Luôn dùng Bidirectional Dijkstra.
- Luật đơn giản: nếu Euclidean > ngưỡng thì A\*, ngược lại bidirectional.
- **Oracle:** thuật toán nhanh nhất cho từng truy vấn (upper bound).

### 4.4. Metric

- **Top-1 accuracy:** chọn đúng thuật toán nhanh nhất.
- **Mean speedup** so với thuật toán cố định tốt nhất.
- **Regret:** trung bình (runtime được chọn − runtime tốt nhất) / runtime tốt nhất.
- **Win rate:** tỉ lệ truy vấn mô hình nhanh hơn baseline.
- **Inference overhead:** thời gian trích feature + dự đoán.
- **Cross-city:** train Đà Nẵng → test Hà Nội; so với train/test cùng thành phố.

### 4.5. Thí nghiệm

1. Trong cùng thành phố: 5-fold cross-validation.
2. Cross-city: train Đà Nẵng → test Hà Nội; và ngược lại (nếu đủ thời gian).
3. Ablation: chỉ feature đồ thị; chỉ feature truy vấn; cả hai.
4. So sánh mô hình: LogReg, RF, HistGradientBoosting, MLP.
5. Phân tích lỗi: truy vấn nào mô hình chọn sai, vì sao; feature importance/SHAP.

### 4.6. Selective prediction (điểm nhấn)

Thay vì luôn chọn argmax, mô hình có quyền **từ chối quyết định** khi độ tin cậy thấp:

- Nếu `max_probability < τ` → fallback về **Dijkstra** (thuật toán an toàn nhất).
- Nếu `max_probability ≥ τ` → dùng thuật toán mô hình chọn.
- Vẽ **risk–coverage curve**: đổi τ, đo coverage (% truy vấn mô hình quyết định) và mean speedup/regret.
- Chọn τ theo mục tiêu: ví dụ "không bao giờ chậm hơn Dijkstra quá 5%" hoặc "giữ 80% coverage".

Đây là phần làm đề tài khác các bài chỉ "train classifier rồi argmax": nó trả lời câu hỏi **khi nào nên tin mô hình**, và cho hội đồng thấy một cơ chế an toàn có thể giải thích.

Metric bổ sung:

- **Coverage:** tỉ lệ truy vấn mô hình dám quyết định.
- **Selective speedup:** speedup trên phần coverage.
- **Worst-case slowdown:** mức chậm nhất so với Dijkstra.
- **Regret@coverage:** đánh đổi giữa coverage và regret.

---

## 5. Dữ liệu

### 5.1. Nguồn

- **OpenStreetMap** qua Geofabrik hoặc OSMnx:
  - Đà Nẵng: `graph_from_place("Da Nang, Vietnam", network_type="drive")`.
  - Hà Nội: `graph_from_place("Hanoi, Vietnam", network_type="drive")`.
- Lưu graph dưới dạng GraphML/Parquet để tái lập.
- Nếu OSMnx/Overpass chậm: tải extract Geofabrik `.osm.pbf` và dùng `pyrosm`/`osmium` để build graph.

### 5.2. Sinh truy vấn

- Random source/target trong thành phần liên thông lớn nhất.
- Phân tầng theo khoảng cách Euclidean: gần/trung bình/xa.
- Loại các cặp quá gần (<100 m) hoặc không cùng component.
- Lưu source, target, Euclidean distance, graph distance (Dijkstra), runtime của 3 thuật toán.

### 5.3. Kích thước dự kiến

- Đà Nẵng: ~20–50k node; Hà Nội: ~100–200k node (tùy extract).
- 1.000 truy vấn/thành phố; chạy 3 thuật toán × 3 lần = 9.000 lần đo/thành phố.
- Nếu Python quá chậm: viết benchmark bằng C++ (user mạnh C++), xuất CSV; ML bằng Python.

---

## 6. Hệ thống và demo

### 6.1. Kiến trúc

```
[OSM graph] → [Preprocess] → [Graph store / DB: SQLite/Postgres]
                                   ↓
[Web UI: map, source/target] → [API] → [Feature extractor] → [ML model]
                                   ↓
                         [Run 3 algorithms] → [Save runs] → [Runtime bars + route]
```

- **Backend:** Python FastAPI (hoặc Node) + benchmark binary C++.
- **Frontend:** MapLibre/Leaflet + HTML/CSS/JS; chọn source/target trên bản đồ.
- **Model:** scikit-learn/XGBoost; lưu `.joblib`/`.onnx`.
- **Dữ liệu demo:** graph Đà Nẵng đã preprocess; các truy vấn mẫu; kết quả benchmark.

### 6.2. Màn hình demo

1. **Map:** chọn 2 điểm; hiện route của thuật toán được chọn.
2. **So sánh:** 3 thanh thời gian chạy; thuật toán nhanh nhất được highlight.
3. **Model:** hiện thuật toán mô hình chọn, độ tin cậy, feature quan trọng (SHAP/feature importance); nếu độ tin cậy thấp, hiện “không chắc → fallback Dijkstra” và giải thích.
4. **Dashboard:** bảng kết quả cross-city, confusion matrix, speedup.

### 6.3. Điểm nhấn khi bảo vệ

- Demo sống: chọn một truy vấn dài, cho thấy A\* thắng; chọn truy vấn ngắn, bidirectional thắng; mô hình chọn đúng.
- Chỉ ra chi phí suy luận vài ms so với lợi ích hàng trăm ms.
- Trình bày cross-city: mô hình train Đà Nẵng vẫn thắng baseline ở Hà Nội bao nhiêu %.

---

## 7. Kế hoạch 5 tuần

| Tuần | Thời gian | Việc chính | Kết quả kiểm tra |
|---|---|---|---|
| 1 | 27/10–02/11 | Chốt scope, viết proposal 1 trang, hỏi thầy; setup repo; tải OSM; implement 3 thuật toán; kiểm tra correctness | 3 thuật toán cho cùng distance trên 100 cặp |
| 2 | 03/11–09/11 | Sinh 1.000 truy vấn/thành phố; benchmark; lưu CSV; trích feature | CSV đủ nhãn; baseline oracle |
| 3 | 10/11–16/11 | Train 4 model; cross-validation; cross-city; ablation; SHAP; selective prediction (τ, risk–coverage) | Bảng metric; mô hình tốt nhất; chọn τ |
| 4 | 17/11–23/11 | Làm web demo; tích hợp API; precompute graph; test với bạn bè | Demo chạy ổn định 1 truy vấn <3s |
| 5 | 24/11–30/11 | Báo cáo 20+ trang; slide tiếng Anh; video demo; buffer | Nộp 30/11 |

**Mốc quyết định:** cuối tuần 2 phải có benchmark đầy đủ. Nếu chưa, cắt xuống 1 thành phố và 500 truy vấn.

---

## 8. Phân công

| Việc | Người A (bạn) | Người B (bạn cùng nhóm) |
|---|---|---|
| Thuật toán + benchmark | Chính | Hỗ trợ test |
| Data OSM + sinh truy vấn | Hỗ trợ | Chính |
| Feature + ML | Chính | Hỗ trợ evaluate |
| Web UI/map | Hỗ trợ | Chính |
| Báo cáo/slide | Chính phần AI | Chính phần UI/demo |

Nếu bạn B không mạnh code: bạn B làm UI/UX + data pipeline + kiểm thử + báo cáo; vẫn có phần kỹ thuật (frontend/API) để hội đồng chấm.

---

## 9. Rủi ro và giảm thiểu

| Rủi ro | Mức | Giảm thiểu |
|---|---|---|
| Runtime noise (máy yếu, thermal) | Cao | Cắm sạc, warm-up, 3–5 lần, median, cùng máy, ghi lại variance |
| Graph quá lớn, Python chậm | Cao | Dùng C++ benchmark; giới hạn city extract; 1.000 truy vấn |
| A\*/bidirectional sai | Trung bình | So distance với Dijkstra; unit test; kiểm tra chéo |
| Mô hình không hơn baseline | Trung bình | Vẫn có sản phẩm; báo cáo trung thực; thêm rule baseline; phân tích lỗi |
| Mô hình quá tự tin, chọn sai | Trung bình | Selective prediction + fallback Dijkstra; calibration (Platt/isotonic); báo cáo worst-case |
| Cross-city kém | Trung bình | Train thêm synthetic; báo cáo là phát hiện; thử fine-tune |
| OSM/Overpass lỗi | Trung bình | Cache GraphML; dùng Geofabrik; thử bbox nhỏ |
| Scope creep | Cao | MVP 3 thuật toán, 2 thành phố; chỉ mở rộng nếu xong sớm |
| Độ mới | Trung bình | Cite xAI-for-SPP; nhấn per-query + cross-city; không claim "chưa ai làm" |

---

## 10. Độ mới và công trình liên quan

### 10.1. Đã có

- **Algorithm selection problem** (Rice, 1976); **SATzilla**, **ASlib** — chọn thuật toán theo instance cho SAT/CSP/QBF.
- **xAI-for-SPP** (GitHub, 2025): benchmark 9 thuật toán shortest path trên random/geometric/real graphs; dùng SHAP + ML để chọn thuật toán **theo cả đồ thị** dựa trên feature đồ thị.
- **ML để tăng tốc Dijkstra** (arXiv): dự đoán khoảng cách để tỉa cạnh, không phải chọn thuật toán.
- Các nghiên cứu routing thực tế (ALT, contraction hierarchies) chọn một thuật toán/preprocessing cố định.

### 10.2. Điểm khác của RoutePick

1. **Per-query, không phải per-graph:** chọn thuật toán cho từng cặp source-target, dùng feature của truy vấn (không chỉ feature đồ thị).
2. **Cross-city generalization:** train ở Đà Nẵng, test ở Hà Nội — câu hỏi thực tế cho dịch vụ bản đồ.
3. **Nền tảng có demo sống:** map, runtime bars, model explanation — không chỉ notebook.
4. **Phân tích chi phí/lợi ích:** inference overhead vs speedup.
5. **Selective prediction:** mô hình từ chối khi không chắc, fallback an toàn; đánh đổi coverage–regret. Mình chưa thấy bài algorithm selection nào làm đúng phần này; cần kiểm tra thêm.

**Lưu ý trung thực:** mình chưa tìm thấy đúng bài "per-query selection trên road network Việt Nam"; nhưng phải kiểm tra kỹ trước khi viết "chưa ai làm". Nếu có bài gần giống, cite và so sánh.

### 10.3. Đã có ai làm chưa?

**Trong group AWAD-FIT-HCMUS:** 0/28 bài. Mình đã lọc theo các từ khóa "thuật toán", "tìm đường", "shortest", "route", "graph", "tối ưu" — chỉ ra **LoadGraph** (sandbox thiết kế hệ thống, AI chỉ ra node nghẽn). Các bài travel (AI Travel Planner, TripBudget, Trợ lý lịch trình…) dùng routing như một tính năng, không so sánh hay chọn thuật toán. Không có bài nào về algorithm selection, benchmark hiệu năng, hay hệ thống/hiệu năng.

**Ngoài thực tế:**

| Mức | Đã có | Ví dụ | RoutePick khác gì |
|---|---|---|---|
| Chọn thuật toán theo loại đồ thị (giáo trình) | Dijkstra cho sparse, Floyd–Warshall cho dense, Bellman–Ford cho negative weights | Giáo trình algorithm | Không làm lại; mình học **per-query** bằng ML |
| Per-instance algorithm selection (nghiên cứu) | Chọn thuật toán cho từng instance của bài toán | SATzilla, ASlib, survey Kerschke et al. (2019) | Áp vào shortest path **theo từng truy vấn**, không chỉ theo graph |
| Per-graph shortest path + ML | Benchmark 9 thuật toán + SHAP + ML chọn 1 thuật toán cho cả graph | [xAI-for-SPP](https://github.com/krminaciv/xAI-for-SPP) (2025) | Chọn theo **từng cặp source–target**, cross-city, selective fallback |
| ML tăng tốc Dijkstra | Dự đoán khoảng cách để tỉa cạnh, không chọn thuật toán | arXiv "Using ML Predictions to Speed-up Dijkstra" | Không sửa thuật toán; chọn trong portfolio |
| Routing engine thực tế | Chọn preprocessing/thuật toán cố định | OSRM (CH/MLD), GraphHopper (CH/ALT), pgRouting (Dijkstra/A*/BD) | Họ không dùng ML per-query |
| Algorithm selection cho bài toán khác | ML chọn thuật toán cho Multi-Agent Path Finding | MAPFAST (arXiv) | Cùng ý tưởng, khác bài toán và feature |
| Selective prediction | Mô hình từ chối khi không chắc | Framework chung (selective classification) | Áp vào algorithm selection + fallback + risk–coverage |

**Kết luận:**

- **Trong group:** chưa ai làm → không trùng.
- **Ngoài thực tế:** ý tưởng "chọn thuật toán bằng ML" **không mới**; đã có per-instance selection và per-graph cho shortest path.
- **Combo của RoutePick** (per-query trên road network + cross-city + selective fallback + web benchmark) là chỗ mình chưa tìm thấy ai làm đúng; nhưng **không được nói "chưa từng có ai"** khi chưa kiểm tra kỹ.
- **Độ mới cho đồ án:** khoảng **6.5–7/10** — đủ để làm và bảo vệ, không phải phát minh đột phá.

**Cách trả lời thầy nếu bị hỏi "có ai làm chưa":**

> "Em biết per-instance algorithm selection đã có từ lâu (SATzilla, ASlib) và có repo xAI-for-SPP chọn thuật toán theo cả đồ thị. Nhóm em không làm lại phần đó; nhóm em đi vào **per-query** trên mạng đường Việt Nam, kiểm tra **cross-city**, và thêm **abstention/fallback** để giới hạn worst-case. Em không claim là chưa từng có; em đóng góp phần per-query + cross-city + benchmark."

---

## 11. Câu hỏi cần hỏi thầy

1. Đề tài dạng **công cụ/nền tảng benchmark** có được chấp nhận không, hay bắt buộc app cho người dùng cuối?
2. Mức AI/ML như vậy có đủ "thực chất" không, hay thầy muốn deep learning/LLM?
3. Đổi đề tài sau khi đã nộp đề cương: có phải nộp lại không, hạn mới?
4. AI4Life: có cần đổi từ TrafficWave sang RoutePick không?
5. Dùng OpenStreetMap có cần lưu ý license/attribution không?
6. Có yêu cầu demo trên máy của trường/hội đồng không (offline, GPU yếu)?

---

## 12. Phương án dự phòng

Nếu thầy không thích shortest path hoặc data OSM quá nặng:

- **MST selection:** Kruskal/Prim/Borůvka; ít người làm hơn; demo MST trên bản đồ.
- **String matching selection:** KMP/Boyer-Moore/Rabin-Karp/Aho-Corasick; dữ liệu text dễ; demo tìm kiếm.
- **Doctor handwriting OCR:** chỉ nếu thầy muốn hướng y tế; dữ liệu khó, nhạy cảm, rủi ro cao — không khuyến khích trong 5 tuần.

---

## 13. Tóm tắt để trả lời thầy trong 30 giây

"Em làm một nền tảng chọn thuật toán tìm đường theo từng truy vấn. Với mỗi cặp điểm đi–đến, hệ thống dự đoán Dijkstra, A\* hay bidirectional Dijkstra sẽ nhanh nhất, chạy thử và so sánh thời gian thực. Phần AI/ML là mô hình phân loại dựa trên feature của đồ thị và truy vấn; em đo top-1 accuracy, speedup so với baseline, và kiểm tra mô hình train ở Đà Nẵng có chuyển được sang Hà Nội không. Khi mô hình không chắc, nó từ chối và fallback về Dijkstra để giới hạn worst-case. Sản phẩm là một web demo + bộ benchmark, không phải app chỉ đường thương mại."

---

## 14. Q&A bảo vệ: "Khác gì Google Maps?"

### 14.1. Câu chốt 1 hơi

> "RoutePick không phải app dẫn đường để cạnh tranh Google Maps. Nó là một phòng thí nghiệm/benchmark cho các engine định tuyến: đo và chọn thuật toán nào nhanh nhất cho từng truy vấn trên mạng đường Việt Nam. Google Maps tối ưu cho người dùng cuối; em tối ưu cho câu hỏi kỹ thuật 'chọn thuật toán nào, khi nào, và có chuyển được sang thành phố khác không'."

### 14.2. Trả lời 30 giây

"Google Maps là một sản phẩm end-to-end: có dữ liệu giao thông, POI, hạ tầng, engine đóng. Em không có và không cố làm những thứ đó. Em làm một lớp mở hơn: benchmark per-query trên OSM, một model nhẹ chọn Dijkstra/A\*/bidirectional, có explanation và fallback. Giá trị của em là bằng chứng đo được và tính tái lập, không phải trải nghiệm dẫn đường. Nếu cô hỏi 'ai cần?', đó là team làm routing engine nhỏ, sinh viên học thuật toán, hoặc nhóm nghiên cứu algorithm selection — không phải người đi đường."

### 14.3. Từng câu hỏi

| Câu hỏi của cô | Trả lời của em |
|---|---|
| **Nó sinh ra để làm gì?** | Để trả lời câu hỏi: trên mạng đường Việt Nam, với từng truy vấn, thuật toán nào nhanh nhất; model nhẹ có chọn đúng hơn baseline không; train ở Đà Nẵng có chuyển sang Hà Nội không. Sản phẩm là benchmark + demo + model, không phải app dẫn đường. |
| **Nó có ích gì?** | Giúp developer chọn thuật toán theo truy vấn thay vì mặc định; đo speedup/regret; có fallback an toàn; benchmark mở để so sánh. Không cần đổi dữ liệu bản đồ. |
| **Khác gì Google Maps?** | Google Maps là sản phẩm end-to-end, đóng, tối ưu UX; em là lớp benchmark/selector mở, tối ưu câu hỏi kỹ thuật. Em không có traffic real-time, không dẫn đường, không cạnh tranh. |
| **Google Maps có gì mà em không có?** | Dữ liệu traffic, lịch sử, hạ tầng, đội ngũ, tiền, SLA. Em không cạnh tranh về tài nguyên. |
| **Em có gì mà họ không có?** | Tính mở, tái lập, chi phí thấp, quyền thử nghiệm graph/thuật toán, và câu hỏi hẹp. Không phải lợi thế sản phẩm; là lợi thế nghiên cứu. |
| **Vậy ai dùng?** | Team routing nhỏ dùng OSRM/GraphHopper/pgRouting, sinh viên, nhóm nghiên cứu. Không phải end user. |
| **Google Maps nhanh rồi, cần gì?** | Google Maps nhanh nhờ CH/MLD + data + hạ tầng; đó là engine đóng. Câu hỏi của em là với dữ liệu hạn chế, model nhẹ có chọn tốt hơn baseline không; kết quả dùng cho engine nhỏ/benchmark. |
| **Có phải chỉ là bài tập?** | Đúng một phần là nghiên cứu ứng dụng; nhưng có benchmark + demo + code mở, và câu hỏi cross-city/selective là thật. Giá trị không phải "thay Google Maps". |
| **Nếu Google Maps làm rồi thì sao?** | Có thể họ làm nội bộ; em không biết. Điều đó không làm câu hỏi mất giá trị: em cần benchmark mở để so sánh, và em không claim "chưa ai làm". |
| **Sao không dùng Google Maps API?** | API là black box, có cost/quota, không cho phép thay đổi thuật toán để đo. Em cần quyền kiểm soát graph và thuật toán. |

### 14.4. Những câu không nên nói

- "Em làm Google Maps Việt Nam."
- "Nhanh hơn Google Maps."
- "Chưa ai làm."
- "Google Maps không làm được."
- "AI của em thay thế thuật toán."
- "Sản phẩm này sẽ cạnh tranh với Google."

### 14.5. Nếu cô dồn 3 câu

1. **"Nó là gì?"** → "Một benchmark/selector cho routing engine, không phải app dẫn đường."
2. **"Khác Google Maps?"** → "Google Maps là sản phẩm đóng; em là lớp đo lường mở. Em không có data traffic; em có per-query + explanation + fallback."
3. **"Công ty có gì?"** → "Họ có data/hạ tầng; em có câu hỏi hẹp và tính mở. Em không nói họ không làm được; em nói họ không công bố."

### 14.6. Analogy dễ nhớ

> "Google Maps là chiếc xe hoàn chỉnh; RoutePick là phòng dyno đo hộp số. Không ai mua dyno thay xe, nhưng kỹ sư cần dyno."

Hoặc:

> "Google Maps là nhà hàng; RoutePick là cái nhiệt kế và cân nguyên liệu. Không cạnh tranh với nhà hàng, nhưng giúp bếp biết món nào nấu nhanh nhất."

### 14.7. Slide gợi ý: "Why not Google Maps?"

| | Google Maps | RoutePick |
|---|---|---|
| Mục tiêu | Dẫn đường end-to-end | Benchmark + chọn thuật toán |
| Dữ liệu | Traffic, POI, lịch sử, vệ tinh | OSM + truy vấn tự sinh |
| Đầu ra | Route, ETA, chỉ đường | Thuật toán + runtime + explanation |
| Đóng/mở | Đóng | Mở, tái lập |
| Người dùng | End user | Developer/nghiên cứu |
| Cạnh tranh | Không | Không |
| Giá trị | Trải nghiệm | Bằng chứng đo được |

**Câu kết khi bị hỏi khó:**

> "Em không cạnh tranh với Google Maps. Em làm phần mà các engine lớn không công bố: một benchmark mở, per-query, có giải thích và fallback, trên mạng đường Việt Nam. Giá trị của em là bằng chứng và công cụ, không phải bản đồ."
