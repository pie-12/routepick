# KẾ HOẠCH HOÀN THIỆN ROUTEPICK (v2) — quy trình theo session

> Lập ngày 15/12/2026, dựa trên bản đọc toàn bộ repo cùng ngày. File này là **bản tổng quan và lý do thiết kế**.
> **Chỉ dẫn thực thi chi tiết nằm ở `docs/sessions/`** (mỗi session một file tự chứa, kèm `_COMMON.md` và
> `00_HUONG_DAN_CHAY.md`). Nếu file này mâu thuẫn với một file session, **file session thắng**.
> Khác biệt về tên: mục S4 ở đây tương ứng `S04a` (viết mã) + `S04b` (chạy đầy đủ); mục S13 tương ứng `S13a/b/c`.
> Nhật ký tiến độ nay nằm ở `docs/sessions/reports/Sxx_REPORT.md`, không ghi vào mục 8 của file này.
>
> **Bảo vệ:** 03/12/2026 – 03/01/2027 (hãy xác nhận ngày cụ thể của nhóm rồi chốt lịch ở mục 4).

---

## 0. Cách dùng file này

1. Mỗi session mở bằng prompt mẫu ở Phụ lục E, chỉ định rõ `S<n>`.
2. Việc đầu tiên của mọi session: đọc mục 0–3, đọc mục `S<n>`, kiểm tra **điều kiện đầu vào**, kiểm tra `data/benchmarks/.bench_lock` (xem mục 3.3).
3. Việc cuối của mọi session: tick checkbox, ghi 3–6 dòng log vào mục 8, commit **chỉ các file mình sở hữu** (mục 3.4).
4. Không đổi các **quyết định đã chốt** (mục 2) giữa chừng. Nếu cần đổi, ghi lý do vào mục 8 và hỏi người dùng.
5. Không sửa các file thuộc cấu hình đóng băng v1 (`pipeline/features.py`, `scripts/holdout_eval.py`, `docs/PIPELINE_FREEZE.md`, tag `freeze-v1`). Cần thay đổi thì tạo module mới (`*_v2`).

### Cần bạn quyết trước khi bắt đầu

- [ ] Ngày bảo vệ cụ thể của nhóm: `____` (quyết định mục 4).
- [ ] Có máy tính thứ hai chạy Windows/Linux x86-64 để đo lại không (cho S11)? `có / không`.
- [ ] Các ảnh và file thừa ở thư mục gốc (`budgets-*`, `transactions-*`, `analytics-*`, `notion_*`, `sheet_*`, `claude-*`…): **chuyển sang thư mục lưu trữ ngoài repo** hay xoá? (S0 sẽ không tự xoá.)
- [ ] Đồng ý dùng 5 vùng đô thị mới ở Phụ lục B (hoặc đề xuất vùng khác)?

---

## 1. Mục tiêu: vá 5 điểm yếu và 12 lỗi tài liệu

### 1.1. Năm điểm yếu và cách xử lý đã chọn

| # | Điểm yếu | Cách xử lý | Session |
|---|---|---|---|
| 1 | Đóng góp ML mỏng | **Cách B**: huấn luyện gộp nhiều đồ thị, đặc trưng không phụ thuộc quy mô, đánh giá leave-one-graph-out (LOGO) | S2–S4, S9–S10 |
| 2 | Kết quả khiêm tốn; "sao không dùng ALT" | **ALT với landmark lỗi thời** dưới trọng số thời gian giờ cao điểm và sự cố cục bộ (đo thay vì lập luận) | S5–S6, S9–S10 |
| 3 | Công thức `net>1 ⇔ φh>ρ` chỉ là phân rã định nghĩa | **Dự báo hoà vốn từ mẫu thử nhỏ** (pilot) trên ~15 điểm (đồ thị × chế độ trọng số), đo sai số dự báo ngoài mẫu; đổi tên thành "phân tích hoà vốn" | S7, S10 |
| 4 | Phạm vi hẹp (một máy, bbox, cơ cấu truy vấn tự thiết kế, một baseline) | Holdout mới có **hai baseline**, tập **uniform tự nhiên**, đường cong net theo cơ cấu truy vấn, **máy thứ hai**, 5 vùng đô thị mới | S1, S9–S11 |
| 5 | "AI thực chất" | **Cổng chi phí học được** (suy ra từ công thức hoà vốn), huấn luyện cost-sensitive, và viết lại thông điệp | S4, S7, S10, S13 |

### 1.2. Cái gì KHÔNG đổi

- Headline v1 (holdout seed 2027, MLP + cổng 10 km, 51 µs) **giữ nguyên làm kết quả chính thức đã đóng băng**.
- Phần v2 là **bằng chứng bổ sung và xác nhận**. Nếu v2 mâu thuẫn v1, báo cả hai và giải thích, không thay số cũ một cách im lặng.
- Không CH/MLD, không dữ liệu giao thông thật, không deep learning, không đổi đề tài.

### 1.3. Danh sách tất cả deliverable

- Dữ liệu: 9 đồ thị (4 cũ + 5 mới), tập dev, holdout v2 (phân tầng 2.000 + uniform 1.000), 3 đồ thị × 2 chế độ trọng số cho ALT.
- Mã: `features_v2`, huấn luyện gộp/LOGO, cổng học được, dự báo hoà vốn, đánh giá cuối, kiểm toán số liệu, test tự động.
- Tài liệu: `PIPELINE_FREEZE_V2.md`, `RESULTS_FINAL_V2.md`, báo cáo/slide/Q&A/demo cập nhật.

---

## 2. Quyết định đã chốt (đăng ký trước khi thấy kết quả)

| Mã | Quyết định |
|---|---|
| D1 | **Tập đồ thị (9):** `da_nang`, `ha_noi`, `ha_noi_big`, `vn_north` (cũ) + `hai_phong`, `hue`, `can_tho`, `nha_trang`, `ho_chi_minh` (mới). Mục tiêu 30k–200k đỉnh; gọi chính xác là **"vùng đô thị cắt theo bbox"**, không gọi là "cả thành phố". |
| D2 | **Tập truy vấn:** `dev` (3.000, seed 42; đồ thị cũ dùng lại file `_3k`), `hold1` (đồ thị cũ, seed 2027, đã dùng một lần, chỉ để đối chiếu), `hold2` (2.000 phân tầng 30/40/30, **seed 3031**), `hold2u` (1.000 **uniform** ngẫu nhiên, seed 3032). `hold2`/`hold2u` chỉ sinh **sau** freeze v2. |
| D3 | **Portfolio chính:** Dijkstra, A*, Bidirectional. **Portfolio mở rộng (chỉ mục ALT):** thêm `alt_stale` và `alt_fresh`. |
| D4 | **Mô hình triển khai:** MLP 64–32 + StandardScaler + ONNX (như v1). Các họ khác (LogReg, RF, HistGB) chỉ để so sánh trên dev. |
| D5 | **Đặc trưng:** v1 (38 chiều, đóng băng) và biến thể v2: `V0` = v1; `V1` = chỉ đặc trưng không phụ thuộc quy mô; `V2` = `V1` + tối đa 4 đặc trưng cấp đồ thị (`g_log_n`, `g_lbtight`, `g_oneway_share`, `g_mean_edge_len`). Chọn biến thể **chỉ bằng LOGO trên dev**. |
| D6 | **Baseline báo cả hai:** (a) `B_dev` = thuật toán có tổng thời gian nhỏ nhất trên dev của đồ thị đó; (b) `B_hold` = nhỏ nhất trên chính holdout đang xét. **Số bảo thủ hơn** (thấp hơn) là số dùng làm headline v2. |
| D7 | **Độ đo chính:** net speedup theo tổng thời gian, CI bootstrap ghép cặp 2.000 lần; phụ: median, p95, thời gian giảm (1−1/net), W/T/L, oracle. Giữa các đồ thị chỉ mô tả (đếm số đồ thị net>1, trung bình), không kiểm định. |
| D8 | **Chi phí quyết định:** giữ 51 µs cho mô hình ONNX; đo lại **một lần** ở S8 trên máy yên tĩnh. Chỉ thay nếu lệch >20%. Cổng học được phải dùng công thức tuyến tính tính trực tiếp (không gọi ONNX), mục tiêu ≤ 5 µs, **phải đo**. |
| D9 | **Chuyển giao (LOGO):** huấn luyện gộp trên 8 đồ thị còn lại, thử trên đồ thị bỏ ra. Ba chế độ: `Z0` zero-shot (baseline suy ra từ mô hình hồi quy gộp), `F100` (100 truy vấn của đồ thị đích chỉ để chọn baseline; headline chuyển giao), `F+` (thêm N∈{300, 1000, 3000} truy vấn đích vào tập huấn luyện). |
| D10 | **Cổng:** `G0` không cổng; `G1` 10 km (đóng băng); `G2` cổng hồi quy tuyến tính dự đoán thời gian baseline, ngưỡng `θ = c/(φ̂·h)` ước lượng bằng CV trên dev; `G3` hồi quy tuyến tính dự đoán mức tiết kiệm từng truy vấn, gọi mô hình nếu `ĝ(x) > c`. **Quy tắc chấp nhận:** chỉ thay `G1` nếu trên LOGO-dev `G2/G3` hơn `G1` với CI không chứa 0; còn không thì giữ `G1` và báo rằng 10 km đã gần tối ưu. |
| D11 | **Dự báo hoà vốn:** lấy mẫu thử N∈{50, 100, 300, 1000} truy vấn con của dev, ước lượng `T̄`, `h`, `φ` bằng mô hình gộp, dự báo `net`. So với `net` đo trên hold2. Báo MAE và độ chính xác của quyết định "net>1?" theo N. |
| D12 | **ALT:** 3 đồ thị (`da_nang`, `ha_noi`, `ha_noi_big`) × 2 chế độ trọng số (`peak` toàn cục và `incident` cục bộ ×3 trong 5 vùng bán kính 1,5 km). Landmark `stale` tính trên trọng số `time_free`; `fresh` tính lại trên chế độ đang xét. Heuristic A* nhân `1/v_max` đúng theo chế độ. `verify` phải báo 0 sai lệch. |
| D13 | **Không chỉnh gì trên hold2.** Chạy đánh giá cuối đúng một lần (S10); nếu phải chạy lại vì lỗi mã thì ghi rõ lý do và lỗi. |
| D14 | **Báo cáo mọi kết quả, kể cả âm.** Không bỏ cặp (đồ thị, chế độ) nào đã đo. |

---

## 3. Song song hay tuần tự?

### 3.1. Câu trả lời ngắn

**Pha hỗn hợp.** Mọi việc *đo thời gian* phải tuần tự và độc quyền máy; viết mã, phân tích dữ liệu đã có và viết tài liệu chạy song song được.

Lý do: benchmark đo từng phép tìm đường ở mức 0,1–10 ms. Một tiến trình nặng khác (dựng đồ thị, huấn luyện, trình duyệt, antivirus quét) đủ làm đổi nhãn "thuật toán nhanh nhất". Dữ liệu hiện có đã cho thấy hậu quả: ở 116k, tỉ lệ A* thắng là 82,5% ở tập dev nhưng 52,6% ở holdout, nhiều khả năng do khác phiên đo.

### 3.2. Sơ đồ phụ thuộc

```
S0 dọn nền ───────────────┐ (song song với mọi thứ, không đo)
S1 giao thức đo (đo 20 ph)┤
                          ▼
              S2 dựng 5 đồ thị mới ──► S3 ĐO dev ──► S4 ML dev (LOGO) ──┐
                          │                                              ├─► S7 cổng + dự báo (dev) ─┐
              S5 mã ALT + đồ thị thời gian ──► S6 ĐO dev ALT ────────────┘                           │
                                                                                                      ▼
                                                                                 S8 FREEZE v2 (tag freeze-v2)
                                                                                                      │
                                                                                 S9 sinh hold2 + ĐO (độc quyền)
                                                                                    │                 │
                                                                                    ▼                 ▼
                                                                    S10 đánh giá cuối       S11 máy thứ hai (máy khác)
                                                                                    │
S12 demo/API (song song từ S4) ────────────────────────────────────────────────────┤
                                                                                    ▼
                                                              S13 báo cáo ─► S14 slide/Q&A/video ─► S15 kiểm toán cuối
```

**Hàng đợi đo trên máy chính (tuần tự, không chen nhau):** S1 → S3 → S6 → S9. S11 chạy trên máy khác nên song song được với S10.

### 3.3. Quy tắc "đèn đỏ / đèn xanh"

- Mọi lệnh đo chạy qua `scripts/run_bench_batch.ps1` (tạo ở S1). Script này tạo `data/benchmarks/.bench_lock` khi bắt đầu và xoá khi xong.
- **Đèn đỏ** (lock tồn tại): các session khác **không** được chạy dựng đồ thị, huấn luyện, `npm`, `uvicorn`, build C++, hay bất kỳ việc nào dùng >10% CPU. Chỉ được sửa văn bản và đọc file.
- **Đèn xanh** (không có lock): được chạy việc nặng, nhưng **không được bắt đầu đo** nếu một session khác đang chạy việc nặng. Script đo tự kiểm tra CPU nền <10% trong 30 giây trước khi chạy.
- Trong cửa sổ đo: cắm sạc, chọn "High performance", đóng trình duyệt và IDE nặng, tắt tìm kiếm/cập nhật Windows nếu được.
- **Canary:** mỗi cửa sổ đo chạy 200 truy vấn tham chiếu cố định trên `ha_noi` ở đầu và cuối. Nếu trung vị của bất kỳ thuật toán nào lệch >10% giữa đầu và cuối, hoặc >15% so với lần đo chuẩn ở S1, cửa sổ đó bị đánh dấu không hợp lệ và phải đo lại.

### 3.4. Sở hữu file khi nhiều session chạy cùng lúc

Các session dùng chung một thư mục làm việc (dữ liệu nằm ngoài git nên không dùng được worktree). Mỗi session chỉ sửa file thuộc phần mình:

| Session | File sở hữu |
|---|---|
| S0 | `.gitignore`, `requirements.txt`, `tests/`, `benchmark/README.md`, thư mục lưu trữ nháp, `api/schemas.py` (chỉ chú thích) |
| S1 | `scripts/run_bench_batch.ps1`, `scripts/bench_canary.py`, `ml/graphs.py`, `docs/results/session_drift.md` |
| S2 | `pipeline/graph_features.py`, `pipeline/generate_queries.py` (chế độ mới), `data/processed/<đồ thị mới>*` |
| S4, S7, S10 | `pipeline/features_v2.py`, `ml/pooled.py`, `ml/gate.py`, `ml/breakeven.py`, `scripts/final_eval_v2.py`, `docs/results/*_v2*` |
| S5–S6 | `benchmark/src/*`, `pipeline/perturb_weights.py`, `scripts/time_weights_experiment.ps1`, `data/processed/*_t*` |
| S12 | `api/`, `web/`, `scripts/deploy_models.py` (bản v2) |
| S13–S14 | `docs/BAO_CAO_*`, `docs/SLIDES_*`, `docs/QA_BAO_VE.md`, `scripts/build_*` |

Commit theo đường dẫn cụ thể (`git add <paths>`), không `git add -A`. **Không dùng nhánh riêng cho từng session**: thư mục làm việc dùng chung nên `git checkout` của một session sẽ đổi file của mọi session khác. Tất cả commit thẳng trên nhánh hiện tại, chỉ các đường dẫn của mình.

---

## 4. Lịch tham khảo, Go/No-Go và cắt giảm

| Giai đoạn | Session | Công sức | Ghi chú |
|---|---|---|---|
| Nền | S0, S1 | 1 ngày | S0 và S1 song song |
| Dữ liệu B | S2, S3 | 1,5 ngày | S3 chạy qua đêm |
| ML dev | S4 (+ S5 song song) | 2 ngày | |
| ALT dev + cổng | S6, S7 | 1,5 ngày | S6 chạy qua đêm |
| Freeze + hold2 | S8, S9 | 1 ngày | S9 chạy qua đêm |
| Đánh giá cuối | S10, S11, S12 | 1,5 ngày | S11, S12 song song với S10 |
| Viết | S13, S14, S15 | 3 ngày | Một phần bắt đầu sớm (mục 3.2) |
| **Tổng đường găng** | | **khoảng 9–11 ngày** | Nếu thiếu ngày, cắt theo danh sách dưới |

**Điểm Go/No-Go**

- **G1 (sau S1):** nếu `session_drift` cho thấy lệch phiên >15% ở bất kỳ thuật toán nào, mọi tập dev/hold phải đo xen kẽ trong cùng một cửa sổ. Cập nhật S3 và S9 trước khi chạy.
- **G2 (sau S3):** nếu độ trùng nhãn khi chia đôi 11 lần đo <85% ở đồ thị mới nào, xem lại đồ thị đó (bbox quá nhỏ hoặc nhiễu) trước khi dùng.
- **G3 (sau S4):** nếu huấn luyện gộp không có net>1 ở đồ thị nào, **vẫn tiếp tục**, ghi kết quả âm và chuyển trọng tâm sang S6–S7. Không làm quá mức để "cứu" kết quả.
- **G4 (trước S8):** mọi quyết định mô hình, đặc trưng, cổng phải xong. Sau freeze không sửa.

**Danh sách cắt (theo thứ tự cắt trước)**

1. S11 máy thứ hai (giữ tối thiểu 1 đồ thị nếu có máy).
2. Chế độ `incident` trong S5–S6 (giữ `peak`).
3. Giảm đồ thị mới từ 5 xuống 3 (`ho_chi_minh`, `hai_phong`, `can_tho`).
4. Biến thể cổng `G3` theo từng truy vấn (giữ `G2`).
5. Video demo mới.

**Không cắt:** S0 (các lỗi tài liệu), S1 (giao thức đo), hold2 với hai baseline, cập nhật báo cáo.

---

## 5. Các session

> Quy ước thời lượng là ước lượng cho một người có hỗ trợ agent. "ĐO" nghĩa là chiếm máy độc quyền.

### S0 — Dọn nền, kiểm thử, vệ sinh repo (0,5 ngày, không đo)

**Vào:** repo hiện tại. **Song song:** có (mọi session).

- [ ] Tạo tag `pre-v2` ở commit hiện tại. Xử lý `.gitignore` đang sửa dở (xem `git diff .gitignore`, commit nếu hợp lý).
- [ ] Chuyển các file thừa ở thư mục gốc (ảnh `budgets-*`, `transactions-*`, `analytics-*`, `notion_*`, `sheet_*`, `claude-*`, `transactions-390.md`…) sang thư mục **ngoài repo** theo lựa chọn của người dùng. Không xoá khi chưa được đồng ý.
- [ ] Chuyển file nháp `docs/_rw_*`, `docs/_rewrite_*`, `docs/_req_*`, `docs/_rewrite_*.txt` vào `docs/_drafts/`. Giữ `docs/_vku_*` (bản dựng VKU đang dùng).
- [ ] Đánh dấu `docs/HO_SO_DU_AN_ROUTEPICK.md` là lỗi thời ở dòng đầu (đã có ghi chú ở PHAN_BIEN_VONG_3, nhưng file chính cần tự nói).
- [ ] Cập nhật `requirements.txt`: bỏ `osmnx`, `shap` (không dùng); thêm `pyrosm`, `scipy`, `onnxruntime`, `skl2onnx`, `pypdf`, `python-docx`. Ghi phiên bản đang dùng.
- [ ] Cập nhật `benchmark/README.md` cho đúng CLI thật (`bench`, `verify`, `landmarks`, `solve`, `nearest`, định dạng CSV thật).
- [ ] `api/schemas.py`: sửa mô tả `tau` (nay không còn tác dụng, mặc định trong mã là 0,40). Xoá `DEFAULT_TAU`, `tau` khỏi nhật ký nếu không dùng, hoặc ghi chú rõ là di sản.
- [ ] Tạo `tests/` với pytest tối thiểu:
  - `test_features.py`: đặc trưng landmark bất biến theo hoán vị, số cột = 38, không có cột rò rỉ (`t_*`, `nodes_*`, `path_length_m`).
  - `test_lowerbound.py`: `lb ≤ d` trên 200 truy vấn của `da_nang` (dùng `verify` hoặc Dijkstra Python nhỏ).
  - `test_gate.py`: cổng 10 km trả đúng nhánh.
  - `test_onnx_parity.py`: ONNX khớp scikit-learn trên 200 dòng.
- [ ] Chạy `pytest -q` xanh.

**Xong khi:** test xanh, repo sạch, `git status` không còn file lạ ngoài `data/`.

### S1 — Giao thức đo, chẩn đoán lệch phiên, registry (0,5–1 ngày, có đo ngắn ~20 phút)

**Vào:** S0 không bắt buộc. **Song song:** viết mã song song được; phần đo độc quyền.

- [ ] Viết `scripts/run_bench_batch.ps1`: nhận danh sách (đồ thị, tập truy vấn, thuật toán, đầu ra); kiểm tra sạc/CPU nền; tạo/xoá `.bench_lock`; chạy tuần tự; ghi `data/benchmarks/_manifest.json` (thời gian, hash commit, SHA256 của exe, tên máy, kế hoạch nguồn điện); chạy canary đầu và cuối.
- [ ] Viết `scripts/bench_canary.py`: 200 truy vấn tham chiếu cố định (seed 99) trên `ha_noi`; lưu trung vị theo thuật toán; so với lần chuẩn.
- [ ] **Chẩn đoán lệch phiên (quan trọng):** đo lại **300 truy vấn dev** và **300 truy vấn hold1** của `ha_noi_big` ngay bây giờ. So trung vị từng thuật toán với giá trị đã lưu trong `ha_noi_big_features_3k.csv` và `ha_noi_big_holdout_features.csv`. Làm tương tự cho `vn_north` (để có đối chứng ổn định). Ghi `docs/results/session_drift.md`: bảng lệch theo thuật toán; kết luận lệch phiên có thật hay không; ảnh hưởng tới nhãn.
- [ ] Viết `ml/graphs.py`: registry `GRAPHS = {slug: {dev_features, hold1_features, hold2_features, hold2u_features, nodes, bbox, weight}}`. Mọi script mới đọc từ đây, **không** hard-code danh sách như `holdout_eval.py`.
- [ ] Cập nhật **G1** ở mục 4 theo kết quả.

**Xong khi:** `session_drift.md` có số, registry chạy, script đo có khoá và canary.

### S2 — Dựng 5 đồ thị mới + truy vấn dev + landmark + đặc trưng cấp đồ thị (1 ngày, nặng CPU, không đo)

**Vào:** S1 (registry). **Chỉ chạy khi đèn xanh.** **Song song:** với S5 (cẩn thận tranh CPU), S0.

Với mỗi đồ thị mới (bbox ở Phụ lục B, kiểm tra và chỉnh):

- [ ] `python pipeline/build_graph.py --pbf data/raw/vietnam-latest.osm.pbf --city <slug> --bbox <...> --out-dir data/processed`
- [ ] Ghi bảng chấp nhận: đỉnh, cạnh, tỉ lệ giữ lại sau SCC, bậc ra trung bình. Mục tiêu 30k–200k đỉnh và tỉ lệ giữ lại ≥90%. Chỉnh bbox nếu lệch; ghi lại lần chỉnh.
- [ ] Thêm chế độ `--mode uniform` vào `pipeline/generate_queries.py` (cặp nguồn–đích ngẫu nhiên đều trên các đỉnh, không phân tầng, vẫn loại <100 m và trùng đỉnh). **Không đổi hành vi chế độ mặc định** (v1).
- [ ] Sinh `dev` 3.000 truy vấn (seed 42, phân tầng): `data/processed/<slug>_dev_queries.csv`. Ghi cơ cấu thực tế gần/trung bình/xa (đồ thị nhỏ có thể thiếu "xa"; nếu vậy ghi lại như đã làm với Bắc Bộ).
- [ ] `routepick_bench.exe landmarks --city <slug> --k 16 --out data/processed/<slug>_landmarks.csv`.
- [ ] `routepick_bench.exe verify` trên 1.000 truy vấn dev: 0 sai lệch (đúng đắn thuật toán trên đồ thị mới).
- [ ] Viết `pipeline/graph_features.py` → `data/processed/<slug>_graphfeat.json` cho **cả 9 đồ thị**: `g_log_n`, `g_mean_edge_len`, `g_oneway_share` (1 − tỉ lệ cạnh có cạnh ngược), `g_deg3plus_share`, `g_diam_m` (đường chéo bbox), `g_lbtight` (trung vị `lb/euclid` trên 500 cặp ngẫu nhiên, dùng landmark sẵn có). Không chạy tìm kiếm nào.
- [ ] Cập nhật registry với 5 đồ thị mới.

**Xong khi:** 9 đồ thị có `nodes/edges/landmarks/graphfeat`; 5 đồ thị mới có `dev_queries`; `verify` 0 sai lệch.

### S3 — ĐO dev cho 5 đồ thị mới (độc quyền, khoảng 2–4 giờ, qua đêm)

**Vào:** S2. **Lock:** có.

- [ ] Chạy qua `run_bench_batch.ps1`: `bench --repeat 11` cho 5 đồ thị mới trên `dev_queries` (3 thuật toán), canary đầu/cuối.
- [ ] `pipeline/extract_features.py` (v1) để có `data/processed/<slug>_dev_features.csv`.
- [ ] Kiểm tra chất lượng nhãn như E1: CV runtime theo cặp, độ trùng nhãn khi chia đôi 11 lần đo, độ chênh best-vs-second. Bảng vào `docs/results/dev_quality_new_graphs.md`.
- [ ] Đo `label mix` và `best_fixed` cho từng đồ thị mới; đưa vào registry.
- [ ] **G2:** đồ thị nào có độ trùng nhãn <85% thì đánh dấu và quyết định (đổi bbox / giữ lại có ghi chú).

**Xong khi:** 9 đồ thị đều có `dev_features.csv`; canary hợp lệ.

### S4 — ML dev: đặc trưng v2, huấn luyện gộp, LOGO (2 ngày, không đo)

**Vào:** có thể viết mã ngay sau S2 (dùng 4 đồ thị cũ), **chạy đầy đủ sau S3**. Huấn luyện nặng CPU: chạy khi đèn xanh. **Song song:** viết mã song song được với S3.

- [ ] `pipeline/features_v2.py`: lớp `CityContextV2` kế thừa `CityContext` (không sửa `features.py`). Thêm đặc trưng không phụ thuộc quy mô: `s_euclid_over_diam`, `s_log_hops`, các `lm_k/euclid` cho k=1..4, giữ các tỉ lệ vô hướng sẵn có; ghép 4 đặc trưng `g_*` đã chọn ở D5. Xuất ba tập cột `V0/V1/V2`.
- [ ] `ml/pooled.py`:
  - Gộp dev của các đồ thị với **trọng số mỗi đồ thị bằng nhau**.
  - So sánh `V0/V1/V2` × {LogReg, MLP, HistGB, RF} trong LOGO trên dev. Thêm biến thể **cost-sensitive** (trọng số mẫu = chênh thời gian best vs second, chuẩn hoá theo đồ thị) nếu `MLPClassifier` hỗ trợ `sample_weight`; nếu không, so sánh bằng HistGB và ghi chú.
  - Trong mỗi LOGO: báo net (cổng 10 km) theo hai baseline `B_dev`/`B_hold-on-dev`, oracle, W/T/L, đối chiếu với mô hình **trong cùng đồ thị** (5-fold OOF).
  - Chế độ chuyển giao `Z0` (baseline suy ra từ hồi quy log-runtime gộp, cộng dồn dự đoán), `F100`, `F+` (N=300, 1000, 3000) trên dev bằng cách chia dev đích.
  - **Chạy lại ablation, lần này gồm cả 16 đặc trưng `lm_k`** (bản trong báo cáo chỉ dùng 22 trong 38 cột).
  - Importance (permutation) cho biến thể được chọn. Không dùng SHAP.
- [ ] Quy tắc chọn (đăng ký trước): chọn biến thể có **trung bình net LOGO cao nhất**; nếu hai biến thể chênh <0,005 thì chọn biến thể ít cột hơn / không có `g_*`. Mô hình triển khai vẫn là MLP nếu nằm trong 0,01 net so với họ tốt nhất.
- [ ] Đầu ra: `docs/results/logo_dev.json`, `logo_dev.md`, `ablation_v2.json`, hình `docs/figures/logo_net_by_graph.png`, `learning_curve_target_queries.png`.
- [ ] **G3.**

**Xong khi:** có bảng LOGO 9 đồ thị cho các biến thể; ghi quyết định biến thể cuối vào mục 8.

### S5 — Mã cho ALT lỗi thời + đồ thị trọng số thời gian (1 ngày, không đo; dựng đồ thị tốn CPU)

**Vào:** S1. **Song song:** viết mã song song với S3/S4; dựng đồ thị chỉ khi đèn xanh.

- [ ] Viết `scripts/time_weights_experiment.ps1` để tái lập đầy đủ Phụ lục C (hiện chưa có script nào lưu lại lệnh).
- [ ] Dựng bộ đồ thị `time_free` cho `da_nang`, `ha_noi`, `ha_noi_big`: slug `<g>_tfree`, `--weight-mode time_free`. Bộ `time_peak` đã có cho `da_nang` và `ha_noi` (`*_time`); dựng thêm cho `ha_noi_big`. **Kiểm tra id đỉnh trùng với đồ thị chiều dài** (cùng số đỉnh, cùng `osm_id` theo id) và số cạnh bằng nhau.
- [ ] `pipeline/perturb_weights.py`: tạo `<g>_tinc_edges.csv` = trọng số `tfree` nhân 3 cho các cạnh có điểm giữa trong 5 vùng bán kính 1,5 km (chọn ngẫu nhiên, seed cố định); ghi danh sách vùng vào JSON.
- [ ] Sửa `benchmark/src`:
  - `bench`/`verify` nhận `--landmarks-stale` và `--landmarks-fresh`, sinh hai thuật toán `alt_stale` và `alt_fresh`.
  - `--algos` đã có; thêm hai tên mới.
  - Kiểm tra `h-scale` cho A* với `v_max` đúng của từng chế độ (`time_free`: 90 km/h; `peak`: 76,5 km/h; `incident`: như `time_free`).
- [ ] Landmark `stale` = tính trên `<g>_tfree`; `fresh` = tính trên đồ thị của chế độ đang đo. Đo thời gian tính lại landmark (giây) cho từng đồ thị để báo chi phí cập nhật.
- [ ] `pipeline/extract_features.py`: nhận `--algos` để dùng portfolio 5 thuật toán.
- [ ] `verify` với 4–5 thuật toán: **0 sai lệch** trên 1.000 truy vấn cho mỗi (đồ thị, chế độ). Nếu có sai lệch, dừng: gần như chắc chắn là lỗi admissible/consistent.
- [ ] Đo độ chặt landmark: trung vị `lb/d` cho `stale` và `fresh` ở từng chế độ.

**Xong khi:** `verify` 0 sai lệch ở cả 6 tổ hợp, có bảng độ chặt, script tái lập.

### S6 — ĐO dev ALT (độc quyền, khoảng 3–5 giờ, qua đêm)

**Vào:** S5. **Xếp hàng sau S3.**

- [ ] Với 3 đồ thị × 2 chế độ (`peak`, `incident`): bench 3.000 truy vấn dev (các file `_3k` hiện có, cùng cặp nguồn–đích với chế độ chiều dài để so sánh), portfolio 5 thuật toán (`dijkstra, astar, bidir, alt_stale, alt_fresh`), `--repeat 11`, canary.
- [ ] Trích đặc trưng v1 (landmark từ `tfree`, vì đó là thứ có sẵn lúc phục vụ).
- [ ] Phân tích dev (OOF 5-fold): với mỗi tổ hợp, đo tổng thời gian từng thuật toán, headroom portfolio 3 và portfolio 5, `φ`, `ρ`, net. Trả lời đúng câu hỏi:
  1. Khi landmark lỗi thời, ALT còn nhanh hơn A* bao nhiêu lần?
  2. Headroom hồi phục từ 0,4% lên bao nhiêu?
  3. Bộ chọn có net>1 so với baseline mạnh nhất (kể cả ALT) không?
  4. `alt_fresh` có đáng tính lại không (so chi phí tính lại landmark)?
- [ ] Đầu ra: `docs/results/alt_regimes_dev.json/md`, hình `docs/figures/alt_regimes.png`.

**Xong khi:** bảng 6 tổ hợp, kèm kết luận thẳng (dù ALT vẫn áp đảo thì cũng ghi rõ).

### S7 — Cổng chi phí học được + dự báo hoà vốn (dev) (1 ngày, không đo)

**Vào:** S4 (mô hình gộp, OOF), S6 để lấy thêm điểm chế độ (có thể làm phần đầu trước S6). Chạy khi đèn xanh.

**Cổng (D10)**

- [ ] `ml/gate.py`: hồi quy tuyến tính trên `log T_base` với đặc trưng rẻ (`log euclid`, `lm_1/euclid`, `lb_max/euclid`, `g_*` nếu V2). Xuất hệ số ra JSON, hàm dự đoán thuần numpy (một vài phép nhân).
- [ ] `G2`: `θ = c/(φ̂·h)` với `φ̂, h` ước lượng bằng CV trên dev của đồ thị đích (LOGO: trên các đồ thị khác). Gọi mô hình khi `T̂_base > θ`.
- [ ] `G3`: hồi quy tuyến tính trên `g(x) = T_base − T_min`; gọi mô hình khi `ĝ(x) > c`.
- [ ] Đo chi phí cổng (µs) và cộng vào chi phí tổng. Nếu >5 µs thì loại biến thể.
- [ ] So `G0/G1/G2/G3` bằng LOGO trên dev theo quy tắc D10; ghi quyết định.

**Dự báo hoà vốn (D11)**

- [ ] `ml/breakeven.py`: thu thập điểm `(đồ thị, chế độ trọng số)` từ 9 đồ thị chiều dài + 6 tổ hợp ALT/thời gian ≈ 15 điểm. Cho mỗi điểm đo thật `h, T̄, φ, ρ, net` (dev).
- [ ] Mô phỏng pilot: lấy N∈{50, 100, 300, 1000} truy vấn con ngẫu nhiên (50 lần lặp) của dev, ước lượng `h, T̄, φ̂` bằng mô hình gộp (LOGO), dự báo `net`; so với net đo trên toàn dev. Báo MAE, độ chính xác "net>1?" theo N.
- [ ] Đây là bản dev. Bản xác nhận trên hold2 chạy ở S10.

**Xong khi:** ghi quyết định cổng (giữ `G1` hay đổi) và sai số dự báo theo N vào mục 8.

### S8 — FREEZE v2 (0,25 ngày)

**Vào:** S4, S6, S7 xong. **G4.** **Làm một mình, không song song.**

- [ ] Đo lại chi phí quyết định một lần trên máy yên tĩnh (ONNX MLP, đặc trưng, cổng học được nếu chọn): `scripts/measure_overhead.py` hoặc bản mới. Quy tắc D8.
- [ ] Viết `docs/PIPELINE_FREEZE_V2.md` gồm: biến thể đặc trưng, danh sách cột, siêu tham số, họ mô hình, cổng được chọn, baseline `B_dev`/`B_hold`, chi phí quyết định, quy tắc chuyển giao `Z0/F100/F+`, giao thức dự báo hoà vốn, các đồ thị và chế độ ALT, thông số canary, SHA256 của: danh sách cột, các file mã trong `ml/`, `pipeline/features_v2.py`, `benchmark/src/*`.
- [ ] Huấn luyện mô hình triển khai cuối (một lần) trên dev theo đúng freeze; lưu `ml/models/_v2/`.
- [ ] `git tag freeze-v2`.

**Xong khi:** tag tồn tại, `PIPELINE_FREEZE_V2.md` được commit **trước** khi tạo bất kỳ file hold2 nào.

### S9 — Sinh hold2 + ĐO (độc quyền, khoảng 5–8 giờ, qua đêm hoặc hai đêm)

**Vào:** S8. **Lock:** có.

- [ ] Sinh `hold2` (2.000, seed 3031, phân tầng) và `hold2u` (1.000, seed 3032, uniform) cho **9 đồ thị**. Kiểm tra không có cặp nào trùng với dev hoặc hold1.
- [ ] Bench (3 thuật toán, `--repeat 11`) cho 9 đồ thị × `{hold2, hold2u}`. **Cùng cửa sổ đo cho dev lấy mẫu lại?** Nếu `session_drift` ở S1 báo lệch phiên đáng kể: đo xen kẽ thêm 500 truy vấn dev trong cùng cửa sổ để hiệu chỉnh/đối chiếu.
- [ ] Bench 3 đồ thị × 2 chế độ ALT trên `hold2` (5 thuật toán).
- [ ] Trích đặc trưng v2 cho hold2/hold2u; `verify` 0 sai lệch trên 8.000+ truy vấn mới.
- [ ] Canary ở đầu và cuối mỗi cửa sổ; cửa sổ không hợp lệ phải đo lại.

**Xong khi:** file `*_hold2_features.csv`, `*_hold2u_features.csv` cho 9 đồ thị; nhật ký canary hợp lệ.

### S10 — Đánh giá cuối (một lần) (1 ngày, không đo)

**Vào:** S9. **Không chỉnh gì sau khi xem kết quả (D13).**

- [ ] `scripts/final_eval_v2.py` chạy một lệnh, sinh `docs/results/RESULTS_FINAL_V2.md/json`:
  1. **Gộp/LOGO trên hold2** (D9): `Z0`, `F100`, `F+(300/1000/3000)`, so với mô hình trong cùng đồ thị. Hai baseline `B_dev` và `B_hold`. Đường cong học theo số truy vấn đích.
  2. **hold2u (uniform):** net theo cơ cấu tự nhiên.
  3. **Đường cong net theo cơ cấu truy vấn:** gán lại trọng số các tầng gần/trung bình/xa đã có (ví dụ tỉ lệ xa từ 0% đến 60%), kèm cơ cấu "thực tế" ước lượng. Hình `docs/figures/net_vs_far_share.png`.
  4. **Cổng:** `G0/G1/G2/G3` trên hold2 (theo kết luận ở S7).
  5. **Dự báo hoà vốn trên hold2:** MAE và độ chính xác quyết định theo N.
  6. **ALT lỗi thời:** bảng 6 tổ hợp trên hold2 như S6.
  7. **Đối chiếu v1:** tái hiện headline v1 (holdout seed 2027) và đưa cạnh hold2; nêu rõ khác biệt, đặc biệt `ha_noi_big` (baseline A* so với Bidirectional trên holdout).
- [ ] Bảng "bảo thủ nhất" cho từng đồ thị (D6) và bảng tóm tắt "đồ thị nào có lãi" với CI.
- [ ] Viết `docs/results/V2_FINDINGS.md`: 1 trang, trả lời thẳng từng điểm yếu 1–5 bằng số liệu (đạt hay không đạt).

**Xong khi:** `RESULTS_FINAL_V2.md` là nguồn số duy nhất cho phần viết lại.

### S11 — Máy thứ hai (0,5 ngày, trên **máy khác**, song song được với S10)

**Vào:** S9. **Điều kiện:** có máy thứ hai (mục 0).

- [ ] Sao chép `routepick_bench.exe` (đã `-static`) và dữ liệu nhỏ cần thiết (`nodes/edges/landmarks`) của 3 đồ thị (`da_nang`, `ha_noi`, `ha_noi_big`) cùng `hold2` (cắt còn 600 truy vấn đầu).
- [ ] Chạy cùng giao thức (sạc, hiệu năng cao, canary). Ghi cấu hình máy (CPU, RAM, hệ điều hành).
- [ ] So sánh với máy chính: độ trùng nhãn, thứ hạng thuật toán, net của chính sách đóng băng.
- [ ] Đầu ra: `docs/results/second_machine.md`. Kết quả là **định tính**: thứ hạng và dấu của net có giữ không.

### S12 — Demo/API cập nhật (1 ngày, có thể bắt đầu từ sau S4)

**Song song:** có (không đo; không chạy khi có khoá). **Số liệu chốt sau S10.**

- [ ] `api/main.py`: `CITY_LABELS` mở rộng ít nhất cho `ha_noi_big`, `vn_north` (nơi có kết quả mạnh nhất) và 1–2 đồ thị mới; tự đọc danh sách từ registry/`deploy.json` thay vì hard-code.
- [ ] `scripts/deploy_models.py` (bản v2): huấn luyện/xuất ONNX cho đồ thị mới; ghi `deploy.json` (cổng, baseline, chi phí).
- [ ] `pipeline/build_db.py`: mở rộng `CITIES`.
- [ ] `pipeline/export_web_geojson.py`: GeoJSON cho đồ thị lớn có thể rất nặng; thêm tuỳ chọn chỉ vẽ đường chính cho khung nhìn tổng quan (không ảnh hưởng truy vấn).
- [ ] `/benchmark/summary` đọc từ `RESULTS_FINAL_V2.json` (kèm v1).
- [ ] Thêm hiển thị cho biết nhánh cổng, chi phí quyết định, baseline đang dùng.
- [ ] Kiểm thử bằng tay: 1 truy vấn dưới cổng, 1 truy vấn trên cổng, ở ít nhất 3 đồ thị.

### S13 — Viết lại báo cáo (3 ngày; chia ba phần có thể song song)

**Vào:** Các nội dung không phụ thuộc số liệu mới (S13a) bắt đầu sau S8. Chương kết quả (S13b) sau S10. **Dùng skill `vku-do-an-report`** để dựng DOCX/PDF.

**S13a — Chương 1–2 và phụ lục A, B**
- [ ] Đổi "định luật/lý thuyết" thành **"phân tích hoà vốn"**; gọi đồ thị là **"vùng đô thị cắt theo bbox"**.
- [ ] Mô tả đầy đủ pipeline v2 (đặc trưng không phụ thuộc quy mô, huấn luyện gộp, cổng, kiểm tra đúng đắn trên đồ thị mới).
- [ ] Sửa Mục 2.7 (hai cách chọn baseline) cho đúng với D6; sửa mâu thuẫn "baseline trên chính tập đang xét" và "chốt trên train".

**S13b — Chương 3 (kết quả)**
- [ ] Giữ bảng holdout v1 như kết quả đã đóng băng; thêm bảng v2 và bảng "bảo thủ nhất" (xem mục 5.S10).
- [ ] Viết lại Bảng 3.1: **số liệu và nguồn thống nhất** (dev 3.000 của từng đồ thị, trung vị và tỉ lệ thắng từ file dev thật).
- [ ] Giải thích lệch dev–holdout ở 116k bằng kết quả S1.
- [ ] Thêm các mục mới: chuyển giao khi huấn luyện gộp, ALT lỗi thời, cổng học được, dự báo hoà vốn, máy thứ hai, đường cong theo cơ cấu truy vấn.
- [ ] Sửa ablation (Bảng 3.7) bằng kết quả đã gồm `lm_k`.

**S13c — Chương 4, kết luận, tóm tắt**
- [ ] Viết lại thông điệp điểm yếu 5: *"học máy quyết định khi nào đáng gọi học máy; giá trị bị chặn bởi headroom của portfolio"*.
- [ ] Cập nhật hạn chế (một máy → hai máy; còn lại giữ trung thực), hướng phát triển (CH, giao thông thật, so với OSRM).
- [ ] Bảng 4.1 đối chiếu mục tiêu theo kết quả thật. **Xoá dòng rác `4 minutes ago`**; sửa số trang theo file build.

**Cuối S13:** build lại DOCX/PDF (cả bản thường và bản VKU); đếm trang thật; chạy kiểm toán số liệu (S15).

### S14 — Slide, Q&A, video (1–1,5 ngày)

- [ ] Cập nhật slide tiếng Anh: slide 2 theo số liệu đã sửa; thêm 2–3 slide cho kết quả v2 (LOGO, ALT lỗi thời, dự báo hoà vốn); giữ tối đa 15–17 slide.
- [ ] `docs/QA_BAO_VE.md`: sửa câu 4, 8, 10 theo D6; thêm câu về chuyển giao gộp, ALT lỗi thời, máy thứ hai, "sao baseline ở 116k khác nhau".
- [ ] Quay video demo 2–3 phút (chưa làm).
- [ ] Diễn tập: đọc to 10 câu khó nhất, bấm giờ <45 giây mỗi câu, mỗi câu một con số.

### S15 — Kiểm toán cuối và đóng gói (0,5 ngày)

- [ ] `scripts/audit_numbers.py`: đọc `docs/results/claims.json` (danh sách các số chính: tên, giá trị, file nguồn), kiểm tra từng số có xuất hiện đúng trong báo cáo `.md`, slide `.html`, và `docs/QA_BAO_VE.md`. Báo cáo mọi chỗ lệch.
- [ ] Kiểm tra không còn: `4 minutes ago`, "38 trang" sai, "đồ thị thành phố" không chính xác, "AI4Life", "trọng số haversine" (trọng số là `length` của pyrosm).
- [ ] Kiểm tra số trang DOCX/PDF thật và cập nhật mọi chỗ nhắc số trang.
- [ ] `pytest -q` xanh, `verify` chạy lại trên mẫu, quick-start trong `README.md` chạy được từ đầu trên thư mục sạch (ít nhất cho một đồ thị nhỏ).
- [ ] Cập nhật `README.md` (bảng kết quả v1 và v2, danh sách đồ thị, cách chạy).
- [ ] `git tag final-v2`, ghi `docs/results/MANIFEST.md` (commit, SHA256 của mô hình, exe, PBF), sao lưu zip repo + báo cáo + slide + video.

---

## 6. Rủi ro đã biết

| Rủi ro | Xử lý |
|---|---|
| Lệch phiên đo làm nhãn mất nhất quán giữa dev và hold | S1 chẩn đoán, canary mỗi cửa sổ, đo xen kẽ nếu cần |
| Huấn luyện gộp vẫn không chuyển giao được | Chấp nhận kết quả âm (G3); `F100` và `F+` cho thấy cần bao nhiêu truy vấn đích; nội dung vẫn là kết quả nghiên cứu |
| Chỉ 9 đồ thị nên đặc trưng cấp đồ thị dễ quá khớp | Tối đa 4 đặc trưng `g_*`, chọn bằng LOGO, quy tắc ưu tiên mô hình đơn giản (S4) |
| ALT vẫn áp đảo cả khi lỗi thời | Kết luận mạnh hơn cho bài toán chọn, không phải thất bại |
| Cổng học được không hơn 10 km | Quy tắc D10: giữ `G1` và nói 10 km đã gần tối ưu |
| Đồ thị mới có ít truy vấn "xa" (bbox nhỏ) | Ghi cơ cấu thực tế như với Bắc Bộ; kiểm tra `hold2u` |
| HCM quá lớn, đo lâu | Thu nhỏ bbox cho tới ≤200k đỉnh |
| Sai lệch giữa tài liệu và số liệu khi làm song song | `claims.json` + `audit_numbers.py` (S15); S13 chỉ lấy số từ `RESULTS_FINAL_V2` |
| Hết thời gian | Danh sách cắt ở mục 4 |

---

## 7. Phụ lục

### A. Lỗi tài liệu đã biết cần sửa (đối chiếu với repo ngày 15/12/2026)

- [ ] **A1.** Dòng rác `4 minutes ago` trước "TÀI LIỆU THAM KHẢO" trong `BAO_CAO_RoutePick.md`, `_vku_content.md`, cả hai DOCX, cả hai PDF.
- [ ] **A2.** Số trang: Bảng 4.1 ghi "38 trang"; PDF thật 39 (bản thường) và 41 (bản VKU); README ghi 31; PHAN_BIEN_VONG_3 ghi 32.
- [ ] **A3.** Bảng 3.1 ghi "tập huấn luyện 3.000 truy vấn" nhưng lẫn nguồn: trung vị và tỉ lệ thắng của Đà Nẵng/Hà Nội khớp bản 1.000 truy vấn cũ; tỉ lệ thắng 116k (2/55/43) và 297k (4/55/41) không khớp dev 3k (A* 82%). Slide 2 dùng số 116k này.
- [ ] **A4.** Baseline: `PIPELINE_FREEZE.md` ghi chọn "trên chính tập đánh giá"; `RESULTS_FINAL.md` và `scripts/holdout_eval.py` chọn trên train; Mục 2.7 báo cáo tự mâu thuẫn. Ở `ha_noi_big` hai cách cho baseline khác nhau (A* so với Bidirectional); headline 1,089 so với A*, còn so với Bidirectional khoảng 1,048.
- [ ] **A5.** Lệch dev–holdout ở 116k (A* thắng 82,5% so với 52,6%; trung vị Bidirectional 1,13 so với 0,64 ms): chưa được giải thích. S1 xử lý.
- [ ] **A6.** "Công thức hoà vốn" được viết như đóng góp lý thuyết; đổi thành phân tích hoà vốn.
- [ ] **A7.** "Đồ thị thành phố" so với bbox: gọi chính xác là vùng đô thị cắt bbox.
- [ ] **A8.** Ablation (Bảng 3.7) chỉ dùng 22 cột (thiếu 16 cột `lm_k`) trong khi mô hình dùng 38 cột.
- [ ] **A9.** Phụ lục C (trọng số thời gian) không có script tái lập (S5 bổ sung).
- [ ] **A10.** Demo chỉ phục vụ `da_nang` và `ha_noi`; DB chỉ chứa hai thành phố này; kết quả mạnh nhất ở 116k và 297k không demo được.
- [ ] **A11.** `requirements.txt` thiếu `pyrosm`, `scipy`, `onnxruntime`, `skl2onnx`; liệt kê `osmnx`, `shap` không dùng; `benchmark/README.md` mô tả CLI cũ (TODO chưa làm).
- [ ] **A12.** Mô tả `tau` trong `api/schemas.py` (0,60) khác mã (0,40) và tham số này không còn tác dụng. Đồng thời không có unit test.

### B. Vùng đô thị mới (bbox lon_min,lat_min,lon_max,lat_max) — **gần đúng, phải kiểm tra bằng `build_graph`**

| Slug | Vùng | bbox ban đầu | Ghi chú |
|---|---|---|---|
| `hai_phong` | Hải Phòng nội đô | `106.50,20.72,106.85,20.98` | sông nhiều, detour cao |
| `hue` | Huế | `107.40,16.28,107.75,16.58` | sông Hương, đầm phá |
| `can_tho` | Cần Thơ | `105.60,9.90,105.95,10.20` | sông kênh, nhiều đường vòng |
| `nha_trang` | Nha Trang | `109.05,12.10,109.35,12.45` | ven biển, địa hình dài |
| `ho_chi_minh` | TP.HCM lõi | `106.60,10.68,106.90,10.92` | dày, có thể >200k đỉnh; thu nhỏ nếu cần |

Điều kiện chấp nhận: 30k–200k đỉnh, giữ lại ≥90% đỉnh sau SCC, đủ truy vấn xa (nếu không thì ghi cơ cấu thực tế).

### C. Quy ước tên file

```
data/processed/<g>_{nodes,edges}.csv  <g>_graph.json  <g>_landmarks.csv  <g>_graphfeat.json
data/processed/<g>_dev_queries.csv        (đồ thị cũ: <g>_queries_3k.csv, có trong registry)
data/processed/<g>_hold2_queries.csv      <g>_hold2u_queries.csv
data/benchmarks/<g>_{dev,hold2,hold2u}_runs.csv
data/processed/<g>_{dev,hold2,hold2u}_features.csv
data/processed/<g>_{tfree,tpeak,tinc}_*        (chế độ trọng số thời gian)
ml/models/_v2/<tên-biến-thể>/
docs/results/*_v2*.{json,md}
```

### D. Giao thức đo (tóm tắt, dùng cho mọi cửa sổ đo)

Cắm sạc, "High performance", đóng ứng dụng nặng, không chạy gì khác trong cửa sổ. 1 warm-up + 11 lần đo, median, xoay vòng thứ tự thuật toán. Ghi `_manifest.json`. Canary đầu/cuối ± 10%. Cửa sổ không hợp lệ phải đo lại. Không so sánh số tuyệt đối giữa máy; chỉ so thứ hạng và net.

### E. Prompt mẫu để mở session

```
Đọc docs/KE_HOACH_HOAN_THIEN.md mục 0–3, mục 2 (quyết định đã chốt) và mục S<n>.
Kiểm tra data/benchmarks/.bench_lock (đèn đỏ thì chỉ sửa văn bản).
Thực hiện đúng các checkbox của S<n>, không đổi quyết định ở mục 2, không sửa file đóng băng v1.
Chỉ sửa file thuộc quyền sở hữu của S<n> (mục 3.4). Làm trên nhánh feat/s<n>-<tên>.
Khi xong: tick checkbox, ghi log vào mục 8, commit theo đường dẫn cụ thể, báo cho tôi các số quan trọng
và bất kỳ điều gì mâu thuẫn với kế hoạch.
```

Prompt riêng cho S9/S10: thêm câu *"Đây là bước đánh giá cuối: không chỉnh bất cứ thứ gì sau khi thấy số liệu hold2."*

### F. Backlog (không làm trong đợt này, có thể nhắc ở hướng phát triển)

- Cài Contraction Hierarchies (kết quả dự đoán: headroom ≈ 0, củng cố đường cong "portfolio mạnh thì headroom nhỏ").
- Khối lượng theo lô k×m (điểm hẹn): chi phí quyết định chạy lô chỉ ~1,8 µs mỗi dòng; hợp lý để làm tiếp nếu còn thời gian sau S15.
- So sánh với OSRM/GraphHopper chỉ để đặt độ lớn tuyệt đối.
- Dùng thẻ `maxspeed` thật và heuristic A* chặt hơn cho trọng số thời gian.
- Điểm quy mô >1 triệu đỉnh (cả miền Bắc/cả nước) để xem xu hướng tiếp tục không (tốn RAM và bộ nhớ landmark).
- Dữ liệu giao thông thật.

---

## 8. Nhật ký tiến độ (mỗi session thêm một dòng ở đầu bảng)

| Ngày | Session | Việc đã xong | Số quan trọng / quyết định | Ghi chú, vấn đề còn lại |
|---|---|---|---|---|
| | | | | |
