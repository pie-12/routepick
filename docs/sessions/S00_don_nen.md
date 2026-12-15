# S00 — Dọn nền, kiểm thử, vệ sinh repo

> Bước 1: đọc `docs/sessions/_COMMON.md` (bắt buộc). Bước 2: làm đúng file này.

- **Loại:** không đo. Chạy song song với mọi session. **Ước lượng:** 2–4 giờ.
- **Điều kiện đầu vào:** không có.
- **Phụ thuộc:** không session nào chờ S00 (ngoại trừ S15).

## File bạn sở hữu

`.gitignore`, `requirements.txt`, `tests/**` (tạo mới), `benchmark/README.md`, `api/schemas.py` (chỉ mô tả `tau`), `docs/_drafts/**` (tạo mới), dòng đầu của `docs/HO_SO_DU_AN_ROUTEPICK.md`.
Không sửa `api/main.py` (S12 sẽ làm).

## Việc cần làm

### 1. Mốc an toàn
- [x] `git status --short`; ghi lại hiện trạng vào báo cáo.
- [x] Tạo tag `pre-v2` ở HEAD nếu chưa có: `git tag pre-v2`.

### 2. `.gitignore`
- [x] Xem `git diff .gitignore`. Giữ các thay đổi hợp lý (không bỏ mục đã chặn dữ liệu lớn), commit.

### 3. File thừa ở thư mục gốc
Các file này thuộc dự án khác (app tài chính "Budgetly", Notion, Google Sheet) hoặc là ảnh chụp tạm, không liên quan RoutePick.
- [x] Tạo thư mục **ngoài repo** `D:\Work\Uni\_ngoai_do_an\`.
- [x] **Di chuyển (không xoá)** vào đó: mọi `*.png` ở thư mục gốc repo, `claude-reply.txt`, `claude-snapshot.yml`, `transactions-390.md`.
- [x] Trước khi di chuyển, mở xem khoảng 6 ảnh đại diện để xác nhận không phải ảnh RoutePick (bản đồ Đà Nẵng, demo…). Ảnh nào thực sự của RoutePick thì **để nguyên** và ghi vào báo cáo.
- [x] **Không đụng** các thư mục `tools/`, `AWAD_group_posts/`, `New folder/`, `output/`, `.dsh-handoff/`, `.playwright-mcp/`, `docs/figures/`.
- [x] Liệt kê đầy đủ file đã chuyển vào báo cáo.

### 4. File nháp trong `docs/`
Các file này đang được git theo dõi.
- [x] Tạo `docs/_drafts/`; dùng `git mv` chuyển vào: `docs/_rw_*.md`, `docs/_rewrite_*.md`, `docs/_rewrite_*.txt`, `docs/_req_*.md`.
- [x] **Giữ nguyên** `docs/_vku_*.md`, `docs/_vku_cover.json` (đang dùng để dựng bản VKU).

### 5. Đánh dấu tài liệu lỗi thời
- [x] Thêm vào **đầu** `docs/HO_SO_DU_AN_ROUTEPICK.md` dòng: `> **LỖI THỜI (từ 23/11/2026).** Số liệu hiện hành nằm ở docs/results/RESULTS_FINAL.md (v1) và docs/results/RESULTS_FINAL_V2.md (v2, khi có). File này chỉ còn giá trị tham khảo cấu trúc.`

### 6. `requirements.txt`
- [x] `python -m pip install pytest` (đang thiếu).
- [x] Lấy phiên bản đang dùng bằng `pip show <gói>` cho: pandas, numpy, scikit-learn, scipy, joblib, fastapi, uvicorn, pydantic, matplotlib, onnxruntime, skl2onnx, pyrosm, networkx, pypdf, python-docx, pytest, pyarrow.
- [x] Viết lại file: **bỏ** `osmnx`, `shap`, `seaborn`, `jupyterlab`, `python-dotenv`, `tqdm` nếu không được import ở bất kỳ file `.py` nào (`Select-String` để kiểm tra); **thêm** `pyrosm`, `scipy`, `onnxruntime`, `skl2onnx`, `pypdf`, `python-docx`. Dùng ràng buộc `>=` theo phiên bản đang chạy. Giữ dòng chú thích Python 3.11+.

### 7. `benchmark/README.md`
- [x] Viết lại theo CLI thật (đọc `benchmark/src/main.cpp`): các chế độ `bench`, `verify`, `landmarks`, `solve`, `nearest`, tham số, ví dụ.
- [x] Schema thật: `queries.csv` = `query_id,source,target,euclidean_m,bucket`; `runs.csv` = `query_id,algorithm,run,runtime_ms,nodes_expanded,path_length_m`; `nodes.csv` = `id,osm_id,lat,lon`; `edges.csv` = `u,v,length_m[,physical_m]`; `landmarks.csv` = `node,l0_out..l15_out,l0_in..l15_in`.
- [x] Cách build: `scripts\build_bench.ps1` và lý do build ra thư mục ASCII tạm. Nêu rõ: exe v1 `routepick_bench.exe` đã đóng băng.

### 8. `api/schemas.py`
- [x] Sửa mô tả `QueryRequest.tau`: "Không còn tác dụng: cổng 10 km thay thế selective prediction. Giữ lại để tương thích." (không đổi kiểu hay mặc định).

### 9. Test tự động
Tạo `tests/conftest.py` (thêm thư mục gốc repo và `pipeline/` vào `sys.path`) và các test sau. Test phải **bỏ qua có lý do** nếu thiếu dữ liệu, và chạy < 60 giây tổng cộng.
- [x] `tests/test_features.py`: nạp `da_nang` bằng `CityContext`; chạy `features(...)` trên 100 truy vấn đầu của `da_nang_queries_3k.csv`; kiểm tra: có đúng 38 cột đặc trưng khi lọc theo quy tắc `features_of` trong `scripts/holdout_eval.py`; không có cột `t_*`, `nodes_*`, `path_length_m`, `label`; không NaN/inf trong các cột landmark; **bất biến hoán vị**: các cột `lm_1..lm_16` giảm dần theo từng dòng.
- [x] `tests/test_lowerbound.py`: với 50 truy vấn của `da_nang`, tính khoảng cách thật bằng `scipy.sparse.csgraph.dijkstra` (dựng CSR từ `da_nang_edges.csv`), kiểm tra `lb_max ≤ d + 1e-6` và `lb_max ≥ 0`.
- [x] `tests/test_frozen_constants.py`: `scripts.holdout_eval.GATE_KM == 10.0`, `OVERHEAD_MS == 0.051`; `ml/models/da_nang/deploy.json` (nếu có) có `gate_km == 10`.
- [x] `tests/test_onnx_parity.py`: nếu có `ml/models/da_nang/{model.joblib,model.onnx,classes.json,features.json}`, ONNX và scikit-learn cho cùng nhãn trên 200 dòng đầu của `da_nang_features_3k.csv`.
- [x] `python -m pytest -q` xanh.

### 10. Commit
- [x] Commit theo đường dẫn: `.gitignore`, `requirements.txt`, `tests/`, `benchmark/README.md`, `api/schemas.py`, `docs/_drafts/`, `docs/HO_SO_DU_AN_ROUTEPICK.md` và các file `git mv`.

## Tiêu chí hoàn thành

- [x] Tag `pre-v2` tồn tại.
- [x] Thư mục gốc repo không còn ảnh/file thừa (hoặc có lý do trong báo cáo).
- [x] `python -m pytest -q` xanh (tối đa 2 test bị skip, có lý do).
- [x] `requirements.txt` khớp với import thật.
- [x] Báo cáo `docs/sessions/reports/S00_REPORT.md`.
