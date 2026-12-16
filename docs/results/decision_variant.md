# Quyết định biến thể đặc trưng (S04b)

- Nguồn: `docs/results/logo_dev.json`, `docs/results/logo_dev_cs.json` (commit kết quả `a8aa2d7472`). Sinh bởi `python scripts/plot_logo.py decide` lúc 2026-12-16 11:35 (commit mã `b834602212`).
- Đồ thị: `da_nang, ha_noi, ha_noi_big, vn_north, hai_phong, hue, ho_chi_minh` (7 đồ thị trong `ml.graphs.ALL`; `can_tho`, `nha_trang` đã bị S02 loại vì < 25.000 đỉnh, nên trung bình lấy trên số đồ thị này thay vì 9).
- Tiêu chí (đăng ký trước): trung bình net gated 10 km theo `B_dev`, LOGO, họ `mlp`, không cost-sensitive.

## Tiêu chí theo biến thể

| Biến thể | Số cột | Tiêu chí (MLP, không CS) | MLP có CS |
|---|---:|---:|---:|
| V0 | 38 | 0.9219 | 0.9183 |
| V1 | 18 | 0.9760 | 0.9654 |
| V1a | 19 | 0.9820 | 0.9812 |
| V2 | 23 | 0.9987 | 0.9970 |

## Họ mô hình trên biến thể được chọn (không CS)

| Họ | Mean net gộp |
|---|---:|
| logreg | 0.9020 |
| mlp | 0.9987 |
| histgb | 0.9998 |
| rf | 0.9597 |

## Áp dụng quy tắc

1. Quy tắc 1: tiêu chí cao nhất là `V2` (0.9987).
2. Quy tắc 2: không có biến thể nào chênh < 0,005 so với biến thể đứng đầu → không áp dụng.
3. Quy tắc 3: họ tốt nhất trên `V2` là `histgb` (0.9998); MLP 0.9987, chênh 0.0012 ≤ 0,01 → giữ MLP.
4. Quy tắc 4: MLP cost-sensitive trên `V2` = 0.9970, không CS = 0.9987, chênh -0.0016 → không dùng cost-sensitive (ngưỡng ≥ 0,005).

**Quyết định:** `V2` + `mlp`, cost-sensitive = `False`. Quy tắc quyết định: **1**.

## Mô tả thêm (không dùng để chọn)

So sánh `V2` gộp (LOGO) với mô hình trong cùng đồ thị `V0` (5-fold trên dev), MLP, cổng 10 km.

| Đồ thị | B_dev | Net gộp | CI 95% | Net trong-đồ-thị V0 | Hiệu | Oracle |
|---|---|---:|---|---:|---:|---:|
| da_nang | bidir | 0.939 | [0.928; 0.949] | 0.984 | -0.046 | 1.095 |
| ha_noi | bidir | 0.987 | [0.986; 0.987] | 1.009 | -0.023 | 1.108 |
| ha_noi_big | astar | 1.111 | [1.090; 1.131] | 1.102 | +0.009 | 1.193 |
| vn_north | astar | 1.035 | [1.019; 1.053] | 1.057 | -0.022 | 1.109 |
| hai_phong | bidir | 0.932 | [0.923; 0.942] | 0.983 | -0.050 | 1.074 |
| hue | bidir | 0.975 | [0.975; 0.976] | 0.986 | -0.011 | 1.131 |
| ho_chi_minh | bidir | 1.012 | [0.994; 1.030] | 1.070 | -0.058 | 1.217 |

- Số đồ thị net gộp > 1: **3/7** (trong-đồ-thị V0: 4/7).
- Số đồ thị gộp vượt trong-đồ-thị V0: **1/7**.
- Trung bình net gộp 0.9987 so với trong-đồ-thị V0 1.0274; chênh trung bình -0.0287.
- Thua nhiều nhất: `ho_chi_minh` (-0.058).

## Khối JSON cho S08

```json
{
 "variant": "V2",
 "family": "mlp",
 "cost_sensitive": false,
 "criterion_mean_net": 0.99866,
 "n_graphs": 7,
 "notes": "Rule 1; graphs = ml.graphs.ALL (7); best family on dev = histgb."
}
```
