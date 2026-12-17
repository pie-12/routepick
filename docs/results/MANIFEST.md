# RoutePick — Danh mục bản nộp v2

Ngày đóng gói 17/12/2026. Bản VKU là bản nộp chính. Các đường dẫn tính từ thư mục gốc của kho mã.

## 1. Phiên bản

| Mốc | Commit hoặc lệnh tra cứu | Phạm vi |
|---|---|---|
| `freeze-v1` | `5c279a8b925a9792d65e542f18a8197eb42eff77` | Cấu hình v1 |
| `freeze-v2` | `37d81617e304127268440a211aa27265f79bb280` | Cấu hình v2 trước khi sinh các tập kiểm tra |
| Bộ tài liệu đã kiểm toán | `901e5e2c93adf7de5e3bbf96e76072284ce3cbe4` | Nguồn, bộ dựng slide, bộ kiểm toán và hai bản báo cáo |
| `final-v2` | `git rev-parse final-v2` | Commit kết thúc S15, gồm cả danh mục này và báo cáo phiên |

Mã commit của bộ tài liệu trùng với trường `git_commit` trong [báo cáo kiểm toán](audit_report.json). Tag `final-v2` xác định bản đóng gói sau khi bổ sung các biên bản. Có thể đọc mã commit của bản đóng gói từ phần chú thích của tệp ZIP.

## 2. Tệp nộp và tài liệu bảo vệ

Kích thước tính theo byte. Số trang DOCX theo lần xuất PDF bằng Microsoft Word, số trang PDF do `pypdf` đếm. Git chuẩn hoá ký tự xuống dòng của tệp văn bản thành LF theo `.gitattributes`.

| Tệp | Trên máy | Trong Git | Số trang hoặc slide |
|---|---:|---:|---:|
| `docs/BAO_CAO_RoutePick_VKU.pdf` | 1.711.253 | 1.711.253 | 87 |
| `docs/BAO_CAO_RoutePick_VKU.docx` | 3.255.627 | 3.255.627 | 87 |
| `docs/BAO_CAO_RoutePick.pdf` | 1.960.157 | 1.960.157 | 85 |
| `docs/BAO_CAO_RoutePick.docx` | 3.243.066 | 3.243.066 | 85 |
| `docs/SLIDES_RoutePick.html` | 3.925.448 | 3.925.000 | 16 slide |
| `docs/QA_BAO_VE.md` | 26.065 | 26.065 | — |
| `docs/VIDEO_KICHBAN.md` | 6.920 | 6.920 | — |
| `docs/BAO_CAO_RoutePick.md` | 216.938 | 216.021 | — |
| `README.md` | 18.007 | 18.007 | — |

Trong bản VKU, phần Mở đầu đến hết Kết luận được đánh số 1–68, tương ứng trang PDF 9–76. Danh mục gồm 25 bảng và 12 hình. Bảng 4.1 ghi tổng số trang của bản VKU.

## 3. Dấu kiểm SHA-256

Các giá trị tính trực tiếp từ tệp trên máy bằng `hashlib.file_digest`. Có thể đối chiếu bằng `Get-FileHash -Algorithm SHA256 -LiteralPath <đường-dẫn>` trong PowerShell.

| Tệp | Byte | SHA-256 |
|---|---:|---|
| `benchmark/build/routepick_bench.exe` | 2.945.942 | `f412e2a244498170d9af41315ebfaadb23359c023b7ca81a6097763c1146e936` |
| `benchmark/build/routepick_bench_v2.exe` | 2.954.611 | `626edc6d6c1b7897e267c9b783e4a89abd43dbadd689fa836951e3916ec9a887` |
| `data/raw/vietnam-latest.osm.pbf` | 332.779.297 | `5f54e58351d246e71c240c6eb67158c37adc595d2656b25131106034e7f72e3f` |
| `ml/freeze_v2.json` | 4.028 | `1f030e29011a55fb23737d6e98e0fdff4bd2a19fa4c95af7c5760b146fb358bc` |

## 4. Môi trường kiểm tra

Windows, Python 3.11.9 (64 bit). Phiên bản cài đặt lấy từ `importlib.metadata.version`.

| Nhóm | Thư viện và phiên bản |
|---|---|
| Dữ liệu và tính toán | pandas 2.3.3, numpy 2.4.6, scipy 1.16.3, pyarrow 21.0.0, pyrosm 0.29.0, networkx 3.6, matplotlib 3.10.7 |
| Học máy và suy luận | scikit-learn 1.9.1, joblib 1.5.2, onnx 1.23.2, onnxruntime 1.31.1, skl2onnx 1.20.0 |
| API | fastapi 0.164.0, uvicorn 0.54.0, pydantic 2.12.5 |
| Tài liệu và kiểm thử | python-docx 1.2.0, pypdf 6.20.0, PyMuPDF 2.0, pytest 9.2.0 |

## 5. Phạm vi tái lập và sao lưu

- Nguồn kết quả là [RESULTS_FINAL.md](RESULTS_FINAL.md) cho v1 và [RESULTS_FINAL_V2.json](RESULTS_FINAL_V2.json) cùng [bản đọc](RESULTS_FINAL_V2.md) cho v2. Trong 9 vùng đã dựng, 4 vùng có `hold1` và 7 vùng hoạt động có `hold2` và `hold2u`. Xem [kiểm toán S15](audit_report.md).
- `backup_routepick_20261217.zip` chứa các tệp tại `final-v2` từ `git archive`, bao gồm hai bộ DOCX/PDF, slide và `docs/results/**`, kèm các mô hình ONNX thuộc các vùng đã triển khai.
- Gói loại trừ `data/raw/`, `data/processed/`, `data/benchmarks/` và `web/node_modules/`. Hai tệp thực thi C++ và PBF được nhận diện bằng SHA-256 ở trên và nằm ngoài gói. Cần chuẩn bị dữ liệu và môi trường theo README để chạy hệ thống.
