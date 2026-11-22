# Scaling — MLP, hai chế độ phủ

| Dataset | Đỉnh | Coverage | Net speedup | Tổng giảm | Median | p95 | Oracle |
|---|---:|---:|---:|---:|---:|---:|---:|
| Da Nang | 24,576 | 93% (toàn bộ) | 0.928 | -7.7% | -3.6% | -4.0% | 1.095 |
| Da Nang | 24,576 | 30% (chỉ truy vấn > 10 km) | 0.975 | -2.5% | +1.2% | -3.9% | 1.095 |
| Ha Noi | 50,909 | 94% (toàn bộ) | 0.973 | -2.8% | -7.2% | -1.9% | 1.108 |
| Ha Noi | 50,909 | 30% (chỉ truy vấn > 10 km) | 1.003 | +0.3% | +0.2% | -1.9% | 1.108 |
| Ha Noi extended | 116,073 | 94% (toàn bộ) | 1.107 | +9.7% | -9.5% | +16.4% | 1.193 |
| Ha Noi extended | 116,073 | 30% (chỉ truy vấn > 10 km) | 1.099 | +9.0% | -0.7% | +14.6% | 1.193 |
| Northern Vietnam | 297,114 | 98% (toàn bộ) | 1.057 | +5.4% | -2.7% | +9.5% | 1.109 |
| Northern Vietnam | 297,114 | 49% (chỉ truy vấn > 10 km) | 1.056 | +5.3% | -0.9% | +9.5% | 1.109 |
