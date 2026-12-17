# RoutePick

**Query-level algorithm selection for shortest paths on Vietnamese road networks.**

Với mỗi cặp điểm đi–đến trên vùng đô thị cắt theo hộp giới hạn kinh vĩ độ (bbox) từ OpenStreetMap Việt Nam, RoutePick ước lượng chi phí truy vấn qua một cổng tuyến tính cực nhẹ (`G2`, `3,095 µs`), gọi mô hình học máy (`MLP 64–32` xuất ONNX) khi truy vấn đủ đắt để chọn thuật toán tìm đường nhanh nhất trong tập không chỉ mục (Dijkstra, A*, Bidirectional Dijkstra), đồng thời chạy thật trên binary C++17 để hiển thị bằng chứng thời gian và độ tin cậy. Sản phẩm là nền tảng thực nghiệm đo kiểm + chọn thuật toán có kiểm soát nhiễu hệ thống, không phải ứng dụng dẫn đường thương mại.

## Kết quả thực nghiệm (v1 đóng băng & v2 bảo thủ)

Đề tài áp dụng quy trình đóng băng hai thế hệ độc lập trước khi sinh tập kiểm tra cuối:

- **Thế hệ v1 (`freeze-v1`, `docs/PIPELINE_FREEZE.md`)**: 4 vùng cũ, tập `hold1` (2.000 truy vấn phân tầng/vùng, `seed = 2027`), biến thể `V0` (38 cột), cổng khoảng cách cứng 10 km (`G1`), trừ chi phí quyết định **51 µs**/lần mở cổng, so với `B_dev` (tái hiện độc lập ở v2 với độ lệch `|Δ| = 0,00000` trên cả 4 vùng).
- **Thế hệ v2 (`freeze-v2`, `docs/PIPELINE_FREEZE_V2.md`, `ml/freeze_v2.json`)**: khảo sát **9 vùng đô thị cắt theo bbox** (`17.204`–`297.114` đỉnh). Ngưỡng `≥ 25.000` đỉnh chỉ áp dụng cho 5 vùng mới. `ml.graphs.ALL` gồm **7 vùng hoạt động** (4 vùng cũ và 3 vùng mới), được chấm đúng một lần trên tập phân tầng `hold2` (2.000 truy vấn/vùng, `seed = 3031`) và tập ngẫu nhiên đều tự nhiên `hold2u` (1.000 truy vấn/vùng, `seed = 3032`). Cấu hình đóng băng: biến thể `V2` (23 cột vô hướng + ngữ cảnh đồ thị), cổng tuyến tính `G2_pooled` (`θ = 1,5779 ms`), trừ đủ **108,8347 µs**/lần mở cổng (`42,7827 µs` ONNX + `66,0520 µs` trích đặc trưng) cộng **3,095 µs**/truy vấn cho cổng, lấy **headline bảo thủ** `min(net(B_dev), net(B_hold))`.

### Bảng tổng hợp 9 vùng khảo sát (v1 `hold1` và v2 `hold2` / `hold2u`)

| Vùng đô thị (`slug`) | Đỉnh | Cạnh có hướng | v1 `hold1` (`B_dev`, 51 µs) | `B_dev` / `B_hold2` | **v2 `hold2` (bảo thủ)** | CI 95% (`hold2`) | **v2 `hold2u` (tự nhiên)** | Oracle (`hold2`) | Ghi chú |
|---|---:|---:|---:|---|---:|---|---:|---:|---|
| Cần Thơ (`can_tho`) | 17.204 | 42.870 | — | — | — | — | — | — | Loại trước đóng băng (`< 25.000` đỉnh) |
| Nha Trang (`nha_trang`) | 18.505 | 44.103 | — | — | — | — | — | — | Loại trước đóng băng (`< 25.000` đỉnh) |
| Đà Nẵng (`da_nang`) | 24.576 | 64.210 | 0,991 | `bidir` / `bidir` | **0,997** | [0,993; 1,003] | 0,994 | 1,112 | `net ≤ 1` |
| Huế (`hue`) | 26.075 | 65.495 | — | `bidir` / `bidir` | **0,983** | [0,981; 0,985] | 0,982 | 1,140 | Vùng mới · `net ≤ 1` |
| Hải Phòng (`hai_phong`) | 30.513 | 70.777 | — | `bidir` / `bidir` | **0,979** | [0,975; 0,982] | 0,982 | 1,090 | Vùng mới · `net ≤ 1` |
| Hà Nội (`ha_noi`) | 50.909 | 124.787 | 1,005 | `bidir` / `bidir` | **0,994** | [0,988; 1,000] | 0,990 | 1,106 | `net ≤ 1` |
| **TP. Hồ Chí Minh (`ho_chi_minh`)** | **82.451** | **189.995** | — | `bidir` / `bidir` | **1,041** | [1,020; 1,061] | **1,046** | 1,223 | Vùng mới · **`net > 1` (CI dưới > 1)** |
| **Hà Nội mở rộng (`ha_noi_big`)** | **116.073** | **288.443** | **1,089** *(1,048 vs `B_hold1`)* | `astar` / `bidir` | **1,040** *(1,117 vs `B_dev`)* | [1,025; 1,056] | **1,070** | 1,142 | **`net > 1` (CI dưới > 1)** |
| **Bắc Bộ (`vn_north`)** | **297.114** | **733.879** | **1,066** | `astar` / `astar` | **1,028** | [1,012; 1,045] | **1,051** | 1,104 | **`net > 1` (CI dưới > 1)** |
| *Trung bình 7 vùng hoạt động* | — | — | — | — | **1,009** | — | **1,016** | — | `3/3` vùng `> 80k` đỉnh đều thắng |

### Các phát hiện chính của đợt hoàn thiện v2

- **Ranh giới quy mô sắc nét và bền vững theo cơ cấu truy vấn**: cả **3/3 vùng trên 80.000 đỉnh** đều đạt `net > 1` với cận dưới CI 95% `> 1` trên cả `hold2` lẫn `hold2u` và đạt ngưỡng tỉ lệ truy vấn xa `p* = 0,0%`; ngược lại **4/4 vùng từ 50.909 đỉnh trở xuống** đều có `net ≤ 1` (`0,979`–`0,997`). Tại `ha_noi_big`, phép đo chẩn đoán xen kẽ 500 truy vấn `dev` xác nhận tập `dev` gốc bị lệch phiên bất đối xứng làm chậm `bidir` (`-31,4%`, đổi `30,8%` nhãn); khi chấm nghiêm ngặt theo `B_hold = bidir`, mức tăng tốc vẫn đạt `1,048` (`hold1`), `1,040` (`hold2`) và `1,070` (`hold2u`).
- **Cổng chi phí học được `G2` vượt cổng cố định 10 km (`G1`)**: trên `hold2`, `G2` (`3,095 µs`, độ phủ TB `26,8%`, chi phí TB `32,24 µs`) nâng trung bình 7 vùng từ `0,9947` (`G1`) lên **`1,0089`** (hiệu **`+0,0142`**, CI `[+0,0121; +0,0163]`, so với không cổng `G0` `0,9441`) và ở chuyển giao `F100` từ `0,9771` lên **`1,0028`** (`+0,0258`).
- **Huấn luyện gộp đa vùng (LOGO trên `V2` 23 cột)**: khắc phục thất bại chuyển giao đơn nguồn của v1 (`0,820`–`0,962`); trên `hold2`, `Z0` đạt `0,994` (`hold2u`: `1,010`), **`F100`** (100 truy vấn đích chỉ để chọn baseline mặc định, không huấn luyện lại MLP) đạt **`1,003`** (`hold2u`: `1,012`, `ha_noi_big 1,054`, `ho_chi_minh 1,031`, `vn_north 1,013`), và **`F+(300)`** đạt **`1,008`** (`hold2u`: `1,016`, lệch đúng `-0,001` so với mô hình nội vùng 3.000 truy vấn `1,009`).
- **Dự báo hoà vốn từ mẫu thử pilot (`N = 300`)**: bộ dự báo `P2` (mô hình gộp zero-shot trên pilot) đạt **`MAE = 0,0200`** trên 7 vùng chiều dài (thắng cả hai đối chứng `0,0246` và `0,0322`) với độ chính xác quyết định **`92,9%`** (`94,9%` trên 13 điểm Portfolio 3, `MAE = 0,0208`); bộ dự báo công thức `P1` đạt độ chính xác quyết định **`100,0%`** nhưng `MAE = 0,0320` (`0,0295` trên 13 điểm P3) chưa thắng đối chứng hằng `1,00` (`0,0223` / `0,0182`).
- **ALT dưới landmark lỗi thời (`tpeak`, `tinc` trên `hold2`)**: khi có landmark tươi, `alt_fresh` nhanh gấp **`5,33×`–`7,69×`** A* và bộ chọn ML trên Portfolio 5 đạt **`0/6`** tổ hợp `net > 1` (`0,942`–`0,989`). Dưới sự cố cục bộ (`tinc`), `alt_stale` vẫn nhanh gấp **`3,54×`–`5,55×`** A* (hoà vốn tính lại `7.890`–`30.207` truy vấn); nhưng dưới giờ cao điểm toàn cục (`tpeak`), `alt_stale` **chậm hơn Bidirectional không chỉ mục `1,59×`–`1,87×`**, nơi tính lại 16 landmark (`1,45`–`7,09 s`) hoà vốn chỉ sau `1.759`–`3.563` truy vấn.
- **Kiểm chứng đúng đắn**: `0` sai lệch khoảng cách trên tổng cộng **`65.000`** lượt kiểm tra `verify` truy vấn–chế độ (`20.000` v1 + `5.000` vùng mới + `21.000` `hold2/hold2u` + `19.000` ALT tĩnh/động); tỉ số `length / haversine ≥ 0,9994` trên mọi cạnh; **`21` bài kiểm thử `pytest`** xanh.

## Trạng thái

- [x] Pipeline OSM PBF → 9 vùng đô thị cắt theo bbox (`pyrosm`, thành phần liên thông mạnh lớn nhất, trọng số cạnh là chiều dài đoạn đường `length` tính bằng mét; heuristic A* dùng khoảng cách cầu haversine)
- [x] Sinh truy vấn phân tầng (`dev`, `hold1`, `hold2`) và ngẫu nhiên đều tự nhiên (`hold2u`)
- [x] Benchmark C++17 (`routepick_bench.exe` v1 & `routepick_bench_v2.exe` mở rộng ALT 5 thuật toán) + khoá đo cách ly `scripts/lock.ps1` & kiểm định canary (`scripts/bench_canary.py`)
- [x] Trích đặc trưng `V0..V2` (16 landmark hai chiều, tỉ số vô hướng `s_*`, ngữ cảnh đồ thị `g_*`)
- [x] Huấn luyện nội vùng, huấn luyện gộp chuyển giao LOGO (`Z0`, `F100`, `F+`), cổng chi phí `G2`, dự báo hoà vốn pilot (`P1`, `P2`), thí nghiệm ALT động (`tpeak`, `tinc`)
- [x] Bộ kiểm thử tự động `pytest` (`tests/`, 8 tệp, 21 test xanh) và kiểm toán số liệu tự động (`scripts/audit_numbers.py`)
- [x] API FastAPI + SQLite + web demo MapLibre ngoại tuyến phục vụ 7 vùng hoạt động với cổng `G2`
- [x] Báo cáo chuẩn VKU (87 trang PDF) & bản thường (85 trang PDF), 16 slide bảo vệ tiếng Anh ngoại tuyến, bộ 23 câu hỏi – đáp án bảo vệ và kịch bản quay video
- [ ] Video demo 2 phút 40 giây (kịch bản & 4 URL đã kiểm chứng sẵn trong `docs/VIDEO_KICHBAN.md`, chờ người dùng bấm máy ghi màn hình)

## Cấu trúc thư mục

```text
pipeline/   build_graph.py, generate_queries.py (--mode stratified|uniform),
            extract_features.py, features.py, features_v2.py (V0..V2, s_*),
            graph_features.py (g_*), perturb_weights.py,
            export_web_geojson.py, build_db.py
benchmark/  src/{graph,algorithms,main}.cpp — CLI C++17: bench / verify / landmarks / solve / nearest
            build/{routepick_bench.exe (v1 đóng băng), routepick_bench_v2.exe (mở rộng ALT)}
ml/         graphs.py (registry 9 vùng), pooled.py (LOGO Z0/F100/F+), gate.py (G0..G3),
            breakeven.py (P1/P2), ablation_v2.py, freeze_v2.json, train.py, evaluate.py,
            selective.py, policy.py
api/        main.py, schemas.py — FastAPI phục vụ 7 vùng với đặc trưng V2 + cổng G2 (ONNX/NumPy)
web/        React + Vite + MapLibre, bản đồ vẽ từ GeoJSON ngoại tuyến (font tự host)
scripts/    lock.ps1, run_bench_batch.ps1, bench_canary.py, session_drift.py, label_quality.py,
            s09_hold2_tools.py, measure_overhead_v2.py, deploy_models_v2.py, final_eval_v2.py,
            mix_reweight.py, audit_numbers.py, build_vku_report.py, build_report_docx.py,
            build_slides.py, build_bench.ps1, run_demo.ps1
tests/      conftest.py, test_features.py, test_features_v2.py, test_lowerbound.py,
            test_frozen_constants.py, test_onnx_parity.py, test_pooled.py, test_gate.py,
            test_api_features_v2.py
docs/       BAO_CAO_RoutePick.md, BAO_CAO_RoutePick_VKU.{docx,pdf}, BAO_CAO_RoutePick.{docx,pdf},
            SLIDES_RoutePick.html, QA_BAO_VE.md, VIDEO_KICHBAN.md,
            PIPELINE_FREEZE.md, PIPELINE_FREEZE_V2.md, figures/, results/
data/       raw/ (vietnam-latest.osm.pbf, không commit), processed/, benchmarks/
```

## Hướng dẫn chạy và tái lập (v2)

Chạy toàn bộ lệnh tại **thư mục gốc repo** bằng đường dẫn tương đối trong Windows PowerShell:

```powershell
pip install -r requirements.txt
python -m pip install onnxruntime skl2onnx pytest pypdf pymupdf

# 1. Kiểm tra bộ test tự động và danh mục file dữ liệu của 7 vùng hoạt động
python -m pytest -q
python -m ml.graphs

# 2. Dựng vùng đô thị cắt theo bbox, biên dịch exe v2, sinh 16 landmark hai chiều và đặc trưng đồ thị
python pipeline/build_graph.py --pbf data/raw/vietnam-latest.osm.pbf --city hai_phong `
  --bbox 106.50,20.72,106.85,20.98 --out-dir data/processed
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build_bench.ps1 `
  -Out benchmark/build/routepick_bench_v2.exe
.\benchmark\build\routepick_bench_v2.exe landmarks --graph data/processed --city hai_phong `
  --k 16 --out data/processed/hai_phong_landmarks.csv
python pipeline/graph_features.py --graphs all

# 3. Sinh tập truy vấn (phân tầng hoặc tự nhiên) và kiểm chứng đúng đắn đường đi ngắn nhất
python pipeline/generate_queries.py --city hai_phong --n 3000 --seed 42 `
  --mode stratified --out data/processed/hai_phong_dev_queries.csv
.\benchmark\build\routepick_bench.exe verify --graph data/processed --city da_nang `
  --queries data/processed/da_nang_queries_3k.csv

# 4. Đo thời gian trong cửa sổ khoá độc quyền (có kiểm soát nguồn AC và canary đầu–cuối)
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_bench_batch.ps1 `
  -Jobs data/benchmarks/_jobs/S09_main.json -Name S09_main -Exe benchmark/build/routepick_bench.exe

# 5. Trích đặc trưng V2, huấn luyện gộp LOGO, chọn cổng G2, dự báo hoà vốn và đánh giá cuối v2
python pipeline/features_v2.py --graphs all --splits dev
python ml/pooled.py logo --graphs all --variants V0,V1,V1a,V2 --families logreg,mlp,histgb,rf `
  --out docs/results/logo_dev.json
python scripts/final_eval_v2.py --help
python scripts/deploy_models_v2.py

# 6. Kiểm toán số liệu tài liệu và khởi chạy ứng dụng demo (FastAPI cổng 8000 + Vite cổng 5173)
python scripts/audit_numbers.py --expected-vku-pages 87 --expected-std-pages 85 --expected-slides 16
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_demo.ps1 -NoBrowser
```

Mở `http://localhost:5173` — chọn vùng đô thị (7 vùng hoạt động), nhấp hai điểm A/B trên bản đồ hoặc dùng các URL mẫu đã kiểm chứng qua API thật (`repeat=3`, ngưỡng cổng `θ = 1,578 ms`):
- `http://localhost:5173/?demo=1&city=ha_noi_big&q=10` — nhánh đóng cổng (`T̂ = 0,674 ms < 1,578 ms`, chỉ tốn `3,1 µs`).
- `http://localhost:5173/?demo=1&city=ha_noi_big&q=5` — nhánh mở cổng (`T̂ = 6,072 ms > 1,578 ms`, ONNX MLP chọn `astar` thắng).
- `http://localhost:5173/?demo=1&city=ho_chi_minh&q=10` — vùng mới TP.HCM, nhánh đóng cổng (`T̂ = 0,558 ms < 1,578 ms`).
- `http://localhost:5173/?demo=1&city=ho_chi_minh&q=8` — vùng mới TP.HCM, nhánh mở cổng (`T̂ = 7,359 ms > 1,578 ms`, ONNX MLP chọn `bidir` thắng).

Khi dùng xong, tắt sạch hai dịch vụ bằng `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_demo.ps1 -Stop`.

![Demo RoutePick](docs/figures/demo_da_nang.png)

## Giao diện

Giao diện demo đi theo hướng **institutional / editorial** thay vì dashboard tối:
nền giấy ấm `#faf8f3`, mực `#1a1d23`, navy `#1e3a5f` cho dữ liệu chính và terracotta
`#a16207` cho điểm nhấn; tiêu đề serif (Lora), nội dung Be Vietnam Pro, số dùng
IBM Plex Mono với `tabular-nums`. Font được **tự host** trong `web/public/fonts`
(kèm subset tiếng Việt) nên bảo vệ ngoại tuyến không bị lỗi dấu. Hệ thống thiết kế lưu tại
[`design-system/routepick/MASTER.md`](design-system/routepick/MASTER.md).

## Ghi chú kỹ thuật

- **Hoàn toàn ngoại tuyến sau khi tải PBF**: đồ thị cắt trực tiếp từ Geofabrik `vietnam-latest.osm.pbf` bằng `pyrosm` (không gọi Overpass/Nominatim).
- **Đường dẫn có dấu tiếng Việt**: GNU `ld` trên Windows không liên kết được khi đường dẫn chứa ký tự ngoài ASCII, nên `scripts/build_bench.ps1` biên dịch tại thư mục tạm ASCII rồi chép tệp thực thi về kho mã.
- **Tách bạch chi phí quyết định**: cổng tuyến tính `G2` chạy thuần NumPy (`3,095 µs`); khi mở cổng, ONNX Runtime đơn dòng mất `42,7827 µs` (theo lô 256 dòng chỉ `0,68 µs/dòng`, cộng `66,0520 µs` chuẩn bị bảng đặc trưng Python).
- **Dữ liệu OSM**: © OpenStreetMap contributors, giấy phép ODbL. Các tệp dữ liệu lớn (`data/`, `*.exe`, `*.onnx`, `web/public/*.geojson`) không đưa vào Git; mã băm toàn vẹn được ghi tại [`docs/results/MANIFEST.md`](docs/results/MANIFEST.md).

## Tài liệu chính

- [`docs/BAO_CAO_RoutePick.md`](docs/BAO_CAO_RoutePick.md) — nguồn Markdown đầy đủ của báo cáo (4 chương + 3 phụ lục).
- [`docs/BAO_CAO_RoutePick_VKU.docx`](docs/BAO_CAO_RoutePick_VKU.docx) / [`docs/BAO_CAO_RoutePick_VKU.pdf`](docs/BAO_CAO_RoutePick_VKU.pdf) — **bản nộp chính theo định dạng VKU (87 trang**, gồm trang bìa khung xanh + logo màu, lời cảm ơn, mục lục, danh mục từ viết tắt/bảng/hình đánh số La Mã, 68 trang nội dung chính Mở đầu–Kết luận đánh số 1–68, tài liệu tham khảo và 3 phụ lục đánh số La Mã).
- [`docs/BAO_CAO_RoutePick.docx`](docs/BAO_CAO_RoutePick.docx) / [`docs/BAO_CAO_RoutePick.pdf`](docs/BAO_CAO_RoutePick.pdf) — bản dựng thường (**85 trang**, có bìa, mục lục cập nhật tự động, phần tóm tắt và toàn văn).
- [`docs/SLIDES_RoutePick.html`](docs/SLIDES_RoutePick.html) — **16 slide** bảo vệ tiếng Anh tự chứa (nhúng sẵn ảnh và font dạng base64, mở ngoại tuyến).
- [`docs/QA_BAO_VE.md`](docs/QA_BAO_VE.md) — bộ 23 câu hỏi – đáp án phản biện, danh sách câu không nên nói, tờ số cố định v2 + v1 và kịch bản diễn tập 20 phút.
- [`docs/VIDEO_KICHBAN.md`](docs/VIDEO_KICHBAN.md) — kịch bản quay video demo 2 phút 40 giây kèm 4 URL đã kiểm chứng qua API thật.
- [`docs/results/RESULTS_FINAL_V2.md`](docs/results/RESULTS_FINAL_V2.md) & [`docs/results/V2_FINDINGS.md`](docs/results/V2_FINDINGS.md) — toàn bộ bảng kết quả đánh giá cuối v2 và bản tổng kết 5 điểm yếu.
- [`docs/results/RESULTS_FINAL.md`](docs/results/RESULTS_FINAL.md) — kết quả đóng băng thế hệ v1 (`freeze-v1`).
- [`docs/PIPELINE_FREEZE.md`](docs/PIPELINE_FREEZE.md) & [`docs/PIPELINE_FREEZE_V2.md`](docs/PIPELINE_FREEZE_V2.md) — hồ sơ đóng băng cấu hình trước khi sinh `hold1` và `hold2`.
- [`docs/results/audit_report.md`](docs/results/audit_report.md) & [`docs/results/MANIFEST.md`](docs/results/MANIFEST.md) — báo cáo kiểm toán số liệu tự động và biên bản mã băm toàn vẹn bản nộp `final-v2`.
