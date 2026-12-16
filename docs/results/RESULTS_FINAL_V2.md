# KẾT QUẢ ĐÁNH GIÁ CUỐI V2 — RoutePick (`hold2` & `hold2u`)

**Nguồn số liệu duy nhất của đợt hoàn thiện v2.** Toàn bộ kết quả dưới đây được sinh tất định trong **đúng một lần chạy** sau mốc đóng băng `freeze-v2` (`ml/freeze_v2.json`), không tinh chỉnh bất kỳ siêu tham số, tập đặc trưng, quy tắc cổng hay ngưỡng quyết định nào trên tập đánh giá cuối (`D13`). Mọi kết quả — bao gồm cả các vùng đô thị và tổ hợp có `net <= 1` — đều được báo cáo nguyên văn (`D14`).

- **Lệnh sinh duy nhất:** `python scripts/final_eval_v2.py` (cấu hình: `ml/freeze_v2.json`).
- **Commit Git khi chạy:** `c25db13160c0137b62edfb1fedfee8a0755cfc2a` · **Thời điểm sinh:** `2026-12-17T00:28:23+0700` · **Thời lượng:** `222,8 s`.
- **Cấu hình đóng băng v2:** Biến thể **`V2`** (`23` đặc trưng), mô hình **`MLP 64–32`** (`StandardScaler`, `cost_sensitive = false`, `seed = 42`), cổng tuyến tính **`G2` (`G2_pooled`**, $\theta = 1,5779\text{ ms}$), chi phí mô hình + trích đặc trưng **`108,8347 µs/lần mở cổng`**, chi phí tính cổng **`3,095 µs/truy vấn`** (`D8`).
- **Quy tắc hai baseline (`D6`):** `B_dev` là thuật toán cố định có tổng thời gian nhỏ nhất trên tập `dev` (được hệ thống thực thi khi đóng cổng); `B_hold` là thuật toán cố định có tổng thời gian nhỏ nhất trên chính tập đang chấm (`hold2` hoặc `hold2u`). **Headline v2 bảo thủ** = $\min(\text{net}(B_{\text{dev}}),\ \text{net}(B_{\text{hold}}))$.
- **Tập đồ thị (`D1`):** 9 vùng đô thị cắt theo bbox được khảo sát trong `ml/graphs.py`, trong đó **7 vùng hoạt động** đạt ngưỡng $\ge 25.000$ đỉnh (`da_nang`, `ha_noi`, `ha_noi_big`, `vn_north`, `hai_phong`, `hue`, `ho_chi_minh`) và **2 vùng nhỏ bị loại từ S02** (`can_tho` `17.204` đỉnh, `nha_trang` `18.505` đỉnh).

---

## 1. Kiểm tra tái hiện kết quả v1 đóng băng trên `hold1`

*Nguồn:* `RESULTS_FINAL_V2.json:section1_v1_reproduction` · *Lệnh sinh:* `python scripts/final_eval_v2.py` (gọi `ml.pooled.verify_v1_hold1`, cấu hình v1: `V0` 38 cột, cổng 10 km, `51 µs`).

| Vùng đô thị (`OLD`) | v1 đóng băng | Tái hiện S10 | Độ lệch `|Δ|` | Dung sai `±0,002` | `B_dev` | `B_hold1` | Net v1 so với `B_hold1` | CI 95% (`B_dev`) |
|---|---:|---:|---:|---|---|---|---:|---|
| `da_nang` (Da Nang) | 0,991 | **0,991** | 0,00000 | ĐẠT | `bidir` | `bidir` | 0,991 | [0,984; 0,999] |
| `ha_noi` (Ha Noi) | 1,005 | **1,005** | 0,00000 | ĐẠT | `bidir` | `bidir` | 1,005 | [0,996; 1,014] |
| `ha_noi_big` (Ha Noi extended) | 1,089 | **1,089** | 0,00000 | ĐẠT | `astar` | `bidir` | 1,048 | [1,063; 1,115] |
| `vn_north` (Northern Vietnam) | 1,066 | **1,066** | 0,00000 | ĐẠT | `astar` | `astar` | 1,066 | [1,046; 1,087] |

---

## 2. Kết quả chính trên `hold2` và `hold2u` (Mô hình trong cùng đồ thị, 3 thuật toán)

### 2.1. Bảng tổng hợp headline bảo thủ nhất cho toàn bộ 9 vùng đô thị

*Nguồn:* `RESULTS_FINAL_V2.json:section2_within_graph` · *Lệnh sinh:* `python scripts/final_eval_v2.py`.

| Vùng đô thị | Số đỉnh | v1 (`hold1`) | `B_dev` / `B_hold2` | Headline `hold2` (bảo thủ) | CI 95% (`hold2`) | Headline `hold2u` (uniform) | CI 95% (`hold2u`) | Kết luận `hold2` |
|---|---:|---:|---|---:|---|---:|---|---|
| `da_nang` | 24.576 | 0,991 | `bidir` / `bidir` | **0,997** | [0,993; 1,003] | **0,994** | [0,990; 0,999] | net ≤ 1 |
| `ha_noi` | 50.909 | 1,005 | `bidir` / `bidir` | **0,994** | [0,988; 1,000] | **0,990** | [0,982; 0,998] | net ≤ 1 |
| `ha_noi_big` | 116.073 | 1,089 | `astar` / `bidir` | **1,040** | [1,025; 1,056] | **1,070** | [1,054; 1,085] | **net > 1 (CI dưới > 1)** |
| `vn_north` | 297.114 | 1,066 | `astar` / `astar` | **1,028** | [1,012; 1,045] | **1,051** | [1,029; 1,072] | **net > 1 (CI dưới > 1)** |
| `hai_phong` | 30.513 | — | `bidir` / `bidir` | **0,979** | [0,975; 0,982] | **0,982** | [0,981; 0,984] | net ≤ 1 |
| `hue` | 26.075 | — | `bidir` / `bidir` | **0,983** | [0,981; 0,985] | **0,982** | [0,979; 0,985] | net ≤ 1 |
| `ho_chi_minh` | 82.451 | — | `bidir` / `bidir` | **1,041** | [1,020; 1,061] | **1,046** | [1,023; 1,069] | **net > 1 (CI dưới > 1)** |
| `can_tho` | 17.204 | — | — | — | — | — | — | *Loại ở S02 (< 25.000 đỉnh sau khi mở rộng bbox +0,05 độ)* |
| `nha_trang` | 18.505 | — | — | — | — | — | — | *Loại ở S02 (< 25.000 đỉnh sau khi mở rộng bbox +0,05 độ)* |

- **Danh sách đồ thị có `net > 1` với cận dưới CI 95% > 1 trên `hold2` (bảo thủ):** `ha_noi_big`, `vn_north`, `ho_chi_minh` (**3/7** đồ thị hoạt động).
- **Danh sách đồ thị có điểm ước lượng `net > 1` trên `hold2` (bảo thủ):** `ha_noi_big`, `vn_north`, `ho_chi_minh` (**3/7**); trên `hold2u`: `ha_noi_big`, `vn_north`, `ho_chi_minh` (**3/7**, CI dưới > 1: `ha_noi_big`, `vn_north`, `ho_chi_minh`).
- **Danh sách đồ thị có `net ≤ 1` trên `hold2` (bảo thủ):** `da_nang`, `ha_noi`, `hai_phong`, `hue` (**4/7**).
- **Trung bình 7 đồ thị hoạt động:** `hold2` headline = **`1,009`** (theo `B_dev`: `1,020`, theo `B_hold`: `1,009`); `hold2u` headline = **`1,016`** (theo `B_dev`: `1,021`).

### 2.2. Chi tiết trên tập `hold2` (2.000 truy vấn phân tầng 30/40/30, seed 3031)

*Nguồn:* `RESULTS_FINAL_V2.json:section2_within_graph.hold2` · *Lệnh sinh:* `python scripts/final_eval_v2.py`.

| Đồ thị | v1 | `B_dev` | Net (`B_dev`) | `B_hold` | Net (`B_hold`) | **Headline** | CI 95% (headline) | Median Δ% | p95 Δ% | W / T / L | Oracle | Coverage |
|---|---:|---|---:|---|---:|---:|---|---:|---:|---|---:|---:|
| `da_nang` | 0,991 | `bidir` | 0,997 | `bidir` | 0,997 | **0,997** | [0,993; 1,003] | +0,47% | -2,61% | 7/0/1993 | 1,112 | 4,0% |
| `ha_noi` | 1,005 | `bidir` | 0,994 | `bidir` | 0,994 | **0,994** | [0,988; 1,000] | -0,44% | -1,01% | 53/0/1947 | 1,106 | 20,5% |
| `ha_noi_big` | 1,089 | `astar` | 1,117 | `bidir` | 1,040 | **1,040** | [1,025; 1,056] | +5,74% | -2,08% | 1212/0/788 | 1,142 | 36,1% |
| `vn_north` | 1,066 | `astar` | 1,028 | `astar` | 1,028 | **1,028** | [1,012; 1,045] | -5,87% | +4,38% | 135/0/1865 | 1,104 | 73,6% |
| `hai_phong` | — | `bidir` | 0,979 | `bidir` | 0,979 | **0,979** | [0,975; 0,982] | -1,11% | -5,15% | 0/0/2000 | 1,090 | 6,3% |
| `hue` | — | `bidir` | 0,983 | `bidir` | 0,983 | **0,983** | [0,981; 0,985] | -0,94% | -4,44% | 1/0/1999 | 1,140 | 8,2% |
| `ho_chi_minh` | — | `bidir` | 1,041 | `bidir` | 1,041 | **1,041** | [1,020; 1,061] | +4,12% | -1,86% | 380/0/1620 | 1,223 | 38,8% |

### 2.3. Chi tiết trên tập `hold2u` (1.000 truy vấn ngẫu nhiên đều uniform, seed 3032)

*Nguồn:* `RESULTS_FINAL_V2.json:section2_within_graph.hold2u` · *Lệnh sinh:* `python scripts/final_eval_v2.py`.

| Đồ thị | v1 | Cơ cấu `near/mid/far` | `B_dev` | Net (`B_dev`) | `B_hold` | Net (`B_hold`) | **Headline** | CI 95% (headline) | Median Δ% | p95 Δ% | W / T / L | Oracle | Coverage |
|---|---:|---|---|---:|---|---:|---:|---|---:|---:|---|---:|---:|
| `da_nang` | 0,991 | 42/525/433 | `bidir` | 0,994 | `bidir` | 0,994 | **0,994** | [0,990; 0,999] | -0,54% | -1,08% | 5/0/995 | 1,102 | 5,9% |
| `ha_noi` | 1,005 | 25/302/673 | `bidir` | 0,990 | `bidir` | 0,990 | **0,990** | [0,982; 0,998] | -0,34% | -1,43% | 56/0/944 | 1,101 | 48,4% |
| `ha_noi_big` | 1,089 | 6/151/843 | `astar` | 1,103 | `bidir` | 1,070 | **1,070** | [1,054; 1,085] | +13,80% | -0,83% | 529/0/471 | 1,152 | 86,3% |
| `vn_north` | 1,066 | 3/57/940 | `astar` | 1,051 | `astar` | 1,051 | **1,051** | [1,029; 1,072] | -1,48% | +14,11% | 102/0/898 | 1,120 | 97,7% |
| `hai_phong` | — | 18/265/717 | `bidir` | 0,982 | `bidir` | 0,982 | **0,982** | [0,981; 0,984] | -0,51% | -3,38% | 0/0/1000 | 1,083 | 15,2% |
| `hue` | — | 24/279/697 | `bidir` | 0,982 | `bidir` | 0,982 | **0,982** | [0,979; 0,985] | -0,84% | -3,56% | 2/0/998 | 1,156 | 21,2% |
| `ho_chi_minh` | — | 19/302/679 | `bidir` | 1,046 | `bidir` | 1,046 | **1,046** | [1,023; 1,069] | +18,41% | -5,32% | 362/0/638 | 1,221 | 73,5% |

### 2.4. Đối chiếu song song `v1 (hold1)` ↔ `v2 (hold2 & hold2u)` trên 4 đồ thị cũ

*Nguồn:* `RESULTS_FINAL_V2.json:section2_within_graph.legacy_v1_vs_v2` · *Lệnh sinh:* `python scripts/final_eval_v2.py`.

| Đồ thị (`OLD`) | v1 (`hold1`, `B_dev`, 51 µs, G1) | v1 so với `B_hold1` | `hold2` theo `B_dev` (108,8 µs, G2) | `hold2` theo `B_hold2` | **Headline `hold2`** | **Headline `hold2u`** | Chẩn đoán `hold2` nếu 51 µs + G2 (`B_dev`) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `da_nang` (24.576) | 0,991 (`bidir`) | 0,991 (`bidir`) | 0,997 (`bidir`) | 0,997 (`bidir`) | **0,997** [0,993; 1,003] | **0,994** [0,990; 0,999] | 1,000 |
| `ha_noi` (50.909) | 1,005 (`bidir`) | 1,005 (`bidir`) | 0,994 (`bidir`) | 0,994 (`bidir`) | **0,994** [0,988; 1,000] | **0,990** [0,982; 0,998] | 1,002 |
| `ha_noi_big` (116.073) | 1,089 (`astar`) | 1,048 (`bidir`) | 1,117 (`astar`) | 1,040 (`bidir`) | **1,040** [1,025; 1,056] | **1,070** [1,054; 1,085] | 1,128 |
| `vn_north` (297.114) | 1,066 (`astar`) | 1,066 (`astar`) | 1,028 (`astar`) | 1,028 (`astar`) | **1,028** [1,012; 1,045] | **1,051** [1,029; 1,072] | 1,035 |

#### Phân tích riêng `ha_noi_big` (116.073 đỉnh): Baseline `A*` (`B_dev`) so với `Bidirectional` (`B_hold`)

- **Tổng thời gian chạy theo thuật toán trên `ha_noi_big`:**
  - Tập `dev` gốc (3.000 truy vấn, v1): `dijkstra = 12,148 s`, **`astar = 8,011 s`** (`B_dev`), `bidir = 8,554 s` (do lệch phiên đo bất đối xứng làm chậm `bidir` trên `dev` cũ, đã chứng minh tại `docs/results/session_drift.md` và kiểm chứng lại ở Mục 8).
  - Tập `hold1` (2.000 truy vấn, v1): `dijkstra = 6,879 s`, `astar = 4,555 s`, **`bidir = 4,386 s`** (`B_hold1`). Vì vậy ở v1, net so với `B_dev` (`astar`) là `1,089`, nhưng nếu so hậu nghiệm với `B_hold1` (`bidir`) thì chỉ đạt `1,048`.
  - Tập `hold2` (2.000 truy vấn, v2): `dijkstra = 7,104 s`, `astar = 4,848 s`, `bidir = 4,514 s` (`B_hold2 = bidir`). Net của mô hình triển khai v2 so với `B_dev` (`astar`) đạt `1,117` [1,090; 1,145], còn so với `B_hold2` (`bidir`) đạt **`1,040`** [1,025; 1,056] (headline bảo thủ = **`1,040`**).
  - Tập `hold2u` (1.000 truy vấn uniform, tỷ lệ truy vấn xa tự nhiên cao): `dijkstra = 10,379 s`, `astar = 6,918 s`, `bidir = 6,707 s` (`B_hold2u = bidir`); headline bảo thủ đạt **`1,070`** [1,054; 1,085].

---

## 3. Chuyển giao và huấn luyện gộp đa đồ thị (LOGO: `Z0`, `F100`, `F+`)

*Nguồn:* `RESULTS_FINAL_V2.json:section3_transfer_logo` · *Lệnh sinh:* `python scripts/final_eval_v2.py` · *Hình:* `docs/figures/transfer_hold2.png`.

### 3.1. Tổng hợp các chế độ chuyển giao trên `hold2` và `hold2u` (7 đồ thị)

| Chế độ | Mẫu đích dùng | TB Headline `hold2` | Hiệu vs Trong (`hold2`) | Số ĐT `net > 1` / `CI > 1` (`hold2`) | TB `B_dev` `hold2` | Đúng `B_dev` / `B_hold2` | TB Headline `hold2u` | Số ĐT `net > 1` (`hold2u`) |
|---|---:|---:|---:|---:|---:|---|---:|---:|
| `Z0` (zero-shot) | 0 | **0,994** | -0,015 | 2/7 (2/7) | 1,005 | 3/7 · 4/7 | 1,010 | 3/7 |
| **`F100` (headline chuyển giao)** | 100 (chỉ chọn `B̂`) | **1,003** | -0,006 | 3/7 (2/7) | 1,014 | 6/7 · 5/7 | 1,012 | 3/7 |
| `F+(300)` | 300 (`B̂` + gộp MLP) | **1,008** | -0,001 | 3/7 (3/7) | 1,019 | 6/7 · 5/7 | 1,016 | 3/7 |
| `F+(1000)` | 1.000 (`B̂` + gộp MLP) | **1,006** | -0,003 | 3/7 (3/7) | 1,017 | 7/7 · 6/7 | 1,014 | 3/7 |
| `F+(3000)` | 3.000 (`B̂` + gộp MLP) | **1,008** | -0,001 | 3/7 (3/7) | 1,018 | 7/7 · 6/7 | 1,018 | 3/7 |
| **Trong-đồ-thị (Mục 2)** | 3.000 (riêng đích) | **1,009** | +0,000 | 3/7 (3/7) | 1,020 | 7/7 · — | 1,016 | 3/7 |

- **Đối chiếu với chuyển giao đơn nguồn ở v1 (`docs/results/cross_city_net.json`):** Ở v1 (38 cột chứa mét tuyệt đối `V0`, huấn luyện trên 1 đồ thị nguồn), chuyển giao chéo thành phố thất bại hoàn toàn với `net` nằm trong khoảng **`0,820–0,962`** (trung bình `0,900`: `hn→dn 0,820`, `big→hn 0,883`, `dn→big 0,937`, `dn→hn 0,962`). Ở v2, huấn luyện gộp LOGO trên đặc trưng `V2` + cổng `G2` nâng net trung bình trên `hold2` lên **`0,994`** ở `Z0`, **`1,003`** ở `F100` (chỉ cần 100 truy vấn không huấn luyện lại MLP), và **`1,008`** ở `F+(300)`.

### 3.2. Chi tiết từng đồ thị trên `hold2` (headline bảo thủ & hiệu `net_gộp − net_trong` kèm CI 95%)

*Nguồn:* `RESULTS_FINAL_V2.json:section3_transfer_logo.hold2` · *Lệnh sinh:* `python scripts/final_eval_v2.py`.

| Đồ thị đích | v1 | Trong-đồ-thị | `Z0` (`B̂`) | `F100` (`B̂`) | Hiệu `F100 − Trong` (CI 95%) | `F+(300)` | `F+(1000)` | `F+(3000)` |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| `da_nang` | 0,991 | **0,997** | 0,982 (`bidir`) | **0,982** (`bidir`) | -0,016 [-0,027; -0,006] | 0,987 | 0,987 | 0,988 |
| `ha_noi` | 1,005 | **0,994** | 0,949 (`astar`) | **0,982** (`bidir`) | -0,012 [-0,018; -0,006] | 0,987 | 0,989 | 0,994 |
| `ha_noi_big` | 1,089 | **1,040** | 1,047 (`bidir`) | **1,054** (`astar`) | +0,014 [0,005; 0,023] | 1,045 | 1,030 | 1,035 |
| `vn_north` | 1,066 | **1,028** | 0,993 (`bidir`) | **1,013** (`astar`) | -0,016 [-0,024; -0,006] | 1,027 | 1,026 | 1,028 |
| `hai_phong` | — | **0,979** | 0,976 (`bidir`) | **0,976** (`bidir`) | -0,003 [-0,007; 0,000] | 0,980 | 0,980 | 0,980 |
| `hue` | — | **0,983** | 0,982 (`bidir`) | **0,982** (`bidir`) | -0,001 [-0,002; 0,000] | 0,983 | 0,983 | 0,987 |
| `ho_chi_minh` | — | **1,041** | 1,031 (`astar`) | **1,031** (`astar`) | -0,010 [-0,023; 0,004] | 1,044 | 1,048 | 1,040 |

### 3.3. Chi tiết từng đồ thị trên `hold2u` (1.000 truy vấn uniform, headline bảo thủ)

*Nguồn:* `RESULTS_FINAL_V2.json:section3_transfer_logo.hold2u` · *Lệnh sinh:* `python scripts/final_eval_v2.py`.

| Đồ thị đích | v1 | Trong-đồ-thị | `Z0` (`B̂`) | `F100` (`B̂`) | Hiệu `F100 − Trong` (CI 95%) | `F+(300)` | `F+(1000)` | `F+(3000)` |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| `da_nang` | 0,991 | **0,994** | 0,981 (`bidir`) | **0,981** (`bidir`) | -0,013 [-0,022; -0,005] | 0,985 | 0,991 | 0,991 |
| `ha_noi` | 1,005 | **0,990** | 0,968 (`astar`) | **0,977** (`bidir`) | -0,013 [-0,021; -0,005] | 0,981 | 0,987 | 0,988 |
| `ha_noi_big` | 1,089 | **1,070** | 1,075 (`bidir`) | **1,077** (`astar`) | +0,007 [-0,003; 0,018] | 1,075 | 1,057 | 1,062 |
| `vn_north` | 1,066 | **1,051** | 1,039 (`bidir`) | **1,040** (`astar`) | -0,011 [-0,022; 0,000] | 1,049 | 1,046 | 1,051 |
| `hai_phong` | — | **0,982** | 0,982 (`bidir`) | **0,982** (`bidir`) | -0,001 [-0,003; 0,001] | 0,983 | 0,983 | 0,983 |
| `hue` | — | **0,982** | 0,981 (`bidir`) | **0,981** (`bidir`) | -0,001 [-0,004; 0,002] | 0,979 | 0,979 | 0,983 |
| `ho_chi_minh` | — | **1,046** | 1,047 (`astar`) | **1,047** (`astar`) | +0,001 [-0,014; 0,016] | 1,060 | 1,056 | 1,069 |

![Đường cong học và chuyển giao LOGO trên hold2](../figures/transfer_hold2.png)

---

## 4. Cơ cấu khoảng cách truy vấn (`mix_reweight`) và đối chiếu `hold2u` tự nhiên

*Nguồn:* `RESULTS_FINAL_V2.json:section4_mix_reweight` · *Lệnh sinh:* `python scripts/mix_reweight.py` (tích hợp trong `python scripts/final_eval_v2.py`) · *Hình:* `docs/figures/net_vs_far_share.png`.

### 4.1. Net speedup theo tỉ lệ truy vấn xa `p ∈ {0, 5, 10, 20, 30, 40, 50, 60%}` (`near:mid = 3:4`, headline bảo thủ)

| Đồ thị | v1 | `p=0%` | `p=5%` | `p=10%` | `p=20%` | `p=30%` | `p=40%` | `p=50%` | `p=60%` | `p*` (bảo thủ) | `p*` (`B_dev`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| `da_nang` | 0,991 | 0,992 | 0,994 | 0,995 | 0,996 | **0,997** | 0,998 | 0,999 | 0,999 | **không đạt** | không đạt |
| `ha_noi` | 1,005 | 0,994 | 0,994 | 0,994 | 0,994 | **0,994** | 0,994 | 0,994 | 0,994 | **không đạt** | không đạt |
| `ha_noi_big` | 1,089 | 1,015 | 1,026 | 1,031 | 1,037 | **1,040** | 1,042 | 1,043 | 1,044 | **0,0%** | 0,0% |
| `vn_north` | 1,066 | 1,011 | 1,018 | 1,022 | 1,025 | **1,027** | 1,028 | 1,028 | 1,029 | **0,0%** | 0,0% |
| `hai_phong` | — | 0,984 | 0,982 | 0,981 | 0,980 | **0,979** | 0,979 | 0,978 | 0,978 | **không đạt** | không đạt |
| `hue` | — | 0,988 | 0,986 | 0,985 | 0,984 | **0,983** | 0,983 | 0,982 | 0,982 | **không đạt** | không đạt |
| `ho_chi_minh` | — | 1,008 | 1,020 | 1,027 | 1,036 | **1,041** | 1,044 | 1,046 | 1,048 | **0,0%** | 0,0% |

### 4.2. So sánh độc lập với phân phối tự nhiên `hold2u` (1.000 truy vấn uniform)

*Nguồn:* `RESULTS_FINAL_V2.json:section4_mix_reweight.rows[*].hold2u_natural` · *Lệnh sinh:* `python scripts/final_eval_v2.py`.

| Đồ thị | v1 | Tỉ lệ xa tự nhiên `hold2u` | Net `hold2u` (bảo thủ) | CI 95% (`hold2u`) | Dự đoán từ `hold2` gán lại tại `p_natural` | Net `hold2` phân tầng (`p=30%`) |
|---|---:|---:|---:|---|---:|---:|
| `da_nang` | 0,991 | 43,3% | **0,994** | [0,990; 0,999] | 0,998 | 0,997 |
| `ha_noi` | 1,005 | 67,3% | **0,990** | [0,982; 0,998] | 0,994 | 0,994 |
| `ha_noi_big` | 1,089 | 84,3% | **1,070** | [1,054; 1,085] | 1,046 | 1,040 |
| `vn_north` | 1,066 | 94,0% | **1,051** | [1,029; 1,072] | 1,030 | 1,027 |
| `hai_phong` | — | 71,7% | **0,982** | [0,981; 0,984] | 0,978 | 0,979 |
| `hue` | — | 69,7% | **0,982** | [0,979; 0,985] | 0,982 | 0,983 |
| `ho_chi_minh` | — | 67,9% | **1,046** | [1,023; 1,069] | 1,049 | 1,041 |

![Net speedup theo tỉ lệ truy vấn xa p trên hold2](../figures/net_vs_far_share.png)

---

## 5. Đánh giá cổng chi phí trên `hold2` (`G2` đóng băng so với đối chứng `G0`, `G1`)

*Nguồn:* `RESULTS_FINAL_V2.json:section5_gates` · *Lệnh sinh:* `python scripts/final_eval_v2.py` (chỉ chấm đúng cổng đã chọn `G2` và hai mốc đối chứng `G0`, `G1`; đã trừ `108,8347 µs` khi mở cổng và `3,095 µs/truy vấn` cho `G2`).

### 5.1. Tổng hợp 3 cổng trên `hold2` (7 đồ thị)

| Chế độ mô hình | Cổng | Chi phí cổng (µs/q) | Chi phí TB đã trừ (µs/q) | Độ phủ TB | TB Headline Net | TB `B_dev` Net | Median Δ% TB | p95 Δ% TB | Hiệu `G − G1` (macro CI 95%) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| Trong-đồ-thị (Mục 2) | `G0` (không cổng) | 0,000 | 108,83 | 100,0% | **0,9441** | 0,9548 | -12,81% | -2,38% | -0,0506 [-0,0532; -0,0482] |
| Trong-đồ-thị (Mục 2) | `G1` (10 km) | 0,000 | 35,60 | 32,7% | **0,9947** | 1,0055 | +1,37% | -2,44% | 0,0000 (mốc đối chứng) |
| Trong-đồ-thị (Mục 2) | **`G2` (đóng băng)** | 3,095 | 32,24 | 26,8% | **1,0089** | 1,0199 | +0,28% | -1,82% | +0,0142 [0,0121; 0,0163] |
| Gộp LOGO `F100` (Mục 3) | `G0` (không cổng) | 0,000 | 108,83 | 100,0% | **0,9221** | 0,9329 | -16,73% | -4,25% | -0,0550 [-0,0583; -0,0518] |
| Gộp LOGO `F100` (Mục 3) | `G1` (10 km) | 0,000 | 35,60 | 32,7% | **0,9771** | 0,9880 | +2,82% | -4,54% | 0,0000 (mốc đối chứng) |
| Gộp LOGO `F100` (Mục 3) | **`G2` (đóng băng)** | 3,095 | 32,24 | 26,8% | **1,0028** | 1,0140 | +1,54% | -2,27% | +0,0258 [0,0225; 0,0289] |

### 5.2. Chi tiết từng đồ thị trên `hold2` (Mô hình trong cùng đồ thị, headline bảo thủ)

*Nguồn:* `RESULTS_FINAL_V2.json:section5_gates.within_graph_hold2.rows` · *Lệnh sinh:* `python scripts/final_eval_v2.py`.

| Đồ thị | v1 | `G0` Net (Cov / Med / p95) | `G1` 10 km Net (Cov / Med / p95) | **`G2` Net (Cov / Med / p95 / Chi phí TB)** | Hiệu `G2 − G1` (CI 95%) |
|---|---:|---|---|---|---|
| `da_nang` | 0,991 | 0,901 (100% / -10,5% / -4,0%) | 0,972 (30,0% / +1,3% / -4,0%) | **0,997** (4,0% / +0,5% / -2,6% / 7,4 µs) | +0,0260 [0,0217; 0,0300] |
| `ha_noi` | 1,005 | 0,953 (100% / -6,6% / -1,3%) | 0,997 (30,0% / +1,1% / -1,3%) | **0,994** (20,5% / -0,4% / -1,0% / 25,5 µs) | -0,0034 [-0,0095; 0,0029] |
| `ha_noi_big` | 1,089 | 1,010 (100% / -8,1% / -2,0%) | 1,024 (30,0% / +7,8% / -2,5%) | **1,040** (36,1% / +5,7% / -2,1% / 42,4 µs) | +0,0165 [0,0095; 0,0244] |
| `vn_north` | 1,066 | 1,024 (100% / -5,7% / +4,4%) | 1,027 (49,0% / -1,7% / +4,4%) | **1,028** (73,6% / -5,9% / +4,4% / 83,2 µs) | +0,0012 [-0,0011; 0,0037] |
| `hai_phong` | — | 0,820 (100% / -38,9% / -7,6%) | 0,938 (30,0% / -0,3% / -7,6%) | **0,979** (6,3% / -1,1% / -5,1% / 10,0 µs) | +0,0417 [0,0375; 0,0461] |
| `hue` | — | 0,874 (100% / -31,3% / -4,3%) | 0,967 (30,0% / -0,6% / -4,3%) | **0,983** (8,2% / -0,9% / -4,4% / 12,0 µs) | +0,0161 [0,0080; 0,0240] |
| `ho_chi_minh` | — | 1,026 (100% / +11,4% / -1,8%) | 1,039 (30,0% / +1,9% / -1,8%) | **1,041** (38,8% / +4,1% / -1,9% / 45,3 µs) | +0,0017 [-0,0026; 0,0063] |

---

## 6. Dự báo hoà vốn từ mẫu thử pilot (`P1`, `P2`) đối chiếu `net` thật trên `hold2`

*Nguồn:* `RESULTS_FINAL_V2.json:section6_breakeven` · *Lệnh sinh:* `python scripts/final_eval_v2.py` (`50` lần lấy mẫu pilot từ `dev`, `seed = 202607`; hệ số OLS và đối chứng trung bình khớp **chỉ trên `dev` của các đồ thị khác**; đối chiếu `P1` với `net` thật của **mô hình trong-đồ-thị trên `hold2`**, và `P2` với `net` thật của **mô hình gộp zero-shot trên `hold2`**).

### 6.1. Tập 7 đồ thị chiều dài độc lập (`length`, Portfolio 3)

| Cỡ pilot `N` | MAE `P1` (vs Trong `hold2`) | MAE `net=1` (vs Trong) | MAE `TB khác` (vs Trong) | Acc quyết định `P1` | MAE `P2` (vs Gộp `hold2`) | MAE `net=1` (vs Gộp) | MAE `TB khác` (vs Gộp) | Acc quyết định `P2` |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 50 | **0,0331** | 0,0223 | 0,0307 | **98,9%** (7/7) | **0,0289** | 0,0246 | 0,0322 | **82,0%** (6/7) |
| 100 | **0,0311** | 0,0223 | 0,0307 | **99,4%** (7/7) | **0,0250** | 0,0246 | 0,0322 | **84,6%** (6/7) |
| 300 | **0,0320** | 0,0223 | 0,0307 | **100,0%** (7/7) | **0,0200** | 0,0246 | 0,0322 | **92,9%** (7/7) |
| 1000 | **0,0309** | 0,0223 | 0,0307 | **100,0%** (7/7) | **0,0196** | 0,0246 | 0,0322 | **94,0%** (7/7) |

### 6.2. Gộp 13 điểm Portfolio 3 (7 đồ thị chiều dài + 6 điểm thời gian động `tpeak`/`tinc`) và 6 điểm ALT Portfolio 5

*Nguồn:* `RESULTS_FINAL_V2.json:section6_breakeven.portfolio_3_combined_13` & `alt_portfolio_5_6` · *Lệnh sinh:* `python scripts/final_eval_v2.py`.

| Tập điểm | `N` | MAE `P1` | MAE `net=1` | MAE `TB khác` | Acc `P1` | Acc `net=1` | Acc `TB khác` | MAE `P2` (vs Gộp) | Acc `P2` (vs Gộp) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 13 điểm P3 (`7 dài + 6 thời gian`) | 50 | **0,0305** | 0,0182 | 0,0210 | **98,9%** | 76,9% | 15,4% | 0,0409 | 89,7% |
| 13 điểm P3 (`7 dài + 6 thời gian`) | 100 | **0,0293** | 0,0182 | 0,0210 | **99,5%** | 76,9% | 15,4% | 0,0292 | 89,8% |
| 13 điểm P3 (`7 dài + 6 thời gian`) | 300 | **0,0295** | 0,0182 | 0,0210 | **100,0%** | 76,9% | 15,4% | 0,0208 | 94,9% |
| 13 điểm P3 (`7 dài + 6 thời gian`) | 1000 | **0,0289** | 0,0182 | 0,0210 | **100,0%** | 76,9% | 15,4% | 0,0169 | 96,6% |
| 6 điểm ALT P5 (`riêng`) | 100 | 0,0584 | 0,0343 | 0,0225 | 100,0% | 100,0% | 100,0% | — | — |
| 6 điểm ALT P5 (`riêng`) | 300 | 0,0567 | 0,0343 | 0,0225 | 100,0% | 100,0% | 100,0% | — | — |

---

## 7. ALT với landmark lỗi thời trên `hold2` (3 đồ thị × 2 chế độ trọng số động)

*Nguồn:* `RESULTS_FINAL_V2.json:section7_alt_hold2` · *Lệnh sinh:* `python scripts/final_eval_v2.py` · *Hình:* `docs/figures/alt_regimes_hold2.png`.

### 7.1. Tổng thời gian 5 thuật toán, tỉ số tốc độ `ALT/A*` và độ chặt landmark trên `hold2` (2.000 truy vấn)

| Đồ thị | v1 (dài) | Chế độ | Dijkstra (s) | A* (s) | Bidir (s) | ALT stale (s) | ALT fresh (s) | `ALT_stale / A*` | `ALT_fresh / A*` | `lb/d` stale → fresh |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| `da_nang` | 0,991 | `tpeak` | 2,442 | 3,977 | 1,277 | 2,039 | **0,746** | **1,95×** | **5,33×** | 0,523 → 0,781 |
| `da_nang` | 0,991 | `tinc` | 2,606 | 3,991 | 1,560 | 1,129 | **0,702** | **3,54×** | **5,69×** | 0,795 → 0,859 |
| `ha_noi` | 1,005 | `tpeak` | 4,821 | 6,388 | 2,103 | 3,594 | **0,830** | **1,78×** | **7,69×** | 0,540 → 0,805 |
| `ha_noi` | 1,005 | `tinc` | 4,412 | 5,426 | 2,326 | 0,977 | **0,779** | **5,55×** | **6,97×** | 0,853 → 0,862 |
| `ha_noi_big` | 1,089 | `tpeak` | 7,150 | 7,861 | 2,787 | 5,206 | **1,227** | **1,51×** | **6,40×** | 0,500 → 0,763 |
| `ha_noi_big` | 1,089 | `tinc` | 6,343 | 6,925 | 3,106 | 1,588 | **1,073** | **4,36×** | **6,45×** | 0,814 → 0,838 |

### 7.2. Headroom (Portfolio 3 vs 5) và Net speedup bộ chọn huấn luyện trên `dev` ALT → chấm `hold2` ALT

*Nguồn:* `RESULTS_FINAL_V2.json:section7_alt_hold2.combinations` · *Lệnh sinh:* `python scripts/final_eval_v2.py`.

| Đồ thị | v1 (dài) | Chế độ | Headroom P3 | Headroom P5 | `B_dev` / `B_hold` (P5) | Net P5 cổng `G2` (`B_dev` / `B_hold`) | CI 95% (`G2` headline) | Net P5 cổng `G1` 10 km | Net P5 không cổng `G0` | Hoà vốn tính lại landmark |
|---|---:|---|---:|---:|---|---|---|---|---|---:|
| `da_nang` | 0,991 | `tpeak` | 4,74% | 7,72% | `alt_fresh` / `alt_fresh` | 0,989 / **0,989** | [0,987; 0,990] | 0,920 | 0,775 | 2.236 q (1,45 s) |
| `da_nang` | 0,991 | `tinc` | 4,40% | 6,08% | `alt_fresh` / `alt_fresh` | 0,988 / **0,988** | [0,987; 0,990] | 0,915 | 0,763 | 7.890 q (1,68 s) |
| `ha_noi` | 1,005 | `tpeak` | 2,12% | 1,84% | `alt_fresh` / `alt_fresh` | 0,966 / **0,966** | [0,963; 0,969] | 0,927 | 0,792 | 1.759 q (2,43 s) |
| `ha_noi` | 1,005 | `tinc` | 2,20% | 13,38% | `alt_fresh` / `alt_fresh` | 0,960 / **0,960** | [0,953; 0,966] | 0,911 | 0,757 | 30.207 q (2,99 s) |
| `ha_noi_big` | 1,089 | `tpeak` | 1,96% | 3,84% | `alt_fresh` / `alt_fresh` | 0,949 / **0,949** | [0,946; 0,952] | 0,949 | 0,849 | 3.563 q (7,09 s) |
| `ha_noi_big` | 1,089 | `tinc` | 1,56% | 6,86% | `alt_fresh` / `alt_fresh` | 0,942 / **0,942** | [0,939; 0,945] | 0,943 | 0,831 | 27.139 q (6,99 s) |

![Tổng thời gian và Headroom ALT lỗi thời trên hold2](../figures/alt_regimes_hold2.png)

---

## 8. Kiểm tra lệch phiên đo xen kẽ (`dev500_in_hold2_window`)

*Nguồn:* `RESULTS_FINAL_V2.json:section8_session_drift` · *Lệnh sinh:* `python scripts/final_eval_v2.py` (đối chiếu trung vị 11 lần chạy của 500 truy vấn `dev` đo xen kẽ trong cửa sổ `hold2` với giá trị `dev` gốc).

### 8.1. Độ lệch thời gian chạy từng thuật toán giữa cửa sổ `hold2` và tập `dev` gốc

| Đồ thị | v1 | Số truy vấn khớp | Trung vị `t_mới/t_cũ` (`dijkstra`) | Trung vị `t_mới/t_cũ` (`astar`) | Trung vị `t_mới/t_cũ` (`bidir`) | Độ lệch lớn nhất | Đổi nhãn (%) | `B_500` cũ → mới |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `da_nang` | 0,991 | 500 | 1,055 (+5,5%) | 1,062 (+6,2%) | 1,061 (+6,1%) | **6,2%** *(>5%)* | 5,0% | `bidir` → `bidir` |
| `ha_noi` | 1,005 | 500 | 1,312 (+31,2%) | 1,308 (+30,8%) | 1,336 (+33,6%) | **33,6%** *(>5%)* | 8,4% | `bidir` → `bidir` |
| `ha_noi_big` | 1,089 | 500 | 0,854 (-14,6%) | 1,017 (+1,7%) | 0,686 (-31,4%) | **31,4%** *(>5%)* | 30,8% | `astar` → `bidir` |
| `vn_north` | 1,066 | 500 | 0,746 (-25,4%) | 0,776 (-22,4%) | 0,763 (-23,7%) | **25,4%** *(>5%)* | 6,6% | `astar` → `astar` |
| `hai_phong` | — | 500 | 1,063 (+6,3%) | 1,064 (+6,4%) | 1,059 (+5,9%) | **6,4%** *(>5%)* | 3,4% | `bidir` → `bidir` |
| `hue` | — | 500 | 1,121 (+12,1%) | 1,100 (+10,0%) | 1,127 (+12,7%) | **12,7%** *(>5%)* | 6,8% | `bidir` → `bidir` |
| `ho_chi_minh` | — | 500 | 1,079 (+7,9%) | 1,065 (+6,5%) | 1,098 (+9,8%) | **9,8%** *(>5%)* | 8,0% | `bidir` → `bidir` |

### 8.2. Phân tích phụ: Kết quả đã hiệu chỉnh bằng hệ số lệch phiên (chỉ áp dụng cho các đồ thị có độ lệch > 5%)

> **Lưu ý học thuật (`D13`):** Bảng dưới đây là **phân tích phụ** nhằm bóc tách ảnh hưởng vật lý của lệch phiên đo giữa đợt thu thập `dev` và đợt thu thập `hold2`; tuyệt đối **không thay thế** các con số headline chính thức ở Mục 2.

| Đồ thị | v1 | Chính thức chưa hiệu chỉnh (Headline `hold2`) | Phụ A: Hiệu chỉnh `dev × k_a` rồi huấn luyện lại (`B_dev_cal`, Headline) | Phụ B: Quy chuẩn `hold2 / k_a` về mặt bằng `dev` (`B_hold_norm`, Headline) |
|---|---:|---|---|---|
| `da_nang` | 0,991 | **0,997** [0,993; 1,003] (`bidir`/`bidir`) | 0,997 [0,992; 1,002] (`B_dev_cal=bidir`) | 0,997 [0,992; 1,002] (`B_hold_norm=bidir`) |
| `ha_noi` | 1,005 | **0,994** [0,988; 1,000] (`bidir`/`bidir`) | 0,996 [0,989; 1,002] (`B_dev_cal=bidir`) | 0,986 [0,980; 0,992] (`B_hold_norm=bidir`) |
| `ha_noi_big` | 1,089 | **1,040** [1,025; 1,056] (`astar`/`bidir`) | 1,000 [0,995; 1,006] (`B_dev_cal=bidir`) | 0,940 [0,920; 0,961] (`B_hold_norm=astar`) |
| `vn_north` | 1,066 | **1,028** [1,012; 1,045] (`astar`/`astar`) | 1,032 [1,015; 1,049] (`B_dev_cal=astar`) | 1,026 [1,009; 1,042] (`B_hold_norm=astar`) |
| `hai_phong` | — | **0,979** [0,975; 0,982] (`bidir`/`bidir`) | 0,980 [0,979; 0,982] (`B_dev_cal=bidir`) | 0,978 [0,974; 0,981] (`B_hold_norm=bidir`) |
| `hue` | — | **0,983** [0,981; 0,985] (`bidir`/`bidir`) | 0,984 [0,982; 0,986] (`B_dev_cal=bidir`) | 0,981 [0,979; 0,983] (`B_hold_norm=bidir`) |
| `ho_chi_minh` | — | **1,041** [1,020; 1,061] (`bidir`/`bidir`) | 1,039 [1,018; 1,061] (`B_dev_cal=bidir`) | 1,023 [1,003; 1,043] (`B_hold_norm=bidir`) |
