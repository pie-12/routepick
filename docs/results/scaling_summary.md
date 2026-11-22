# Scaling summary (3,000 queries per dataset)

| Graph | Nodes | Best fixed | Policy | Net speedup | 95% CI | Median vs fixed | p95 vs fixed | Oracle | Gap captured |
|---|---:|---|---|---:|---|---:|---:|---:|---:|
| Da Nang | 24,576 | bidir | mlp+hybrid | 0.992 | [0.985; 1.001] | +6.8% | 2.12 vs 2.09 ms | 1.095 | -8% |
| Ha Noi | 50,909 | bidir | mlp+hybrid | 1.017 | [1.008; 1.026] | +1.9% | 3.87 vs 3.84 ms | 1.108 | 16% |
| Ha Noi extended | 116,073 | astar | histgb | 1.130 | [1.108; 1.152] | -3.2% | 9.70 vs 11.91 ms | 1.193 | 67% |
