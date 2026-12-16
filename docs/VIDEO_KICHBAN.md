# KỊCH BẢN QUAY VIDEO DEMO — RoutePick (2 phút 40 giây)

Tài liệu chuẩn bị trọn bộ để người dùng quay video trình bày trong **một lần quay duy nhất** (màn hình 1920×1080, tốc độ đọc ~135 từ/phút).

---

## 1. Kịch bản lời thoại theo mốc thời gian (160 giây · ~340 từ tiếng Việt)

| Mốc | Thời lượng | Cảnh hiển thị trên màn hình | Lời thoại (đọc tự nhiên, rõ số liệu) |
|---|---:|---|---|
| **0:00–0:15** | 15 s | Slide 1 → Slide 2 (`SLIDES_RoutePick.html`) | **Vấn đề:** Trên mạng đường OpenStreetMap, không thuật toán tìm đường nào nhanh nhất cho mọi truy vấn. Ở Hà Nội mở rộng 116k đỉnh, A\* thắng 82,5% tập huấn luyện, Bidirectional thắng 15,7%; nhưng trên đồ thị nhỏ Bidirectional lại dẫn đầu. RoutePick chọn thuật toán theo từng truy vấn để giảm tổng thời gian. |
| **0:15–0:30** | 15 s | Slide 4 → Slide 6 | **Kiến trúc:** Hệ thống trích 23 đặc trưng vô hướng chuẩn `V2`, qua cổng tuyến tính `G2` thuần NumPy chỉ tốn 3,1 micro giây. Khi truy vấn vượt ngưỡng 1,578 mili giây, mô hình MLP 64–32 trên ONNX mới chạy và gọi thẳng tệp thực thi C++17 của benchmark. |
| **0:30–1:05** | 35 s | Trình duyệt: `ha_noi_big`, `q=10` (dưới cổng) | **Demo dưới cổng:** Mở truy vấn số 10 tại Hà Nội mở rộng, dài 4,75 km. Cổng `G2` ước lượng 0,67 mili giây, dưới ngưỡng 1,578 mili giây nên đóng cổng: bỏ qua MLP, chạy thẳng thuật toán mặc định với chi phí chỉ 3,1 micro giây. Truy vấn ngắn không gánh độ trễ suy luận 109 micro giây, giữ nguyên tốc độ cho phần lớn lưu lượng. |
| **1:05–1:40** | 35 s | Trình duyệt: `ha_noi_big`, `q=5` → `ho_chi_minh`, `q=8` (trên cổng) | **Demo trên cổng:** Truy vấn số 5 dài 29,2 km, `G2` ước lượng 6,07 mili giây nên mở cổng. MLP chọn A\* và A\* thắng ở 5,24 mili giây, nhanh hơn Bidirectional gần 2 mili giây. Trên TP.HCM 82k đỉnh, truy vấn số 8 dài 31,5 km mở cổng, MLP chọn Bidirectional và thắng 6,10 so với 7,82 mili giây của A\*. |
| **1:40–2:10** | 30 s | Slide 9 → Slide 11 | **Kết quả chính:** Trên `hold2` đóng băng với baseline bảo thủ nhất, cả 3 vùng trên 80k đỉnh đều tăng tốc chắc chắn: TP.HCM 1,041, Hà Nội mở rộng 1,040 và 1,070 trên tập tự nhiên, Bắc Bộ 1,028. Huấn luyện gộp đa đồ thị chỉ cần 300 mẫu đích đã đạt 1,008, ngang mô hình 3.000 mẫu trong đồ thị. |
| **2:10–2:30** | 20 s | Slide 13 (`alt_regimes_hold2.png`) | **Headroom và ALT:** Ngược lại, 4 vùng từ 51k đỉnh trở xuống đều lỗ vì chi phí quyết định vượt biên headroom. Khi có chỉ mục ALT tươi, ALT áp đảo và ML lỗ cả 6 tổ hợp; nhưng dưới giờ cao điểm, ALT lỗi thời lại chậm hơn Bidirectional 1,59 đến 1,87 lần. |
| **2:30–2:40** | 10 s | Slide 16 (Tổng kết) | **Kết luận:** RoutePick xác lập ranh giới định lượng khi nào việc chọn thuật toán có lãi trên mạng đường thực. Cảm ơn hội đồng đã theo dõi. |

*(Độ dài lời thoại: ≤ 380 từ. Giữ nhịp đều, dừng nhẹ 1 giây mỗi khi chuyển cảnh.)*

---

## 2. Danh sách chuẩn bị & URL từng cảnh (đã kiểm tra bằng API thật)

### 2.1. Lệnh khởi động và tắt demo

Chạy tại thư mục gốc repo `D:\Work\Uni\Đồ án` trong PowerShell:

```powershell
# Khởi động FastAPI (cổng 8000) + Vite (cổng 5173)
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_demo.ps1 -NoBrowser

# Sau khi quay xong, tắt sạch hai dịch vụ
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\run_demo.ps1 -Stop
```

> **Mẹo quay mượt:** Trước khi bấm ghi hình, mở sẵn 4 tab URL bên dưới và đợi mỗi tab chạy xong 1 lần để ấm bộ nhớ đệm đồ thị và phiên ONNX (thời gian phản hồi ấm ~0,6–1,1 giây/truy vấn).

### 2.2. Các cảnh demo với mã truy vấn `q` đã kiểm chứng qua API `api/main.py` (`/query`, `repeat=3`)

| Cảnh | Mục đích | Đồ thị | URL cụ thể | Kết quả kiểm chứng API thật (v2, `θ = 1,578 ms`) |
|---|---|---|---|---|
| **Cảnh A** *(chính — dưới cổng)* | Minh hoạ đóng cổng (`G2` bỏ qua MLP) | `ha_noi_big` (116k) | `http://localhost:5173/?demo=1&city=ha_noi_big&q=10` | `4,75 km` · `T̂ = 0,674 ms < 1,578 ms` · `gated = true` · chi phí `3,1 µs` · chạy `astar` (`0,585 ms` vs `dijkstra 0,804`, `bidir 0,948`) |
| **Cảnh B** *(chính — trên cổng, A\* thắng)* | Minh hoạ mở cổng gọi ONNX MLP | `ha_noi_big` (116k) | `http://localhost:5173/?demo=1&city=ha_noi_big&q=5` | `29,21 km` · `T̂ = 6,072 ms > 1,578 ms` · `gated = false` · chi phí `111,9 µs` · chọn `astar` (thắng: `5,237 ms` vs `bidir 7,123`, `dijkstra 12,252`) |
| **Cảnh C** *(đồ thị mới — dưới cổng)* | Đồ thị mới TP.HCM, nhánh đóng cổng | `ho_chi_minh` (82k) | `http://localhost:5173/?demo=1&city=ho_chi_minh&q=10` | `3,93 km` · `T̂ = 0,558 ms < 1,578 ms` · `gated = true` · chi phí `3,1 µs` · chạy `bidir` (`0,614 ms`) |
| **Cảnh D** *(đồ thị mới — trên cổng, Bidir thắng)* | Đồ thị mới TP.HCM, nhánh mở cổng | `ho_chi_minh` (82k) | `http://localhost:5173/?demo=1&city=ho_chi_minh&q=8` | `31,53 km` · `T̂ = 7,359 ms > 1,578 ms` · `gated = false` · chi phí `111,9 µs` · chọn `bidir` (`66%`, thắng: `6,103 ms` vs `astar 7,822`, `dijkstra 7,847`) |

### 2.3. Slide trình chiếu song song

- Mở trực tiếp tệp offline (không cần mạng): `docs/SLIDES_RoutePick.html`
- Phím tắt chuyển nhanh: dùng `#1`, `#2`, `#4`, `#9`, `#11`, `#13`, `#16` trên thanh địa chỉ hoặc phím mũi tên trái/phải.

---

## 3. Kế hoạch dự phòng nếu demo trực tiếp gặp sự cố

Nếu máy quay bị nghẽn cổng 8000/5173 hoặc bản đồ GeoJSON tải chậm, chuyển ngay sang bộ ảnh tĩnh đã có sẵn trong repo (không cần khởi động server):

1. **Cảnh dưới cổng (thay Cảnh A/C):** dùng `docs/figures/demo_gated.png` (minh hoạ trực tiếp nhánh đóng cổng không gọi mô hình).
2. **Cảnh trên cổng (thay Cảnh B/D):** dùng `docs/figures/demo_ha_noi.png` (minh hoạ trực tiếp nhánh mở cổng gọi ONNX MLP) và `docs/figures/demo_da_nang.png` (đối chiếu đồ thị nhỏ).
3. **Trình chiếu toàn bộ kết quả v2:** mở trực tiếp `docs/SLIDES_RoutePick.html` (đã nhúng sẵn toàn bộ font chữ và 6 biểu đồ PNG dạng base64, chạy hoàn toàn ngoại tuyến).
