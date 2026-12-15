# S06 — báo cáo

**Trạng thái: DONE**
**Cập nhật lần cuối:** 2026-12-16 00:20 +07:00

## 1. Tóm tắt (3–6 dòng)

Session S06 đã kiểm chứng tương đương thời gian thực thi giữa `routepick_bench.exe` (v1) và `routepick_bench_v2.exe` (v2) đạt ngưỡng `≤ 5%` (`+0,17%` đến `+0,89%` theo trung vị ghép cặp truy vấn; `+0,63%` đến `+1,91%` theo tổng thời gian), sau đó đo hoàn chỉnh 6 tổ hợp (`da_nang`, `ha_noi`, `ha_noi_big` × `tpeak`, `tinc`) bằng `v2` qua `run_bench_batch.ps1 -Name S06` (tất cả 6/6 đạt `valid: true`, đủ `165.000` dòng/file), trích xuất 6 bảng đặc trưng ngữ cảnh `tfree`, và chạy phân tích đầy đủ `scripts/alt_regimes_analysis.py`.

**Nhận định thẳng:** (1) **`alt_fresh` vẫn áp đảo tuyệt đối** ở cả 6 tổ hợp (nhanh hơn A* **5,28×–8,06×** và nhanh hơn Bidirectional **1,72×–2,81×**), khiến **bộ chọn ML không đạt `net > 1` ở bất kỳ tổ hợp nào (0/6)** trong cả portfolio 5 (`0,916–0,973` có cổng 10 km; `0,810–0,920` không cổng) lẫn portfolio 3 (`0,977–0,990` có cổng 10 km). (2) **Landmark lỗi thời (`alt_stale`) bị suy yếu rõ rệt theo loại biến động:** dưới ùn tắc toàn cục (`tpeak`), độ chặt `lb/d` tụt từ `0,76–0,81` xuống `0,50–0,54` khiến `alt_stale` dù vẫn nhanh hơn A* (`1,49×–1,93×`) nhưng **chậm hơn Bidirectional 1,59×–1,89×** (và việc tính lại landmark `1,45–7,09 s` hoà vốn rất nhanh chỉ sau **1.649–3.721 truy vấn**); ngược lại dưới sự cố cục bộ (`tinc`), `lb/d` hầu như giữ nguyên (`0,79–0,85`), `alt_stale` vẫn nhanh hơn A* `3,93×–6,14×` và nhanh hơn Bidirectional `1,47×–2,59×` (tính lại cần **12.055–57.770 truy vấn** mới hoà vốn).

## 2. Số quan trọng

### Bảng tóm tắt 6 tổ hợp (nguồn: `docs/results/alt_regimes_dev.json`, `docs/results/alt_regimes_dev.md`)

| Đồ thị | Chế độ | `ALT_stale/A*` (tổng) | `ALT_fresh/A*` (tổng) | `lb/d` stale → fresh | Headroom P3 | Headroom P5 | Net P5 cổng 10 km (CI 95%) | Net P5 không cổng | Tiết kiệm `fresh` / 1k q vs tính lại |
|---|---|---:|---:|---:|---:|---:|---|---:|---|
| `da_nang` | `tpeak` | 1,84× | 5,28× | 0,522 → 0,780 | 3,79% | 8,18% | 0,9726 [0,969; 0,977] | 0,9062 | +0,877 s vs 1,445 s (1.649 q) |
| `da_nang` | `tinc` | 3,93× | 6,08× | 0,792 → 0,850 | 3,38% | 7,53% | 0,9280 [0,914; 0,940] | 0,8181 | +0,140 s vs 1,684 s (12.055 q) |
| `ha_noi` | `tpeak` | 1,93× | 8,06× | 0,539 → 0,810 | 1,59% | 1,29% | 0,9480 [0,946; 0,950] | 0,8435 | +0,884 s vs 2,430 s (2.748 q) |
| `ha_noi` | `tinc` | 6,14× | 7,31× | 0,850 → 0,861 | 1,87% | 13,21% | 0,9162 [0,890; 0,941] | 0,8096 | +0,052 s vs 2,992 s (57.770 q) |
| `ha_noi_big` | `tpeak` | 1,49× | 6,20× | 0,498 → 0,759 | 2,03% | 4,59% | 0,9734 [0,969; 0,976] | 0,9200 | +1,905 s vs 7,087 s (3.721 q) |
| `ha_noi_big` | `tinc` | 4,47× | 6,18× | 0,811 → 0,834 | 1,61% | 6,91% | 0,9587 [0,949; 0,968] | 0,9002 | +0,208 s vs 6,988 s (33.644 q) |

| Chỉ số bổ sung | Giá trị | Nguồn (file) |
|---|---|---|
| Tương đương `v2` vs `v1` (trung vị ghép cặp 66 lặp) | `dijkstra` +0,89% · `astar` +0,17% · `bidir` +0,78% (**ĐẠT ≤ 5%**) | `docs/results/exe_equivalence.md` |
| Tương đương `v2` vs `v1` (tổng thời gian 200 q) | `dijkstra` +1,14% · `astar` +0,63% · `bidir` +1,91% | `docs/results/exe_equivalence.md` |
| Baseline tốt nhất (P3 / P5) ở cả 6 tổ hợp | P3: `bidir` (6/6) · P5: `alt_fresh` (6/6) | `docs/results/alt_regimes_dev.json` |
| Số tổ hợp có `net > 1` (P5, cổng 10 km / không cổng) | **0/6** (cả 2 cấu hình, cận trên CI 95% đều `< 1`) | `docs/results/alt_regimes_dev.md` |
| Thời gian `alt_stale` vs `bidir` trong `tpeak` | `da_nang`: 4,039 vs 2,428 s · `ha_noi`: 3,489 vs 2,191 s · `ha_noi_big`: 7,517 vs 3,975 s | `docs/results/alt_regimes_dev.md` |

## 3. File đã tạo / sửa

- `docs/results/exe_equivalence.md` — báo cáo đối chiếu thời gian thực thi `v1` vs `v2` (2 đợt, 6 lượt/binary xen kẽ) và kết luận đạt `≤ 5%`.
- `scripts/alt_regimes_analysis.py` — script phân tích 6 tổ hợp ALT (tổng/trung vị thời gian, tỉ số ALT/A*, % thắng, headroom P3/P5, độ chặt `lb/d`, 5-fold OOF MLP 64–32 có/không cổng 10 km, bootstrap CI 2.000 lần seed 7, bài toán hoà vốn tính lại landmark, và xuất biểu đồ).
- `docs/results/alt_regimes_dev.json` — toàn bộ số liệu cấu trúc kèm cấu hình (`seed=42`, `boot_n=2000`, `boot_seed=7`, `commit`).
- `docs/results/alt_regimes_dev.md` — bảng 6 tổ hợp và 4 câu trả lời trực tiếp bằng số ở đầu tài liệu.
- `docs/figures/alt_regimes.png` — biểu đồ 2 khung (cột tổng thời gian 5 thuật toán; đường headroom P3 vs P5).
- `data/benchmarks/_jobs/S06*.json`, `data/benchmarks/<g>_<mode>_dev_runs.csv` (6 file × 165.000 dòng), `data/processed/<g>_<mode>_dev_features.csv` (6 file × 3.000 dòng × 58 cột) — dữ liệu sinh ra (không nằm trong git).
- `docs/sessions/S06_do_alt_dev.md` — đánh dấu hoàn thành các hạng mục.
- `docs/sessions/reports/S06_REPORT.md` — báo cáo hoàn thành session S06.

## 4. Tiêu chí hoàn thành

- [x] `exe_equivalence.md` có độ lệch v1/v2 và kết luận (≤5%) — độ lệch ghép cặp `+0,17%` đến `+0,89%`, độ lệch tổng `+0,63%` đến `+1,91%`.
- [x] 6 file `_dev_runs.csv` đủ dòng, manifest `valid: true` — kiểm chứng tất cả 6 file có đúng `165.001` dòng (`165.000` bản ghi dữ liệu + tiêu đề) và cửa sổ hợp lệ `valid: true` trong `data/benchmarks/_manifest.jsonl` (`da_nang_tpeak` đạt ở lần 2, `da_nang_tinc` đạt ở lần 3, 4 tổ hợp còn lại đạt ngay lần 1).
- [x] `alt_regimes_dev.md` có bảng 6 tổ hợp + bốn câu trả lời — bốn câu hỏi trọng tâm đặt nguyên văn ngay đầu tài liệu kèm đầy đủ 4 bảng chi tiết và hình minh hoạ.
- [x] `S06_REPORT.md` có: bảng tóm tắt 6 tổ hợp (tốc độ ALT so với A*, headroom 3 và 5, net) và nhận định thẳng — trình bày tại Mục 1 và Mục 2 của báo cáo này.

## 5. Lệch so với kế hoạch / quyết định đã tự đưa ra

- **Kiểm tra tương đương `v1`/`v2` chạy 2 đợt (tổng 6 lượt/exe):** Đợt 1 (`v1, v2, v1, v2, v1, v2`) chạy ngay khi phiên S03 vừa nhả khoá nên máy đang hạ nhiệt (làm `v1` chịu phần nhiệt đầu cao hơn); do đó đã chạy thêm đợt 2 đối xứng ABBA (`v2, v1, v1, v2, v2, v1`) và tổng hợp cả 6 lượt (66 lần lặp/truy vấn) để triệt tiêu trôi nhiệt tuyến tính.
- **Tách 6 job đo chính thành 6 cửa sổ `run_bench_batch.ps1 -Name S06` riêng biệt** (có nghỉ 25 s giữa cửa sổ, tự đo lại tối đa 2 lần nếu canary lệch > 10%): áp dụng đúng khuyến nghị tránh hạ xung nhiệt i7-9850H từ `S01_REPORT.md`, giúp đạt `valid: true` ở cả 6/6 tổ hợp.

## 6. Vấn đề cho phiên điều phối

- **Gợi ý chiến lược bài báo / báo cáo (S13):** Kết quả S06 củng cố lập luận trung thực và có chiều sâu:
  - Khi hệ thống cho phép tiền xử lý chỉ mục đồ thị (ALT `fresh`), ALT nhanh gấp 5–8× A* và bộ chọn ML theo truy vấn không có đất diễn (`net < 1` ở 6/6 tổ hợp, vì chi phí quyết định 51 µs đã chiếm 2,5–6,0% thời gian trung bình 0,26–0,60 ms của `alt_fresh`, trong khi `φ` thấp/âm).
  - Tuy nhiên, dưới ùn tắc toàn cục (`tpeak`), ALT lỗi thời (`alt_stale`) bị tụt hiệu năng nghiêm trọng xuống **chậm hơn cả Bidirectional Dijkstra không cần chỉ mục** (`1,59×–1,89×`), và giải pháp thực tế là tính lại landmark (chỉ tốn `1,45–7,09 s`, hoà vốn sau `1,6k–3,7k` truy vấn) thay vì gắn bộ chọn ML.
  - Ngược lại dưới sự cố cục bộ (`tinc`, 2–12% cạnh), ALT lỗi thời vẫn rất mạnh (`3,9×–6,1×` A*) và không cần tính lại landmark thường xuyên (hoà vốn tới `12k–58k` truy vấn).
- Binary `routepick_bench_v2.exe` đã vượt qua kiểm tra tương đương `≤ 5%`, sẵn sàng cho S09 nếu cần.

## 7. Việc người dùng cần làm (nếu có)

- Không có.

## 8. Nếu được gọi tiếp (chỉ khi PARTIAL)

- Không áp dụng (`DONE`).

## 9. Nhật ký

| Ngày giờ | Việc |
|---|---|
| 2026-12-15 22:27 | Đọc `S06_do_alt_dev.md`, `_COMMON.md`, `S01_REPORT.md`, `S05_REPORT.md`, `run_bench_batch.ps1`, `bench_canary.py`, `landmark_recompute_time.json`. |
| 2026-12-15 22:28 | Viết sẵn `scripts/alt_regimes_analysis.py` và sinh 6 file job `data/benchmarks/_jobs/S06_*.json` trong lúc xếp hàng chờ khoá `bench` của S03. |
| 2026-12-15 22:36–22:41 | Chạy 2 đợt kiểm tra tương đương `v1` vs `v2` (tổng 6 lượt/binary xen kẽ) và ghi `docs/results/exe_equivalence.md` (ĐẠT `≤ 5%`). |
| 2026-12-15 22:42–00:16 | Chạy 6 tổ hợp đo chính `da_nang/ha_noi/ha_noi_big × tpeak/tinc` qua `run_bench_batch.ps1 -Name S06` bằng `v2`; cả 6/6 đạt `valid: true`, đủ `165.000` dòng/file. |
| 2026-12-16 00:16–00:18 | Trích xuất 6 bảng đặc trưng `*_dev_features.csv` và chạy `scripts/alt_regimes_analysis.py` (trong khoá `heavy`), sinh `alt_regimes_dev.json/.md` và `docs/figures/alt_regimes.png`. |
| 2026-12-16 00:20 | Cập nhật `S06_do_alt_dev.md`, viết `S06_REPORT.md`, và commit các đường dẫn sở hữu. |
