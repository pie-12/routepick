# RoutePick

**Query-level algorithm selection for shortest paths on Vietnamese road networks.**

Với mỗi cặp điểm đi–đến, RoutePick dự đoán thuật toán nào (Dijkstra, A*, Bidirectional Dijkstra)
trả lời nhanh nhất, chạy thật cả ba thuật toán, và hiển thị bằng chứng thời gian cùng độ tin cậy
của mô hình. Sản phẩm là một nền tảng benchmark + demo, không phải ứng dụng dẫn đường.

## Kết quả hiện tại

Bảng dưới là **tập holdout độc lập 2.000 truy vấn/dataset** (seed 2027), đo ở phiên riêng, với
pipeline đóng băng trong `docs/PIPELINE_FREEZE.md` **trước khi** sinh truy vấn: MLP 64–32 export
ONNX, chi phí quyết định **51 µs**, cổng 10 km (dưới ngưỡng thì dùng thuật toán cố định, không gọi
model). Quy ước % là **thời gian giảm**.

| Dataset | Đỉnh | Cố định tốt nhất | Net speedup | Tổng giảm | Median | p95 | Oracle |
|---|---:|---|---:|---:|---:|---:|---:|
| Đà Nẵng | 24.576 | Bidirectional | 0,991 | −0,9% | +0,5% | −2,9% | 1,104 |
| Hà Nội | 50.909 | Bidirectional | 1,005 | +0,5% | +3,0% | −2,2% | 1,104 |
| Hà Nội mở rộng | 116.073 | A* | **1,089** | **+8,2%** | −0,4% | **+12,3%** | 1,211 |
| Bắc Bộ | 297.114 | A* | **1,066** | **+6,2%** | −0,1% | **+9,2%** | 1,122 |

- Lợi ích chỉ xuất hiện khi truy vấn đủ đắt; ở hai đồ thị nhỏ bộ chọn hoà (0,99–1,005).
- Cross-validation 3.000 truy vấn lệch holdout ≤ 0,016 ở cả bốn dataset.
- **ALT (phụ lục)**: ở 116k nhanh 5,1× so với A* và thắng 97,6% truy vấn; khi thêm ALT, headroom
  của bài toán chọn sụp từ 19,3% xuống **0,4%** — giá trị của selection tỉ lệ với độ đa dạng portfolio.
- Kiểm chứng: ba thuật toán cho cùng khoảng cách trên **20.000 truy vấn** (0 sai lệch);
  `r = length/haversine` nhỏ nhất 0,9994 trên mọi cạnh của cả bốn đồ thị.

## Trạng thái

- [x] Pipeline OSM PBF → graph (pyrosm, largest SCC, trọng số haversine)
- [x] Sinh truy vấn phân tầng (gần / trung bình / xa)
- [x] Benchmark C++17: Dijkstra, A*, Bidirectional, verify, landmark, solve, nearest
- [x] Trích đặc trưng (hình học, cấu trúc, landmark ALT)
- [x] Huấn luyện + 5-fold CV + cross-city + ablation + selective prediction
- [x] API FastAPI + SQLite + web demo MapLibre (bản đồ offline)
- [x] Báo cáo, hình, log thí nghiệm
- [ ] Slide tiếng Anh, video demo (đang hoàn thiện)

## Cấu trúc

```text
pipeline/   build_graph.py, generate_queries.py, extract_features.py, features.py,
            export_web_geojson.py, build_db.py
benchmark/  src/{graph,algorithms,main}.cpp — CLI: bench / verify / landmarks / solve / nearest
ml/         train.py, evaluate.py, selective.py, ablation.py, policy.py
api/        main.py, schemas.py — FastAPI (ONNX hoặc joblib)
web/        React + Vite + MapLibre, bản đồ vẽ từ GeoJSON (không cần tile server)
scripts/    build_bench.ps1, make_figures.py, export_onnx.py, measure_overhead.py
docs/       BAO_CAO_RoutePick.md, experiments.md, figures/, results/
data/       raw/ (PBF, không commit), processed/, benchmarks/
```

## Quickstart

```powershell
pip install -r requirements.txt
python -m pip install onnxruntime skl2onnx   # cho serving nhanh

# 1. Graph từ OSM PBF (tải vietnam-latest.osm.pbf từ Geofabrik vào data/raw/)
python pipeline/build_graph.py --pbf data/raw/vietnam-latest.osm.pbf --city da_nang `
  --bbox 107.90,15.95,108.35,16.15 --out-dir data/processed

# 2. Truy vấn
python pipeline/generate_queries.py --city da_nang `
  --out data/processed/da_nang_queries.csv --n 1000

# 3. Build + benchmark
.\scripts\build_bench.ps1
.\benchmark\build\routepick_bench.exe verify --city da_nang `
  --queries data/processed/da_nang_queries.csv
.\benchmark\build\routepick_bench.exe bench --city da_nang `
  --queries data/processed/da_nang_queries.csv `
  --out data/benchmarks/da_nang_runs.csv --repeat 11
.\benchmark\build\routepick_bench.exe landmarks --city da_nang --k 8 `
  --out data/processed/da_nang_landmarks.csv

# 4. Đặc trưng + huấn luyện + export
python pipeline/extract_features.py --city da_nang `
  --queries data/processed/da_nang_queries.csv --runs data/benchmarks/da_nang_runs.csv `
  --out data/processed/da_nang_features.csv
python ml/train.py --features data/processed/da_nang_features.csv --out-dir ml/models/da_nang
python scripts/export_onnx.py --city da_nang

# 5. Dữ liệu cho web + DB
python pipeline/export_web_geojson.py --city da_nang --out web/public/da_nang.geojson
python pipeline/build_db.py

# 6. Chạy API + web
uvicorn api.main:app --port 8000
cd web; npm install; npm run dev
```

Mở http://localhost:5173 — click hai điểm A/B trên bản đồ rồi bấm "Chạy và so sánh".
Thêm `?demo=1` để tự chạy một truy vấn mẫu, `?city=ha_noi` để đổi thành phố,
`?demo=1&q=643` để chạy đúng một truy vấn trong bộ benchmark (dùng khi rehearsal).

![Demo RoutePick](docs/figures/demo_da_nang.png)

## Giao diện

Giao diện demo đi theo hướng **institutional / editorial** thay vì dashboard tối:
nền giấy ấm `#faf8f3`, mực `#1a1d23`, navy `#1e3a5f` cho dữ liệu chính và terracotta
`#a16207` cho điểm nhấn; tiêu đề serif (Lora), nội dung Be Vietnam Pro, số dùng
IBM Plex Mono với `tabular-nums`. Font được **tự host** trong `web/public/fonts`
(kèm subset tiếng Việt) nên bảo vệ offline không bị lỗi dấu.

Design system được chốt bằng skill `ui-ux-pro-max` và lưu tại
[`design-system/routepick/MASTER.md`](design-system/routepick/MASTER.md).

## Ghi chú kỹ thuật

- **Không dùng Overpass/Nominatim** (bị chặn trong môi trường làm bài): graph lấy từ Geofabrik PBF,
  xử lý bằng pyrosm. Nhờ vậy pipeline chạy offline sau khi tải PBF một lần.
- **Đường dẫn có dấu tiếng Việt**: GNU ld trên Windows không link được khi thư mục chứa ký tự ngoài ASCII,
  nên `scripts/build_bench.ps1` build ra thư mục tạm ASCII rồi copy vào repo.
- **Serving**: scikit-learn dự đoán từng dòng rất chậm (hàng chục ms do overhead gọi hàm);
  API dùng ONNX Runtime (~40 µs/truy vấn) và tự fallback về joblib nếu thiếu onnxruntime.
- **Dữ liệu OSM**: © OpenStreetMap contributors, ODbL. Không commit graph/OSM/model vào git.

## Tài liệu

- [`docs/BAO_CAO_RoutePick.md`](docs/BAO_CAO_RoutePick.md) – báo cáo đầy đủ (nguồn Markdown).
- [`docs/BAO_CAO_RoutePick.docx`](docs/BAO_CAO_RoutePick.docx) / [`docs/BAO_CAO_RoutePick.pdf`](docs/BAO_CAO_RoutePick.pdf) – bản nộp (31 trang, có bìa, mục lục, số trang).
- [`docs/SLIDES_RoutePick.html`](docs/SLIDES_RoutePick.html) – 15 slide tiếng Anh, tự chứa, mở offline.
- [`docs/experiments.md`](docs/experiments.md) – nhật ký thí nghiệm E1–E7.
- [`DE_TAI_RoutePick.md`](DE_TAI_RoutePick.md) – đề tài chi tiết + Q&A bảo vệ.
- [`KE_HOACH_RoutePick.md`](KE_HOACH_RoutePick.md) – kế hoạch triển khai.
