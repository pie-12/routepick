# S02 — báo cáo

**Trạng thái: DONE**
**Cập nhật lần cuối:** 2026-12-15 21:41 +07:00

## 1. Tóm tắt (3–6 dòng)

Đã thêm tuỳ chọn `--mode {stratified,uniform}` vào `pipeline/generate_queries.py` và xác nhận chế độ mặc định giữ nguyên hành vi (SHA256 trùng khớp `da_nang_queries_3k.csv`). Đã dựng, sinh landmark ($k=16$), sinh `dev_queries` (3.000 truy vấn) và `verify` (`mismatches=0`) cho cả 5 đồ thị mới từ `vietnam-latest.osm.pbf`. Trong đó, 3 đồ thị đạt ngưỡng 25k–220k đỉnh (`hai_phong`, `hue` sau 1 lần mở rộng bbox, `ho_chi_minh`); 2 đồ thị không đạt 25k đỉnh sau 1 lần mở rộng bbox (`can_tho` 17.204 đỉnh, `nha_trang` 18.505 đỉnh) đã được loại khỏi `ml.graphs.NEW`. Đạt toàn bộ tiêu chí hoàn thành (tối thiểu 3 đồ thị mới).

## 2. Số quan trọng

| Chỉ số | Giá trị | Nguồn (file) |
|---|---|---|
| SHA256 `da_nang_queries_3k.csv` vs mặc định | `81ECDB1C...7426321F2` (khớp 100%) | `pipeline/generate_queries.py` |
| `hai_phong` đỉnh / cạnh / verify | 30.513 / 70.777 / `mismatches=0` | `data/processed/hai_phong_graph.json` |
| `hue` đỉnh / cạnh / verify (bbox mở rộng +0,05°) | 26.075 / 65.495 / `mismatches=0` | `data/processed/hue_graph.json` |
| `ho_chi_minh` đỉnh / cạnh / verify | 82.451 / 189.995 / `mismatches=0` | `data/processed/ho_chi_minh_graph.json` |
| `can_tho` (bị loại khỏi `NEW`, +0,05°) | 17.204 / 42.870 / `mismatches=0` | `data/processed/can_tho_graph.json` |
| `nha_trang` (bị loại khỏi `NEW`, +0,05°) | 18.505 / 44.103 / `mismatches=0` | `data/processed/nha_trang_graph.json` |

## 3. File đã tạo / sửa

- `pipeline/generate_queries.py` — thêm `--mode {stratified,uniform}` (mặc định `stratified` giữ nguyên từng byte).
- `ml/graphs.py` — cập nhật `bbox` cho `hue`, `can_tho`, `nha_trang`; đánh dấu `"excluded": True` cho `can_tho`, `nha_trang` để loại khỏi `NEW` và `ALL`.
- `docs/results/new_graphs_summary.md` — bảng tổng hợp 5 đồ thị mới và đối chiếu 4 đồ thị cũ.
- `docs/sessions/S02_do_thi_moi.md` — đánh dấu hoàn thành các mục kiểm tra.
- `docs/sessions/reports/S02_REPORT.md` — báo cáo session S02.
- `data/processed/{hai_phong,hue,ho_chi_minh,can_tho,nha_trang}_{nodes,edges,graph,landmarks,dev_queries}.*` — dữ liệu đồ thị, landmark và truy vấn dev (không commit git).

## 4. Tiêu chí hoàn thành

- [x] Đồ thị mới trong `ml.graphs.NEW` (`hai_phong`, `hue`, `ho_chi_minh`) có đủ `nodes, edges, graph_json, landmarks, dev_q` (`python -m ml.graphs` báo `5/17` cho cả 3; `can_tho` và `nha_trang` cũng đã dựng đủ nhưng loại khỏi `NEW` theo quy tắc).
- [x] Mỗi đồ thị đạt chuẩn: 25k–220k đỉnh (`hai_phong` 30.513, `hue` 26.075, `ho_chi_minh` 82.451), `verify` 0 sai lệch (`mismatches=0` trên 1.000 truy vấn).
- [x] Chế độ mặc định của `generate_queries.py` giữ nguyên (SHA256 khớp tuyệt đối).
- [x] `docs/results/new_graphs_summary.md` và `S02_REPORT.md` đã hoàn thiện.

Kết quả `python -m ml.graphs`:
```text
da_nang      11/17  nodes edges graph_json landmarks graphfeat dev_q dev_runs dev_feat hold1_q hold1_runs hold1_feat
ha_noi       11/17  nodes edges graph_json landmarks graphfeat dev_q dev_runs dev_feat hold1_q hold1_runs hold1_feat
ha_noi_big   11/17  nodes edges graph_json landmarks graphfeat dev_q dev_runs dev_feat hold1_q hold1_runs hold1_feat
vn_north     11/17  nodes edges graph_json landmarks graphfeat dev_q dev_runs dev_feat hold1_q hold1_runs hold1_feat
hai_phong     5/17  nodes edges graph_json landmarks dev_q
hue           5/17  nodes edges graph_json landmarks dev_q
ho_chi_minh   5/17  nodes edges graph_json landmarks dev_q
```

## 5. Lệch so với kế hoạch / quyết định đã tự đưa ra

- Đã loại `can_tho` (17.204 đỉnh) và `nha_trang` (18.505 đỉnh) khỏi `ml.graphs.NEW` bằng cờ `"excluded": True` (và cập nhật `NEW = [g for g, v in GRAPHS.items() if not v["legacy"] and not v.get("excluded")]`, `ALL = OLD + NEW`) vì cả hai đều không đạt ngưỡng 25.000 đỉnh sau 1 lần mở rộng bbox +0,05°. Giữ lại entry trong `GRAPHS` để `path()` vẫn tra cứu được nếu cần kiểm tra lại dữ liệu thô.

## 6. Vấn đề cho phiên điều phối

- Danh sách `ml.graphs.NEW` hiện gồm 3 đồ thị (`hai_phong`, `hue`, `ho_chi_minh`), giảm từ 5 xuống 3 (đạt ngưỡng tối thiểu 3 đồ thị mới theo S02). Các session sau (`S03`, `S04a/b`, `S05`, `S06`, `S09`) đọc từ `ml.graphs.NEW` / `ALL` sẽ tự động dùng 3 đồ thị mới này.

## 7. Việc người dùng cần làm (nếu có)

- Không có.

## 8. Nhật ký

| Ngày giờ | Việc |
|---|---|
| 2026-12-15 21:00 | Thêm `--mode {stratified,uniform}` vào `pipeline/generate_queries.py`; kiểm tra hash SHA256 khớp `da_nang_queries_3k.csv`. |
| 2026-12-15 21:01 | Dựng `hai_phong` (30.513 đỉnh, đạt) và `hue` (21.871 đỉnh, cần mở rộng). |
| 2026-12-15 21:07–21:16 | Dựng lại `hue` với bbox mở rộng (26.075 đỉnh, đạt); dựng `can_tho` (12.713 → 17.204 đỉnh, loại) và `nha_trang` (14.343 → 18.505 đỉnh, loại). |
| 2026-12-15 21:31 | Dựng `ho_chi_minh` (82.451 đỉnh, đạt). Sinh `dev_queries` cho tất cả 5 đồ thị. |
| 2026-12-15 21:39 | Sinh `landmarks` ($k=16$) và `verify --limit 1000` (`mismatches=0`) cho cả 5 đồ thị. |
| 2026-12-15 21:41 | Cập nhật `ml/graphs.py`, viết `docs/results/new_graphs_summary.md` và `S02_REPORT.md`. |
