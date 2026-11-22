# Bảng cuối — một pipeline cho mọi quy mô (30 µs không còn dùng; latency đo thật)

Quy ước: % là **thời gian giảm** (1 − 1/speedup). Hybrid = Dijkstra dưới 0,8 km, không gọi model.

## MLP (chi phí quyết định 51 µs/truy vấn)

| Dataset | Đỉnh | Cố định tốt nhất | Net speedup | CI 95% | Tổng giảm | Median | p95 | Oracle | Gap | Top 10% dài nhất |
|---|---:|---|---:|---|---:|---:|---:|---:|---:|---:|
| Da Nang | 24,576 | bidir | 0.947 | [0.939; 0.954] | -5.6% | -0.6% | -3.3% | 1.095 | -56% | nan% |
| Ha Noi | 50,909 | bidir | 0.986 | [0.978; 0.995] | -1.4% | -4.5% | -1.5% | 1.108 | -13% | nan% |
| Ha Noi extended | 116,073 | astar | 1.110 | [1.087; 1.132] | +9.9% | -7.4% | +16.6% | 1.193 | 57% | 117% |
| Northern Vietnam | 297,114 | astar | 1.059 | [1.044; 1.074] | +5.6% | -2.1% | +9.5% | 1.109 | 54% | 108% |

## RF (chi phí quyết định 47 µs/truy vấn)

| Dataset | Đỉnh | Cố định tốt nhất | Net speedup | CI 95% | Tổng giảm | Median | p95 | Oracle | Gap | Top 10% dài nhất |
|---|---:|---|---:|---|---:|---:|---:|---:|---:|---:|
| Da Nang | 24,576 | bidir | 0.954 | [0.945; 0.963] | -4.9% | +2.6% | -3.7% | 1.095 | -49% | nan% |
| Ha Noi | 50,909 | bidir | 0.990 | [0.981; 0.999] | -1.0% | -2.6% | -1.5% | 1.108 | -9% | nan% |
| Ha Noi extended | 116,073 | astar | 1.079 | [1.054; 1.104] | +7.4% | -7.6% | +13.7% | 1.193 | 41% | 156% |
| Northern Vietnam | 297,114 | astar | 1.027 | [1.009; 1.046] | +2.7% | -1.8% | +8.3% | 1.109 | 25% | 252% |

