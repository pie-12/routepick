# Ablation nhóm đặc trưng v2 (đầy đủ 38 cột)

- **Nhóm:** `geometry` (6), `graph` (10), `landmark` (22: `lm_1..lm_16` + 6 cột tổng hợp), `all` (38)
- **Mô hình:** `HistGradientBoostingClassifier` · **CV:** `5-fold Stratified` (`seed=42`)
- **Đồ thị:** `da_nang, ha_noi, ha_noi_big, vn_north, hai_phong, hue, ho_chi_minh` · **Commit:** `a8aa2d7472`

| Đồ thị | Tổ hợp nhóm | Số cột | Accuracy | Macro-F1 | Mean Speedup (policy_metrics) | Mean Regret | Net Gated 10 km |
|---|---|---:|---:|---:|---:|---:|---:|
| da_nang | geometry | 6 | 0.5450 | 0.4938 | 1.0411 | 0.1903 | 0.956 |
| da_nang | graph | 10 | 0.5477 | 0.4903 | 1.0375 | 0.1899 | 0.959 |
| da_nang | landmark | 22 | 0.6007 | 0.5429 | 1.0796 | 0.1412 | 0.978 |
| da_nang | geometry+graph | 16 | 0.5673 | 0.5008 | 1.0538 | 0.1681 | 0.965 |
| da_nang | geometry+landmark | 28 | 0.6437 | 0.6008 | 1.0956 | 0.1178 | 0.992 |
| da_nang | graph+landmark | 32 | 0.6137 | 0.5574 | 1.0841 | 0.1336 | 0.981 |
| da_nang | all | 38 | 0.6530 | 0.6049 | 1.1020 | 0.1091 | 0.988 |
| ha_noi | geometry | 6 | 0.5027 | 0.5091 | 1.0688 | 0.1989 | 0.962 |
| ha_noi | graph | 10 | 0.5347 | 0.5395 | 1.0849 | 0.1737 | 0.971 |
| ha_noi | landmark | 22 | 0.6043 | 0.6045 | 1.1251 | 0.1221 | 1.004 |
| ha_noi | geometry+graph | 16 | 0.5303 | 0.5364 | 1.0839 | 0.1710 | 0.978 |
| ha_noi | geometry+landmark | 28 | 0.6107 | 0.6135 | 1.1280 | 0.1167 | 1.011 |
| ha_noi | graph+landmark | 32 | 0.6117 | 0.6100 | 1.1283 | 0.1166 | 1.002 |
| ha_noi | all | 38 | 0.6157 | 0.6156 | 1.1330 | 0.1106 | 1.013 |
| ha_noi_big | geometry | 6 | 0.8147 | 0.4363 | 1.0048 | 0.0744 | 1.045 |
| ha_noi_big | graph | 10 | 0.8203 | 0.4247 | 1.0083 | 0.0635 | 1.054 |
| ha_noi_big | landmark | 22 | 0.8923 | 0.6031 | 1.0392 | 0.0227 | 1.103 |
| ha_noi_big | geometry+graph | 16 | 0.8300 | 0.4336 | 1.0116 | 0.0565 | 1.057 |
| ha_noi_big | geometry+landmark | 28 | 0.8963 | 0.6087 | 1.0403 | 0.0211 | 1.108 |
| ha_noi_big | graph+landmark | 32 | 0.8893 | 0.5958 | 1.0392 | 0.0224 | 1.104 |
| ha_noi_big | all | 38 | 0.8950 | 0.6137 | 1.0403 | 0.0201 | 1.107 |
| vn_north | geometry | 6 | 0.8067 | 0.4826 | 1.0013 | 0.0472 | 1.023 |
| vn_north | graph | 10 | 0.8153 | 0.4471 | 1.0020 | 0.0453 | 1.015 |
| vn_north | landmark | 22 | 0.8387 | 0.5128 | 1.0148 | 0.0293 | 1.037 |
| vn_north | geometry+graph | 16 | 0.8340 | 0.4757 | 1.0088 | 0.0338 | 1.038 |
| vn_north | geometry+landmark | 28 | 0.8580 | 0.5499 | 1.0195 | 0.0227 | 1.051 |
| vn_north | graph+landmark | 32 | 0.8490 | 0.5311 | 1.0175 | 0.0258 | 1.044 |
| vn_north | all | 38 | 0.8590 | 0.5370 | 1.0210 | 0.0212 | 1.058 |
| hai_phong | geometry | 6 | 0.6153 | 0.4833 | 1.0377 | 0.1899 | 0.923 |
| hai_phong | graph | 10 | 0.6510 | 0.5156 | 1.0581 | 0.1511 | 0.943 |
| hai_phong | landmark | 22 | 0.7003 | 0.5902 | 1.0829 | 0.1149 | 0.975 |
| hai_phong | geometry+graph | 16 | 0.6673 | 0.5257 | 1.0622 | 0.1470 | 0.945 |
| hai_phong | geometry+landmark | 28 | 0.7187 | 0.6157 | 1.0939 | 0.1005 | 0.983 |
| hai_phong | graph+landmark | 32 | 0.7180 | 0.6034 | 1.0926 | 0.1027 | 0.980 |
| hai_phong | all | 38 | 0.7323 | 0.6258 | 1.1006 | 0.0919 | 0.984 |
| hue | geometry | 6 | 0.5087 | 0.4660 | 1.0387 | 0.2406 | 0.949 |
| hue | graph | 10 | 0.5320 | 0.4834 | 1.0479 | 0.2231 | 0.951 |
| hue | landmark | 22 | 0.6020 | 0.5568 | 1.0841 | 0.1694 | 0.968 |
| hue | geometry+graph | 16 | 0.5613 | 0.5135 | 1.0620 | 0.1997 | 0.965 |
| hue | geometry+landmark | 28 | 0.6210 | 0.5770 | 1.0982 | 0.1546 | 0.985 |
| hue | graph+landmark | 32 | 0.6237 | 0.5778 | 1.0980 | 0.1553 | 0.984 |
| hue | all | 38 | 0.6333 | 0.5855 | 1.1040 | 0.1459 | 0.994 |
| ho_chi_minh | geometry | 6 | 0.5310 | 0.4895 | 1.1809 | 0.2032 | 1.038 |
| ho_chi_minh | graph | 10 | 0.5187 | 0.4762 | 1.1815 | 0.2001 | 0.976 |
| ho_chi_minh | landmark | 22 | 0.5980 | 0.5528 | 1.2155 | 0.1538 | 1.042 |
| ho_chi_minh | geometry+graph | 16 | 0.5607 | 0.5125 | 1.2014 | 0.1752 | 1.045 |
| ho_chi_minh | geometry+landmark | 28 | 0.6313 | 0.5863 | 1.2393 | 0.1212 | 1.081 |
| ho_chi_minh | graph+landmark | 32 | 0.6160 | 0.5602 | 1.2254 | 0.1389 | 1.048 |
| ho_chi_minh | all | 38 | 0.6453 | 0.5929 | 1.2436 | 0.1154 | 1.080 |
