# S04a — Mã ML v2: đặc trưng không phụ thuộc quy mô, huấn luyện gộp, LOGO (chạy thử trên 4 đồ thị cũ)

> Bước 1: đọc `docs/sessions/_COMMON.md` (bắt buộc). Bước 2: làm đúng file này.

- **Loại:** viết mã + chạy thử nặng CPU (bọc `heavy`), **không đo giờ**. **Ước lượng:** 6–10 giờ.
- **Điều kiện đầu vào:** 4 đồ thị cũ có `dev_feat` và `hold1_feat` (đã có). **Không cần** đồ thị mới: S04b chạy đầy đủ sau.
- **Phụ thuộc:** S04b, S07, S10 dùng mã của bạn. Song song được với S00, S01, S02, S05.

## File bạn sở hữu (tạo mới)

`pipeline/graph_features.py`, `pipeline/features_v2.py`, `ml/pooled.py`, `ml/ablation_v2.py`, `tests/test_features_v2.py`, `tests/test_pooled.py`, `docs/results/logo_dev_smoke.*`.
**Không sửa** `pipeline/features.py`, `ml/policy.py`, `ml/train.py`, `ml/ablation.py`.

## Thiết kế đã chốt

### 1. `pipeline/graph_features.py`
Hàm `compute_graph_features(slug) -> dict` và CLI `python pipeline/graph_features.py --graphs all|<slug,...>` ghi `path(slug,"graphfeat")`. Không chạy tìm kiếm nào. Dùng `CityContext` (v1) và các file `nodes/edges/landmarks` của registry:
- `g_log_n` = `log(số đỉnh)`; `g_mean_edge_len` = trung bình `length_m` của cạnh; `g_oneway_share` = tỉ lệ cạnh có hướng `(u,v)` **không** có cạnh ngược `(v,u)`; `g_deg3plus_share` = tỉ lệ đỉnh có bậc ra ≥ 3; `g_diam_m` = haversine giữa hai góc đối của hộp bao các đỉnh; `g_lbtight` = trung vị của `lb_over_euclid` trên 500 cặp ngẫu nhiên (seed 7, cặp khác đỉnh và cách nhau ≥ 100 m) tính bằng đặc trưng landmark v1. Nếu thiếu landmark thì `g_lbtight = null`.
- Mỗi lần chạy ghi thêm `computed_at` và `n_pairs`.

### 2. `pipeline/features_v2.py`
Hàm thuần `add_v2_columns(df, gf)` nhận DataFrame đặc trưng v1 (có `euclidean_m`, `lm_1..lm_16`, `lb_max`, `lb_mean`, `hops_estimate`, …) và dict `gf` từ bước 1, **trả về bản sao** có thêm cột. Không đọc đồ thị. API phục vụ sau này dùng đúng hàm này để tính cho truy vấn trực tiếp.
- Cột mới (không phụ thuộc quy mô): `s_euclid_over_diam = euclidean_m / g_diam_m`; `s_log_hops = log1p(hops_estimate)`; `s_lm1_over_euclid … s_lm4_over_euclid = lm_k / euclidean_m`; `s_lbmean_over_euclid = lb_mean / euclidean_m`.
- Cột `g_*` hằng số theo đồ thị: `g_log_n, g_lbtight, g_oneway_share, g_mean_edge_len` (thêm `g_diam_m, g_deg3plus_share` vào bảng nhưng **không** dùng làm đặc trưng mô hình).
- `variant_columns(name)` trả danh sách cột cho `V0, V1, V1a, V2`:
  - `V0` = đúng 38 cột v1 (dùng hàm `features_of` của `scripts/holdout_eval.py`, copy logic, không import để tránh phụ thuộc).
  - `V1` = `degree_src, degree_dst, deg_min, deg_max, deg_ratio, nb_deg_src, nb_deg_dst, hops_estimate, lb_over_euclid, euclid_over_lb, lb_hops` + các cột `s_*` ở trên.
  - `V1a` = `V1` + `log_euclidean`.
  - `V2` = `V1a` + `g_log_n, g_lbtight, g_oneway_share, g_mean_edge_len`.
- Xử lý NaN/inf: thay bằng 0 như v1 (`fillna(0)`, `replace(±inf, 0)`), nhưng **đếm và báo** số ô bị thay.

### 3. `ml/pooled.py`
Thư viện + CLI. Dùng `ml.graphs.path`.
- `load(slug, split, variant)` → `(X, y, T, meta)`; `T` là ma trận `t_dijkstra,t_astar,t_bidir`; `meta` có `euclidean_m`, `query_id`, `bucket`. `split` ∈ `dev, hold1, hold2, hold2u`.
- `net_gated(T, pred, base, km, gate_km=10.0, c_ms=0.051)` → các số theo **đúng công thức** `scripts/holdout_eval.py`: `net = Σbase / Σ(gated + cost)`; truy vấn `km ≥ gate` dùng thuật toán dự đoán và cộng `c_ms`; còn lại dùng `base`. Trả thêm `median_delta_pct`, `p95_delta_pct`, W/T/L, `oracle`, `coverage`, CI bootstrap ghép cặp 2.000 lần (seed 7). Có bản không cổng (`gate_km=0`).
- `make_model(family, cost_sensitive)` với họ `logreg, mlp, histgb, rf`. Cấu hình: `mlp` = Pipeline(StandardScaler, MLPClassifier(64,32), max_iter=1500, early_stopping=True, random_state=42) — **đúng cấu hình v1**; `rf` n_estimators=200, min_samples_leaf=3, class_weight balanced; `histgb` như `ml/train.py`; `logreg` như `ml/train.py`. `cost_sensitive`: `sample_weight = clip((t_second − t_best)/t_best, 0.02, 2.0)` chuẩn hoá để trung bình = 1 theo từng đồ thị (cả `MLPClassifier` ở sklearn 1.9.1 đều hỗ trợ `sample_weight`; với Pipeline truyền `model__sample_weight`).
- `logo(graphs, variants, families, cost_sensitive, split="dev")`: với mỗi đồ thị đích: huấn luyện trên **dev của 8 đồ thị còn lại gộp** (mỗi đồ thị đóng góp **đúng 3.000 hàng**; nếu có đồ thị ít hơn thì lấy mẫu có hoàn lại cho đủ 3.000), dự đoán toàn bộ `split` của đồ thị đích. Baseline `B_dev` = thuật toán có tổng thời gian nhỏ nhất trên dev của đích. Đối chiếu: **mô hình trong cùng đồ thị** (5-fold OOF, cùng biến thể và họ).
- Chế độ chuyển giao (trên dev, vì hold2 chưa có):
  - `Z0`: hồi quy gộp `HistGradientBoostingRegressor` cho `log1p(t_a)` từng thuật toán (huấn luyện trên 8 đồ thị khác); `baseline_hat = argmin_a Σ expm1(dự đoán)` trên các truy vấn đích; dùng mô hình phân loại gộp.
  - `F100`: lấy 100 truy vấn ngẫu nhiên (seed 5) của dev đích **chỉ để chọn baseline** (tổng thời gian nhỏ nhất); mô hình vẫn là gộp; chấm trên các truy vấn dev **còn lại**.
  - `F+`: thêm N ∈ {100, 300, 1000, 2000} truy vấn dev đích (seed 5) vào tập huấn luyện gộp; chấm trên phần còn lại.
- CLI: `python ml/pooled.py logo --graphs <list|all> --variants V0,V1,V1a,V2 --families logreg,mlp,histgb,rf [--cost-sensitive] --out docs/results/<tên>.json`; ghi cả `.md`.
- Mọi cấu hình ghi vào file kết quả (seed, tham số, commit hash).

### 4. `ml/ablation_v2.py`
Giống `ml/ablation.py` (HistGB, 5-fold, speedup theo `policy_metrics`) nhưng nhóm đặc trưng **đầy đủ**: `geometry` (6), `graph` (10), `landmark` = **16 cột `lm_k` + `lb_max, lb_mean, lb_std, lb_over_euclid, euclid_over_lb, lb_hops`** (22). Mục đích: sửa lỗi bản cũ chỉ dùng 6/22 cột landmark. In thêm `all` = 38 cột. Chạy cho mọi đồ thị có `dev_feat`.

## Việc cần làm

- [x] Viết `pipeline/graph_features.py`; chạy cho **4 đồ thị cũ** (các đồ thị mới sẽ chạy ở S04b khi có landmark). Kiểm tra giá trị hợp lý (ví dụ `g_oneway_share` ∈ (0,1), `g_lbtight` ∈ (0,1]).
- [x] Viết `pipeline/features_v2.py`; kiểm tra trên 4 đồ thị: không NaN/inf sau xử lý, số cột đúng, `V1` **không** chứa cột nào tính bằng mét tuyệt đối (`euclidean_m, dx_m, dy_m, abs_dx, abs_dy, log_euclidean, edge_len_*, lm_*, lb_max, lb_mean, lb_std`).
- [x] Viết `ml/pooled.py` đủ các hàm trên.
- [x] **Kiểm tra tính nhất quán với v1:** với `da_nang`, `ha_noi`, `ha_noi_big`, `vn_north`, dùng `V0` + MLP + `net_gated` trên **hold1** với mô hình huấn luyện trên dev của chính đồ thị đó: phải tái hiện **0,991 / 1,005 / 1,089 / 1,066 (±0,002)** (cùng baseline `B_dev`). Nếu lệch >0,002 → lỗi trong `net_gated` hoặc `load`; sửa trước khi làm tiếp. Ghi bảng đối chiếu vào báo cáo. (Chỉ để kiểm tra mã; **không** dùng hold1 để chọn gì.)
- [x] Chạy **smoke LOGO** trên 4 đồ thị cũ, `variants V0,V1,V1a,V2`, họ `logreg,mlp,histgb`, **không** cost-sensitive và một lần có; ghi `docs/results/logo_dev_smoke.json/.md`. (Với 4 đồ thị, mỗi lần huấn luyện gộp 3 đồ thị; đây chỉ để thử mã, không rút kết luận.)
- [x] Chạy `ml/ablation_v2.py` cho 4 đồ thị cũ → `docs/results/ablation_v2_smoke.json`.
- [x] Test: `tests/test_features_v2.py` (cột đúng, `V1` không có cột tuyệt đối, hàm thuần không sửa đầu vào, `add_v2_columns` bất biến hoán vị landmark), `tests/test_pooled.py` (`net_gated` trên dữ liệu nhỏ tự tạo: không cổng, cổng, W/T/L đúng; tái hiện v1 nếu dữ liệu có, nếu không thì skip).
- [x] Mọi việc nặng (huấn luyện, LOGO) bọc `heavy-start/heavy-end` tên `S04a`.
- [x] Commit các file bạn sở hữu.

## Tiêu chí hoàn thành

- [x] Tái hiện v1 trên hold1 trong ±0,002 cho cả 4 đồ thị.
- [x] `python -m pytest -q tests/test_features_v2.py tests/test_pooled.py` xanh.
- [x] Có `docs/results/logo_dev_smoke.md` và `ablation_v2_smoke.json`.
- [x] `S04a_REPORT.md` mô tả giao diện hàm/CLI để S04b, S07, S10 gọi (chữ ký hàm, ví dụ lệnh).
