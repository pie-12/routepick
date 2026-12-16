# S12 — Demo và API cập nhật

> Bước 1: đọc `docs/sessions/_COMMON.md` (bắt buộc). Bước 2: làm đúng file này.

- **Loại:** viết mã; kiểm thử bằng tay cần `uvicorn` và `npm` (việc nặng → bọc `heavy`). **Ước lượng:** 5–8 giờ.
- **Điều kiện đầu vào:** S08 DONE (`ml/freeze_v2.json`, quyết định cổng). Số liệu hiển thị cuối cùng từ S10 (nếu S10 chưa xong, hoàn tất mọi thứ khác, để phần số liệu ở trạng thái "chờ S10", đặt `PARTIAL`; khi được gọi tiếp thì cập nhật).
- **Song song:** có (không đo). Không mở cùng lúc với cửa sổ đo dài nếu bạn cần chạy `npm`/`uvicorn`: chờ khoá `heavy`.

## Vấn đề hiện tại

Demo chỉ phục vụ `da_nang` và `ha_noi` (`CITY_LABELS` cứng trong `api/main.py`), DB chỉ có hai thành phố, và các kết quả mạnh nhất (116k, 297k) không demo được. API chỉ chạy `solve` 3 thuật toán bằng exe v1 (`solve` không đổi nên vẫn dùng được).

## File bạn sở hữu

`api/main.py`, `api/schemas.py` (ngoài dòng mô tả `tau` do S00 sửa), `scripts/deploy_models.py` (tạo bản `deploy_models_v2.py`, **không** sửa bản cũ), `pipeline/build_db.py` (thêm tham số, không đổi mặc định), `pipeline/export_web_geojson.py` (thêm tuỳ chọn), `web/src/App.jsx`, `web/src/styles.css`, `web/public/*.geojson`.

## Việc cần làm

### 1. Danh sách thành phố động
- [x] Bỏ `CITY_LABELS` cứng: đọc từ `ml.graphs.GRAPHS` (nhãn `label`), chỉ liệt kê đồ thị có `nodes/edges` **và** `ml/models/<g>/deploy.json` + `model.onnx`.
- [x] `context()` và `selector()` dùng `lru_cache(maxsize=…)` đủ cho số đồ thị cần (≥ 6). Cảnh báo RAM: đồ thị lớn (297k) tốn vài trăm MB; nạp lười (lazy), không nạp tất cả lúc khởi động. `warm_cache` chỉ nạp đồ thị mặc định.

### 2. Mô hình triển khai v2
- [x] `scripts/deploy_models_v2.py`: theo `ml/freeze_v2.json` (biến thể, mô hình, cổng, chi phí). Với **mỗi đồ thị trong ít nhất** `ha_noi_big`, `vn_north`, `da_nang`, `ha_noi` và **tối thiểu hai đồ thị mới** (ưu tiên `ho_chi_minh`, `can_tho`): huấn luyện MLP trên dev của chính đồ thị, xuất `model.joblib`, `model.onnx`, `classes.json`, `features.json`, `deploy.json` (có `gate_km`, `overhead_us`, `best_fixed`, `variant`). Bọc `heavy`.
- [x] `best_fixed` ghi trong `deploy.json` = **`B_dev`** (tổng nhỏ nhất trên dev).
- [x] Nếu biến thể là `V1/V1a/V2`: API tính đặc trưng bằng `ctx.features(...)` rồi `pipeline.features_v2.add_v2_columns` với `graphfeat`; **dùng đúng cột của `freeze_v2.json`**. Viết test nhỏ: đặc trưng API cho 20 truy vấn dev trùng với đặc trưng trong `dev_feat` (sai số 1e-6).
- [x] Nếu cổng là `G2/G3`: API tính cổng bằng công thức thuần numpy từ `deploy.json` (không dùng ONNX); ghi chi phí cổng vào ghi chú trả về.

### 3. Dữ liệu bản đồ và DB
- [x] `pipeline/build_db.py`: nhận `--cities` (mặc định cũ `da_nang,ha_noi`); chạy cho các đồ thị mới được triển khai. Dùng đường dẫn từ registry.
- [x] `pipeline/export_web_geojson.py`: thêm `--min-edge-m` (bỏ cạnh ngắn hơn ngưỡng, để giảm kích thước cho đồ thị lớn) và `--max-mb` (cảnh báo). Xuất GeoJSON cho các đồ thị được triển khai vào `web/public/<g>.geojson`. Nếu file > 40 MB, tăng `--min-edge-m` cho đến khi ≤ 40 MB (đường tìm được vẫn tính trên đồ thị đầy đủ; bản đồ chỉ để hiển thị).
- [x] `web/src/App.jsx`: lấy danh sách thành phố từ `/cities` (đã có), mặc định `da_nang`; hiển thị đúng nhánh cổng, chi phí quyết định, baseline đang dùng; ghi chú "bản đồ giản lược" cho đồ thị lớn.

### 4. Tóm tắt benchmark
- [x] `/benchmark/summary`: đọc `docs/results/RESULTS_FINAL_V2.json` nếu có, nếu không thì rơi về `holdout_results.json` (v1). Trả cả hai nguồn kèm nhãn (`v1`, `v2`); không tính lại số nào trong API.
- [ ] Sau khi S10 xong: kiểm tra `meta-strip` hiển thị đúng headline bảo thủ cho từng đồ thị.

### 5. Kiểm thử
- [x] `uvicorn api.main:app --port 8000` (bọc `heavy`, chạy nền): `/health`, `/cities` (≥ 6 đồ thị), `/nearest/<g>`, `/queries/sample/<g>`, `/query` với **một truy vấn dưới cổng và một trên cổng** ở **ít nhất 3 đồ thị** (gồm một đồ thị lớn). Ghi thời gian phản hồi lần đầu và lần ấm.
- [x] `npm run build` trong `web/` thành công; mở thử bằng `?demo=1&city=<g>` (nếu có công cụ trình duyệt; còn không thì kiểm API là đủ). _(npm build đạt; chưa mở trình duyệt: subagent lỗi quota)_
- [ ] Chụp 3 ảnh minh hoạ nếu có công cụ trình duyệt: dưới cổng, trên cổng, một đồ thị mới → `docs/figures/demo_v2_*.png`.
- [x] Dừng `uvicorn`/`vite` khi xong, nhả khoá.
- [x] Commit các file bạn sở hữu (không commit `web/dist`, `*.geojson`, đã bị ignore).

## Tiêu chí hoàn thành

- [x] `/cities` trả ≥ 6 đồ thị (gồm `ha_noi_big` và `vn_north`).
- [x] `/query` hoạt động ở cả hai nhánh cổng, ở đồ thị lớn trong < 3 giây khi ấm.
- [x] Đặc trưng API khớp đặc trưng huấn luyện (test).
- [x] `S12_REPORT.md` nêu đồ thị nào được triển khai, kích thước GeoJSON, thời gian phản hồi, và phần còn chờ S10 (nếu có).
