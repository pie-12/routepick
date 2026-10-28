# KẾ HOẠCH TRIỂN KHAI – ROUTEPICK

**Đề tài:** RoutePick – Học cách chọn thuật toán tìm đường theo từng truy vấn trên bản đồ Việt Nam
**Thời gian:** 29/10/2026 → 30/11/2026 (4,5 tuần)
**Nhóm:** 2 người
**Tài liệu liên quan:** `DE_TAI_RoutePick.md` (đề tài + Q&A bảo vệ)

---

## 0. Kết luận nhanh: có phải một đồ án ổn không?

**Có — nhưng là đồ án "khá tốt", không phải "10/10 thần thánh".**

| Tiêu chí | Điểm dự kiến | Ghi chú |
|---|---|---|
| Khả thi trong 4,5 tuần | 8/10 | 3 thuật toán, 2 thành phố, 1.000 truy vấn; không GPU/LLM |
| Độ sâu AI/ML | 7/10 | Classifier + regression + cross-city + selective prediction |
| Độ mới | 6,5/10 | Per-instance selection đã có; per-query + cross-city + fallback là phần mới |
| Demo | 8,5/10 | Bản đồ, thanh runtime, model explanation; trực quan |
| Độ "SE" | 8/10 | Full-stack, DB, benchmark, API, web |
| **Tổng** | **~7,5/10** | Có thể lên 8,5 nếu demo mượt và kết quả cross-city thuyết phục |

**Điều kiện để thành công:**

1. Chốt được với cô/thầy việc đổi đề tài và hạn nộp lại đề cương.
2. Giữ scope nhỏ: 3 thuật toán, 2 thành phố, 1.000 truy vấn.
3. Có **minimum viable result** ngay từ tuần 2, không để nước đến chân mới nhảy.
4. Demo phải chạy được cả khi model không hơn baseline (fallback + benchmark vẫn là sản phẩm).

**Không phù hợp nếu:**

- Cô bắt buộc app cho người dùng cuối, không chấp nhận công cụ/benchmark.
- Bạn không có ít nhất 15–20 giờ/tuần cho đến 30/11.
- Bạn muốn một đề tài "chưa ai làm" tuyệt đối — cái đó không tồn tại trong 4 tuần.

---

## 1. Mục tiêu và phạm vi

### 1.1. Mục tiêu

Xây dựng một nền tảng **benchmark + chọn thuật toán tìm đường theo từng truy vấn** trên mạng đường Việt Nam, với:

- 3 thuật toán: Dijkstra, A\*, Bidirectional Dijkstra.
- Một mô hình ML nhẹ chọn thuật toán nhanh nhất cho mỗi truy vấn.
- Đánh giá cross-city: train Đà Nẵng → test Hà Nội.
- Cơ chế selective prediction: không chắc thì fallback Dijkstra.
- Web demo + DB + báo cáo + slide tiếng Anh.

### 1.2. MVP (bắt buộc)

| Hạng mục | MVP |
|---|---|
| Thuật toán | Dijkstra, A\*, Bidirectional Dijkstra |
| Thành phố | Đà Nẵng (train/demo), Hà Nội (test cross-city) |
| Truy vấn | 1.000/thành phố, chia gần/trung bình/xa |
| Model | Logistic Regression + Random Forest + HistGradientBoosting |
| Baseline | Luôn Dijkstra, luôn A\*, luôn Bidirectional, rule-based, oracle |
| Metric | Top-1 accuracy, mean speedup, regret, coverage, worst-case slowdown |
| Demo | Map chọn điểm, chạy 3 thuật toán, hiện runtime + model choice + explanation |
| DB | SQLite (đủ cho đồ án) |
| Báo cáo | 20+ trang, slide tiếng Anh, video demo |

### 1.3. Không làm

- Không làm app dẫn đường cho người dùng cuối.
- Không traffic real-time, không API Google Maps.
- Không deep learning nặng, không train LLM.
- Không ALT/Contraction Hierarchies trong MVP (chỉ mở rộng nếu xong sớm).
- Không làm MST/string matching trong cùng đồ án.

### 1.4. Tiêu chí thành công

| Mức | Kết quả |
|---|---|
| **Pass** | 3 thuật toán đúng; benchmark 1 thành phố; 1 model; demo chạy; báo cáo đủ |
| **Good** | Model thắng baseline tốt nhất trên ít nhất 1 thành phố; cross-city có phân tích; selective fallback; demo mượt |
| **Great** | Model thắng baseline rõ ràng; cross-city giữ được phần lớn speedup; risk–coverage curve đẹp; demo ấn tượng; báo cáo chặt |

---

## 2. Kiến trúc và tech stack

### 2.1. Kiến trúc

```
[OSM .osm.pbf / OSMnx]
        ↓
[Pipeline: build graph, largest SCC, weights]
        ↓
[SQLite/Parquet: graph metadata + queries + benchmark runs]
        ↓
[C++ benchmark CLI]  →  [CSV/Parquet: runtimes, node expansions]
        ↓
[Python ML: features, train, evaluate, save model]
        ↓
[FastAPI: /predict, /query, /benchmark]
        ↓
[Web: MapLibre + React/Vite]  →  user chọn source/target
        ↓
[Map + runtime bars + model choice + explanation]
```

### 2.2. Tech stack

| Tầng | Công nghệ | Lý do |
|---|---|---|
| Graph data | OSMnx / PyROS M, NetworkX | Nhanh, quen thuộc, miễn phí |
| Benchmark | C++17 | Đo runtime chính xác, nhanh; bạn mạnh C++ |
| Data/ML | Python, pandas, numpy, scikit-learn | Đủ cho ML cơ bản; không cần GPU |
| Model nâng cao | LightGBM/XGBoost (tuỳ chọn) | Nếu có thời gian; không bắt buộc |
| Explain | SHAP (tuỳ chọn), feature importance | Giải thích model |
| API | FastAPI | Nhanh, dễ viết, tự docs |
| DB | SQLite | Không cần server; đủ lưu benchmark |
| Web | React + Vite + MapLibre GL JS | UI đẹp, map mượt |
| Chart | Recharts hoặc Chart.js | Thanh runtime, dashboard |
| Report | Markdown/LaTeX → PDF | Dễ version |
| Slide | PowerPoint/Google Slides | Yêu cầu tiếng Anh |

**Không dùng:** Docker (trừ khi rảnh), Kubernetes, cloud trả tiền, LLM API.

### 2.3. Môi trường

- Python 3.11+, Node 20+, C++17 (MSVC/GCC).
- Windows laptop (MX150) — không cần GPU cho ML.
- RAM khuyến nghị 16GB; nếu 8GB, dùng graph Đà Nẵng + subset Hà Nội.

---

## 3. Cấu trúc repo

```
routepick/
├─ README.md
├─ requirements.txt
├─ .gitignore
├─ data/
│  ├─ raw/                 # OSM pbf/graphml (không commit)
│  ├─ processed/           # graph đã clean, queries
│  └─ benchmarks/          # CSV/Parquet kết quả đo
├─ benchmark/
│  ├─ src/                 # C++ algorithms + CLI
│  ├─ CMakeLists.txt
│  └─ README.md
├─ pipeline/
│  ├─ build_graph.py
│  ├─ generate_queries.py
│  └─ extract_features.py
├─ ml/
│  ├─ train.py
│  ├─ evaluate.py
│  ├─ selective.py
│  └─ models/              # .joblib
├─ api/
│  ├─ main.py
│  └─ schemas.py
├─ web/
│  ├─ src/
│  └─ package.json
├─ notebooks/
│  └─ 01_eda.ipynb
├─ docs/
│  ├─ proposal.md
│  ├─ experiments.md
│  └─ figures/
└─ scripts/
   ├─ run_benchmark.sh
   └─ setup.ps1
```

**Quy ước:**

- `main` luôn chạy được; nhánh `feat/...` cho từng việc.
- Commit message: `feat:`, `fix:`, `data:`, `docs:`.
- Không commit `.env`, graph lớn, model lớn; dùng `.gitignore`.
- Mỗi experiment ghi `docs/experiments.md` (ngày, config, kết quả).

---

## 4. Kế hoạch dữ liệu

### 4.1. Nguồn

- **OSM** qua Geofabrik hoặc OSMnx:
  - Đà Nẵng: `graph_from_place("Da Nang, Vietnam", network_type="drive")`.
  - Hà Nội: `graph_from_place("Hanoi, Vietnam", network_type="drive")`.
- Nếu OSMnx/Overpass lỗi: tải `.osm.pbf` từ Geofabrik, dùng `pyrosm` hoặc `osmium`.
- Lưu `data/raw/*.graphml`; không commit.

### 4.2. Tiền xử lý

1. Chỉ lấy **thành phần liên thông mạnh lớn nhất** (largest SCC) để mọi cặp đều có đường.
2. Đơn giản hóa graph (OSMnx `simplify=True`).
3. Trọng số:
   - `length` (mét) — baseline.
   - `travel_time` = length / speed (nếu có `maxspeed`; fallback 30 km/h).
4. Bỏ self-loop, cạnh trùng; kiểm tra `n, m, density`.
5. Lưu `data/processed/{city}_graph.graphml` + `graph_stats.json`.

### 4.3. Sinh truy vấn

- 1.000 cặp/thành phố, seed cố định.
- Phân tầng theo khoảng cách Euclidean:
  - 300 gần (<2 km)
  - 400 trung bình (2–10 km)
  - 300 xa (>10 km)
- Loại cặp <100 m hoặc khác component.
- Lưu `data/processed/{city}_queries.csv`:
  `query_id, source, target, euclidean_m, graph_distance_m`.

### 4.4. Benchmark

- Chạy 3 thuật toán, 3–5 lần/truy vấn; bỏ lần đầu (warm-up), lấy median.
- Cùng một máy, cắm sạc, tắt ứng dụng nặng.
- Ghi `runtime_ms`, `nodes_expanded`, `path_length`, `algorithm`, `query_id`, `city`, `timestamp`.
- Lưu `data/benchmarks/{city}_{algorithm}.csv` + `all_runs.parquet`.
- Kiểm tra chéo: distance của A\* và Bidirectional phải bằng Dijkstra (sai số 0).

### 4.5. Chất lượng dữ liệu

- Tỉ lệ query có đường: 100% (SCC).
- Runtime variance: CV < 20% (nếu cao, tăng số lần đo).
- Không có NaN; mọi query có đủ 3 nhãn.
- Ghi log máy, phiên bản code, commit hash.

---

## 5. Kế hoạch AI/ML

### 5.1. Bài toán

- **Phân loại:** nhãn = thuật toán nhanh nhất (3 lớp).
- **Hồi quy (tuỳ chọn):** dự đoán log runtime cho từng thuật toán, chọn argmin.
- **Selective:** nếu max probability < τ → fallback Dijkstra.

### 5.2. Feature

**Graph-level:**
- n, m, density, avg degree, degree std, clustering, largest SCC size, diameter estimate.

**Query-level:**
- Euclidean distance, source/target degree, component size,
- estimated graph distance (Dijkstra lower bound?),
- ratio Euclidean / graph distance,
- landmark distance (nếu có).

**Algorithm-specific:**
- A\* heuristic quality (Euclidean / graph distance),
- expected nodes expanded (nếu instrument được).

### 5.3. Model

| Model | Vai trò |
|---|---|
| Logistic Regression | Baseline, dễ giải thích |
| Random Forest | Mạnh, ổn định |
| HistGradientBoosting | Mạnh, nhanh |
| MLP | So sánh, không bắt buộc |

- Scale feature; xử lý class imbalance (`class_weight='balanced'`).
- 5-fold CV trong cùng thành phố.
- Cross-city: train Đà Nẵng → test Hà Nội; và ngược lại nếu đủ thời gian.
- Lưu model tốt nhất + scaler + feature list.

### 5.4. Baseline

1. Always Dijkstra.
2. Always A\*.
3. Always Bidirectional.
4. Rule-based: Euclidean > threshold → A\*, else Bidirectional.
5. Oracle (upper bound).

### 5.5. Metric

- Top-1 accuracy.
- Mean speedup vs best fixed baseline: `mean(t_baseline / t_chosen)`.
- Regret: `(t_chosen - t_best) / t_best`.
- Coverage (selective): % query model decides.
- Selective speedup, worst-case slowdown.
- Inference overhead (ms).

### 5.6. Thí nghiệm

1. Within-city 5-fold.
2. Cross-city (Đà Nẵng → Hà Nội).
3. Ablation: graph features only; query features only; both.
4. Model comparison.
5. Selective threshold τ: 0.5 → 0.95; risk–coverage curve.
6. Error analysis: confusion matrix, per-distance bucket, SHAP/feature importance.
7. Statistical test: bootstrap CI cho speedup; Wilcoxon nếu cần.

### 5.7. Kết quả tối thiểu

- Bảng metric cho 3 model + 5 baseline.
- Ít nhất 1 thành phố có model thắng baseline.
- Nếu cross-city kém: báo cáo trung thực + phân tích lý do (distribution shift).
- Nếu model không thắng: vẫn có benchmark + demo + rule-based fallback; báo cáo negative result.

---

## 6. Kế hoạch demo

### 6.1. Màn hình

1. **Map:** MapLibre, chọn source/target bằng click; marker A/B; route highlight.
2. **Run:** nút "Chạy"; hiện 3 thanh runtime; thuật toán nhanh nhất highlight.
3. **Model:** hiện thuật toán chọn, confidence, feature quan trọng; nếu confidence thấp → "không chắc, fallback Dijkstra".
4. **Benchmark dashboard:** bảng cross-city, confusion matrix, speedup, risk–coverage.

### 6.2. API

| Endpoint | Chức năng |
|---|---|
| `GET /health` | Kiểm tra |
| `GET /graph/{city}` | Metadata graph |
| `POST /query` | Source/target → route + runtimes + model choice |
| `POST /predict` | Feature → model prediction |
| `GET /benchmark/summary` | Bảng metric |
| `GET /queries/sample` | Danh sách query mẫu |

### 6.3. Dữ liệu demo

- Graph Đà Nẵng đã preprocess; 20 query mẫu.
- Nếu live run chậm: precompute 20 query, nhưng vẫn chạy live 1 query để chứng minh.
- Video demo dự phòng 2–3 phút.

### 6.4. Hiệu năng demo

- Mục tiêu: 1 query <3 giây (3 thuật toán + model).
- Nếu graph lớn: giới hạn demo ở bán kính/điểm trung tâm.
- Cache kết quả cho query mẫu.

---

## 7. Timeline

### 7.1. Tổng quan

| Tuần | Thời gian | Mục tiêu | Deliverable | Checkpoint |
|---|---|---|---|---|
| 0 | 29/10–01/11 | Chốt đề tài, setup, data, algorithms skeleton | Proposal gửi cô; repo; graph Đà Nẵng; 3 algorithms chạy đúng | Cô đồng ý đổi đề tài |
| 1 | 02/11–08/11 | Benchmark + feature | 1.000 query Đà Nẵng; CSV runtime; feature table | Benchmark đầy đủ, distance khớp |
| 2 | 09/11–15/11 | ML + cross-city + selective | Bảng metric; model; risk–coverage | Model thắng baseline hoặc có phân tích |
| 3 | 16/11–22/11 | Web demo + DB + báo cáo draft | Demo chạy; API; report 50% | Demo ổn định |
| 4 | 23/11–30/11 | Hoàn thiện + nộp | Report 20+ trang; slide EN; video; nộp | Nộp 30/11 |

### 7.2. Week 0 chi tiết (29/10–01/11)

**29/10 (Thứ 5):**
- Gửi cô proposal 1 trang + file `DE_TAI_RoutePick.md` (mục 13 tóm tắt 30 giây).
- Hỏi: đổi đề tài có phải nộp lại đề cương? AI4Life có cần đổi? Công cụ/benchmark có được chấp nhận?
- Tạo repo Git, `.gitignore`, README.
- Cài Python/Node/C++ toolchain; `pip install osmnx networkx pandas scikit-learn fastapi uvicorn`.

**30/10 (Thứ 6):**
- Tải graph Đà Nẵng; build SCC; lưu GraphML; kiểm tra n, m.
- Implement Dijkstra + A\* + Bidirectional bằng Python (bản tham chiếu) hoặc C++.
- Test 20 cặp: distance 3 thuật toán phải khớp.

**31/10 (Thứ 7):**
- Sinh 100 query mẫu; đo runtime Python; quyết định C++ hay Python.
- Nếu Python >1s/query: chuyển C++ benchmark.
- Viết `docs/proposal.md` bản 1 trang.

**01/11 (CN):**
- Chốt câu trả lời của cô; cập nhật scope.
- Chuẩn bị tuần 1: benchmark protocol, CSV schema.
- Nghỉ sớm nếu xong.

### 7.3. Go/No-Go

| Mốc | Ngày | Điều kiện Go | Nếu No-Go |
|---|---|---|---|
| G1 | 01/11 | Cô đồng ý; 3 algorithms đúng trên 20 query | Đổi sang MST/string matching hoặc 1 thành phố |
| G2 | 08/11 | 1.000 query Đà Nẵng có đủ nhãn; runtime ổn | Cắt còn 500 query; bỏ Hà Nội |
| G3 | 15/11 | Có model + metric; demo skeleton | Dùng rule-based + benchmark; báo cáo negative result |
| G4 | 22/11 | Demo chạy end-to-end | Dùng precomputed + video; cắt dashboard |
| G5 | 29/11 | Report + slide xong | Ưu tiên nộp; cắt phần mở rộng |

---

## 8. WBS – phân rã công việc

| ID | Task | Owner | Ước lượng | Phụ thuộc | Acceptance |
|---|---|---|---|---|---|
| T1 | Proposal + hỏi cô | A | 2h | — | Cô trả lời |
| T2 | Repo + setup | A | 2h | — | `README` chạy được |
| T3 | Tải OSM Đà Nẵng | B | 3h | T2 | GraphML + stats |
| T4 | Tiền xử lý graph | B | 4h | T3 | SCC, weights, no NaN |
| T5 | Dijkstra C++ | A | 4h | T2 | Khớp Python |
| T6 | A\* C++ | A | 4h | T5 | Khớp Dijkstra |
| T7 | Bidirectional C++ | A | 5h | T5 | Khớp Dijkstra |
| T8 | Benchmark CLI | A | 4h | T5-T7 | CSV đúng schema |
| T9 | Sinh 1.000 query | B | 3h | T4 | Phân tầng đủ |
| T10 | Chạy benchmark Đà Nẵng | A+B | 6h | T8,T9 | 9.000 runs, CV thấp |
| T11 | Feature extraction | A | 6h | T10 | Feature table |
| T12 | Train model | A | 8h | T11 | 4 model + CV |
| T13 | Cross-city Hà Nội | B+A | 8h | T12 | Bảng metric |
| T14 | Selective prediction | A | 5h | T12 | Risk–coverage |
| T15 | API FastAPI | B | 6h | T10 | `/query` chạy |
| T16 | Web map UI | B | 12h | T15 | Chọn điểm, route |
| T17 | Runtime bars + model UI | B | 6h | T16 | Hiện 3 bars + confidence |
| T18 | DB SQLite | B | 3h | T10 | Lưu query/runs |
| T19 | Integration + test | A+B | 6h | T15-T18 | Demo end-to-end |
| T20 | Report draft | A | 10h | T12-T14 | 20 trang |
| T21 | Figures/tables | B | 6h | T20 | 8–10 hình |
| T22 | Slide EN | B+A | 6h | T20 | 12–15 slide |
| T23 | Demo video | B | 3h | T19 | 2–3 phút |
| T24 | Buffer/fix | A+B | 10h | — | Nộp |

**Tổng ~150–170 giờ cho 2 người** — tức ~15–20 giờ/người/tuần. Nếu ít thời gian hơn, cắt theo mục 11.

---

## 9. Báo cáo và slide

### 9.1. Cấu trúc báo cáo (20+ trang)

1. Giới thiệu (2 trang): vấn đề, mục tiêu, đóng góp.
2. Cơ sở lý thuyết (3 trang): Dijkstra, A\*, Bidirectional, algorithm selection.
3. Related work (2 trang): SATzilla, ASlib, xAI-for-SPP, routing engines.
4. Bài toán và phương pháp (4 trang): per-query selection, feature, model, selective.
5. Dữ liệu và thực nghiệm (3 trang): OSM, query generation, benchmark protocol.
6. Kết quả (4 trang): within-city, cross-city, ablation, selective, error analysis.
7. Thảo luận (2 trang): limitations, why Google Maps not comparable, future work.
8. Kết luận (1 trang).
9. Tài liệu tham khảo + phụ lục.

### 9.2. Slide (12–15 slide, tiếng Anh)

1. Title.
2. Problem: no single fastest algorithm.
3. Why per-query?
4. Related work + gap.
5. Architecture.
6. Data + benchmark protocol.
7. AI/ML method.
8. Selective prediction.
9. Results within-city.
10. Results cross-city.
11. Demo screenshot/video.
12. Limitations / why not Google Maps.
13. Conclusion + future work.
14. Q&A.

### 9.3. Hình/bảng cần có

- Pipeline diagram.
- Map demo screenshot.
- Runtime distribution (box plot).
- Confusion matrix.
- Speedup bar chart.
- Risk–coverage curve.
- Cross-city table.
- Feature importance/SHAP.
- Dataset stats table.

### 9.4. Lịch viết

- 16/11: outline + related work.
- 18/11: method + data.
- 20/11: results (sau khi có số).
- 22/11: draft đầy đủ.
- 25/11: polish + figures.
- 27/11: slide.
- 29/11: final check.

---

## 10. Phân công

| Vai trò | A (bạn) | B (bạn cùng nhóm) |
|---|---|---|
| Algorithms | Chính | Test/đối chiếu |
| Benchmark | Chính | Chạy phụ, kiểm tra |
| Data OSM | Hỗ trợ | Chính |
| ML | Chính | Evaluate, viết bảng |
| API/DB | Hỗ trợ | Chính |
| Web UI | Hỗ trợ | Chính |
| Report | Chính phần AI | Chính phần UI/data |
| Slide | Hỗ trợ | Chính design |
| Demo | Cả hai | Cả hai |

**Nguyên tắc:**

- Mỗi tuần họp 2 lần (đầu tuần kế hoạch, cuối tuần review).
- Mỗi người có một phần kỹ thuật rõ ràng để hội đồng chấm (70%).
- Không để B chỉ vẽ/trang trí; B phải có code/API/data.

---

## 11. Rủi ro và cut list

### 11.1. Risk register

| Rủi ro | Xác suất | Tác động | Giảm thiểu | Trigger |
|---|---|---|---|---|
| Cô không cho đổi đề tài | Trung bình | Cao | Hỏi ngay 29/10; chuẩn bị phương án MST | Cô từ chối → pivot |
| OSM tải lỗi | Trung bình | Trung bình | Cache GraphML; Geofabrik; bbox nhỏ | 30/10 không có graph → dùng synthetic + Đà Nẵng center |
| Runtime noise | Cao | Trung bình | C++, warm-up, median, cùng máy | CV >20% → tăng runs |
| Graph Hà Nội quá lớn | Trung bình | Trung bình | Subset 30k node | >2GB RAM → cắt subset |
| Model không thắng baseline | Trung bình | Cao | Rule-based fallback; báo cáo negative; selective | G3 không đạt → dùng rule + benchmark |
| Cross-city kém | Cao | Trung bình | Phân tích distribution shift; fine-tune | Kết quả âm vẫn báo cáo |
| Demo lỗi | Trung bình | Cao | Precompute; video; test sớm | G4 không đạt → video + cached |
| Hết thời gian | Cao | Cao | Cut list; buffer tuần 4 | 22/11 chưa demo → cắt dashboard |

### 11.2. Cut list (theo thứ tự)

1. Bỏ Hà Nội → chỉ Đà Nẵng + synthetic.
2. Bỏ MLP → chỉ LogReg + RF + HistGB.
3. Bỏ SHAP → feature importance.
4. Bỏ dashboard → chỉ map + runtime bars.
5. Bỏ live run → precomputed + video.
6. Bỏ DB → CSV.
7. Bỏ ALT/CH.
8. **Không cắt:** 3 algorithms, benchmark, 1 model, demo, report, slide.

---

## 12. Definition of Done

- [ ] Repo public/private, README hướng dẫn chạy.
- [ ] `data/processed/` có graph + queries; `data/benchmarks/` có CSV.
- [ ] 3 thuật toán đúng; test distance khớp.
- [ ] Model + scaler + feature list được lưu.
- [ ] Bảng metric đầy đủ: 4 model, 5 baseline, within-city, cross-city.
- [ ] Selective prediction có risk–coverage.
- [ ] Demo chạy local: map, 3 runtime bars, model choice, explanation.
- [ ] Report 20+ trang, có hình/bảng.
- [ ] Slide tiếng Anh 12–15 slide.
- [ ] Video demo 2–3 phút.
- [ ] Nộp đúng hạn 30/11.
- [ ] Có backup: PDF report, slide, video, repo zip.

---

## 13. 72 giờ đầu (bắt đầu ngay)

### Hôm nay 29/10
- [ ] Gửi cô proposal + câu hỏi (mục 15).
- [ ] Tạo repo, `.gitignore`, README.
- [ ] Cài môi trường: Python, Node, C++.
- [ ] Tải thử graph Đà Nẵng (OSMnx) — nếu lỗi, thử Geofabrik.

### 30/10
- [ ] Build graph SCC, lưu GraphML.
- [ ] Implement Dijkstra + A\* + Bidirectional (Python reference).
- [ ] Test 20 cặp: distance khớp.

### 31/10
- [ ] Sinh 100 query; đo runtime.
- [ ] Quyết định C++ hay Python.
- [ ] Viết proposal 1 trang.

**Nếu 31/10 chưa có 3 thuật toán chạy đúng → báo động: cắt Hà Nội, chỉ Đà Nẵng.**

---

## 14. Alignment với thang điểm

| Thành phần | Trọng số | Cách ghi điểm |
|---|---|---|
| GVHD (30%) | 30% | Tiến độ đều, hiểu bài, báo cáo rõ, hỏi đúng |
| Hội đồng (70%) | 70% | Demo, AI/ML, độ mới, trình bày, trả lời Q&A |

**Điểm nhấn khi bảo vệ:**

1. **Vấn đề rõ:** không có thuật toán nào nhanh nhất mọi truy vấn.
2. **AI/ML thật:** feature, model, baseline, metric, cross-city, selective.
3. **Demo trực quan:** map + runtime bars + model explanation.
4. **Trung thực:** không claim "chưa ai làm"; cite xAI-for-SPP/SATzilla.
5. **Không so với Google Maps:** định vị là benchmark/selector.

---

## 15. Câu hỏi cho cô/thầy

1. Đổi đề tài sau khi nộp đề cương: có phải nộp lại không? Hạn mới?
2. Đề tài dạng **công cụ/benchmark** có được chấp nhận không, hay bắt buộc app end-user?
3. Mức AI/ML (classifier + selective + cross-city) có đủ "thực chất" không?
4. AI4Life: có cần đổi từ TrafficWave sang RoutePick không?
5. Dùng OSM có cần lưu ý license/attribution không?
6. Demo có cần chạy offline/trên máy trường không?
7. Có cần đăng ký đề tài lại với khoa không?

---

## 16. Checklist hàng tuần

**Đầu tuần:**
- [ ] Mục tiêu tuần (3 việc lớn).
- [ ] Phân công + deadline nhỏ.
- [ ] Rủi ro tuần này.

**Cuối tuần:**
- [ ] Demo được gì? (link/commit)
- [ ] Số liệu mới?
- [ ] Việc gì trễ? Cắt gì?
- [ ] Cập nhật `docs/experiments.md`.
- [ ] Commit + tag.

---

## 17. Tóm tắt 1 trang để dán lên tường

- **Đề tài:** RoutePick – per-query algorithm selection cho shortest path trên bản đồ Việt Nam.
- **MVP:** 3 algorithms, 2 cities, 1.000 queries, 3 models, demo map.
- **AI:** classifier + selective fallback; metric top-1, speedup, regret, coverage.
- **Deadline:** 30/11/2026.
- **Điểm mạnh:** algorithms (ICPC), demo, AI thật, data tự sinh.
- **Điểm yếu:** novelty 6.5–7/10, runtime noise, cross-city có thể kém.
- **Nguyên tắc:** giữ scope nhỏ; có MVP sớm; không overclaim; luôn có fallback.

---

*File này là kế hoạch sống — cập nhật mỗi tuần. Nếu cô đổi yêu cầu, sửa mục 1 và 7 trước.*
