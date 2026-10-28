# Experiments log – RoutePick

Ghi lại mọi thí nghiệm để tái lập và viết báo cáo.

## Template

### EYYMMDD-XX – Tên thí nghiệm

- **Ngày:**
- **Commit:**
- **Dữ liệu:** file + hash
- **Cấu hình:** model, feature, threshold
- **Lệnh chạy:**
- **Kết quả:** accuracy / speedup / regret / coverage
- **Nhận xét:**
- **Quyết định:** giữ / bỏ / thử lại

---

## E2601-01 – Baseline benchmark Đà Nẵng

- **Ngày:** TODO
- **Commit:** TODO
- **Dữ liệu:** `data/benchmarks/da_nang_runs.csv`
- **Cấu hình:** Dijkstra / A* / Bidirectional, 3 runs
- **Kết quả:** TODO
- **Nhận xét:** TODO

## E2601-02 – Train within-city

- **Ngày:** TODO
- **Commit:** TODO
- **Dữ liệu:** `data/processed/da_nang_features.csv`
- **Cấu hình:** LogReg / RF / HistGB, 5-fold
- **Kết quả:** TODO
- **Nhận xét:** TODO

## E2601-03 – Cross-city Đà Nẵng → Hà Nội

- **Ngày:** TODO
- **Commit:** TODO
- **Dữ liệu:** train Đà Nẵng, test Hà Nội
- **Kết quả:** TODO
- **Nhận xét:** TODO

## E2601-04 – Selective prediction

- **Ngày:** TODO
- **Commit:** TODO
- **Cấu hình:** τ = 0.5 … 0.95
- **Kết quả:** coverage / speedup / worst-case
- **Nhận xét:** TODO
