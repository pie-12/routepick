# Holdout (một lần, cấu hình đóng băng: MLP + cổng 10 km, 51 µs)

| Dataset | n | Baseline | Coverage | Net speedup | CI 95% | Tổng giảm | Median | p95 | Oracle | Gap |
|---|---:|---|---:|---:|---|---:|---:|---:|---:|---:|
| Da Nang | 2000 | bidir | 30% | 0.991 | [0.984; 0.999] | -0.9% | +0.5% | -2.9% | 1.104 | -8% |
| Ha Noi | 2000 | bidir | 30% | 1.005 | [0.996; 1.014] | +0.5% | +3.0% | -2.2% | 1.104 | 5% |
| Ha Noi extended | 2000 | astar | 30% | 1.089 | [1.063; 1.115] | +8.2% | -0.4% | +12.3% | 1.211 | 42% |
| Northern Vietnam | 2000 | astar | 49% | 1.066 | [1.046; 1.087] | +6.2% | -0.1% | +9.2% | 1.122 | 54% |

## Theo tầng khoảng cách (bản gated)

| Dataset | Tầng | n | Net speedup | Tổng giảm | Median |
|---|---|---:|---:|---:|---:|
| Da Nang | near | 600 | 1.000 | +0.0% | +0.0% |
| Da Nang | mid | 800 | 1.000 | +0.0% | +0.0% |
| Da Nang | far | 600 | 0.987 | -1.3% | -2.2% |
| Ha Noi | near | 600 | 1.000 | +0.0% | +0.0% |
| Ha Noi | mid | 800 | 1.000 | +0.0% | +0.0% |
| Ha Noi | far | 600 | 1.007 | +0.7% | -0.7% |
| Ha Noi extended | near | 600 | 1.000 | +0.0% | +0.0% |
| Ha Noi extended | mid | 800 | 1.000 | +0.0% | +0.0% |
| Ha Noi extended | far | 600 | 1.110 | +9.9% | -0.7% |
| Northern Vietnam | near | 208 | 1.000 | +0.0% | +0.0% |
| Northern Vietnam | mid | 815 | 1.000 | +0.0% | +0.0% |
| Northern Vietnam | far | 977 | 1.073 | +6.8% | -0.7% |
