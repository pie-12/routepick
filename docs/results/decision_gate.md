# Quyết định cổng chi phí (S07)

- **Nguồn:** `docs/results/gate_dev.json` (commit `9ed3b72fd52e1df91d6fd78becc72236eb6392bb`, sinh lúc `2026-12-16T11:59:33+0700`).
- **Mô hình phân loại cơ sở:** LOGO `V2 + mlp`, `cost_sensitive = False` trên 7 đồ thị hoạt động trong `ml.graphs.ALL` (21,000 truy vấn `dev`).
- **Chi phí cổng đo thực nghiệm (`timeit` 10.000 lần, 1 dòng, trong khoá `bench-start/bench-end S07`):**
  - `G2` (`predict_logT` + so ngưỡng `θ`): **`2.953 µs`** (ngưỡng tối đa 5,0 µs → ĐẠT).
  - `G3` (hồi quy mức tiết kiệm `ĝ(x) > c`): **`2.288 µs`** (ngưỡng tối đa 5,0 µs → ĐẠT).

## Kiểm định quy tắc chấp nhận (đăng ký trước)

Quy tắc: thay `G1` (10 km) bằng `G2` hoặc `G3` chỉ khi trên toàn bộ truy vấn gộp của các đồ thị `dev`, hiệu `net_G - net_G1` (bootstrap ghép cặp 2.000 lần, `seed = 7`) có **CI 95% không chứa 0** (cận dưới > 0) **và** trung bình **`≥ +0,005`**.

| Ứng viên | Chi phí cổng (µs) | Net gộp | Net `G1` | Hiệu `net_G - net_G1` | CI 95% (2.000 bootstrap, seed 7) | Hiệu TB theo đồ thị (CI 95%) | Kết luận quy tắc |
|---|---:|---:|---:|---:|---|---|---|
| `G2-pooled` (zero-shot) | 2.953 | 1.0369 | 1.0300 | +0.0069 | [+0.0056; +0.0084] | +0.0172 [+0.0151; +0.0193] | ĐẠT |
| `G3` (tiết kiệm tuyến tính) | 2.288 | 1.0257 | 1.0300 | -0.0044 | [-0.0059; -0.0028] | -0.0128 [-0.0144; -0.0112] | KHÔNG ĐẠT |
| `G2-own` (tham khảo, CV dev đích) | 2.953 | 1.0382 | 1.0300 | +0.0082 | [+0.0067; +0.0099] | +0.0239 [+0.0217; +0.0263] | Tham khảo (cần dev đích) |

**Quyết định:** Chọn **`G2`**.

## Khối JSON cho S08

```json
{
  "gate": "G2",
  "gate_variant": "G2_pooled",
  "gate_cost_us": 2.9532,
  "rule_met": true,
  "mean_diff_net": 0.006932,
  "ci": [
    0.005629,
    0.008373
  ],
  "columns": [
    "log_euclidean",
    "lb_over_euclid",
    "s_lm1_over_euclid",
    "g_log_n",
    "g_lbtight",
    "g_oneway_share",
    "g_mean_edge_len"
  ],
  "coef": [
    1.4884706306748412,
    0.10962634655576742,
    0.10962634655574582,
    0.4688799224658938,
    -0.1554182907451082,
    0.10098379014189414,
    -0.10962425498476594
  ],
  "intercept": -0.5579469609280449,
  "mean": [
    8.6668501686596,
    1.3379219161836908,
    1.3379219161836908,
    11.003680891829504,
    1.1936686176097846,
    0.056522884576791284,
    107.09736312142789
  ],
  "scale": [
    1.2125838485814824,
    0.726823373168965,
    0.726823373168965,
    0.8511455984592798,
    0.02575391111271544,
    0.019509595717490738,
    16.21772170271387
  ],
  "theta_rule": {
    "formula": "c_ms / (phi_hat * h_hat) if (phi_hat > 0 and h_hat > 0) else inf",
    "c_ms": 0.051,
    "pooled_phi_hat": 0.2801681124627707,
    "pooled_h_hat": 0.11536563381387221,
    "pooled_theta_ms": 1.577883793226751
  }
}
```
