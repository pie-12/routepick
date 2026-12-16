# S08 — FREEZE v2 (đóng băng trước khi sinh hold2)

> Bước 1: đọc `docs/sessions/_COMMON.md` (bắt buộc). Bước 2: làm đúng file này.

- **Loại:** quyết định + một phép đo ngắn (cửa sổ đo). **Chạy một mình** (không mở cùng S09). **Ước lượng:** 2–3 giờ.
- **Điều kiện đầu vào (thiếu thì BLOCKED):**
  - S04b DONE: `docs/results/decision_variant.md` (khối JSON).
  - S06 DONE.
  - S07 DONE: `docs/results/decision_gate.md` (khối JSON).
  - Chưa có bất kỳ file `*_hold2*` nào trong `data/` (kiểm tra bằng `Get-ChildItem data -Recurse -Filter "*hold2*"`; nếu có → BLOCKED, vì freeze phải đi trước).
- Mục đích: ghi lại mọi quyết định **trước** khi thấy dữ liệu hold2, để đánh giá cuối (S10) là trung thực. Sau S08, **không đổi** gì trong cấu hình.

## File bạn sở hữu

`ml/freeze_v2.json`, `docs/PIPELINE_FREEZE_V2.md`, `scripts/measure_overhead_v2.py`, `docs/results/overhead_v2.json`, tag `freeze-v2`.

## Việc cần làm

### 1. Đo lại chi phí quyết định (cửa sổ đo, ngắn)
- [x] `scripts/measure_overhead_v2.py`: mô phỏng đúng phương pháp báo cáo v1:
  - **ONNX một dòng**: huấn luyện MLP 64–32 trên đặc trưng của biến thể được chọn (dev của một đồ thị tuỳ ý, vì độ trễ không phụ thuộc dữ liệu), xuất ONNX (`zipmap=False`), đo `sess.run` một dòng, **trung vị của 7 vòng × 300 lần** (sau 50 lần làm nóng), CPU đơn luồng.
  - **Trích đặc trưng**: `CityContext.features` trên 300 truy vấn / số truy vấn (µs/truy vấn), `ha_noi`, cộng thời gian `add_v2_columns` nếu biến thể là V1/V1a/V2.
  - **Cổng** (nếu `decision_gate.md` chọn G2/G3): đo µs của phép cổng.
- [x] Chạy **qua khoá đo**: `lock.ps1 bench-start S08` → chạy → `bench-end S08` (script phải gọi `lock.ps1` trong `try/finally`).
- [x] **Quy tắc D8:** nếu tổng chi phí mới lệch **≤ 20%** so với 51 µs → **giữ 51 µs** (ghi số đo mới làm tham khảo). Nếu lệch >20% → dùng số đo mới làm `c` cho toàn bộ S10, ghi đậm trong freeze.

### 2. Viết `ml/freeze_v2.json` (máy đọc)
Đúng cấu trúc sau (S10 đọc file này; mọi giá trị lấy từ các quyết định đã chốt, **không tự sáng tạo**):
```json
{
  "version": "v2",
  "frozen_at": "<ISO time>",
  "commit": "<git rev-parse HEAD>",
  "variant": "V1a",
  "columns": ["..."],
  "model": {"family": "mlp", "hidden": [64, 32], "max_iter": 1500, "early_stopping": true,
            "seed": 42, "cost_sensitive": false},
  "gate": {"type": "G1", "km": 10.0},
  "overhead_us": {"model_and_features": 51.0, "gate": 0.0},
  "baselines": ["B_dev", "B_hold"],
  "headline_baseline_rule": "min(net_B_dev, net_B_hold)",
  "seeds": {"dev": 42, "hold1": 2027, "hold2": 3031, "hold2u": 3032, "bootstrap": 7, "f100": 5},
  "transfer": {"Z0": "regression_baseline_hat", "F100": {"n": 100}, "Fplus": [300, 1000, 3000]},
  "breakeven": {"pilot_sizes": [50, 100, 300, 1000], "repeats": 50, "predictors": ["P1", "P2"]},
  "alt": {"graphs": ["da_nang", "ha_noi", "ha_noi_big"], "modes": ["tpeak", "tinc"],
          "exe": "benchmark/build/routepick_bench_v2.exe"},
  "graphs": ["<danh sách 9 slug cuối cùng, theo ml.graphs.ALL>"],
  "sha256": {"columns": "...", "ml/pooled.py": "...", "ml/gate.py": "...", "ml/breakeven.py": "...",
             "pipeline/features_v2.py": "...", "pipeline/graph_features.py": "...",
             "benchmark/src/main.cpp": "...", "routepick_bench_v2.exe": "..."}
}
```
- [x] Điền `columns` bằng `variant_columns(<variant>)`; điền cổng đúng như `decision_gate.md` (nếu `G2/G3` thì thêm toàn bộ hệ số).
- [x] Tính SHA256 các file nêu trên bằng `Get-FileHash`.

### 3. Viết `docs/PIPELINE_FREEZE_V2.md` (người đọc)
Theo khuôn `docs/PIPELINE_FREEZE.md`, tiếng Việt, gồm các mục:
- [x] Tập đồ thị (9 slug, bbox cuối cùng), tập truy vấn (dev, hold1, hold2, hold2u: kích thước, seed, quy tắc sinh).
- [x] Biến thể đặc trưng và **lý do chọn** (trích quy tắc đã áp dụng ở S04b, số liệu LOGO).
- [x] Mô hình, siêu tham số, cost-sensitive hay không.
- [x] Cổng được chọn và lý do (trích S07); chi phí quyết định đo được (mục 1).
- [x] Hai baseline và quy tắc headline (số thấp hơn).
- [x] Quy tắc chuyển giao `Z0/F100/F+` với seed.
- [x] Giao thức dự báo hoà vốn (P1, P2, N, số lần lặp, đối chứng).
- [x] Giao thức ALT lỗi thời (đồ thị, chế độ, exe, `h-scale`).
- [x] **Danh sách những điều sẽ báo cáo kể cả khi âm** (D14).
- [x] **Cam kết**: hold2/hold2u chỉ sinh sau tài liệu này; chấm **một lần**; nếu có lỗi mã khiến phải chạy lại thì ghi rõ lỗi và lý do.
- [x] SHA256 từ `freeze_v2.json`.

### 4. Commit và tag
- [x] Commit `ml/freeze_v2.json`, `docs/PIPELINE_FREEZE_V2.md`, `scripts/measure_overhead_v2.py`, `docs/results/overhead_v2.json` (đường dẫn cụ thể).
- [x] `git tag freeze-v2` (ngay sau commit). **Không** sinh bất kỳ dữ liệu hold2 nào.

## Tiêu chí hoàn thành

- [x] Tag `freeze-v2` tồn tại; `PIPELINE_FREEZE_V2.md` và `ml/freeze_v2.json` được commit **trước** mọi file hold2.
- [x] Chi phí quyết định đã đo và quy tắc D8 đã áp dụng.
- [x] `S08_REPORT.md` nêu quyết định cuối: biến thể, họ mô hình, cổng, chi phí, và xác nhận "chưa có hold2".
