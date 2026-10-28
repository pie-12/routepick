# RoutePick

**Query-level algorithm selection for shortest paths on Vietnamese road networks.**

RoutePick là một nền tảng benchmark + chọn thuật toán tìm đường theo từng truy vấn:
với mỗi cặp điểm đi–đến, hệ thống dự đoán thuật toán nào (Dijkstra, A*, Bidirectional Dijkstra)
sẽ trả lời nhanh nhất, chạy thử, và hiển thị bằng chứng thời gian.

> Đây là **scaffold ban đầu**. Phần thuật toán, benchmark và model sẽ được triển khai theo
> `KE_HOACH_RoutePick.md`.

## Trạng thái

- [x] Khởi tạo cấu trúc repo
- [x] Skeleton pipeline / ML / API / web
- [ ] Tải graph OSM
- [ ] Implement 3 thuật toán + benchmark
- [ ] Train model + cross-city
- [ ] Web demo hoàn chỉnh
- [ ] Báo cáo + slide

## Cấu trúc

```text
.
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
│  └─ models/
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

## Quickstart

### 1. Python

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Hoặc:

```powershell
.\scripts\setup.ps1
```

### 2. Tải graph OSM

```powershell
python pipeline/build_graph.py --place "Da Nang, Vietnam" --out data/raw/da_nang.graphml
python pipeline/build_graph.py --place "Hanoi, Vietnam" --out data/raw/ha_noi.graphml
```

### 3. Sinh truy vấn

```powershell
python pipeline/generate_queries.py `
  --graph data/raw/da_nang.graphml `
  --out data/processed/da_nang_queries.csv `
  --n 1000
```

### 4. Benchmark (sau khi implement C++)

```powershell
cmake -S benchmark -B benchmark/build
cmake --build benchmark/build --config Release
.\benchmark\build\Release\routepick_bench.exe --help
```

### 5. API

```powershell
uvicorn api.main:app --reload
```

### 6. Web

```powershell
cd web
npm install
npm run dev
```

## Tài liệu

- `DE_TAI_RoutePick.md` – đề tài chi tiết + Q&A bảo vệ.
- `KE_HOACH_RoutePick.md` – kế hoạch triển khai 4,5 tuần.
- `docs/proposal.md` – đề cương 1 trang gửi GVHD.
- `docs/de_cuong_VKU_ban_chi_tiet.md` – bản chi tiết tham khảo (14 trang).
- `docs/DE_CUONG_RoutePick.docx` – đề cương VKU 5 trang (bản Word).
- `docs/DE_CUONG_RoutePick.pdf` – đề cương VKU 5 trang (bản PDF).
- `scripts/build_de_cuong_vku.py` – script tạo đề cương VKU.
- `docs/experiments.md` – nhật ký thí nghiệm.

## Ghi chú dữ liệu

- Không commit graph/OSM lớn, model, benchmark CSV.
- OSM data: © OpenStreetMap contributors, ODbL. Ghi attribution trong báo cáo.
- Không commit `.env`, API key, hay dữ liệu cá nhân.
