# S04a — báo cáo

**Trạng thái: DONE**
**Cập nhật lần cuối:** 2026-12-15 22:22 +07:00

## 1. Tóm tắt (3–6 dòng)

Đã hoàn thiện toàn bộ mã nền ML v2 gồm bốn mô-đun (`pipeline/graph_features.py`, `pipeline/features_v2.py`, `ml/pooled.py`, `ml/ablation_v2.py`) và hai bộ kiểm thử đơn vị (`tests/test_features_v2.py`, `tests/test_pooled.py`) mà không chạm tới bất kỳ tệp đóng băng nào của v1.
Kiểm tra tính nhất quán với v1 trên tập `hold1` của bốn đồ thị cũ (`V0` + MLP + `net_gated` 10 km, 51 µs) tái hiện chính xác tuyệt đối đến chữ số thập phân thứ 5 (`diff = 0,00000`, nằm sâu trong ngưỡng `±0,002`).
Đã chạy thử nghiệm (smoke) LOGO (cả bản thường, bản `cost-sensitive`, và chế độ chuyển giao `Z0 / F100 / F+`) cùng `ablation_v2` (đủ 38 cột, khắc phục lỗi thiếu 16 cột `lm_k` ở v1) trên bốn đồ thị cũ trong khoá `heavy-start/heavy-end S04a`. Tất cả tiêu chí hoàn thành đều đạt.

## 2. Số quan trọng

### 2.1. Đối chiếu tái hiện v1 trên `hold1` (`V0` + MLP, cổng 10 km, `c = 0,051 ms`)

| Đồ thị | `B_dev` | Net v1 đóng băng | Net tái hiện (`ml/pooled.py`) | Độ lệch `|Δ|` | CI 95% tái hiện | Trạng thái (`±0,002`) | Nguồn |
|---|---|---:|---:|---:|---|---|---|
| `da_nang` | `bidir` | 0,99147 | 0,99147 | 0,00000 | [0,984; 0,999] | ĐẠT | `docs/results/holdout_results.json`, `ml/pooled.py verify-v1` |
| `ha_noi` | `bidir` | 1,00494 | 1,00494 | 0,00000 | [0,996; 1,014] | ĐẠT | `docs/results/holdout_results.json`, `ml/pooled.py verify-v1` |
| `ha_noi_big` | `astar` | 1,08878 | 1,08878 | 0,00000 | [1,063; 1,115] | ĐẠT | `docs/results/holdout_results.json`, `ml/pooled.py verify-v1` |
| `vn_north` | `astar` | 1,06609 | 1,06609 | 0,00000 | [1,046; 1,087] | ĐẠT | `docs/results/holdout_results.json`, `ml/pooled.py verify-v1` |

### 2.2. Đặc trưng cấp đồ thị trên 4 đồ thị cũ (`seed = 7`, 500 cặp cách nhau ≥ 100 m)

| Đồ thị | Số đỉnh | Số cạnh | `g_log_n` | `g_mean_edge_len` (m) | `g_oneway_share` | `g_deg3plus_share` | `g_diam_m` (km) | `g_lbtight` | Nguồn |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `da_nang` | 24.576 | 64.210 | 10,110 | 102,86 | 0,0665 | 0,6910 | 49,41 | 1,1930 | `data/processed/da_nang_graphfeat.json` |
| `ha_noi` | 50.909 | 124.787 | 10,838 | 95,19 | 0,0855 | 0,6220 | 38,79 | 1,2235 | `data/processed/ha_noi_graphfeat.json` |
| `ha_noi_big` | 116.073 | 288.443 | 11,662 | 100,54 | 0,0506 | 0,6618 | 61,94 | 1,1824 | `data/processed/ha_noi_big_graphfeat.json` |
| `vn_north` | 297.114 | 733.879 | 12,602 | 115,09 | 0,0335 | 0,6699 | 122,89 | 1,1609 | `data/processed/vn_north_graphfeat.json` |

### 2.3. Tóm tắt số liệu chạy thử (smoke, 4 đồ thị cũ — chỉ kiểm chứng mã)

| Chỉ số | Giá trị | Nguồn (file) |
|---|---|---|
| Số ô NaN/inf bị thay bằng `0` trên `dev` (4 đồ thị) | `0` ô | `docs/results/logo_dev_smoke.json` |
| Số ô NaN/inf bị thay bằng `0` trên `hold1` (4 đồ thị) | `1` ô (`ha_noi:hold1`, cột `euclid_over_lb`) | `pipeline/features_v2.py --graphs old` |
| Smoke LOGO (4 đồ thị, `mlp`, không CS): Mean Net gộp `V0 / V1 / V1a / V2` | `0,943 / 0,971 / 0,982 / 0,990` | `docs/results/logo_dev_smoke.json` |
| Smoke LOGO (4 đồ thị, `mlp`, có CS): Mean Net gộp `V0 / V1 / V1a / V2` | `0,956 / 0,982 / 0,988 / 1,001` | `docs/results/logo_dev_smoke.json` |
| Smoke chuyển giao (`V1a + mlp`, 4 đồ thị): Mean Net `Z0 / F100 / F+(1000) / Trong-đồ-thị` | `0,945 / 0,981 / 0,988 / 1,033` | `docs/results/logo_dev_smoke.json` |
| Ablation v2 (`HistGB`, 5-fold, `all = 38` cột): Net 10 km `da_nang / ha_noi / ha_noi_big / vn_north` | `0,988 / 1,013 / 1,107 / 1,058` | `docs/results/ablation_v2_smoke.json` |

## 3. File đã tạo / sửa

- `pipeline/graph_features.py` — Tính đặc trưng cấp đồ thị không cần tìm kiếm (`compute_graph_features(slug)` và CLI `--graphs`).
- `pipeline/features_v2.py` — Hàm thuần `add_v2_columns(df, gf)` thêm cột không phụ thuộc quy mô `s_*` và cột ngữ cảnh `g_*`, đếm số ô NaN/inf bị thay thế, và `variant_columns(name)` cho `V0` (38), `V1` (18), `V1a` (19), `V2` (23).
- `ml/pooled.py` — Thư viện & CLI đánh giá gộp đa đồ thị (`load`, `net_gated`, `make_model`, `fit_model`, `logo`, `transfer_logo`, `verify_v1_hold1`).
- `ml/ablation_v2.py` — Thí nghiệm cắt bỏ nhóm đặc trưng đầy đủ 38 cột (`geometry` 6 + `graph` 10 + `landmark` 22).
- `tests/test_features_v2.py` — Kiểm thử số lượng cột, tính không chứa mét tuyệt đối của `V1`, tính thuần không đổi đầu vào, đếm NaN/inf, và bất biến hoán vị landmark.
- `tests/test_pooled.py` — Kiểm thử `net_gated` (không cổng, có cổng, mặt nạ cổng tuỳ biến `call_model`, `fallback`, W/T/L), trọng số nhạy chi phí, các họ mô hình và tái hiện v1 trên `hold1`.
- `docs/results/logo_dev_smoke.json`, `docs/results/logo_dev_smoke.md` — Kết quả chạy thử LOGO & chuyển giao trên 4 đồ thị cũ.
- `docs/results/ablation_v2_smoke.json`, `docs/results/ablation_v2_smoke.md` — Kết quả chạy thử ablation 38 cột trên 4 đồ thị cũ.
- `data/processed/{da_nang,ha_noi,ha_noi_big,vn_north}_graphfeat.json` — Tệp đặc trưng cấp đồ thị của 4 đồ thị cũ (nằm trong `data/`, git-ignored).
- `docs/sessions/S04a_ml_code.md` — Đánh dấu hoàn thành các đầu việc.

## 4. Giao diện hàm và CLI cho S04b, S07, S10, S12

### 4.1. `pipeline/graph_features.py`
- **Hàm Python:**
  ```python
  from pipeline.graph_features import compute_graph_features
  gf: dict = compute_graph_features(slug)
  # Khoá trả về: slug, n_nodes, n_edges, g_log_n, g_mean_edge_len,
  # g_oneway_share, g_deg3plus_share, g_diam_m, g_lbtight (float | None),
  # n_pairs, computed_at
  ```
- **CLI (cho S04b):**
  ```powershell
  python pipeline/graph_features.py --graphs all
  ```

### 4.2. `pipeline/features_v2.py`
- **Hàm Python (cho S04b, S12 API):**
  ```python
  from pipeline.features_v2 import add_v2_columns, variant_columns

  df_v2 = add_v2_columns(df_v1, gf)
  # df_v2.attrs["n_replaced"] -> tổng số ô NaN/±inf đã thay bằng 0.0
  # df_v2.attrs["replaced_by_col"] -> dict {tên_cột: số_ô}

  cols = variant_columns(name)  # name in {"V0", "V1", "V1a", "V2"}
  # Số cột: V0=38, V1=18, V1a=19, V2=23
  ```

### 4.3. `ml/pooled.py`
- **Hàm Python (cho S04b, S07, S10):**
  ```python
  from ml.pooled import (
      ALGOS,               # ("dijkstra", "astar", "bidir")
      best_fixed_algo,     # best_fixed_algo(T) -> str ("B_dev" / "B_hold")
      boot_ci,             # boot_ci(num, den, n_boot=2000, seed=7) -> (lo, hi)
      fit_model,           # fit_model(model, X, y, sample_weight=None)
      graph_sample_weight, # graph_sample_weight(T) -> ndarray (mean = 1.0)
      load,                # load(slug, split, variant="V0") -> (X_df, y_arr, T_mat, meta_df)
      logo,                # logo(graphs, variants, families, cost_sensitive=False, split="dev", ..., return_preds=False) -> dict
      make_model,          # make_model(family, cost_sensitive=False, seed=42)
      net_gated,           # net_gated(T, pred, base, km=None, gate_km=10.0, c_ms=0.051, *, fallback=None, call_model=None, gate_cost_ms=0.0) -> dict
      transfer_logo,       # transfer_logo(graphs, variant, family="mlp", cost_sensitive=False, split="dev", fplus_ns=(100,300,1000,2000)) -> dict
      verify_v1_hold1,     # verify_v1_hold1(tol=0.002) -> dict
      within_graph_predict,# within_graph_predict(X_dev, y_dev, T_dev, family, cost_sensitive=False, split="dev", X_eval=None) -> ndarray
  )
  ```
  - `T` trả về từ `load` là `np.ndarray` kích thước `(n, 3)` ứng với `(t_dijkstra, t_astar, t_bidir)`. `net_gated` chấp nhận `T` dạng `ndarray (n, 3)`, `DataFrame`, hoặc `dict`; `base` và `fallback` nhận tên thuật toán (`"bidir"`), chỉ số (`0..2`), hoặc vector thời gian 1 chiều.
  - Mở rộng sẵn cho **S07**: `net_gated(..., call_model=mask_bool, gate_cost_ms=...)` nhận trực tiếp mặt nạ boolean của cổng học được `G2`/`G3` và cộng chi phí tính cổng; `logo(..., return_preds=True)` trả sẵn `pred_pooled` và `pred_within` từng truy vấn.
  - Mở rộng sẵn cho **S10**: `logo(..., split="hold2")` và `transfer_logo(..., split="hold2", fplus_ns=[300, 1000, 3000])` tự động lấy mẫu pilot / `F+` từ `dev` của đồ thị đích và chấm trên toàn bộ tập `hold2` / `hold2u`.
  - Các khoá trong kết quả `net_gated`: `n`, `net_speedup` (đồng danh `net`), `ci` (`[lo, hi]`), `time_reduction_pct`, `median_delta_pct`, `p95_delta_pct`, `W_T_L` (`[W, T, L]`), `oracle`, `headroom`, `oracle_gap_captured_pct`, `coverage`, `coverage_pct`, `mean_base_ms`, `mean_net_ms`.
- **CLI (cho S04b, S10):**
  ```powershell
  # 1. Lưới chính LOGO 9 đồ thị (ghi cả .json và .md):
  python ml/pooled.py logo --graphs all --variants V0,V1,V1a,V2 --families logreg,mlp,histgb,rf --out docs/results/logo_dev.json

  # 2. Lưới cost-sensitive:
  python ml/pooled.py logo --graphs all --variants V0,V1,V1a,V2 --families mlp,histgb --cost-sensitive --out docs/results/logo_dev_cs.json

  # 3. Chế độ chuyển giao Z0 / F100 / F+:
  python ml/pooled.py transfer --graphs all --variant V1a --family mlp --fplus-n 100,300,1000,2000 --out docs/results/logo_dev_transfer.json

  # 4. Kiểm tra tái hiện v1 trên hold1:
  python ml/pooled.py verify-v1
  ```

### 4.4. `ml/ablation_v2.py`
- **CLI (cho S04b):**
  ```powershell
  python ml/ablation_v2.py --graphs all --out docs/results/ablation_v2.json
  ```
  Tự động xuất cả `ablation_v2.json` và `ablation_v2.md`.

## 5. Tiêu chí hoàn thành

- [x] Tái hiện v1 trên `hold1` trong `±0,002` cho cả 4 đồ thị (`0,9915 / 1,0049 / 1,0888 / 1,0661`, độ lệch `0,00000` cho cả 4 đồ thị).
- [x] `python -m pytest -q tests/test_features_v2.py tests/test_pooled.py` xanh (`7 passed`).
- [x] Có `docs/results/logo_dev_smoke.md` (cùng `.json`) và `docs/results/ablation_v2_smoke.json` (cùng `.md`).
- [x] `S04a_REPORT.md` mô tả đầy đủ giao diện hàm và CLI để `S04b`, `S07`, `S10`, `S12` gọi.

## 6. Lệch so với kế hoạch / quyết định đã tự đưa ra

- **Đánh giá `net` trong chế độ chuyển giao (`Z0`, `F100`, `F+`):** Khi thuật toán dự phòng ước lượng `baseline_hat` (dùng dưới cổng 10 km) khác với `B_dev` thật của đồ thị đích, `net_gated` thực thi `fallback = baseline_hat` cho các truy vấn dưới cổng (phản ánh đúng hành vi triển khai khi chưa biết `B_dev`), trong khi tử số đối chiếu vẫn giữ cố định là `Σ T[B_dev]` thật. Thiết kế này đảm bảo ước lượng sai baseline luôn bị phạt đúng thực tế (ví dụ trên `ha_noi_big` trong smoke test, `Z0` đoán nhầm `bidir` đạt `net = 1,005`, còn `F100` nhận diện đúng `astar` phục hồi `net = 1,091`).
- **Sắp xếp lại `lm_*` trong `add_v2_columns`:** Dù `CityContext.features` đã sắp xếp giảm dần `lm_1..lm_16`, `add_v2_columns` vẫn sắp xếp giảm dần các hàng hữu hạn `lm_*` trước khi tính `s_lm1_over_euclid .. s_lm4_over_euclid`. Kết quả trùng khớp từng bit trên dữ liệu thực, đồng thời đảm bảo `add_v2_columns` bất biến hoàn toàn ngay cả khi đầu vào bị hoán vị thứ tự cột `lm_*`.
- **Mở rộng chữ ký `net_gated`:** Bổ sung tham số tuỳ chọn `call_model` và `gate_cost_ms` (mặc định không đổi hành vi v1) để `S07` tái sử dụng trực tiếp mà không phải sửa `ml/pooled.py`.

## 7. Vấn đề cho phiên điều phối

- **Giá trị thực nghiệm của `g_lbtight` > 1:** Gợi ý kiểm tra nhanh trong đề bài ghi ví dụ `g_lbtight ∈ (0, 1]`, nhưng theo công thức định nghĩa chính thức (`median(lb_over_euclid)` với `lb_over_euclid = lb_max / euclidean_m` từ đặc trưng landmark v1), giá trị trên 4 đồ thị thực tế nằm trong khoảng `1,161 – 1,223`. Lý do toán học: `lb_max` là cận dưới có hướng của **độ dài đường đi ngắn nhất trên mạng đường** `d_G(s, t)` chứ không phải cận dưới của khoảng cách đường chim bay `euclidean_m`; do hệ số vòng vèo mạng đường (`detour_ratio` thường `1,15 – 1,35`), cận dưới chặt của `d_G(s, t)` lớn hơn `euclidean_m` là hoàn toàn hợp lý và đúng định nghĩa.

## 8. Việc người dùng cần làm (nếu có)

- Không có.

## 9. Nhật ký

| Ngày giờ | Việc |
|---|---|
| 2026-12-15 21:00 | Đọc `_COMMON.md`, `S04a_ml_code.md` và khảo sát giao diện `S04b`, `S07`, `S10`, `S12`. |
| 2026-12-15 21:10 | Viết `pipeline/graph_features.py`, `pipeline/features_v2.py`, `ml/pooled.py`, `ml/ablation_v2.py`, `tests/test_features_v2.py`, `tests/test_pooled.py` trong lúc chờ cửa sổ khoá đo của `S01`. |
| 2026-12-15 21:16 | Xếp hàng `lock.ps1 heavy-start S04a` chờ `.bench_lock` (`S01_drift_r2`). |
| 2026-12-15 21:38 | Giữ khoá `heavy S04a`; tính `graphfeat` 4 đồ thị cũ, xác nhận tái hiện v1 `hold1` (`diff = 0,00000`), chạy `pytest` (`7 passed`), sinh `logo_dev_smoke.*` và `ablation_v2_smoke.*`, nhả khoá `heavy-end S04a`. |
| 2026-12-15 22:22 | Hoàn tất `S04a_REPORT.md`, đánh dấu `S04a_ml_code.md` và commit các tệp sở hữu. |
