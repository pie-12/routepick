# S11 — Kiểm tra trên máy thứ hai (TUỲ CHỌN)

> Bước 1: đọc `docs/sessions/_COMMON.md` (bắt buộc). Bước 2: làm đúng file này.
> **Chỉ mở session này nếu bạn có máy tính thứ hai chạy Windows x64.** Nếu không có, bỏ qua S11; không ảnh hưởng các session khác.

- **Loại:** hai pha: (A) tạo gói trên máy chính (nhẹ); (B) bạn chạy gói trên máy thứ hai (khoảng 30–60 phút); (C) phân tích kết quả trên máy chính.
- **Điều kiện đầu vào:** S09 DONE (có `hold2_q` của `da_nang`, `ha_noi`, `ha_noi_big`); exe v1 tồn tại (`-static`, chạy được trên máy khác).
- **Song song:** pha A và C song song được với S10 (nhẹ). Pha B chạy trên máy khác nên không ảnh hưởng máy chính.

## File bạn sở hữu

`scripts/make_machine2_pack.ps1`, `data/benchmarks/machine2/**`, `docs/results/second_machine.md`.

## Pha A — Tạo gói (máy chính)

- [ ] `scripts/make_machine2_pack.ps1` tạo `D:\Work\Uni\machine2_pack.zip` (ngoài repo) gồm:
  - `routepick_bench.exe` (v1; **không** v2, để không phụ thuộc landmark);
  - `data/processed/{da_nang,ha_noi,ha_noi_big}_{nodes,edges}.csv`;
  - 600 truy vấn đầu của mỗi `hold2_q` (3 file, giữ tiêu đề) và 200 truy vấn canary `data/benchmarks/_canary_queries.csv` (kèm `ha_noi_nodes/edges`);
  - `run_pack.ps1`: kiểm tra đang cắm sạc, đặt power plan hiệu năng cao (khôi phục sau), chạy `bench --repeat 11` cho 3 đồ thị × 600 truy vấn và canary đầu/cuối (qua exe, cùng giao thức), ghi `results/<g>_hold2_600_runs.csv`, `results/machine_info.json` (CPU, RAM, hệ điều hành, phiên bản PowerShell), `results/canary.csv`; in hướng dẫn "đóng mọi ứng dụng khác khi chạy".
  - `README.txt` ngắn bằng tiếng Việt: giải nén, mở PowerShell tại thư mục, chạy `powershell -NoProfile -ExecutionPolicy Bypass -File run_pack.ps1`, nén thư mục `results` gửi lại.
- [ ] Kiểm tra gói chạy được trên máy chính bằng một job nhỏ (đặt `--repeat 1`) trước khi bàn giao.
- [ ] Ghi vào báo cáo: **người dùng cần làm gì** (mang gói sang máy 2, chạy, mang `results` về, đặt vào `data/benchmarks/machine2/`), và đặt `Trạng thái: PARTIAL` cho tới khi có kết quả.

## Pha C — Phân tích (khi `data/benchmarks/machine2/` có kết quả)

- [ ] Với từng đồ thị, so **trên cùng 600 truy vấn** giữa máy chính (`hold2_runs` đã có) và máy 2:
  - trung vị thời gian từng thuật toán và **tỉ số máy 2 / máy chính**;
  - **độ trùng nhãn** (thuật toán nhanh nhất theo trung vị) giữa hai máy;
  - **thứ hạng tổng thời gian** của ba thuật toán có đổi không; baseline tốt nhất theo tổng có đổi không;
  - **net** của chính sách đóng băng (mô hình huấn luyện ở máy chính, theo `ml/freeze_v2.json`, dự đoán trên 600 truy vấn) tính bằng **thời gian đo ở máy 2** so với máy chính. Dùng `ml/pooled.net_gated`.
- [ ] `docs/results/second_machine.md`: bảng và kết luận **định tính**: thứ hạng và dấu của net có giữ giữa hai máy không? Nêu cấu hình hai máy. Không so số tuyệt đối.
- [ ] Commit `scripts/make_machine2_pack.ps1`, `docs/results/second_machine.md`.

## Tiêu chí hoàn thành

- [ ] Có `machine2_pack.zip` đã kiểm tra.
- [ ] Khi có kết quả: `second_machine.md` với độ trùng nhãn, tỉ số tốc độ, net hai máy.
- [ ] `S11_REPORT.md` ghi rõ pha nào đã xong.
