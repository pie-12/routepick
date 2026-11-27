# KẾT QUẢ CUỐI — RoutePick (23/11/2026)

**Nguồn số liệu duy nhất.** Bảng chính lấy từ **tập holdout độc lập 2.000 truy vấn/dataset**
(seed 2027), đo ở phiên riêng, cấu hình đóng băng trong `docs/PIPELINE_FREEZE.md` **trước khi**
sinh truy vấn. Số cross-validation (3.000 truy vấn, seed 42) chỉ dùng để đối chiếu.
Quy ước: **% là thời gian giảm** (1 − 1/speedup), dương = nhanh hơn.

## 1. Cấu hình đóng băng

- **Model**: MLP 64–32, 38 đặc trưng, export ONNX; chi phí quyết định **51 µs**
  (3 µs trích đặc trưng + 48,1 µs ONNX, đo trung vị 7 vòng × 300 lần).
- **Cổng theo chi phí**: chỉ gọi model khi khoảng cách chim bay **≥ 10 km**; dưới ngưỡng đó chạy
  luôn thuật toán cố định tốt nhất của dataset. Ngưỡng cố định cho mọi dataset, trùng tầng "xa"
  của thiết kế 30/40/30.
- **Baseline**: thuật toán cố định có tổng thời gian nhỏ nhất **trên tập huấn luyện** (không dùng
  holdout để chọn), rồi áp lên holdout.
- Benchmark: 1 warm-up + 11 lần đo, median, thứ tự xoay vòng; C++17 CSR.

## 2. Kết quả holdout (một lần, không tune lại)

| Dataset | n | Baseline | Coverage | Net speedup | CI 95% | Tổng giảm | Median | p95 | Oracle | Gap |
|---|---:|---|---:|---:|---|---:|---:|---:|---:|---:|
| Đà Nẵng (24k) | 2.000 | Bidirectional | 30% | 0,991 | [0,984; 0,999] | −0,9% | **+0,5%** | −2,9% | 1,104 | âm |
| Hà Nội (51k) | 2.000 | Bidirectional | 30% | 1,005 | [0,996; 1,014] | +0,5% | **+3,0%** | −2,2% | 1,104 | 5% |
| **Hà Nội mở rộng (116k)** | 2.000 | **A\*** | 30% | **1,089** | **[1,063; 1,115]** | **+8,2%** | **−0,4%** | **+12,3%** | 1,211 | **42%** |
| **Bắc Bộ (297k)** | 2.000 | A\* | 49% | **1,066** | **[1,046; 1,087]** | **+6,2%** | **−0,1%** | **+9,2%** | 1,122 | **54%** |

**Theo tầng khoảng cách (bản gated):** tầng gần và trung bình cho net đúng 1,000 (không gọi model,
không mất gì); toàn bộ lợi ích nằm ở tầng xa:
Đà Nẵng 0,987 · Hà Nội 1,007 · **116k 1,110 (+9,9%)** · **297k 1,073 (+6,8%)**.

## 3. Đối chiếu CV và holdout

| Dataset | CV (3.000, seed 42) | Holdout (2.000, seed 2027) | Lệch |
|---|---:|---:|---:|
| Đà Nẵng | 0,975 | 0,991 | +0,016 |
| Hà Nội | 1,003 | 1,005 | +0,002 |
| Hà Nội mở rộng | 1,099 | 1,089 | −0,010 |
| Bắc Bộ | 1,056 | 1,066 | +0,010 |

Mọi lệch ≤ 0,016, dưới ngưỡng 0,02 đặt trước → **không có dấu hiệu selection bias trên CV**.

## 3b. Phân rã định lượng (bổ sung sau phản biện vòng 3)

$\text{net} = 1/(1 - \varphi h + \rho)$, với $h = 1 - \text{oracle}/\text{baseline}$,
$\rho = c \cdot \text{coverage}/\bar{T}_{\text{base}}$, $c = 51$ µs. Net > 1 khi $\varphi h > \rho$.

| Đồ thị | h | φ | ρ | φh − ρ | net | Ngưỡng ms | Thời gian TB |
|---|---:|---:|---:|---:|---:|---:|---:|
| Đà Nẵng 24k | 9,44% | 0,10 | 1,80% | −0,86% | 0,991 | 1,62 | 0,85 |
| Hà Nội 51k | 9,46% | 0,18 | 1,24% | +0,46% | 1,005 | 0,90 | 1,23 |
| Hà Nội mở rộng 116k | 17,43% | 0,51 | 0,67% | +8,2% | 1,089 | 0,17 | 2,28 |
| Bắc Bộ 297k | 10,86% | 0,60 | 0,31% | +6,2% | 1,066 | 0,38 | 8,08 |

Ngưỡng = $c \cdot \text{coverage}/(\varphi h)$: chỉ cài bộ chọn khi thời gian truy vấn trung bình
vượt ngưỡng. Với ALT ($h = 0,41\%$) ngưỡng là 12,4 ms (không cổng) hoặc 3,7 ms (có cổng 10 km), so với thực tế 0,52 ms → không thể hoà vốn.

## 4. Bốn kết luận

1. **Chỉ có lãi khi truy vấn đủ đắt.** 24k–51k đỉnh: 0,99–1,005, tức hoà (không mất, không được).
   116k: **+8,2%**; 297k: **+6,2%** (đã trừ 51 µs cho mỗi lần gọi model).
2. **Cổng 10 km xoá cái giá của việc quyết định.** Bản ungated ở 116k cho net 1,107 nhưng median
   chậm 9,5%; bản gated còn 1,089 mà median chỉ −0,4% và p95 vẫn +12,3%.
3. **Lợi ích nằm ở đuôi.** Ở 116k, tầng xa nhanh hơn 9,9%, p95 nhanh hơn 12,3%; truy vấn điển hình
   gần như không đổi. Đây là đánh đổi đúng cho hệ thống định tuyến: không làm chậm ca phổ biến.
4. **Headroom quyết định giá trị, không phải số đỉnh.** 116k có oracle 1,211 (nhiều đất), 297k chỉ
   1,122 (A* đã gần tối ưu trên mạng liên tỉnh). Bộ chọn ăn 42% và 54% headroom.

## 5. ALT — phụ lục (đã đo, không vào portfolio chính)

Ở 116k, thêm ALT vào portfolio:

| | Tổng thời gian | Ghi chú |
|---|---:|---|
| Dijkstra | 12.148 ms | |
| A* | 8.011 ms | baseline cố định tốt nhất của portfolio 3 |
| Bidirectional | 8.554 ms | |
| **ALT** | **1.566 ms** | nhanh 5,1× so với A*, thắng 97,6% truy vấn |

- Oracle 3 thuật toán = 6.713 ms; oracle 4 thuật toán = 1.560 ms.
- **Oracle 4 / luôn-ALT = 1,004** → headroom sụp từ 19,3% xuống **0,4%**.
- **Ngay cả oracle cũng lỗ**: trả 51 µs mỗi lần gọi, oracle 4 thuật toán chỉ đạt **0,914** (không cổng)
  và **0,973** (cổng 10 km) so với luôn-ALT.
- Kết luận: *giá trị của algorithm selection tỉ lệ với độ đa dạng của portfolio*; một thuật toán
  áp đảo (ALT với landmark 16 điểm, độ chặt 95%) làm bài toán chọn gần như biến mất.
- Verify ALT: khớp khoảng cách 100% trên 1.000 truy vấn.

## 6. Kiểm chứng trọng số

`r = length/haversine` trên mọi cạnh của cả bốn đồ thị: **r_min = 0,9994–0,9997**; 22% số cạnh lệch
dưới 0,06% (ellipsoid vs cầu R = 6.371 km). `verify` 0 sai lệch trên **12.000 truy vấn** (3.000 × 4)
và 0 sai lệch trên **8.000 truy vấn holdout**. Báo cáo phải ghi đúng: trọng số là `length` cộng dồn
của pyrosm, không phải "tính lại bằng haversine".

## 7. Việc còn lại

- [x] Đóng băng pipeline trước khi sinh holdout.
- [x] Holdout 2.000/dataset, đo phiên riêng, chấm một lần.
- [x] ALT phụ lục (verify + đo + so headroom).
- [ ] Đồng bộ demo: MLP ONNX, cổng 10 km, 9 lần đo hiển thị median.
- [ ] Viết lại chương 4 báo cáo + 3 slide kết quả theo bảng holdout.
- [ ] Xoá AI4Life khỏi mọi tài liệu (đã xong ở hồ sơ; kiểm tra lần cuối trước khi nộp).


## 8. Trọng số thời gian (thí nghiệm phụ lục, chạy sau đóng băng)

Cùng topology, chỉ đổi trọng số sang thời gian giờ cao điểm (speed theo lớp 30–90 km/h, peak 0,4–0,85);
heuristic A* nhân thêm 1/v_max để giữ admissible (`verify` 0 sai lệch sau khi sửa).

| Đồ thị | Trọng số | Best fixed | Oracle | h | ρ | φ | net |
|---|---|---|---|---|---|---|---|
| Đà Nẵng | length | Bidir | 1,095 | 8,7% | 2,22% | 0,07 | 0,984 |
| Đà Nẵng | time | Bidir | 1,035 | 3,4% | 2,70% | 0,15 | 0,979 |
| Hà Nội | length | Bidir | 1,108 | 9,7% | 1,38% | 0,24 | 1,009 |
| Hà Nội | time | Bidir | 1,017 | 1,7% | 1,94% | −0,01 | 0,981 |

- A* từ 32–39% xuống 1% số truy vấn thắng; Bidir thắng 83–87%.
- Headroom sụp còn 1,7–3,4% < ρ, nên net < 1: bài toán chọn mất giá trị.
- Chính sách length chạy trên time: net 0,855 (ĐN) / 0,710 (HN); ngược lại 0,983 / 0,987.
- Kết luận: giả thuyết "trọng số động cứu bộ chọn" bị bác bỏ; giá trị phụ thuộc headroom từng chế độ.
