# Experiments log – RoutePick

Ghi lại các thí nghiệm đã chạy để tái lập và viết báo cáo.
Máy: i7-9850H (6C/12T, 2.6 GHz), 32 GB RAM, Windows 11. g++ 16.2.0 `-O2 -static`, Python 3.11.9.

---

## E1 – Benchmark cơ sở (baseline benchmark)

- **Ngày:** 18/11/2026
- **Dữ liệu:** `data/raw/vietnam-latest.osm.pbf` (Geofabrik, 18/11/2026), cắt bbox
  - Đà Nẵng: `107.90,15.95,108.35,16.15` → 24.576 đỉnh / 64.210 cạnh có hướng
  - Hà Nội: `105.70,20.90,105.95,21.15` → 50.909 đỉnh / 124.787 cạnh
- **Truy vấn:** 1.000/thành phố, phân tầng 300 gần (<2 km) / 400 trung bình / 300 xa (>10 km), seed 42
- **Cấu hình:** 3 thuật toán (Dijkstra, A*, Bidirectional), 1 warm-up + 11 lần đo, median, xoay vòng thứ tự
- **Lệnh:**
  ```
  routepick_bench bench --graph data/processed --city da_nang \
    --queries data/processed/da_nang_queries.csv \
    --out data/benchmarks/da_nang_runs.csv --repeat 11
  ```
- **Kết quả (median ms):**

  | Thành phố | Dijkstra | A* | Bidirectional |
  |---|---:|---:|---:|
  | Đà Nẵng | 0,984 | 0,578 | 0,671 |
  | Hà Nội | 1,331 | 0,746 | 0,752 |

- **Kiểm chứng:** `verify` trên 2.000 truy vấn → 0 sai lệch khoảng cách, 0 truy vấn không có đường.
- **Chất lượng nhãn:** CV trung vị 7,2% / 7,5%; chia đôi 11 lần đo → đồng ý nhãn 92,3% / 93,4%; margin best-vs-second trung vị 22,3% / 24,9%.
- **Quyết định:** giữ; dùng làm nhãn huấn luyện.

## E2 – Chọn thuật toán trong cùng thành phố

- **Ngày:** 18/11/2026
- **Dữ liệu:** `data/processed/{city}_features.csv` (1.000 dòng, 30 đặc trưng)
- **Cấu hình:** 5-fold stratified CV; LogReg / RF (400 cây) / HistGB (300 vòng) / MLP (64-32) / hồi quy chi phí; baseline luôn-X, luật khoảng cách, oracle
- **Lệnh:** `python ml/train.py --features data/processed/da_nang_features.csv --out-dir ml/models/da_nang`
- **Kết quả (speedup vs thuật toán cố định tốt nhất):**

  | Mô hình | Đà Nẵng | Hà Nội |
  |---|---:|---:|
  | Luôn Dijkstra | 0,833 | 0,826 |
  | Luôn A* | 1,056 | 1,109 |
  | Luật khoảng cách | 1,001 | 0,988 |
  | LogReg | 1,106 | 1,131 |
  | Random Forest | **1,123** | **1,166** |
  | HistGB | 1,120 | 1,149 |
  | MLP | 1,071 | 1,127 |
  | Hồi quy chi phí | 1,110 | 1,132 |
  | Oracle | 1,244 | 1,266 |

- **Nhận xét:** RF tốt nhất về chi phí; HistGB tốt nhất về accuracy/macro-F1 ở Đà Nẵng nhưng không tốt nhất về speedup. Luật khoảng cách vô dụng.
- **Quyết định:** giữ RF làm mô hình triển khai (export ONNX).

## E3 – Cross-city

- **Ngày:** 18/11/2026
- **Cấu hình:** train Đà Nẵng → test Hà Nội và ngược lại; bootstrap 2.000 lần cho CI
- **Kết quả:**
  - ĐN → HN: accuracy 58,5%, speedup 1,118 [1,097; 1,140], regret 16,3%
  - HN → ĐN: accuracy 45,6%, speedup 1,073 [1,043; 1,106], regret 23,0%
- **Nhận xét:** chuyển giao dương nhưng bất đối xứng; mô hình HN chuyên môn hóa đô thị nên kém khi gặp truy vấn dài/thưa của ĐN (nhóm xa chỉ 1,012).
- **Quyết định:** giữ; dùng làm phân tích chính.

## E4 – Ablation đặc trưng

- **Ngày:** 18/11/2026
- **Cấu hình:** HistGB, 5-fold, 6 tổ hợp nhóm đặc trưng
- **Kết quả (speedup):**

  | Nhóm | ĐN | HN |
  |---|---:|---:|
  | Hình học | 1,072 | 1,106 |
  | Cấu trúc | 1,073 | 1,102 |
  | Landmark | 1,089 | 1,141 |
  | Hình học + landmark | **1,121** | **1,158** |
  | Tất cả | 1,120 | 1,149 |

- **Nhận xét:** landmark là nhóm mạnh nhất; thêm cấu trúc không giúp. Đủ để chỉ dùng 8 landmark + hình học.
- **Quyết định:** giữ toàn bộ đặc trưng trong pipeline nhưng kết luận rõ nhóm nào đóng góp.

## E5 – Selective prediction

- **Ngày:** 18/11/2026
- **Cấu hình:** xác suất ngoài fold (Random Forest), τ = 0,40…0,99; fallback Dijkstra và Bidirectional
- **Lệnh:** `python ml/selective.py --model ml/models/da_nang --features ... --proba-file ml/models/da_nang/oof_proba.csv`
- **Kết quả tiêu biểu (Đà Nẵng):**

  | Fallback | τ | Coverage | Speedup vs fallback | Regret | p95 chậm thêm |
  |---|---:|---:|---:|---:|---:|
  | Dijkstra | 0,40 | 96,0% | 1,493 | 15,3% | 0,064 ms |
  | Dijkstra | 0,50 | 65,5% | 1,366 | 26,9% | 0,000 ms |
  | Bidirectional | 0,40 | 96,0% | 1,122 | 14,0% | 0,338 ms |
  | Bidirectional | 0,50 | 65,5% | 1,115 | 13,8% | 0,121 ms |

- **Nhận xét:** RF cho xác suất "mềm" nên coverage giảm nhanh theo τ; fallback Dijkstra làm con số speedup đẹp nhưng thực chất đắt hơn; fallback Bidirectional trung thực hơn.
- **Quyết định:** giữ; báo cáo cả hai fallback.

## E6 – Chi phí suy luận và ONNX

- **Ngày:** 18/11/2026
- **Cấu hình:** đo `predict_proba` một dòng bằng scikit-learn; export ONNX bằng skl2onnx và đo bằng onnxruntime
- **Kết quả:**
  - Trích đặc trưng: ~3 µs/truy vấn
  - scikit-learn một dòng: 28–70 ms (overhead gọi hàm, không phải tính toán cây); theo lô 1.000 dòng: 36 µs/dòng
  - ONNX một dòng: 39,8 µs (ĐN), 41,6 µs (HN); trùng khớp 100% với scikit-learn
  - Overhead ONNX = 5,5–5,7% runtime tìm đường trung vị
- **Nhận xét:** serving bằng scikit-learn từng dòng là không khả thi; ONNX là đường triển khai.
- **Quyết định:** API dùng ONNX, fallback về joblib nếu thiếu onnxruntime.

## E7 – Demo end-to-end

- **Ngày:** 18/11/2026
- **Cấu hình:** FastAPI + Vite + MapLibre, bản đồ offline từ GeoJSON, binary C++ gọi qua subprocess
- **Kết quả:** truy vấn ấm cache 150–180 ms; lần đầu ~0,9 s; SQLite ghi lại mỗi dự đoán (`prediction`)
- **Nhận xét:** đáp ứng mục tiêu demo dưới 3 giây; bản đồ không cần tile server nên chạy offline.
