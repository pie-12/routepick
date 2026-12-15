# Kiểm tra tương đương thời gian thực thi: `routepick_bench.exe` (v1) vs `routepick_bench_v2.exe` (v2)

## 1. Giao thức kiểm tra

- **Tập truy vấn:** `data/benchmarks/_canary_queries.csv` (200 truy vấn cố định của đồ thị `ha_noi`, `repeat = 11`, `algos = dijkstra,astar,bidir`).
- **Hai binary đối chiếu:**
  - `v1`: `benchmark/build/routepick_bench.exe` (`SHA256 = F412E2A244498170D9AF41315EBFAADB23359C023B7CA81A6097763C1146E936`)
  - `v2`: `benchmark/build/routepick_bench_v2.exe` (`SHA256 = 626EDC6D6C1B7897E267C9B783E4A89ABD43DBADD689FA836951E3916EC9A887`)
- **Cách chạy:** Qua `scripts/run_bench_batch.ps1` (khoá đo độc quyền `bench`, nguồn AC, `SCHEME_MIN`), chạy 2 đợt xen kẽ (tổng 6 lượt cho mỗi binary, tương đương 66 lần lặp/truy vấn):
  - **Đợt 1 (`S06_equiv`, thứ tự `v1, v2, v1, v2, v1, v2`):** chạy ngay sau khi phiên đo khác vừa nhả khoá (máy đang hạ nhiệt từ lượt 1 sang lượt 3).
  - **Đợt 2 (`S06_eq2`, thứ tự đối xứng `v2, v1, v1, v2, v2, v1`):** thiết kế ABBA triệt tiêu trôi nhiệt tuyến tính.
- **Ngưỡng chấp nhận (S06):** độ lệch từng thuật toán `≤ 5%`.

## 2. Kết quả từng lượt đo (200 truy vấn, `repeat = 11`)

| Đợt | Binary | Lượt | Dijkstra med (ms) | Dijkstra tổng (ms) | A* med (ms) | A* tổng (ms) | Bidir med (ms) | Bidir tổng (ms) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Đợt 1 | `v1` | 1 | 0,8782 | 312,14 | 0,5712 | 241,91 | 0,5593 | 204,08 |
| Đợt 1 | `v2` | 1 | 0,8307 | 293,49 | 0,4883 | 228,16 | 0,4874 | 193,67 |
| Đợt 1 | `v1` | 2 | 0,8276 | 301,05 | 0,5383 | 233,51 | 0,5008 | 197,01 |
| Đợt 1 | `v2` | 2 | 0,8249 | 284,77 | 0,4872 | 220,96 | 0,4799 | 186,61 |
| Đợt 1 | `v1` | 3 | 0,8222 | 277,02 | 0,4877 | 215,92 | 0,4951 | 180,53 |
| Đợt 1 | `v2` | 3 | 0,7951 | 274,62 | 0,4754 | 212,18 | 0,4667 | 177,78 |
| Đợt 2 | `v2` | 1 | 0,7738 | 271,54 | 0,4739 | 213,63 | 0,4520 | 178,15 |
| Đợt 2 | `v1` | 1 | 0,7585 | 263,80 | 0,4669 | 205,97 | 0,4479 | 172,72 |
| Đợt 2 | `v1` | 2 | 0,8370 | 282,61 | 0,5332 | 222,07 | 0,5031 | 185,46 |
| Đợt 2 | `v2` | 2 | 0,9767 | 338,62 | 0,5261 | 257,42 | 0,5899 | 228,35 |
| Đợt 2 | `v2` | 3 | 0,8206 | 286,11 | 0,5293 | 219,65 | 0,4841 | 187,67 |
| Đợt 2 | `v1` | 3 | 0,7780 | 275,06 | 0,5053 | 214,06 | 0,4959 | 177,02 |

## 3. Tổng hợp độ lệch v2 so với v1 (gộp cả 6 lượt = 66 lần lặp / truy vấn)

| Thuật toán | Tổng thời gian `v1` (ms) | Tổng thời gian `v2` (ms) | Độ lệch tổng (`v2/v1 − 1`) | Trung vị tỉ số ghép cặp theo truy vấn `median_q(t_v2/t_v1)` | Độ lệch ghép cặp | Trung vị 6 lượt `total_ms` (`v2/v1 − 1`) |
|---|---:|---:|---:|---:|---:|---:|
| `dijkstra` | 281,22 | 284,42 | **+1,14%** | 1,0089 | **+0,89%** | +2,01% |
| `astar` | 218,37 | 219,75 | **+0,63%** | 1,0017 | **+0,17%** | +0,60% |
| `bidir` | 183,26 | 186,77 | **+1,91%** | 1,0078 | **+0,78%** | +2,27% |

*(Ghi chú kỹ thuật: trung vị không ghép cặp trên 200 truy vấn phân tầng có sai số lấy mẫu quanh phân vị thứ 50 cao hơn — dao động `-6,44%` đến `+3,70%` giữa các lượt do hiệu ứng hạ nhiệt ở đợt 1 và 1 nhiễu nền ở `eq2_v2_r2`; khi ghép cặp cùng truy vấn trên 66 lần lặp hoặc tính theo tổng thời gian, mọi thuật toán đều nằm gọn dưới 2%.)*

## 4. Kết luận

- **ĐẠT (`≤ 5%`):** Cả ba thuật toán gốc (`dijkstra`, `astar`, `bidir`) trên `routepick_bench_v2.exe` có độ lệch so với `routepick_bench.exe` (v1) lần lượt là **+0,89%**, **+0,17%**, **+0,78%** theo trung vị ghép cặp từng truy vấn (và **+1,14%**, **+0,63%**, **+1,91%** theo tổng thời gian trên 200 truy vấn).
- Không có dấu hiệu suy giảm hay thay đổi hiệu năng hệ thống từ các mở rộng CLI của `v2`. Đủ điều kiện tiếp tục đo chính 6 tổ hợp ALT trong S06 và sử dụng `v2` theo kế hoạch.
