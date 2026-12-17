# S12 — báo cáo

**Trạng thái: DONE**
**Cập nhật lần cuối:** 2026-12-17 12:03 +07:00

## 1. Tóm tắt

API và web demo đã chuyển sang phục vụ v2 theo `ml/freeze_v2.json`: danh sách thành phố động từ `ml.graphs`, đặc trưng `V2` (23 cột), cổng `G2` thuần NumPy, chi phí quyết định đo ở S08. `/cities` trả **7 đồ thị** (gồm `ha_noi_big`, `vn_north`). `/query` chạy ở cả hai nhánh cổng trên 5 đồ thị. Test khớp đặc trưng API với đặc trưng huấn luyện đạt (4 đồ thị, 20 truy vấn, sai số 1e-6).

Ngày 17/12, sau khi chốt S15, thanh thông tin đã hiển thị kết quả bảo thủ trên `hold2` cho cả 7 đồ thị. Phần bổ sung giao diện nằm ở commit sau tag `final-v2`, ngoài ZIP S15. Người dùng phụ trách ba ảnh minh hoạ ở mục 7.

## 2. Số quan trọng

| Chỉ số | Giá trị | Nguồn (file) |
|---|---|---|
| Đồ thị được triển khai | 7: `da_nang, ha_noi, ha_noi_big, vn_north, hai_phong, hue, ho_chi_minh` | `GET /cities`; `scripts/deploy_models_v2.py` |
| `can_tho`, `nha_trang` | không triển khai (S02 loại, < 25k đỉnh) | `ml/graphs.py`, `S08_REPORT.md` |
| `best_fixed` (= `B_dev`) | `ha_noi_big`, `vn_north`: astar; 5 đồ thị còn lại: bidir | `ml/models/<g>_deploy_v2/deploy.json` |
| Chi phí quyết định hiển thị | gọi model: 108,83 + 3,095 = 111,93 µs; chỉ cổng: 3,1 µs | `ml/freeze_v2.json` (`overhead_us`) |
| GeoJSON | da_nang 4,58 MB · ha_noi 9,06 · ha_noi_big 20,28 · hai_phong 4,96 · hue 4,53 · ho_chi_minh 13,72 · vn_north 29,87 (`--min-edge-m 60`, bỏ 156.607/379.230 cạnh; bản đầy đủ 50,78 MB > 40) | `web/public/*.geojson`, `*.meta.json` |
| Thời gian `/query` (lạnh, tải đồ thị lần đầu `/queries/sample`) | vn_north 2.269 ms; ha_noi_big 1.058; ho_chi_minh 617 | đo lúc khởi động server mới |
| Thời gian `/query` lần đầu (nạp ONNX) | vn_north 3.102 ms; ha_noi_big 1.368; ho_chi_minh 817 | như trên |
| Thời gian `/query` ấm, truy vấn xa, `repeat=3` | vn_north 2.217 ms (lần chạy 1) / 2.817 ms (lần chạy 2, S09 đang chạy việc nặng); ha_noi_big 870 / 1.105; ho_chi_minh 593 / 794; da_nang 222; hue 273 | smoke test hai lần |
| Test khớp đặc trưng | 4 passed (`da_nang, ha_noi, hue, ha_noi_big`; 20 truy vấn, atol 1e-6) | `tests/test_api_features_v2.py` |
| Toàn bộ test | 21 passed | `python -m pytest -q` |

Nhánh cổng đã kiểm (truy vấn gần nhất và xa nhất trong 300 mẫu dev, seed 3): ở cả 5 đồ thị truy vấn ngắn (0,14–0,46 km, T̂ ≤ 0,06 ms) đóng cổng, truy vấn dài (28–95 km, T̂ 3–42 ms > θ = 1,578 ms) mở cổng và gọi model.

## 3. File đã tạo / sửa

- `scripts/deploy_models_v2.py` — mới; huấn luyện MLP từng đồ thị trên dev, xuất joblib/ONNX/classes/features/deploy.json (độ khớp ONNX–sklearn 1,0000 cả 7 đồ thị).
- `api/main.py`, `api/schemas.py` — thành phố động, nạp lười (`lru_cache` 8), V2 + cổng G2/G3/G1, `/benchmark/summary` hai nguồn.
- `pipeline/build_db.py` — thêm `--cities` (mặc định không đổi); đồ thị ngoài cặp mặc định đọc qua registry.
- `pipeline/export_web_geojson.py` — thêm `--min-edge-m`, `--max-mb` (thoát mã 2 nếu vượt), meta có `min_edge_m`, `size_mb`.
- `web/src/App.jsx` — meta-strip hiển thị cổng, baseline, biến thể; panel quyết định theo G2 (T̂, θ, chi phí); ghi chú "bản đồ giản lược".
- `tests/test_api_features_v2.py` — mới.
- `web/public/*.geojson`, `ml/models/<g>_deploy_v2/`, `data/routepick.db` — sinh ra, bị git bỏ qua.

## 4. Tiêu chí hoàn thành

- [x] `/cities` trả ≥ 6 đồ thị (7, có `ha_noi_big`, `vn_north`).
- [x] `/query` hoạt động ở cả hai nhánh cổng; đồ thị lớn < 3 s khi ấm: `ha_noi_big` 0,9–1,1 s, `vn_north` 2,2 s (lần đo 2,8 s khi máy bận với S09; sát ngưỡng).
- [x] Đặc trưng API khớp đặc trưng huấn luyện (test).
- [x] Đã kiểm tra kết quả v2 từ S10 trên thanh thông tin. `npm run build` thành công, Vite cảnh báo kích thước gói JavaScript vượt 500 kB.

## 5. Lệch so với kế hoạch / quyết định đã tự đưa ra

- **Thư mục mô hình là `ml/models/<g>_deploy_v2/`, không phải `ml/models/<g>/`.** Ghi đè `ml/models/da_nang/{features.json,model.joblib}` bằng bản V2 làm hỏng `tests/test_onnx_parity.py` (đọc `da_nang_features_3k.csv` bằng `features.json`) và các script v1 (`evaluate.py`, `selective.py`, `export_onnx.py`). Không sửa/xoá gì ở thư mục v1.
- **Chỉ có 7 đồ thị** (không phải 9): `can_tho` và `nha_trang` bị loại ở S02, nên "hai đồ thị mới" là `ho_chi_minh` và `hai_phong`, cộng `hue` (ba đồ thị mới).
- **Cổng G2 dùng tham số gộp toàn cục của freeze** (cùng hệ số và θ = 1,5779 ms cho mọi đồ thị), chép vào từng `deploy.json`; `gate_km = 10` ghi kèm chỉ để tham khảo.
- **`/query` không còn dùng `tau`** (đã vô hiệu từ v1). `ModelChoice.threshold` nay là θ (ms) với G2; thêm các trường `gate_type, t_base_hat_ms, theta_ms, baseline, gate_cost_us, model_cost_us, variant`.
- **`/benchmark/summary`** giữ `cities` cho web cũ. Giao diện đọc `v2.data.section2_within_graph.hold2` theo trường `graph`. Các chỉ số tốc độ tăng ròng, mức giảm thời gian, p95 và oracle cùng lấy từ `headline`. Nhãn hiển thị mốc `headline_baseline_which`. Khi thiếu v2, giao diện dùng v1 có nhãn riêng cho bốn vùng cũ và dấu gạch cho vùng thiếu dữ liệu.
- `build_db.py` chạy lại đã tạo lại các bảng `graph/query/run/feature` cho 7 đồ thị (schema vốn DROP); bảng `prediction` giữ nguyên (67 dòng). Với đồ thị mới DB nạp tập dev (3.000 truy vấn) và API lấy truy vấn mẫu từ `dev_q` theo registry (da_nang/ha_noi: file 3k dev).
- `npm run build` lần đầu lỗi `esbuild … remove … Temp: Access is denied` (lỗi môi trường tạm thời); chạy lại với `TEMP` trỏ về thư mục cục bộ thành công. Chunk JS 1,3 MB (cảnh báo kích thước, không ảnh hưởng).

## 6. Vấn đề cho phiên điều phối

- **Thời gian phản hồi bị chi phối bởi exe `solve`** (nạp lại đồ thị mỗi lần gọi), không phải mô hình: `vn_north` ~2,2–2,8 s. Muốn nhanh hơn cần exe giữ đồ thị trong bộ nhớ (ngoài phạm vi S12, exe v1 không được đổi).
- `vn_north.geojson` giản lược (bỏ cạnh < 60 m, 41% số cạnh); đã có ghi chú trên web.
- Phiên đo S09 đang giữ khoá `heavy`; lượt chạy `uvicorn` của S12 diễn ra trong lúc đó dưới khoá `heavy` của S12 (nhiều session cùng giữ được), đã nhả khoá.
- Chi phí quyết định hiển thị 111,9 µs/lần gọi model (không còn 51 µs) theo quy tắc D8 ở S08.

## 7. Việc người dùng cần làm (nếu có)

- Chụp 3 ảnh `docs/figures/demo_v2_*.png` nếu muốn: chạy `uvicorn api.main:app --port 8000` và `npm run dev` trong `web/`, mở `?demo=1&city=da_nang&q=2438` (dưới cổng), `?demo=1&city=da_nang&q=2585` (trên cổng), `?demo=1&city=hue&q=1597` (đồ thị mới). Subagent trình duyệt không chạy được do hết quota (lỗi 429), chưa thử lại bằng mô hình khác vì chờ người dùng quyết định.

## 8. Kiểm tra bổ sung sau S15

- Gọi trực tiếp ứng dụng ASGI cho `/cities` và `/benchmark/summary`, cả hai trả HTTP 200. Dùng dữ liệu phản hồi để kết xuất React tĩnh và kiểm tra cả 7 vùng. Giá trị hiển thị khớp số thấp hơn giữa hai mốc. Riêng Hà Nội mở rộng dùng `B_hold` (1,040×), trong khi `B_dev` cho 1,117×.
- Đã kiểm tra trường hợp chỉ có số liệu v1 và trường hợp vùng mới thiếu kết quả. Chưa thử trên trình duyệt hay chụp ảnh trong lượt bổ sung này.

## 9. Nhật ký

| Ngày giờ | Việc |
|---|---|
| 12:30 | Đọc `_COMMON.md`, S12, S08_REPORT, freeze_v2; kiểm tra điều kiện (7 đồ thị) |
| 12:31 | Viết và chạy `deploy_models_v2.py` (heavy, 12 s) |
| 12:33 | Viết lại `api/main.py`, schemas; test khớp đặc trưng (4 passed) |
| 12:34 | Xuất GeoJSON, `build_db`, `npm run build` (lần 2 thành công) |
| 12:36 | Smoke test API 5 đồ thị × 2 nhánh; đo lạnh/ấm |
| 12:38 | Dừng uvicorn/vite, nhả khoá heavy; `pytest` 21 passed |
| 17/12/2026 12:01–12:03 | Đọc cấu trúc kết quả, cập nhật thanh thông tin, dựng web và đối chiếu dữ liệu API với kết quả hiển thị. |
