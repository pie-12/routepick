# S06 — ĐO dev cho ALT lỗi thời và phân tích

> Bước 1: đọc `docs/sessions/_COMMON.md` (bắt buộc). Bước 2: làm đúng file này.

- **Loại:** **đo độc quyền** + phân tích. **Ước lượng:** 1–3 giờ đo + 3–4 giờ phân tích.
- **Điều kiện đầu vào (thiếu thì BLOCKED):**
  - S01 DONE (`run_bench_batch.ps1`, canary, baseline canary).
  - S05 DONE (`routepick_bench_v2.exe`, landmark `stale`/`fresh`, `verify` 0 sai lệch, `S05_REPORT.md` ghi cú pháp).
- **Song song:** có thể mở ngay khi S01 và S05 DONE, kể cả khi S03 đang đo (khoá tự xếp hàng).

## File bạn sở hữu

`data/benchmarks/_jobs/S06*.json`, `data/benchmarks/<g>_<mode>_dev_runs.csv`, `data/processed/<g>_<mode>_dev_features.csv`, `scripts/alt_regimes_analysis.py`, `docs/results/alt_regimes_dev.*`, `docs/figures/alt_regimes.png`, `docs/results/exe_equivalence.md`.

## Việc cần làm

### 1. Kiểm tra exe v1 ≈ exe v2 về thời gian (làm TRƯỚC; cửa sổ đo ngắn)
- [x] Chạy canary `bench_canary.py` với **cả hai exe** (qua `run_bench_batch.ps1`, ví dụ job 200 truy vấn canary với `-Exe` từng loại), mỗi exe 3 lần xen kẽ. Tính độ lệch trung vị từng thuật toán giữa v1 và v2.
- [x] `docs/results/exe_equivalence.md`: bảng độ lệch. **Quy tắc:** nếu bất kỳ thuật toán nào lệch >5% → dừng, BLOCKED (S09 không được dùng v2 cho đo chính; điều phối sẽ quyết).

### 2. Đo
- [x] Job cho 3 đồ thị `da_nang, ha_noi, ha_noi_big` × 2 chế độ `tpeak, tinc` = 6 job, dùng **exe v2** (`-Exe benchmark\build\routepick_bench_v2.exe`):
  - `city` = slug chế độ (`<g>_tpeak` / `<g>_tinc`), `queries` = **`path(g,"dev_q")`** (3.000 truy vấn dev của đồ thị chiều dài, **cùng cặp** nguồn–đích), `out` = `data/benchmarks/<g>_<mode>_dev_runs.csv`, `repeat` = 11;
  - `algos` = `dijkstra,astar,bidir,alt_stale,alt_fresh`;
  - `extra` = `["--h-scale","<giá trị từ S05>","--landmarks-stale","data/processed/<g>_tfree_landmarks.csv","--landmarks-fresh","data/processed/<g>_<mode>_landmarks.csv"]`.
- [x] Chạy nền qua `run_bench_batch.ps1 -Name S06`; mọi job phải `valid: true`; không hợp lệ → đo lại (tối đa 2 lần).
- [x] Mỗi file phải có `3000 × 5 × 11 = 165.000` dòng.

### 3. Đặc trưng cho phân tích (bọc `heavy`)
- [x] `python pipeline/extract_features.py --city <g>_tfree --queries <dev_q> --runs <runs> --algos dijkstra,astar,bidir,alt_stale,alt_fresh --out data/processed/<g>_<mode>_dev_features.csv`. (Ngữ cảnh `tfree` có landmark `stale`: đúng thứ một hệ thống thật có sẵn.)

### 4. Phân tích: `scripts/alt_regimes_analysis.py`
Cho từng (đồ thị, chế độ):
- [x] Tổng thời gian từng thuật toán; thuật toán cố định tốt nhất (theo tổng) trong **portfolio 3** và **portfolio 5**.
- [x] Tỉ số tốc độ `ALT_stale/A*`, `ALT_fresh/A*` theo tổng và theo trung vị; % truy vấn mà mỗi thuật toán thắng.
- [x] **Headroom** `h = 1 − oracle/baseline` cho portfolio 3 và portfolio 5 (baseline = thuật toán cố định tốt nhất của portfolio đó).
- [x] **Độ chặt landmark:** trung vị `lb/d` cho `stale` và `fresh`, với `d` = `path_length_m` của Dijkstra trong file runs, `lb` tính bằng công thức hai chiều từ file landmark.
- [x] Mô hình: MLP 64–32 (cấu hình v1) 5-fold OOF trên đặc trưng v1 từ bước 3, **portfolio 5**; báo `net` (không cổng và cổng 10 km, `c = 0,051 ms`) so với baseline mạnh nhất của portfolio 5; `φ`, `ρ`, `h`. Làm lại với portfolio 3 để so.
- [x] **Chi phí cập nhật landmark** (từ `landmark_recompute_time.json`): so với thời gian tiết kiệm được nếu dùng `fresh` thay `stale` trên 1.000 truy vấn.
- [x] Đầu ra `docs/results/alt_regimes_dev.json/.md` và `docs/figures/alt_regimes.png` (cột: tổng thời gian từng thuật toán theo (đồ thị, chế độ); đường: headroom portfolio 3 vs 5).
- [x] **Trả lời bằng số bốn câu** (ghi nguyên văn vào đầu `.md`):
  1. Khi landmark lỗi thời, ALT còn nhanh hơn A* bao nhiêu lần (tổng thời gian) ở từng tổ hợp?
  2. Headroom của portfolio 5 là bao nhiêu (so với 0,4% ở chế độ chiều dài, 116k)?
  3. Bộ chọn có net > 1 so với baseline mạnh nhất (kể cả ALT) không? CI?
  4. `alt_fresh` có đáng tính lại không (tiết kiệm trên 1.000 truy vấn so với giây tính lại)?
- [x] Commit script và kết quả.

## Tiêu chí hoàn thành

- [x] `exe_equivalence.md` có độ lệch v1/v2 và kết luận (≤5%).
- [x] 6 file `_dev_runs.csv` đủ dòng, manifest `valid: true`.
- [x] `alt_regimes_dev.md` có bảng 6 tổ hợp + bốn câu trả lời.
- [x] `S06_REPORT.md` có: bảng tóm tắt 6 tổ hợp (tốc độ ALT so với A*, headroom 3 và 5, net) và nhận định thẳng (ALT vẫn áp đảo? hay lỗi thời làm yếu?).

## Gợi ý diễn giải

Cả hai kết cục đều có giá trị: (a) ALT vẫn áp đảo dù lỗi thời → kết luận "bộ chọn không có chỗ" được củng cố bằng số liệu; (b) ALT yếu đi và headroom hồi phục → bộ chọn có chỗ đứng trong kịch bản trọng số động. **Không** chọn lọc chế độ nào có lợi cho câu chuyện.
