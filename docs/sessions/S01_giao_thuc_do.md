# S01 — Giao thức đo, canary, chẩn đoán lệch phiên

> Bước 1: đọc `docs/sessions/_COMMON.md` (bắt buộc). Bước 2: làm đúng file này.

- **Loại:** viết mã (song song được) + một cửa sổ đo ngắn (~20–40 phút, độc quyền). **Ước lượng:** 3–5 giờ.
- **Điều kiện đầu vào:** `benchmark/build/routepick_bench.exe` (v1) tồn tại; các file dev/hold1 của `ha_noi_big`, `vn_north`, `ha_noi` tồn tại (kiểm tra bằng `python -m ml.graphs`).
- **Phụ thuộc:** S03, S06, S09, S10 cần script của bạn. **Làm phần script trước** để các session khác dùng sớm.

## File bạn sở hữu (tạo mới)

`scripts/run_bench_batch.ps1`, `scripts/bench_canary.py`, `scripts/session_drift.py`, `data/benchmarks/_canary_*`, `data/benchmarks/_drift/**`, `docs/results/session_drift.md`.
`scripts/lock.ps1` và `ml/graphs.py` **đã có sẵn** (điều phối tạo); bạn chỉ **đọc**, trừ khi có lỗi (sửa lỗi nhỏ, ghi vào báo cáo).

## Bối cảnh vấn đề cần chẩn đoán

Ở `ha_noi_big`, tập dev (3.000 truy vấn, đo phiên trước) và hold1 (2.000, đo phiên khác) cho kết quả khác hẳn: A* thắng 82,5% ở dev và 52,6% ở hold1; trung vị Bidirectional 1,13 ms (dev) so với 0,64 ms (hold1). Ở `vn_north` hai tập ổn định (82% cả hai). Nghi ngờ **lệch phiên đo**. Cần biết lệch có thật không, vì nó quyết định cách đo ở S03/S09.

## Việc cần làm

### A. Script đo (làm trước)

- [x] **`scripts/bench_canary.py`**
  - Lần đầu: tạo `data/benchmarks/_canary_queries.csv` = 200 truy vấn chọn từ `ha_noi_queries_3k.csv` bằng `numpy.random.default_rng(99)` (giữ cột `query_id,source,target,euclidean_m,bucket`).
  - Chạy `routepick_bench.exe bench --graph data/processed --city ha_noi --queries <canary> --out <tmp> --repeat 11` (tham số `--exe` chọn exe, mặc định v1). Tính trung vị thời gian theo thuật toán.
  - `--tag start|end --window <tên>`: thêm một dòng vào `data/benchmarks/_canary_log.csv` (thời gian, cửa sổ, tag, exe, trung vị 3 thuật toán).
  - `--set-baseline`: ghi `data/benchmarks/_canary_baseline.json` (chỉ khi chưa có hoặc có cờ này).
  - Khi `--tag end`: so với dòng `start` cùng cửa sổ; in độ lệch từng thuật toán. **Thoát mã 3** nếu bất kỳ thuật toán nào lệch >10% giữa start và end. Luôn in độ lệch so với baseline và cảnh báo nếu >15%.
- [x] **`scripts/run_bench_batch.ps1`** với tham số `-Jobs <file.json> -Name <S..> [-Exe <đường dẫn>] [-NoCanary] [-AllowBattery]`.
  - Định dạng jobs (mảng): `{"city":"hue","queries":"data/processed/hue_dev_queries.csv","out":"data/benchmarks/hue_dev_runs.csv","algos":"dijkstra,astar,bidir","repeat":11,"extra":["--landmarks-stale","..."]}`. `algos` và `extra` tuỳ chọn. Mặc định `algos` = `dijkstra,astar,bidir`.
  - Thứ tự: `lock.ps1 bench-start <Name>` → kiểm tra đang cắm sạc (`Win32_Battery`; nếu chạy pin thì dừng trừ khi có `-AllowBattery`) → đặt power plan hiệu năng cao (`powercfg /getactivescheme` để ghi lại, `powercfg /setactive SCHEME_MIN`; **khôi phục** ở cuối) → canary `start` → chạy tuần tự từng job bằng exe với đường dẫn tương đối → canary `end` → ghi `data/benchmarks/_manifest.jsonl` (một dòng JSON mỗi job: thời gian, tên, commit hash, SHA256 của exe, tên máy, CPU, power plan, độ lệch canary, `valid: true/false`) → `bench-end` trong `finally`.
  - Nếu canary cuối báo >10% lệch, đánh dấu `valid: false`, in cảnh báo đỏ và thoát mã 3 (**người gọi phải đo lại cửa sổ đó**).
  - Log mỗi job vào `data/benchmarks/_logs/<Name>_<thời gian>.log`.
- [x] Kiểm thử script trên một job nhỏ: `ha_noi`, 100 truy vấn đầu của `ha_noi_queries_3k.csv`, `repeat 3`, `-NoCanary` và một lần có canary. Kiểm tra khoá được nhả (`lock.ps1 status`).
- [x] Đặt baseline canary (`--set-baseline`) bằng exe v1 **trong một cửa sổ đo hợp lệ** (qua `run_bench_batch`).

### B. Chẩn đoán lệch phiên (cửa sổ đo)

- [x] **`scripts/session_drift.py`**: (1) tạo file con `data/benchmarks/_drift/<g>_{dev,hold1}_sub300.csv` gồm 300 truy vấn có `query_id % 10 == 0` (hoặc lấy đều đến đủ 300) từ file dev và hold1 trong registry; (2) sau khi đo, so sánh với `t_*` đã lưu trong `dev_feat`/`hold1_feat`.
- [x] Đo bằng `run_bench_batch.ps1` (exe v1, `repeat 11`) 3 đồ thị × 2 tập = 6 job: `ha_noi_big` (đối tượng chính), `vn_north` và `ha_noi` (đối chứng ổn định), tập `dev` và `hold1`. Ghi kết quả `data/benchmarks/_drift/<g>_<set>_runs.csv`.
- [x] Phân tích, cho từng (đồ thị, tập, thuật toán): tỉ số `t_mới/t_cũ` theo từng truy vấn → trung vị và khoảng tứ phân vị; phần trăm truy vấn đổi nhãn; tỉ lệ A* thắng cũ so với mới trên cùng 300 truy vấn; tổng thời gian cũ và mới.
- [x] **`docs/results/session_drift.md`**: bảng số liệu, kết luận bằng lời: lệch phiên có thật không? Thuật toán nào bị lệch? Lệch theo hướng nào ở dev so với hold1 của `ha_noi_big`?
- [x] **Khuyến nghị giao thức cho S03/S09** theo quy tắc: nếu **bất kỳ** thuật toán nào có |trung vị tỉ số − 1| > 0,15 ở bất kỳ (đồ thị, tập) → ghi **"CẦN ĐO XEN KẼ"**: S03 và S09 phải đo `dev` và `hold` của mỗi đồ thị trong **cùng một cửa sổ**, và chèn thêm 500 truy vấn dev đo lại trong cửa sổ hold. Ngược lại ghi **"ĐO ĐỘC LẬP ĐƯỢC"**.

## Tiêu chí hoàn thành

- [x] `run_bench_batch.ps1` và `bench_canary.py` chạy được, khoá luôn được nhả, power plan được khôi phục.
- [x] Baseline canary đã có (`_canary_baseline.json`).
- [x] `docs/results/session_drift.md` có số liệu cho 3 đồ thị × 2 tập và khuyến nghị "CẦN ĐO XEN KẼ" hoặc "ĐO ĐỘC LẬP ĐƯỢC".
- [x] Báo cáo `docs/sessions/reports/S01_REPORT.md` có đầy đủ: **tên chính xác của hai script**, cú pháp gọi, và khuyến nghị.
- [x] Commit các script (đường dẫn cụ thể) và `docs/results/session_drift.md`.

## Gợi ý cho báo cáo

Nếu hold1 của `ha_noi_big` cho thấy trung vị tỉ số của Bidirectional khác rõ rệt so với dev, đó là phát hiện quan trọng cần nói thẳng: nó ảnh hưởng đến cách giải thích kết quả v1 ở 116k.
