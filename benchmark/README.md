# Benchmark (C++17)

CLI đo hiệu năng và kiểm chứng cho các thuật toán tìm đường trên đồ thị mạng đường bộ:
Dijkstra, A* (Haversine), Bidirectional Dijkstra và ALT (khi có file landmark).

> **Lưu ý đóng băng v1:** File thực thi `benchmark/build/routepick_bench.exe` (v1) đã được đóng băng và **không được ghi đè**. Khi cần build bản mới phục vụ v2, truyền tham số `-Out` cho `scripts\build_bench.ps1` để xuất ra đường dẫn khác.

## Build

Sử dụng MinGW-w64 (`g++` C++17) qua `scripts\build_bench.ps1`:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build_bench.ps1 -Out benchmark\build\routepick_bench_v2.exe
```

Tuỳ chọn:
- `-Gxx <path>`: chỉ định đường dẫn tới `g++.exe` (mặc định tự tìm `C:\Users\Admin\tools\w64devkit\bin\g++.exe` hoặc trong `PATH`).
- `-Out <path>`: đường dẫn file `.exe` đầu ra (tương đối từ thư mục gốc repo).
- `-DebugBuild`: biên dịch với `-O1 -g` thay vì `-O2 -DNDEBUG`.

**Lý do build ra thư mục ASCII tạm:** trình liên kết GNU `ld` trên Windows gặp lỗi khi đường dẫn đầu ra chứa ký tự không phải ASCII (ví dụ thư mục gốc `Đồ án`). Script sẽ biên dịch vào `%TEMP%\routepick_build\routepick_bench.exe` rồi sao chép vào vị trí đích.

## Các chế độ CLI

Cú pháp chung (chạy từ thư mục gốc repo với đường dẫn tương đối):

```powershell
.\benchmark\build\routepick_bench.exe <mode> [options]
```

### 1. `bench` — Đo thời gian chạy hàng loạt

```powershell
.\benchmark\build\routepick_bench.exe bench `
  --graph data/processed --city da_nang `
  --queries data/queries/da_nang_queries_3k.csv `
  --out data/benchmarks/da_nang_runs_3k.csv `
  --repeat 11 --algos all
```

Tham số:
- `--graph DIR` (mặc định `data/processed`): thư mục chứa `<city>_nodes.csv` và `<city>_edges.csv`.
- `--city NAME` (mặc định `da_nang`): tiền tố tên đồ thị.
- `--queries CSV`: đường dẫn file truy vấn đầu vào.
- `--out CSV` (mặc định `data/benchmarks/runs.csv`): file kết quả đầu ra.
- `--repeat N` (mặc định `5`): số lần đo lặp lại mỗi truy vấn (có 1 lần warm-up bị loại bỏ; thứ tự thuật toán xoay vòng theo từng lần lặp để tránh thiên lệch cache).
- `--algos LIST` (mặc định `all`): danh sách thuật toán cách nhau bởi dấu phẩy (`dijkstra,astar,bidir`, thêm `alt` nếu có `--landmarks`) hoặc `all`.
- `--landmarks CSV` (tuỳ chọn): file landmark để kích hoạt `alt`.
- `--h-scale X` (tuỳ chọn): hệ số nhân cho heuristic Haversine.

### 2. `verify` — Kiểm chứng độ chính xác khoảng cách

Kiểm tra `dijkstra`, `astar`, `bidir` (và `alt` nếu có `--landmarks`) có cho cùng độ dài đường đi ngắn nhất trong sai số `1e-6`. Trả về mã thoát `0` nếu không có sai lệch, `1` nếu có mismatch.

```powershell
.\benchmark\build\routepick_bench.exe verify `
  --graph data/processed --city da_nang `
  --queries data/queries/da_nang_queries_3k.csv --limit 200
```

Tham số: `--graph`, `--city`, `--queries`, `--limit N` (tuỳ chọn), `--landmarks CSV` (tuỳ chọn), `--h-scale X` (tuỳ chọn).

### 3. `landmarks` — Tính bảng khoảng cách Landmark (ALT)

Dùng farthest-point sampling chọn `k` đỉnh làm landmark và chạy SSSP xuôi/ngược trên toàn đồ thị.

```powershell
.\benchmark\build\routepick_bench.exe landmarks `
  --graph data/processed --city da_nang --k 16 `
  --out data/processed/da_nang_landmarks.csv
```

Tham số: `--graph`, `--city`, `--k N` (mặc định `8`), `--out CSV` (mặc định `data/processed/landmarks.csv`).

### 4. `solve` — Giải một truy vấn đơn lẻ (JSON)

Dùng cho FastAPI demo; chạy cả 3 thuật toán (`dijkstra`, `astar`, `bidir`), trả về JSON gồm `runtime_ms` nhỏ nhất, `path_length_m`, `nodes_expanded` và danh sách toạ độ `path`.

```powershell
.\benchmark\build\routepick_bench.exe solve `
  --graph data/processed --city da_nang --source 10 --target 250 --repeat 3
```

### 5. `nearest` — Tìm đỉnh gần toạ độ nhất (JSON)

Ánh xạ cặp `(lat, lon)` sang đỉnh gần nhất trong đồ thị.

```powershell
.\benchmark\build\routepick_bench.exe nearest `
  --graph data/processed --city da_nang --lat 16.0544 --lon 108.2022
```

## Schema dữ liệu CSV

- `<city>_nodes.csv`: `id,osm_id,lat,lon`
- `<city>_edges.csv`: `u,v,length_m[,physical_m]`
- `queries.csv`: `query_id,source,target,euclidean_m,bucket`
- `runs.csv` (output của `bench`): `query_id,algorithm,run,runtime_ms,nodes_expanded,path_length_m`
- `landmarks.csv` (output của `landmarks`, ví dụ `k=16`): `node,l0_out..l15_out,l0_in..l15_in`
