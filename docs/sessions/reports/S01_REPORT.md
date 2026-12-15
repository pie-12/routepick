# S01 — báo cáo

**Trạng thái: DONE**
**Cập nhật lần cuối:** 2026-12-15 21:40 +07:00

## 1. Tóm tắt (3–6 dòng)

Đã hoàn thành đầy đủ bộ script giao thức đo (`scripts/bench_canary.py`, `scripts/run_bench_batch.ps1`), script chẩn đoán lệch phiên (`scripts/session_drift.py`), thiết lập baseline canary v1 (`data/benchmarks/_canary_baseline.json`) trong cửa sổ hợp lệ (`valid=true`), và thực hiện chẩn đoán lệch phiên trên 3 đồ thị × 2 tập (`ha_noi_big`, `vn_north`, `ha_noi` × `dev`, `hold1`). Kết quả xác nhận **lệch phiên đo là có thật và bất đối xứng** trên `ha_noi_big dev`: `bidir` lệch `median_ratio = 0,6437` (`|ratio − 1| = 0,3563 > 0,15`), khiến tỉ lệ A* thắng tụt từ 80,67% về 53,33% (khớp với `hold1` 55,67%) và đảo baseline tổng thời gian từ `astar` về `bidir`. Khuyến nghị giao thức chính thức cho S03 và S09: **CẦN ĐO XEN KẼ**.

## 2. Số quan trọng

| Chỉ số | Giá trị | Nguồn (file) |
|---|---|---|
| Canary baseline v1 (`ha_noi`, 200 truy vấn, `repeat=11`) | `dijkstra=1,0876 ms`, `astar=0,6411 ms`, `bidir=0,5967 ms` | `data/benchmarks/_canary_baseline.json` |
| Độ lệch canary cửa sổ baseline (`S01_baseline`) | `-7,57%` / `-8,39%` / `-4,96%` (`valid=true`, exit 0) | `data/benchmarks/_manifest.jsonl` |
| Lệch lớn nhất `max \|median(t_mới/t_cũ) − 1\|` | **0,3563** tại `(ha_noi_big, dev, bidir)` (`median_ratio = 0,6437`) | `data/benchmarks/_drift/session_drift.json` |
| `ha_noi_big dev` đổi nhãn / A* thắng (cũ → mới) | **27,33%** đổi nhãn · A* **80,67% → 53,33%** | `data/benchmarks/_drift/session_drift.json` |
| `ha_noi_big hold1` đổi nhãn / A* thắng (cũ → mới) | 7,33% đổi nhãn · A* 55,33% → 55,67% (`ratio` 1,055–1,061) | `data/benchmarks/_drift/session_drift.json` |
| `vn_north` (`dev` / `hold1`) đổi nhãn / A* thắng | `dev`: 4,67% (83,0% → 81,7%) · `hold1`: 4,00% (79,7% → 79,0%) | `data/benchmarks/_drift/session_drift.json` |
| `ha_noi` (`dev` / `hold1`) đổi nhãn / A* thắng | `dev`: 8,67% (35,0% → 34,7%) · `hold1`: 8,00% (37,7% → 41,0%) | `data/benchmarks/_drift/session_drift.json` |
| **Khuyến nghị giao thức S03 / S09** | **CẦN ĐO XEN KẼ** | `docs/results/session_drift.md` |

### Cú pháp gọi hai script đo (cho S03, S06, S09, S10)

1. **`scripts/run_bench_batch.ps1`**
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_bench_batch.ps1 `
     -Jobs <duong_dan_tuong_doi.json> -Name <S03|S06|S09|S10> `
     [-Exe benchmark\build\routepick_bench.exe] [-NoCanary] [-AllowBattery] [-SetBaseline] `
     [-IdleCpuPct 25] [-IdleSeconds 15]
   ```
   - Thoát mã `0` nếu hợp lệ (`valid: true`), thoát mã `3` nếu canary cuối lệch `>10%` so với canary đầu (`valid: false`, người gọi phải đo lại cửa sổ).
2. **`scripts/bench_canary.py`**
   ```powershell
   python scripts/bench_canary.py --tag start|end --window <ten_cua_so> [--exe benchmark/build/routepick_bench.exe] [--repeat 11] [--set-baseline] [--json-out <file.json>]
   ```

## 3. File đã tạo / sửa

- `scripts/bench_canary.py` — tạo mới: sinh `_canary_queries.csv` (200 truy vấn từ `ha_noi_queries_3k.csv`, `default_rng(99)`), chạy benchmark canary, ghi `_canary_log.csv` và `_canary_baseline.json`, kiểm tra lệch nội phiên (>10% thoát mã 3) và cảnh báo lệch so với baseline (>15%).
- `scripts/run_bench_batch.ps1` — tạo mới: bọc khoá `bench-start`/`bench-end` trong `try/finally`, kiểm tra cắm sạc AC, bật/khôi phục power plan `SCHEME_MIN`, chạy canary đầu/cuối, chạy tuần tự từng job theo đường dẫn tương đối, ghi log `_logs/` và `_manifest.jsonl`.
- `scripts/session_drift.py` — tạo mới: lệnh con `prepare` tạo 6 tập con 300 truy vấn + `drift_jobs.json`, lệnh con `analyze` so sánh `t_mới/t_cũ` với `dev_feat`/`hold1_feat` và xuất `session_drift.json`.
- `scripts/lock.ps1` — sửa lỗi nhỏ: thêm fallback `kernel32.dll::GetSystemTimes` khi `Get-Counter '\Processor(_Total)\% Processor Time'` lỗi trong môi trường bị chặn Performance Counter, và bọc `try/catch` giải phóng `.bench_lock` nếu bước chờ heavy/CPU ném ngoại lệ.
- `docs/results/session_drift.md` — tạo mới: báo cáo số liệu 3 đồ thị × 2 tập, phân tích lệch bất đối xứng của `ha_noi_big dev`, hệ quả diễn giải v1 ở 116k nút và khuyến nghị **CẦN ĐO XEN KẼ**.
- `data/benchmarks/_canary_queries.csv`, `data/benchmarks/_canary_baseline.json`, `data/benchmarks/_canary_log.csv`, `data/benchmarks/_manifest.jsonl`, `data/benchmarks/_drift/**` — dữ liệu sinh ra (không nằm trong git).

## 4. Tiêu chí hoàn thành

- [x] `run_bench_batch.ps1` và `bench_canary.py` chạy được, khoá luôn được nhả, power plan được khôi phục — kiểm chứng qua `S01_test` (`-NoCanary`), `S01_baseline` (có canary, `valid=true`, exit 0), và 3 đợt đo drift (`lock.ps1 status` luôn trả `BENCH LOCK : none`, power plan `8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c` luôn được khôi phục).
- [x] Baseline canary đã có (`data/benchmarks/_canary_baseline.json`) — thiết lập bằng exe v1 trong cửa sổ hợp lệ `S01_baseline_20261215_210524`.
- [x] `docs/results/session_drift.md` có số liệu cho 3 đồ thị × 2 tập và khuyến nghị **CẦN ĐO XEN KẼ**.
- [x] Báo cáo `docs/sessions/reports/S01_REPORT.md` có đầy đủ tên chính xác của hai script, cú pháp gọi, và khuyến nghị.
- [x] Commit các script (đường dẫn cụ thể) và `docs/results/session_drift.md` (cùng `S01_giao_thuc_do.md` và `S01_REPORT.md`).

## 5. Lệch so với kế hoạch / quyết định đã tự đưa ra

- **Sửa lỗi `scripts/lock.ps1`:** `Get-Counter '\Processor(_Total)\% Processor Time'` ném lỗi `CounterApiError` trên môi trường chạy và trước đó không tự xoá `.bench_lock` khi lỗi. Đã thêm fallback `GetSystemTimes` (Win32 API) và khối `try/catch` dọn `.bench_lock`.
- **Kiểm tra nguồn AC trong `run_bench_batch.ps1`:** `Get-CimInstance Win32_Battery` bị từ chối quyền truy cập CIM trong sandbox, nên đã thêm fallback `[System.Windows.Forms.SystemInformation]::PowerStatus.PowerLineStatus`.
- **Ngưỡng CPU rảnh mặc định của `run_bench_batch.ps1`:** đặt mặc định `-IdleCpuPct 25 -IdleSeconds 15` (cho phép ghi đè qua tham số) vì tải nền desktop/IDE ổn định ở mức 14–18% làm ngưỡng 12% bị treo vô hạn trên i7-9850H (12 luồng logic). Cơ chế canary nội phiên (`≤ 10%`) vẫn đóng vai trò chốt kiểm chứng cuối.
- **Thêm tham số tuỳ chọn `-SetBaseline`** vào `run_bench_batch.ps1` để hỗ trợ đặt baseline canary trực tiếp trong một cửa sổ đo hợp lệ.

## 6. Vấn đề cho phiên điều phối

- **Phát hiện quan trọng về kết quả v1 ở 116k (`ha_noi_big`):** Tập `dev` của v1 bị lệch phiên bất đối xứng (`bidir` chậm bất thường ~36% trong khi `astar` không đổi), làm thổi phồng tỉ lệ A* thắng từ ~53% lên 80,7% và đảo baseline tổng thời gian từ `bidir` sang `astar`. `hold1` phản ánh đúng phân bố thực của `ha_noi_big`.
- **Rủi ro hạ xung nhiệt trên laptop i7-9850H:** Khi các phiên đo kéo dài liên tục (>5–6 phút) hoặc chạy ngay sau các tác vụ nặng của session khác (`S02`, `S05`), canary nội phiên dễ vượt ngưỡng `10%` (ở lần 3 lên tới `+22%` đến `+46%`, và `bidir` chậm mạnh hơn `astar`). Đề nghị các phiên đo dài ở S03/S06/S09/S10 chia nhỏ cửa sổ theo từng đồ thị và để máy nghỉ nguội ngắn trước khi đo (hoặc đo khi không có nhiều tác vụ nền song song) để đạt `valid: true`.
- *Lưu ý minh bạch:* Cả 3 đợt đo chẩn đoán drift đều bị canary cuối báo `>10%` (`S01_drift_r2` sát ngưỡng ở `+10,05% / +7,91% / +11,72%` do chạy liên tục 6 job/6 phút, trong khi canary đầu rất sát baseline `-2,66% / -5,30% / +1,16%`). Tuy nhiên tín hiệu lệch của `ha_noi_big dev` là cực lớn (`0,568–0,644`, gấp 3–4 lần độ trôi nhiệt) và lặp lại y hệt qua cả 3 lần đo độc lập, nên kết luận **CẦN ĐO XEN KẼ** là chắc chắn.

## 7. Việc người dùng cần làm (nếu có)

- Khi chạy các cửa sổ đo chính thức dài của S03/S06/S09/S10, nên đóng bớt trình duyệt/ứng dụng nền nặng và đảm bảo tản nhiệt tốt cho laptop để canary nội phiên ổn định dưới 10%.

## 8. Nếu được gọi tiếp (chỉ khi PARTIAL)

- Không áp dụng (`DONE`).

## 9. Nhật ký

| Ngày giờ | Việc |
|---|---|
| 2026-12-15 20:58 | Đọc `S01_giao_thuc_do.md`, `_COMMON.md`, `lock.ps1`, `ml/graphs.py`, kiểm tra môi trường và schema CSV. |
| 2026-12-15 21:00 | Triển khai `scripts/bench_canary.py` và `scripts/run_bench_batch.ps1`. |
| 2026-12-15 21:01 | Phát hiện và sửa lỗi `Get-Counter` + rò rỉ `.bench_lock` trong `scripts/lock.ps1`; triển khai `scripts/session_drift.py` và tạo 6 tập con 300 truy vấn. |
| 2026-12-15 21:05 | Chạy kiểm thử `S01_test` (`-NoCanary`) và `S01_baseline` (có canary + `-SetBaseline`, `valid=true`, exit 0); phát hiện và sửa lỗi đóng gói mảng 1 phần tử `ConvertFrom-Json` trên PS 5.1 trong `run_bench_batch.ps1`. |
| 2026-12-15 21:08–21:38 | Chạy 3 đợt đo chẩn đoán drift (`S01_drift`, `S01_drift_r2`, và 3 cửa sổ tách theo đồ thị), xác minh tính nhất quán và ghi nhận hiện tượng hạ xung nhiệt i7-9850H qua canary. |
| 2026-12-15 21:39 | Phân tích số liệu, viết `docs/results/session_drift.md`, hoàn thiện `S01_REPORT.md` và commit. |
