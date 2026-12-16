# S07 — Cổng chi phí học được và dự báo hoà vốn (trên dev)

> Bước 1: đọc `docs/sessions/_COMMON.md` (bắt buộc). Bước 2: làm đúng file này.

- **Loại:** phân tích, nặng CPU vừa phải (bọc `heavy`), không đo giờ. **Ước lượng:** 6–10 giờ.
- **Điều kiện đầu vào (thiếu thì BLOCKED):**
  - S04b DONE (`docs/results/decision_variant.md` có khối JSON; `logo_dev.json`; `graphfeat` đủ 9 đồ thị).
  - S06 DONE (`docs/results/alt_regimes_dev.json`).
  - Đọc `S04a_REPORT.md` để biết cách gọi `ml/pooled.py`.
- **Song song:** bạn có thể **viết mã** ngay khi S04b xong (phần cổng), phần dự báo hoà vốn chờ S06. Không song song với S08.

## File bạn sở hữu (tạo mới)

`ml/gate.py`, `ml/breakeven.py`, `tests/test_gate.py`, `docs/results/gate_dev.*`, `docs/results/breakeven_dev.*`, `docs/results/decision_gate.md`, `docs/figures/breakeven_pilot_error.png`.

## Phần A — Cổng chi phí học được

Mục đích: thay cổng 10 km bằng một quy tắc suy ra từ công thức hoà vốn, và kiểm tra xem có hơn không. Cổng phải **rẻ**: nếu nó phải gọi ONNX lần nữa (~30 µs) thì mất hết ý nghĩa.

### `ml/gate.py`
- [x] **Hồi quy tuyến tính** (Ridge, `alpha` chọn bằng CV nội bộ trong tập huấn luyện) dự đoán `log(T_base)` của truy vấn, với đặc trưng rẻ đã có sẵn trong bảng đặc trưng: `log_euclidean`, `lb_max/euclidean_m` (= `lb_over_euclid`), `lm_1/euclidean_m`, và nếu biến thể được chọn là `V2` thì thêm các `g_*` đang dùng. Xuất `coef, intercept, mean, scale, columns` ra JSON; hàm `predict_logT(coef, x)` là **thuần numpy** (một phép nhân vô hướng).
- [x] **`G2`**: gọi mô hình khi `T̂_base(x) > θ`, với `θ = c / (φ̂ · h)`. `φ̂` và `h` ước lượng bằng **CV trên dev của đích** (biến thể `G2-own`) hoặc **trung bình các đồ thị còn lại** (biến thể `G2-pooled`, dùng cho chuyển giao zero-shot). `c = 0,051 ms`. Nếu `φ̂ ≤ 0` hoặc `h ≤ 0`: không bao giờ gọi mô hình (`θ = +∞`).
- [x] **`G3`**: hồi quy tuyến tính dự đoán mức tiết kiệm `g(x) = T_base − T_min` (≥ 0); gọi mô hình khi `ĝ(x) > c`.
- [x] **Đo chi phí cổng**: dùng `timeit` (10.000 lần, một dòng) cho phép tính `G2`/`G3` thuần numpy; **ghi µs**. Chạy trong cửa sổ đo ngắn **qua khoá đo** (`lock.ps1 bench-start S07` / `bench-end`) vì là số thời gian. Quy tắc: nếu cổng > 5 µs thì loại biến thể đó.

### So sánh `G0 / G1 / G2 / G3` (trên dev, LOGO)
- [x] Với mô hình phân loại là đầu ra LOGO của biến thể đã chọn (`decision_variant.md`), tính `net` cho từng cổng ở từng đồ thị (cộng chi phí cổng nếu có). Dùng `net_gated`-tương tự trong `ml/pooled.py`, mở rộng cho cổng tuỳ ý (hàm nhận mặt nạ `call_model`).
- [x] **Quy tắc chấp nhận (đăng ký trước):** thay `G1` bằng `G2` (hoặc `G3`) **chỉ khi** trên **tất cả truy vấn của 9 đồ thị gộp lại**, hiệu `net_G − net_G1` (bootstrap ghép cặp 2.000 lần, seed 7) có CI 95% **không chứa 0** và trung bình **≥ 0,005**. Nếu cả `G2` và `G3` đạt, chọn cái có chi phí cổng thấp hơn. Nếu không cái nào đạt → **giữ `G1`** và ghi: "cổng 10 km đã gần tối ưu".
- [x] Phân tích kèm: độ phủ (coverage) của từng cổng; tại sao 10 km gần hoặc xa tối ưu (so `θ` suy ra với 10 km ở từng đồ thị, quy đổi bằng quan hệ trung vị `T_base` theo km).
- [x] Ghi `docs/results/gate_dev.json/.md` và `docs/results/decision_gate.md` **kèm khối JSON** cuối file, ví dụ:
  ```json
  {"gate": "G1", "gate_km": 10.0, "gate_cost_us": 0.0, "rule_met": false,
   "mean_diff_net": 0.0, "ci": [0.0, 0.0]}
  ```
  (nếu thay bằng `G2`/`G3`: thêm `coef`, `intercept`, `mean`, `scale`, `columns`, `theta_rule`).

## Phần B — Dự báo hoà vốn từ pilot

Câu hỏi: trước khi huấn luyện bất cứ thứ gì trên một đồ thị hoặc chế độ trọng số mới, một **mẫu thử nhỏ** (pilot) N truy vấn có dự báo được `net` và quyết định "có đáng cài bộ chọn không" hay không.

### Tập điểm
- [x] Tập `P` = **(đồ thị × chế độ)**: 9 điểm chiều dài (đọc dev của từng đồ thị) + 6 điểm ALT/thời gian (`alt_regimes_dev.json`, **portfolio 3 thuật toán** cho nhất quán với bài toán chính; thêm portfolio 5 nếu muốn nhưng ghi riêng).
- [x] "net thật" cho mỗi điểm = net của **mô hình trong cùng đồ thị (OOF 5-fold, biến thể đã chọn, cổng được chọn)** trên toàn bộ dev của điểm đó, so với `B_dev`. Ghi cả `h, T̄, φ, ρ`.

### Hai bộ dự báo (với mỗi N ∈ {50, 100, 300, 1000}, mỗi điểm lặp 50 lần lấy pilot ngẫu nhiên từ dev của điểm đó)
- [x] **P1 (không cần mô hình):** từ pilot ước lượng `T̄_pilot` (thời gian trung bình của thuật toán cố định tốt nhất trên pilot), `h_pilot = 1 − oracle/baseline` trên pilot; `φ̂ = a + b·log T̄_pilot` với `a, b` **hồi quy trên các điểm còn lại** (leave-one-point-out; tránh lấy cả hai điểm cùng đồ thị làm huấn luyện khi dự báo điểm thứ ba của cùng đồ thị); `ρ̂ = c · coverage / T̄_pilot` với `coverage` = tỉ lệ pilot có `km ≥ 10`; `net_hat = 1 / (1 − φ̂ h_pilot + ρ̂)`.
- [x] **P2 (mô hình gộp zero-shot):** áp mô hình LOGO gộp (huấn luyện trên các đồ thị **khác**; với 6 điểm chế độ thời gian dùng mô hình gộp huấn luyện trên 8 đồ thị còn lại của chiều dài chỉ để làm mốc, ghi chú nếu không áp dụng được) vào pilot; `net_hat` = net thực hiện trên pilot theo công thức cổng (khuyết điểm: dự báo cho **mô hình gộp**, không phải mô hình trong đồ thị).
- [x] Với mỗi (điểm, N, bộ dự báo): sai số tuyệt đối `|net_hat − net_thật|` (trung vị trên 50 lần lặp); **độ chính xác quyết định** `net_hat > 1` so với `net_thật > 1` (đúng/sai); xác suất quyết định đúng trên 50 lần lặp.
- [x] Tổng hợp: MAE theo N cho P1 và P2; độ chính xác quyết định theo N; điểm nào dự báo sai nhiều nhất. **Đối chứng ngây thơ:** luôn dự báo `net = 1`, và dự báo bằng hằng số trung bình của các điểm khác. Phải thắng cả hai đối chứng thì mới nói là "có giá trị dự báo".
- [x] Hình `docs/figures/breakeven_pilot_error.png`; bảng `docs/results/breakeven_dev.json/.md`.
- [x] Ghi thẳng: sai số dự báo bao nhiêu thì đủ dùng (ví dụ ±0,02 net?), và N tối thiểu hợp lý.

## Tiêu chí hoàn thành

- [x] `decision_gate.md` có quyết định + khối JSON + chi phí cổng đo bằng µs (nếu `G2/G3` không bị loại).
- [x] `breakeven_dev.md` có MAE và độ chính xác quyết định theo N cho P1, P2 và 2 đối chứng.
- [x] `tests/test_gate.py`: hàm cổng đúng nhánh (dưới/trên ngưỡng), `θ = +∞` khi `φ̂ ≤ 0`, `G2` không dùng ONNX.
- [x] `S07_REPORT.md` có đúng 5 con số: chi phí cổng (µs), hiệu `net_G2 − net_G1` + CI (hoặc "không áp dụng"), MAE P1 ở N=300, MAE P2 ở N=300, độ chính xác quyết định ở N=300.
