# S07 — báo cáo

**Trạng thái: DONE**
**Cập nhật lần cuối:** 2026-12-16 12:04 +07:00

## 1. Tóm tắt (3–6 dòng)

Đã hoàn thiện toàn bộ Phần A (`ml/gate.py`, `tests/test_gate.py`) và Phần B (`ml/breakeven.py`) trên tập `dev` của 7 đồ thị hoạt động trong `ml.graphs.ALL` cùng 6 tổ hợp trọng số thời gian động (`tpeak`, `tinc`) từ S06.
Trong cửa sổ đo độc quyền (`bench-start/bench-end S07`), phép tính cổng tuyến tính thuần NumPy một dòng chỉ tốn **`2,953 µs`** cho `G2` và **`2,288 µs`** cho `G3` (đều đạt ngưỡng `≤ 5 µs`).
Trên toàn bộ 21.000 truy vấn `dev` gộp của 7 đồ thị dưới mô hình LOGO đã chọn (`V2 + mlp`, `cost_sensitive = false`), **`G2-pooled` (zero-shot)** vượt cổng cố định `G1` (10 km) với hiệu **`net_G2 − net_G1 = +0,0069`**, **CI 95% `[+0,0056; +0,0084]`** (cận dưới > 0 và trung bình `≥ 0,005`; trung bình theo đồ thị tăng từ `0,9987` lên `1,0158`, hiệu `+0,0172`), nên quy tắc đăng ký trước quyết định **thay `G1` bằng `G2`**.
Ở bài toán dự báo hoà vốn từ mẫu thử pilot `N = 300` trên 13 điểm chính (`7 chiều dài + 6 thời gian Portfolio 3`), bộ dự báo không cần mô hình **`P1` thắng cả hai đối chứng ngây thơ** (`MAE = 0,0208`, độ chính xác quyết định `100,0%`), trong khi `P2` rất sắc trên 7 điểm cùng miền chiều dài (`MAE = 0,0145`, `Acc = 95,7%`) nhưng bị lệch đơn vị giây/mét trên 6 điểm thời gian (`MAE` gộp 13 điểm = `0,1348`, `Acc = 96,3%`).

## 2. Số quan trọng

### 2.1. Năm con số cốt lõi (yêu cầu tiêu chí hoàn thành của S07)

| STT | Chỉ số | Giá trị | Nguồn (file) |
|---:|---|---|---|
| 1 | Chi phí tính cổng thuần NumPy (`timeit` 10.000 lần, 1 dòng, trong khoá đo) | **`G2 = 2,953 µs`** · `G3 = 2,288 µs` (đều `≤ 5,0 µs`) | `docs/results/gate_dev.json`, `docs/results/decision_gate.md` |
| 2 | Hiệu `net_G2 − net_G1` và CI 95% (2.000 bootstrap ghép cặp, `seed = 7`, 21.000 truy vấn) | **`+0,0069`**, CI 95% **`[+0,0056; +0,0084]`** (`G2-pooled` `1,0369` vs `G1` `1,0300`; theo TB 7 đồ thị: `+0,0172` `[+0,0151; +0,0193]`, từ `0,9987` lên `1,0158`) → **ĐẠT quy tắc, chọn `G2`** | `docs/results/gate_dev.json`, `docs/results/decision_gate.md` |
| 3 | MAE của `P1` ở `N = 300` | **`0,0208`** trên 13 điểm chính (`0,0285` trên 7 điểm chiều dài; `0,0118` trên 6 điểm thời gian P3) — thắng cả 2 đối chứng (`net=1`: `0,0224`; `TB khác`: `0,0293`) | `docs/results/breakeven_dev.json`, `docs/results/breakeven_dev.md` |
| 4 | MAE của `P2` ở `N = 300` | **`0,1348`** trên 13 điểm chính (**`0,0145`** trên 7 điểm cùng miền chiều dài; `0,2751` trên 6 điểm thời gian do lệch đơn vị landmark `tfree` giây vs mét) | `docs/results/breakeven_dev.json`, `docs/results/breakeven_dev.md` |
| 5 | Độ chính xác quyết định (`net > 1`) ở `N = 300` | **`P1 = 100,0%`** (`13/13` điểm) · **`P2 = 96,3%`** (`13/13` theo trung vị; `95,7%` trên 7 điểm chiều dài) — vượt xa 2 đối chứng (`net=1`: `76,9%`; `TB khác`: `23,1%`) | `docs/results/breakeven_dev.json`, `docs/results/breakeven_dev.md` |

### 2.2. Bảng tóm tắt so sánh các cổng trên `dev` (LOGO `V2 + mlp`)

| Cổng | Chi phí (µs) | Net gộp 21k truy vấn | Mean Net 7 đồ thị | Độ phủ TB | `net_G − net_G1` (gộp) | CI 95% (gộp) | Quyết định | Nguồn |
|---|---:|---:|---:|---:|---:|---|---|---|
| `G0` (không cổng) | 0,000 | 1,0192 | 0,9674 | 100,0% | -0,0108 | [-0,0123; -0,0092] | Loại | `docs/results/gate_dev.md` |
| `G1` (10 km) | 0,000 | 1,0300 | 0,9987 | 32,8% | 0,0000 | — | Bị thay bởi `G2` | `docs/results/gate_dev.md` |
| **`G2-pooled`** (zero-shot) | **2,953** | **1,0369** | **1,0158** | **26,2%** | **+0,0069** | **[+0,0056; +0,0084]** | **CHỌN (`G2`)** | `docs/results/decision_gate.md` |
| `G2-own` (CV dev đích) | 2,953 | 1,0382 | 1,0226 | 27,4% | +0,0082 | [+0,0067; +0,0099] | Tham khảo (cần dev đích) | `docs/results/gate_dev.md` |
| `G3` (tiết kiệm `ĝ > c`) | 2,288 | 1,0257 | 0,9858 | 72,1% | -0,0044 | [-0,0059; -0,0028] | Không đạt | `docs/results/gate_dev.md` |

- **Lý do vật lý `G2` thắng `G1` (10 km):** Cổng 10 km mở cứng cho ~30% truy vấn ở mọi đô thị bất kể quy mô đồ thị, nhưng tại 10 km, trung vị `T_base` ở các đồ thị nhỏ (`hai_phong` `0,503 ms`, `hue` `0,595 ms`, `da_nang` `0,998 ms`) thấp hơn ngưỡng hoà vốn `θ = c / (φ̂·ĥ) ≈ 1,25–1,58 ms`. Nhờ đặc trưng `log_euclidean` + `g_log_n` (`R² = 0,705–0,905`), `G2-pooled` tự động siết độ phủ xuống `4,4%` ở `da_nang` (net tăng `0,9385 → 0,9833`) và `7,2%` ở `hai_phong` (`0,9323 → 0,9866`), trong khi trên `ha_noi_big` vẫn giữ độ phủ `30,1%` nhưng chọn đúng các truy vấn thực sự tốn thời gian (`1,1110 → 1,1340`).

## 3. File đã tạo / sửa

- `ml/gate.py` — Hồi quy Ridge chuẩn hoá dự đoán `log(T_base)` (`G2`) và mức tiết kiệm `T_base − T_min` (`G3`), hàm dự đoán & quyết định thuần NumPy (`predict_logT`, `compute_theta`, `gate_g2_decide`, `gate_g2_single_fast`, `apply_gate`), đo độ trễ `timeit` và đánh giá LOGO.
- `ml/breakeven.py` — Đánh giá dự báo hoà vốn từ mẫu thử pilot `N ∈ {50, 100, 300, 1000}` (50 lần lặp/điểm) cho `P1`, `P2` và 2 đối chứng trên 13 điểm Portfolio 3 (kèm phân tích phụ 6 điểm Portfolio 5) và vẽ biểu đồ 3 khung.
- `tests/test_gate.py` — 6 kiểm thử đơn vị cho `ml/gate.py` (nhánh dưới/trên ngưỡng của `G2` và `G3`, `θ = +∞` khi `φ̂ ≤ 0` hoặc `h ≤ 0`, cấm hoàn toàn stack ONNX, và hàm `apply_gate`).
- `docs/results/gate_dev.json`, `docs/results/gate_dev.md` — Bảng kết quả chi tiết và phân tích ngưỡng `θ` quy đổi sang km cho 7 đồ thị.
- `docs/results/decision_gate.md` — Quyết định chọn cổng `G2` kèm đầy đủ hệ số (`columns, coef, intercept, mean, scale, theta_rule`) trong khối JSON cuối file cho S08.
- `docs/results/breakeven_dev.json`, `docs/results/breakeven_dev.md` — Kết quả MAE và độ chính xác quyết định theo `N` cho `P1`, `P2`, 2 đối chứng và thông số `(h, T̄, φ, ρ, net_thật)` từng điểm.
- `docs/figures/breakeven_pilot_error.png` — Biểu đồ 3 khung: MAE toàn bộ 13 điểm, MAE 7 điểm chiều dài, và độ chính xác quyết định `net > 1` theo `N`.
- `docs/sessions/S07_cong_du_bao_dev.md` — Đánh dấu hoàn thành tất cả các hạng mục.
- `docs/sessions/reports/S07_REPORT.md` — Báo cáo phiên S07.

## 4. Giao diện hàm và CLI cho S08, S10, S12

### 4.1. `ml/gate.py`
```python
from ml.gate import (
    apply_gate,          # apply_gate(X_df, km_arr, gate_cfg_dict) -> (call_model_mask_bool, gate_cost_ms)
    compute_theta,       # compute_theta(c_ms, phi_hat, h_hat) -> float (+inf khi phi_hat<=0 hoặc h_hat<=0)
    extract_gate_matrix, # extract_gate_matrix(df, columns) -> ndarray (n, d) float64
    gate_columns,        # gate_columns(variant="V2") -> list[str] (7 cột cho V2, 3 cột cho V1/V1a)
    gate_g2_decide,      # gate_g2_decide(params_or_coef, x, theta) -> bool | ndarray[bool]
    gate_g2_single_fast, # gate_g2_single_fast(x_1d, coef, mean, scale, intercept, theta) -> bool
    measure_gate_cost_us,# measure_gate_cost_us(variant="V2", n_iter=10_000, repeats=7) -> dict
    predict_logT,        # predict_logT(params_or_coef, x) -> float | ndarray (thuần NumPy)
    prepare_fast_params, # prepare_fast_params(params_dict) -> (coef, mean, scale, intercept)
)
```
- **Cho S08 (`measure_overhead_v2.py` & `ml/freeze_v2.json`):** Đọc khối JSON cuối `docs/results/decision_gate.md`; gọi `measure_gate_cost_us(variant="V2")` trong khoá `bench-start/bench-end S08` để đo lại µs phép cổng. Lưu toàn bộ `gate`, `gate_cost_us`, `columns`, `coef`, `intercept`, `mean`, `scale`, `theta_rule` vào `ml/freeze_v2.json`.
- **Cho S10 (`final_eval_v2.py`):** Truyền dict cấu hình cổng từ `freeze_v2.json` vào `mask, gate_cost_ms = apply_gate(X_eval, km_eval, freeze["gate"])`, rồi gọi `net_gated(T_eval, pred, base=..., call_model=mask, c_ms=c_ms, gate_cost_ms=gate_cost_ms)`.
- **Cho S12 (`api/main.py` & `deploy_models_v2.py`):** Lưu cấu hình cổng vào `deploy.json`; lúc khởi tạo nạp một lần `coef, mean, scale, intercept = prepare_fast_params(gate_cfg)` và `theta = gate_cfg["theta_rule"]["pooled_theta_ms"]`, mỗi truy vấn trích vector 7 cột `x_1d` và gọi `gate_g2_single_fast(x_1d, coef, mean, scale, intercept, theta)` (thuần NumPy, ~3 µs, không gọi ONNX).

### 4.2. `ml/breakeven.py`
```python
from ml.breakeven import (
    PointData,
    fit_phi_vs_log_tbar,   # fit_phi_vs_log_tbar(train_points) -> (a, b)
    predict_p1_on_pilot,   # predict_p1_on_pilot(T_pilot, km_pilot, a, b, c_ms=0.051, ...) -> float
    predict_p2_on_pilot,   # predict_p2_on_pilot(T_pilot, algos, pred_pooled_pilot, gate_mask_pilot, ...) -> float
    run_breakeven_experiment,
)
```

## 5. Tiêu chí hoàn thành

- [x] `decision_gate.md` có quyết định (`G2`) + khối JSON đầy đủ hệ số + chi phí cổng đo bằng µs (`2,953 µs`, ≤ 5 µs) (`docs/results/decision_gate.md`).
- [x] `breakeven_dev.md` có MAE và độ chính xác quyết định theo `N ∈ {50, 100, 300, 1000}` cho `P1`, `P2` và 2 đối chứng (`docs/results/breakeven_dev.md`, kèm hình `docs/figures/breakeven_pilot_error.png`).
- [x] `tests/test_gate.py`: kiểm tra hàm cổng đúng nhánh dưới/trên ngưỡng, `θ = +∞` khi `φ̂ ≤ 0`, `G2` không dùng ONNX — chạy `python -m pytest -q` đạt **`17 passed`** (`6 passed` riêng trong `tests/test_gate.py`).
- [x] `S07_REPORT.md` có đúng 5 con số yêu cầu tại Mục 2.1.

## 6. Lệch so với kế hoạch / quyết định đã tự đưa ra

- **Số lượng đồ thị chiều dài là 7 thay vì 9 (tập điểm chính `P` gồm `7 + 6 = 13` điểm):** Kế thừa từ S02 và S04b, hai đồ thị `can_tho` và `nha_trang` đã bị loại khỏi `ml.graphs.ALL` do `< 25.000` đỉnh (không có `dev_runs`). Mọi phép gộp truy vấn ở Phần A chạy trên 7 đồ thị hoạt động (`21.000` truy vấn `dev`), và Phần B chạy trên `7 + 6 = 13` điểm Portfolio 3 (kèm bảng phụ riêng cho 6 điểm Portfolio 5).
- **Phân tách rõ `G2-pooled` và `G2-own` trong quy tắc chọn cổng đóng băng:** `G2-own` đòi hỏi chạy CV trên dữ liệu thời gian thực thi `dev` của đồ thị đích nên không áp dụng được cho chuyển giao zero-shot (`Z0`); vì vậy quy tắc chấp nhận cho cổng đóng băng chung được xét trên các cổng zero-shot (`G2-pooled` và `G3`), và chính `G2-pooled` đã vượt ngưỡng đăng ký trước (`+0,0069`, CI `[+0,0056; +0,0084]`).
- **Tương thích tên cột `lm_1/euclidean_m`:** Sử dụng trực tiếp cột `s_lm1_over_euclid` của `pipeline/features_v2.py` (đã kiểm chứng sai khác tuyệt đối `0,0` so với `lm_1 / euclidean_m`), giúp toàn bộ 7 đặc trưng cổng của `G2` là tập con trực tiếp của 23 cột `V2` mà không cần tính thêm cột mới khi triển khai API ở S12. Do `lm_1` là phần tử lớn nhất sau sắp xếp giảm dần, `s_lm1_over_euclid` trùng giá trị với `lb_over_euclid` và hồi quy Ridge tự chia đều trọng số L2 một cách ổn định số học.

## 7. Vấn đề cho phiên điều phối

- **Lưu ý quan trọng cho S08, S10 và S12:** Khác với giả định mặc định giữ `G1` trong ví dụ mẫu của S08, thực nghiệm LOGO trên `dev` cho thấy **`G2` (`G2-pooled`) thắng `G1` có ý nghĩa thống kê và vượt ngưỡng `+0,005`** (`+0,0069`, CI `[+0,0056; +0,0084]`; nâng Mean Net LOGO 7 đồ thị từ `0,9987` vượt mốc hoà vốn lên `1,0158`). S08 cần chép đầy đủ cấu hình `G2` từ khối JSON cuối `docs/results/decision_gate.md` vào `ml/freeze_v2.json` và đo lại chi phí cổng ở `measure_overhead_v2.py`; S10 và S12 chỉ cần gọi hàm `ml.gate.apply_gate` / `gate_g2_single_fast` đã chuẩn bị sẵn.
- **Lưu ý cho S10 Mục 6 (Dự báo hoà vốn trên `hold2`):** Với 6 điểm chế độ thời gian (`tpeak`, `tinc`), đặc trưng `tfree` tính landmark theo giây nên mô hình gộp chiều dài của `P2` bị lệch đơn vị vật lý; S10 nên giữ cách báo cáo song song cả gộp toàn bộ điểm và tách riêng tập điểm chiều dài như `breakeven_dev.md`.

## 8. Việc người dùng cần làm (nếu có)

- Không có.

## 9. Nhật ký

| Ngày giờ | Việc |
|---|---|
| 2026-12-16 11:45 | Đọc `_COMMON.md`, `S07_cong_du_bao_dev.md`, kiểm tra điều kiện đầu vào (`decision_variant.md`, `logo_dev.json`, `alt_regimes_dev.json`, `S04a/S04b/S06_REPORT.md`). |
| 2026-12-16 11:53 | Cài đặt `ml/gate.py`, `ml/breakeven.py`, `tests/test_gate.py`. |
| 2026-12-16 11:54–11:57 | Xếp hàng và đo chi phí cổng trong khoá độc quyền `bench-start/bench-end S07` khi CPU rảnh (`G2 = 2,953 µs`, `G3 = 2,288 µs`). |
| 2026-12-16 11:58–12:00 | Chạy `ml/gate.py eval` và `ml/breakeven.py` trong khoá `heavy-start/heavy-end S07`, sinh `gate_dev.*`, `decision_gate.md`, `breakeven_dev.*`, `breakeven_pilot_error.png`. |
| 2026-12-16 12:02–12:04 | Tinh chỉnh bố cục 3 khung của `breakeven_pilot_error.png`, bổ sung helper `apply_gate`, chạy `python -m pytest -q` (`17 passed`), hoàn thiện `S07_REPORT.md` và commit. |
