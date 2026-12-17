# Quy tắc chung cho mọi session (đọc hết trước khi làm)

Bạn là một session làm việc **độc lập** trong repo RoutePick tại `D:\Work\Uni\Đồ án` (Windows, PowerShell). Nhiều session khác có thể đang chạy cùng lúc trên cùng máy và cùng thư mục.
Người dùng sẽ không hướng dẫn thêm: **file session của bạn là toàn bộ chỉ dẫn**. Thiếu thông tin thì chọn phương án an toàn nhất, ghi lựa chọn vào báo cáo và làm tiếp. Chỉ dừng khi gặp điều kiện BLOCKED (mục 8).

---

## 1. Dự án trong 12 dòng

- **RoutePick**: chọn thuật toán tìm đường theo từng truy vấn (Dijkstra, A*, Bidirectional) trên mạng đường OSM Việt Nam. Đồ án chuyên ngành 2 (VKU), nhóm Nguyễn Tùng Lâm + Đàm Thanh Phượng.
- Benchmark C++17 (`benchmark/src`) đo 11 lần/truy vấn, lấy median. Python (`pipeline/`, `ml/`, `scripts/`) sinh đồ thị, truy vấn, đặc trưng, huấn luyện MLP 64–32, xuất ONNX. API FastAPI (`api/`), web React (`web/`).
- **Headline v1 (đã đóng băng, tag `freeze-v1`)**: holdout 2.000 truy vấn/đồ thị, MLP + cổng 10 km, chi phí quyết định 51 µs. Net speedup: Đà Nẵng 0,991 · Hà Nội 1,005 · Hà Nội mở rộng 1,089 · Bắc Bộ 1,066. Nguồn: `docs/results/RESULTS_FINAL.md`, `docs/results/holdout_results.json`.
- **Net speedup** = `Σ T_baseline / Σ (T_policy + chi phí quyết định)`. **Headroom** `h = 1 − oracle/baseline`. **φ** = phần headroom mô hình lấy được. **ρ** = chi phí quyết định / thời gian trung bình. `net > 1 ⇔ φh > ρ`.
- Đợt hoàn thiện v2 (bạn đang ở trong đó) vá 5 điểm yếu: (1) ML mỏng → huấn luyện gộp nhiều đồ thị; (2) "sao không dùng ALT" → ALT với landmark lỗi thời; (3) công thức hoà vốn chỉ là phân rã → dự báo từ pilot; (4) phạm vi hẹp → holdout mới + hai baseline + 5 đồ thị mới; (5) "AI thực chất" → cổng chi phí học được.
- Kế hoạch tổng: `docs/KE_HOACH_HOAN_THIEN.md`. Nếu mâu thuẫn với file session của bạn, **file session thắng**.

## 2. Môi trường

- Chạy lệnh ở **thư mục gốc repo**, dùng **đường dẫn tương đối** (đường dẫn tuyệt đối có "Đồ án" làm hỏng tham số dòng lệnh của exe).
- Python 3.11.9, scikit-learn 1.9.1 (`MLPClassifier` hỗ trợ `sample_weight`), onnxruntime, skl2onnx, pyrosm, scipy, pandas, numpy. **Không có** shap. **Chưa có pytest** (S00 sẽ cài): nếu bạn cần chạy test mà `python -m pytest` báo thiếu, tự chạy `python -m pip install pytest`. Máy: i7-9850H, 32 GB RAM.
- g++ ở `C:\Users\Admin\tools\w64devkit\bin\g++.exe`. Build bằng `scripts\build_bench.ps1` (có tham số `-Out`).
- **PowerShell chặn script chưa ký.** Luôn gọi script `.ps1` qua: `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\<tên>.ps1 <tham số>`.
- Dữ liệu thô: `data/raw/vietnam-latest.osm.pbf` (317 MB). Dữ liệu `data/`, `ml/models/`, `*.exe`, `*.onnx` **không nằm trong git**.
- Registry dữ liệu: `ml/graphs.py` (`from ml.graphs import GRAPHS, ALL, OLD, NEW, path`). **Luôn dùng registry**, không hard-code tên file hay danh sách đồ thị. Chạy `python -m ml.graphs` để xem file nào đã có.

## 3. Quy tắc bất biến

1. **Không sửa** các thứ đã đóng băng v1: `pipeline/features.py`, `ml/policy.py`, `ml/train.py`, `scripts/holdout_eval.py`, `scripts/final_tables.py`, `docs/PIPELINE_FREEZE.md`, `docs/results/holdout_results.*`, `docs/results/RESULTS_FINAL.md`, tag `freeze-v1`, và **`benchmark/build/routepick_bench.exe` (exe v1: không bao giờ ghi đè)**. Cần hành vi mới thì tạo file mới (`*_v2.py`). Với file cũ như `pipeline/generate_queries.py` và `pipeline/extract_features.py`, chỉ được thêm tuỳ chọn mới mà **hành vi mặc định không đổi**.
2. **Không xoá dữ liệu** của ai. Không ghi đè file trong `data/` mà session khác tạo. Tên file mới theo `ml/graphs.py`.
3. **Không tạo hay đổi nhánh git.** Thư mục làm việc dùng chung, `git checkout` của bạn sẽ đổi file của mọi session khác. Commit thẳng trên nhánh hiện tại, **chỉ các đường dẫn của bạn**: `git add <đường dẫn>` rồi `git commit -m "..." -- <đường dẫn>`. Không bao giờ `git add -A`, `git add .`, `git reset`, `git stash`, `git rebase`, `git push`. Nếu gặp `index.lock`, đợi 10 giây và thử lại.
4. Chỉ sửa **file bạn sở hữu** (liệt kê trong file session). File chưa tồn tại và nằm trong danh sách "bạn tạo" thì tạo mới.
5. **Không bịa số.** Mọi con số trong báo cáo và tài liệu phải đến từ file kết quả bạn vừa sinh hoặc file đã có; ghi nguồn.
6. **Không tinh chỉnh trên tập đánh giá cuối.** Holdout v1 và hold2 chỉ để chấm; không dùng để chọn mô hình, đặc trưng, ngưỡng.
7. **Kết quả âm vẫn báo cáo nguyên văn.** Không "cứu" số liệu bằng cách đổi định nghĩa sau khi thấy kết quả.
8. Tài liệu viết bằng tiếng Việt học thuật, khách quan, không dùng "em/mình/chúng tôi". Mã theo phong cách repo: docstring đầu file giải thích *vì sao*, `from __future__ import annotations`, CLI bằng `argparse`, ghi kết quả ra JSON + Markdown, comment tối thiểu.

## 4. Quyết định đã chốt (không đổi)

| Mã | Nội dung |
|---|---|
| D1 | 9 đồ thị: `da_nang`, `ha_noi`, `ha_noi_big`, `vn_north` (cũ) + `hai_phong`, `hue`, `can_tho`, `nha_trang`, `ho_chi_minh` (mới). Gọi là "vùng đô thị cắt theo bbox", không phải "cả thành phố". |
| D2 | Tập truy vấn: `dev` (3.000, seed 42), `hold1` (đồ thị cũ, seed 2027, đã dùng, chỉ đối chiếu), `hold2` (2.000 phân tầng 30/40/30, seed 3031), `hold2u` (1.000 uniform, seed 3032). `hold2*` chỉ được sinh **sau** `freeze-v2`. |
| D3 | Portfolio chính: `dijkstra`, `astar`, `bidir`. Chỉ mục ALT thêm `alt_stale`, `alt_fresh`. |
| D4 | Mô hình triển khai: MLP 64–32 + StandardScaler + ONNX, `max_iter=1500`, `early_stopping=True`, seed 42. Họ khác chỉ để so sánh trên dev. |
| D5 | Biến thể đặc trưng: `V0` = 38 cột v1; `V1` = chỉ đặc trưng không phụ thuộc quy mô; `V1a` = `V1` + `log_euclidean`; `V2` = `V1a` + 4 đặc trưng đồ thị (`g_log_n`, `g_lbtight`, `g_oneway_share`, `g_mean_edge_len`). Chọn **chỉ bằng LOGO trên dev**. |
| D6 | Hai baseline: `B_dev` (tổng thời gian nhỏ nhất trên dev của đồ thị đó) và `B_hold` (nhỏ nhất trên chính tập đang chấm). Headline v2 dùng số **thấp hơn** trong hai số. |
| D7 | Độ đo: net speedup theo tổng thời gian, CI bootstrap ghép cặp 2.000 lần (seed 7); phụ: median, p95, thời gian giảm `1−1/net`, W/T/L, oracle. Giữa các đồ thị chỉ mô tả. |
| D8 | Chi phí quyết định ONNX 51 µs (đo lại một lần ở S08, chỉ đổi nếu lệch >20%). Cổng học được phải là công thức tuyến tính tính trực tiếp, ≤ 5 µs, và phải đo. |
| D9 | Chuyển giao LOGO: huấn luyện gộp 8 đồ thị, thử trên đồ thị còn lại. `Z0` zero-shot (baseline suy ra từ hồi quy log-runtime gộp); `F100` (100 truy vấn đích chỉ để chọn baseline; headline chuyển giao); `F+` (thêm N truy vấn đích vào huấn luyện). |
| D10 | Cổng: `G0` không cổng; `G1` 10 km (đóng băng); `G2` hồi quy tuyến tính dự đoán thời gian baseline với ngưỡng `θ = c/(φ̂·h)`; `G3` hồi quy tuyến tính dự đoán mức tiết kiệm từng truy vấn, gọi mô hình nếu `ĝ(x) > c`. Chỉ thay `G1` nếu quy tắc ở S07 được thoả. |
| D11 | Dự báo hoà vốn từ pilot N ∈ {50, 100, 300, 1000}: P1 không cần mô hình (`φ̂` hồi quy theo `log T̄` từ các điểm khác), P2 dùng mô hình gộp zero-shot trên pilot. |
| D12 | ALT: 3 đồ thị (`da_nang`, `ha_noi`, `ha_noi_big`) × 2 chế độ (`peak`, `incident`). Landmark `stale` tính trên `time_free`; `fresh` tính trên chế độ đang đo. `verify` phải 0 sai lệch. |
| D13 | Không chỉnh gì trên hold2. Đánh giá cuối chạy đúng một lần. |
| D14 | Báo mọi kết quả kể cả âm; không bỏ cặp (đồ thị, chế độ) nào đã đo. |

## 5. Khoá đo (rất quan trọng)

Benchmark đo từng phép tìm đường ở mức 0,1–10 ms. Một tiến trình nặng khác chạy cùng lúc làm đổi nhãn "thuật toán nhanh nhất". Vì vậy:

- **Việc nặng không đo giờ** (dựng đồ thị, huấn luyện, build C++, `verify`, chạy ONNX hàng loạt, `npm`, `uvicorn`, mọi lệnh >10% CPU quá ~20 giây) phải bọc trong:
  ```powershell
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\lock.ps1 heavy-start <TÊN_SESSION>
  try { ... việc nặng ... } finally {
    powershell -NoProfile -ExecutionPolicy Bypass -File scripts\lock.ps1 heavy-end <TÊN_SESSION>
  }
  ```
  `heavy-start` tự chờ nếu có phiên đo đang chạy. Nhiều session cùng giữ `heavy` được.
- **Việc đo thời gian** (`bench`, đo overhead ONNX, canary) chỉ chạy qua `scripts\run_bench_batch.ps1` (do S01 tạo), script này tự dùng `bench-start`/`bench-end`. Phiên đo xếp hàng tự động sau phiên đo khác, chờ việc nặng kết thúc và chờ CPU rảnh.
- Xem trạng thái: `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\lock.ps1 status`.
- Trong lúc chờ khoá, **làm phần việc nhẹ** (viết mã, viết tài liệu) rồi quay lại. Không bỏ qua khoá "cho nhanh".
- Việc rất ngắn và nhẹ (đọc file, sửa văn bản, chạy `git`, `pytest` một vài test nhỏ) không cần khoá.

## 6. Việc chạy lâu

Lệnh chạy lâu hơn ~2 phút: dùng công cụ shell với `background: true`, hoặc chạy tách rời:

```powershell
New-Item -ItemType Directory -Force data\benchmarks\_logs | Out-Null
Start-Process powershell -WindowStyle Hidden `
  -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','scripts\<job>.ps1' `
  -RedirectStandardOutput data\benchmarks\_logs\<S>.out -RedirectStandardError data\benchmarks\_logs\<S>.err
```

Sau đó đọc log để theo dõi. Nếu việc chạy quá lâu so với phiên làm việc, **ghi `Trạng thái: PARTIAL`** vào báo cáo kèm lệnh kiểm tra (`Get-Content ... -Tail 20`) và mục "Nếu được gọi tiếp"; người dùng sẽ gọi bạn lại. Khi được gọi lại, kiểm tra log và làm nốt phần hậu xử lý.

## 7. Báo cáo (bắt buộc, kể cả khi thất bại)

Cuối session, tạo `docs/sessions/reports/<MÃ_SESSION>_REPORT.md` theo mẫu `docs/sessions/reports/_TEMPLATE.md`. Phiên điều phối đọc các báo cáo này để cập nhật cho người dùng. Cập nhật file khi bạn được gọi tiếp (giữ lịch sử ở mục "Nhật ký"). Dòng đầu phải có `**Trạng thái: DONE | PARTIAL | BLOCKED**`.

Khi xong: tick checkbox trong file session của bạn, commit file mới, commit báo cáo.

## 8. Khi bị chặn (BLOCKED)

Dừng, không đoán, không làm tắt, khi:
- điều kiện đầu vào thiếu mà bạn không tự tạo được trong phạm vi session (ví dụ file của session trước chưa có);
- một kiểm tra đúng đắn thất bại và bạn chưa tìm ra nguyên nhân (ví dụ `verify` báo sai lệch khoảng cách);
- bạn sắp phải sửa file đóng băng hoặc file của session khác;
- kết quả chạm vào một **quy tắc chấp nhận** đã đăng ký mà bạn không biết áp dụng thế nào.

Ghi rõ nguyên nhân, đã thử gì, cần gì để tiếp tục. Rồi dừng.

## 9. Tiêu chuẩn chất lượng

- Mọi script mới chạy lại được từ dòng lệnh và ghi rõ đầu vào, đầu ra.
- Mọi thí nghiệm mới ghi cấu hình (seed, tham số, commit hash) vào file kết quả JSON.
- Mọi bảng kết quả có cả JSON (máy đọc) và Markdown (người đọc).
- Test bạn thêm phải chạy được (`python -m pytest -q`), bỏ qua (`skip`) có lý do nếu thiếu dữ liệu.
