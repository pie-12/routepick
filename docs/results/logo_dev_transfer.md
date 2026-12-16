# Kết quả chuyển giao LOGO (`Z0 / F100 / F+`) — `V2` + `mlp`

- **Đồ thị:** `da_nang, ha_noi, ha_noi_big, vn_north, hai_phong, hue, ho_chi_minh` · **Tập chấm:** `dev` · **Cost-sensitive:** `False`
- **Pilot seed:** `5` · **Model seed:** `42` · **Commit:** `b834602212`

| Đồ thị đích | B_dev | Z0 (B_hat) | F100 (B_hat) | F+(100) | F+(300) | F+(1000) | F+(2000) | Trong-đồ-thị |
|---|---|---|---| ---: | ---: | ---: | ---: |---:|
| da_nang | bidir | 0.939 (`bidir`) | 0.937 (`bidir`) | 0.933 | 0.940 | 0.942 | 0.960 | 0.979 |
| ha_noi | bidir | 0.948 (`astar`) | 0.987 (`bidir`) | 0.986 | 0.999 | 1.000 | 1.003 | 1.010 |
| ha_noi_big | astar | 1.022 (`bidir`) | 1.110 (`astar`) | 1.104 | 1.105 | 1.086 | 1.079 | 1.099 |
| vn_north | astar | 1.001 (`bidir`) | 1.035 (`astar`) | 1.034 | 1.050 | 1.045 | 1.048 | 1.044 |
| hai_phong | bidir | 0.932 (`bidir`) | 0.932 (`bidir`) | 0.961 | 0.971 | 0.971 | 0.971 | 0.969 |
| hue | bidir | 0.975 (`bidir`) | 0.975 (`bidir`) | 0.971 | 0.982 | 0.986 | 0.984 | 0.981 |
| ho_chi_minh | bidir | 1.007 (`astar`) | 1.008 (`astar`) | 1.031 | 1.024 | 1.028 | 1.036 | 1.029 |
| **Trung bình** | — | **0.975** | **0.998** | 1.003 | 1.010 | 1.008 | 1.012 | **1.016** |
