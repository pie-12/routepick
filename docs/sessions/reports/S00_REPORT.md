# S00 — báo cáo

**Trạng thái: DONE**
**Cập nhật lần cuối:** 2026-12-15 21:01 +07:00

## 1. Tóm tắt (3–6 dòng)

Session S00 đã hoàn thành toàn bộ công tác dọn nền, chuẩn hoá phụ thuộc, cập nhật tài liệu kỹ thuật và xây dựng bộ kiểm thử tự động `pytest`. Đã tạo tag mốc an toàn `pre-v2`, di chuyển các file thừa ở thư mục gốc ra `D:\Work\Uni\_ngoai_do_an\`, chuyển 13 file nháp trong `docs/` vào `docs/_drafts/` bằng `git mv`, đánh dấu lỗi thời cho `docs/HO_SO_DU_AN_ROUTEPICK.md`, cập nhật `requirements.txt` theo các gói thực dùng, viết lại `benchmark/README.md` theo đúng CLI C++17, sửa mô tả `QueryRequest.tau` trong `api/schemas.py`, và chạy `python -m pytest -q` đạt `4 passed in 9.10s`.

## 2. Số quan trọng

| Chỉ số | Giá trị | Nguồn (file) |
|---|---|---|
| Kiểm thử `pytest` | 4 passed, 0 skipped (9,10 s) | `tests/` |
| Số đặc trưng chuẩn v1 | 38 cột | `tests/test_features.py`, `scripts/holdout_eval.py` |
| Số file nháp đã `git mv` | 13 file (`_req_*`, `_rewrite_*`, `_rw_*`) | `docs/_drafts/` |
| Số file thừa di chuyển ra ngoài repo | 3 file (`claude-reply.txt`, `claude-snapshot.yml`, `transactions-390.md`) | `D:\Work\Uni\_ngoai_do_an\` |
| Hằng số đóng băng v1 | `GATE_KM = 10.0`, `OVERHEAD_MS = 0.051` | `tests/test_frozen_constants.py` |

### Hiện trạng `git status --short` lúc bắt đầu session

```text
 M .gitignore
?? docs/KE_HOACH_HOAN_THIEN.md
?? docs/sessions/
?? ml/graphs.py
?? scripts/lock.ps1
?? transactions-390.md
```

### Danh sách file di chuyển ra `D:\Work\Uni\_ngoai_do_an\`

- `claude-reply.txt`
- `claude-snapshot.yml`
- `transactions-390.md`
- Ghi chú: kiểm tra thư mục gốc repo không còn file `*.png` nào tại thời điểm thực hiện.

## 3. File đã tạo / sửa

- `.gitignore` — giữ bổ sung `.dsh-handoff/` và commit.
- `requirements.txt` — cài `pytest==9.2.0`; loại bỏ `osmnx`, `shap`, `seaborn`, `jupyterlab`, `python-dotenv`, `tqdm` (đã kiểm tra không có import trong `*.py`); bổ sung `pyrosm`, `scipy`, `onnxruntime`, `skl2onnx`, `pypdf`, `python-docx` với ràng buộc `>=` theo phiên bản thực tế đang chạy.
- `benchmark/README.md` — viết lại theo `benchmark/src/main.cpp` (5 chế độ `bench`, `verify`, `landmarks`, `solve`, `nearest`), schema CSV thực tế, hướng dẫn `scripts\build_bench.ps1` (lý do build qua thư mục ASCII tạm) và ghi chú đóng băng `routepick_bench.exe` v1.
- `api/schemas.py` — cập nhật `description` của `QueryRequest.tau` (giữ nguyên kiểu và giá trị mặc định).
- `docs/HO_SO_DU_AN_ROUTEPICK.md` — thêm dòng cảnh báo lỗi thời ở đầu file.
- `docs/_drafts/` — tiếp nhận 13 file nháp từ `docs/` qua `git mv` (`_req_claude_ch4.md`, `_req_gemini_ch2.md`, `_rewrite_brief.txt`, `_rewrite_ch1.md`, `_rewrite_ch12.md`, `_rewrite_ch3.md`, `_rewrite_ch34.md`, `_rewrite_rules.txt`, `_rw_ch1_out.md`, `_rw_ch2.md`, `_rw_ch3_norm.md`, `_rw_ch3_out.md`, `_rw_ch4.md`), giữ nguyên `docs/_vku_*`.
- `tests/conftest.py` — thêm repo root và `pipeline/` vào `sys.path`.
- `tests/test_features.py` — kiểm tra 38 đặc trưng, không rò rỉ cột `t_*`/`nodes_*`/`path_length_m`/`label`, không NaN/inf ở `lm_1..lm_16`, bất biến hoán vị giảm dần.
- `tests/test_lowerbound.py` — kiểm chứng `lb_max <= d + 1e-6` và `lb_max >= 0` với Dijkstra CSR trên 50 truy vấn `da_nang`.
- `tests/test_frozen_constants.py` — kiểm tra `GATE_KM == 10.0`, `OVERHEAD_MS == 0.051` và `deploy.json`.
- `tests/test_onnx_parity.py` — kiểm tra khớp nhãn dự đoán giữa `model.joblib` và `model.onnx` trên 200 dòng đầu `da_nang_features_3k.csv`.
- `docs/sessions/reports/S00_REPORT.md` — báo cáo hoàn thành session.

## 4. Tiêu chí hoàn thành

- [x] Tag `pre-v2` tồn tại (`git tag -l pre-v2` trả về `pre-v2`).
- [x] Thư mục gốc repo không còn ảnh/file thừa (`claude-reply.txt`, `claude-snapshot.yml`, `transactions-390.md` đã chuyển sang `D:\Work\Uni\_ngoai_do_an\`; không có `*.png` ở gốc).
- [x] `python -m pytest -q` xanh (`4 passed in 9.10s`, 0 skipped).
- [x] `requirements.txt` khớp với import thật.
- [x] Báo cáo `docs/sessions/reports/S00_REPORT.md` đã tạo.

## 5. Lệch so với kế hoạch / quyết định đã tự đưa ra

- Không có file `*.png` nào ở thư mục gốc repo tại thời điểm kiểm tra nên không cần mở xem và di chuyển ảnh.

## 6. Vấn đề cho phiên điều phối

- Không có.

## 7. Việc người dùng cần làm (nếu có)

- Không có.

## 8. Nhật ký

| Ngày giờ | Việc |
|---|---|
| 2026-12-15 20:57 | Tạo tag `pre-v2`, kiểm tra `git status --short`, commit `.gitignore`. |
| 2026-12-15 20:57 | Di chuyển 3 file thừa ở thư mục gốc sang `D:\Work\Uni\_ngoai_do_an\`. |
| 2026-12-15 20:58 | Dùng `git mv` chuyển 13 file nháp vào `docs/_drafts/`, đánh dấu lỗi thời `docs/HO_SO_DU_AN_ROUTEPICK.md`. |
| 2026-12-15 20:58 | Cài `pytest==9.2.0`, kiểm tra phiên bản gói và import thật, cập nhật `requirements.txt`, `benchmark/README.md`, `api/schemas.py`. |
| 2026-12-15 20:59 | Tạo bộ `tests/` và chạy `python -m pytest -q` (`4 passed in 9.10s`). |
| 2026-12-15 21:01 | Hoàn thiện `S00_REPORT.md` và commit các file sở hữu theo đường dẫn. |
