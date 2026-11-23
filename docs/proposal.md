# ĐỀ CƯƠNG ĐỒ ÁN CHUYÊN NGÀNH 2

**Tên đề tài:** Xây dựng hệ thống chọn thuật toán tìm đường theo từng truy vấn trên mạng đường Việt Nam (RoutePick)

**Sinh viên:** Nguyễn Tùng Lâm – 23IT138
**Nhóm:** Nguyễn Tùng Lâm (23IT138) + Đàm Thanh Phượng (23IT219)
**Lớp:** 23JIT
**GVHD:** TS. Đặng Đại Thọ
**Ngày:** 29/10/2026

---

## 1. Đặt vấn đề

Trong các ứng dụng bản đồ, không có một thuật toán tìm đường nào nhanh nhất cho mọi truy vấn:
Dijkstra ổn định nhưng duyệt rộng; A* nhanh khi heuristic sát; Bidirectional Dijkstra nhanh với
truy vấn trung bình nhưng có overhead. Các thư viện định tuyến thường chọn một thuật toán mặc định
hoặc dùng luật đơn giản, bỏ phí sự khác biệt về hiệu năng giữa các truy vấn.

## 2. Mục tiêu

Xây dựng một nền tảng benchmark + chọn thuật toán tìm đường theo từng truy vấn trên mạng đường
Việt Nam, với:

- 3 thuật toán: Dijkstra, A*, Bidirectional Dijkstra.
- Một mô hình ML nhẹ chọn thuật toán nhanh nhất cho mỗi cặp source–target.
- Đánh giá cross-city: train ở Đà Nẵng, test ở Hà Nội.
- Cơ chế selective prediction: không chắc thì fallback Dijkstra.
- Web demo + cơ sở dữ liệu + báo cáo.

## 3. Câu hỏi nghiên cứu

1. Mô hình per-query có chọn đúng thuật toán nhanh hơn baseline cố định không?
2. Feature nào của đồ thị/truy vấn quyết định thuật toán nhanh nhất?
3. Train ở Đà Nẵng có chuyển được sang Hà Nội không?
4. Selective prediction có giữ được phần lớn speedup mà vẫn giới hạn worst-case không?

## 4. Phương pháp

- **Dữ liệu:** OSM drive graph cho Đà Nẵng và Hà Nội; 1.000 truy vấn/thành phố, phân tầng theo khoảng cách.
- **Nhãn:** chạy 3 thuật toán, đo runtime (median 3–5 lần), nhãn = thuật toán nhanh nhất.
- **Feature:** graph (n, m, density, degree, clustering), query (Euclidean, degree, tỉ lệ khoảng cách),
  algorithm-specific (chất lượng heuristic A*).
- **Model:** Logistic Regression, Random Forest, HistGradientBoosting, MLP.
- **Baseline:** luôn Dijkstra/A*/Bidirectional, rule-based, oracle.
- **Metric:** top-1 accuracy, mean speedup, regret, coverage, worst-case slowdown.
- **Selective:** threshold τ; nếu confidence < τ → fallback Dijkstra; vẽ risk–coverage.

## 5. Dữ liệu

- OpenStreetMap (ODbL), tải qua OSMnx/Geofabrik.
- Đà Nẵng: ~20–40k node; Hà Nội: subset ~30k node nếu full quá nặng.
- Truy vấn tự sinh, seed cố định; không cần gán nhãn tay.
- Kết quả benchmark lưu CSV/SQLite.

## 6. Kết quả dự kiến

- Bộ benchmark tái lập cho 2 thành phố.
- Bảng so sánh 4 model × 5 baseline.
- Phân tích cross-city + risk–coverage.
- Web demo: chọn 2 điểm, chạy 3 thuật toán, hiện runtime + model choice + explanation.
- Báo cáo 20+ trang, slide tiếng Anh.

## 7. Kế hoạch

| Tuần | Thời gian | Việc chính |
|---|---|---|
| 0 | 29/10–01/11 | Chốt đề tài; repo; graph Đà Nẵng; 3 thuật toán |
| 1 | 02/11–08/11 | 1.000 query; benchmark; feature |
| 2 | 09/11–15/11 | Train model; cross-city; selective |
| 3 | 16/11–22/11 | Web demo + DB; report draft |
| 4 | 23/11–30/11 | Report, slide, video, nộp |

## 8. Rủi ro và giảm thiểu

- **Runtime noise:** C++, warm-up, median, cùng máy.
- **Graph lớn:** subset Hà Nội; cache GraphML.
- **Model không thắng baseline:** báo cáo trung thực; rule-based fallback; vẫn có benchmark/demo.
- **Cross-city kém:** phân tích distribution shift; fine-tune.
- **Thời gian:** cut list trong `KE_HOACH_RoutePick.md`.

## 9. Tài liệu tham khảo

- Rice, J. R. (1976). The algorithm selection problem.
- Kerschke, P. et al. (2019). Automated Algorithm Selection: Survey and Perspectives.
- SATzilla, ASlib.
- xAI-for-SPP (GitHub, 2025): benchmark shortest path + SHAP + ML per graph.
- OSRM, GraphHopper, pgRouting docs.
