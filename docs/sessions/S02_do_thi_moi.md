# S02 — Dựng 5 đồ thị mới, truy vấn dev, landmark

> Bước 1: đọc `docs/sessions/_COMMON.md` (bắt buộc). Bước 2: làm đúng file này.

- **Loại:** nặng CPU, **không đo giờ** (dùng khoá `heavy`). **Ước lượng:** 4–8 giờ.
- **Điều kiện đầu vào:** `data/raw/vietnam-latest.osm.pbf`; exe v1; `ml/graphs.py` (đã có).
- **Phụ thuộc:** S03 cần kết quả của bạn. Song song được với S00, S01, S04a, S05.

## File bạn sở hữu

`pipeline/generate_queries.py` (chỉ **thêm** chế độ `uniform`), `data/processed/<đồ thị mới>_*` (nodes, edges, graph.json, landmarks, dev_queries), `ml/graphs.py` (**chỉ trường `bbox` của 5 đồ thị mới** nếu phải chỉnh), `docs/results/new_graphs_summary.md`.

## Việc cần làm

### 1. Thêm `--mode` cho `pipeline/generate_queries.py`
- [x] Thêm `--mode {stratified,uniform}`, mặc định `stratified`. Chế độ mặc định **phải giữ nguyên hành vi** (cùng seed → cùng kết quả, từng byte).
- [x] `uniform`: lấy cặp nguồn–đích ngẫu nhiên đều trên toàn bộ đỉnh, loại cặp trùng đỉnh, cặp gần hơn `--min-m` và cặp trùng (không phân biệt thứ tự); vẫn tính cột `bucket` theo ngưỡng `--near-m/--far-m` để báo cáo; **không** áp hạn ngạch 30/40/30.
- [x] **Kiểm tra bất biến hành vi cũ:** `python pipeline/generate_queries.py --city da_nang --n 3000 --seed 42 --out data/processed/_tmp_check_dn.csv` rồi so với `data/processed/da_nang_queries_3k.csv` bằng `Get-FileHash`. Phải **trùng khớp**. Nếu không trùng, tìm nguyên nhân (có thể file gốc dùng tham số khác như `--pool-mult`); đừng sửa hành vi mặc định, ghi vào báo cáo. Xoá file tạm sau khi kiểm tra.

### 2. Dựng từng đồ thị mới
Với mỗi slug trong `ml.graphs.NEW` (`hai_phong`, `hue`, `can_tho`, `nha_trang`, `ho_chi_minh`), bbox lấy từ registry. Có thể dựng **hai đồ thị song song** nếu bộ nhớ cho phép. Bọc mỗi lệnh nặng trong `heavy-start/heavy-end` (tên `S02`).

- [x] `python pipeline/build_graph.py --pbf data/raw/vietnam-latest.osm.pbf --city <slug> --bbox <lon_min,lat_min,lon_max,lat_max> --out-dir data/processed`
- [x] Đọc `data/processed/<slug>_graph.json`. **Quy tắc chấp nhận** (áp dụng tối đa **một lần** chỉnh bbox mỗi đồ thị):
  - số đỉnh < 25.000 → mở bbox thêm 0,05° mỗi phía rồi dựng lại;
  - số đỉnh > 220.000 → thu bbox 0,04° mỗi phía rồi dựng lại;
  - tỉ lệ giữ lại sau SCC (đỉnh cuối / đỉnh thô, in ra ở bước `[2/4]`) < 85% → ghi chú, vẫn dùng nếu số đỉnh nằm trong khoảng cho phép.
  Nếu chỉnh bbox, cập nhật `bbox` trong `ml/graphs.py` và ghi vào báo cáo.
- [x] `routepick_bench.exe landmarks --graph data/processed --city <slug> --k 16 --out data/processed/<slug>_landmarks.csv` (dùng exe v1).
- [x] `python pipeline/generate_queries.py --city <slug> --n 3000 --seed 42 --out data/processed/<slug>_dev_queries.csv`. Ghi cơ cấu gần/trung bình/xa thực tế. **Nếu tầng "xa" < 15%** (bbox quá nhỏ): mở bbox thêm 0,05° (tính vào lần chỉnh duy nhất), dựng lại; nếu vẫn thấp thì chấp nhận và ghi rõ (như Bắc Bộ 49% ở chiều ngược lại).
- [x] `routepick_bench.exe verify --graph data/processed --city <slug> --queries data/processed/<slug>_dev_queries.csv --limit 1000`: phải báo **`mismatches=0`**. Nếu khác 0 → BLOCKED (lỗi đúng đắn hoặc đồ thị hỏng).

### 3. Tổng hợp
- [x] `docs/results/new_graphs_summary.md`: bảng cho 5 đồ thị mới: bbox cuối cùng, đỉnh, cạnh có hướng, bậc ra trung bình, tỉ lệ giữ lại sau SCC, cơ cấu truy vấn gần/trung bình/xa, độ dài truy vấn trung bình, kết quả `verify`, thời gian dựng. Kèm 4 đồ thị cũ làm đối chiếu (đọc từ `*_graph.json`).
- [x] Chạy `python -m ml.graphs` và dán kết quả vào báo cáo.
- [x] Commit: `pipeline/generate_queries.py`, `ml/graphs.py`, `docs/results/new_graphs_summary.md`. (Dữ liệu trong `data/` không nằm trong git.)

## Tiêu chí hoàn thành

- [x] 5 đồ thị mới có đủ `nodes, edges, graph_json, landmarks, dev_q` (kiểm tra bằng `python -m ml.graphs`).
- [x] Mỗi đồ thị: 25k–220k đỉnh (hoặc có lý do rõ ràng), `verify` 0 sai lệch.
- [x] Chế độ mặc định của `generate_queries.py` giữ nguyên (kiểm tra băm khớp).
- [x] `docs/results/new_graphs_summary.md` và `S02_REPORT.md`.

## Ghi chú

- Dựng đồ thị lớn (TP.HCM) có thể tốn >10 phút và vài GB RAM; chạy nền, theo dõi log.
- Không tạo `hold2*` (sinh sau freeze v2 ở S09). Không tính `graphfeat` (S04a/S04b làm).
- Nếu một đồ thị mới không thể đạt tiêu chí sau một lần chỉnh, **loại đồ thị đó khỏi `NEW`** trong registry, ghi lý do, và báo cáo để điều phối biết (tối thiểu cần 3 đồ thị mới).
