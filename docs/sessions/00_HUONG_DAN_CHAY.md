# Hướng dẫn chạy các session (dành cho bạn, không phải cho agent)

## Bước 0 (làm một lần, trước đợt 1)

Các file điều phối (khoá, registry, hướng dẫn, kế hoạch) đang chưa được commit. Commit chúng để các session không thấy chúng như "file lạ":

```powershell
git add scripts/lock.ps1 ml/graphs.py docs/sessions docs/KE_HOACH_HOAN_THIEN.md
git commit -m "chore: v2 completion plan, session files, lock and registry" -- scripts/lock.ps1 ml/graphs.py docs/sessions docs/KE_HOACH_HOAN_THIEN.md
```

Cắm sạc máy và đảm bảo **không** mở ứng dụng nặng trong lúc các phiên đo chạy.

## Cách mở một session

Mở một session mới và gõ đúng một dòng (hoặc dán nội dung file):

```
Đọc và thực hiện đúng docs/sessions/S01_giao_thuc_do.md
```

Agent sẽ tự đọc `docs/sessions/_COMMON.md`, làm việc, tự commit, và ghi báo cáo vào `docs/sessions/reports/S01_REPORT.md`.
Khi xong, quay lại **session điều phối này** và gõ ví dụ `S01 xong`; tôi đọc báo cáo, kiểm tra, và nói bạn mở session nào tiếp.

Xem trạng thái nhanh (không cần hỏi tôi):

```powershell
Get-ChildItem docs\sessions\reports\S*_REPORT.md | ForEach-Object {
  "{0,-28} {1}" -f $_.Name, ((Select-String -Path $_.FullName -Pattern 'Trạng thái' | Select-Object -First 1).Line)
}
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\lock.ps1 status
```

## Thứ tự và phần nào chạy song song

Mở **cùng lúc** các session trong cùng một đợt. Việc đo thời gian tự xếp hàng nhờ khoá (`scripts/lock.ps1`), nên bạn không cần canh.

| Đợt | Mở session | Mở khi nào | Ghi chú |
|---|---|---|---|
| **1** | `S00`, `S01`, `S02`, `S04a`, `S05` | ngay bây giờ, **cả 5 cùng lúc** | S01 có một cửa sổ đo ngắn (20–40 phút); các session khác tự chờ khi cần |
| **2a** | `S03` | khi **S01 và S02** DONE | đo dev cho đồ thị mới |
| **2b** | `S06` | khi **S01 và S05** DONE | xếp hàng sau S03 nếu S03 đang đo |
| **3** | `S04b` | khi **S03 và S04a** DONE | huấn luyện đầy đủ 9 đồ thị |
| **4** | `S07` | khi **S04b và S06** DONE | cổng + dự báo hoà vốn |
| **5** | `S08` | khi **S04b, S06, S07** DONE | **một mình**; đóng băng v2 |
| **6** | `S09`, `S12`, `S13a` | khi **S08** DONE | S09 đo, S12 demo, S13a viết chương 1–2; cả ba cùng lúc |
| **7** | `S10`, `S11` (nếu có máy 2) | khi **S09** DONE | S11 pha B chạy trên máy khác |
| **8** | `S13b`, `S13c`, `S14` | khi **S10** DONE | cả ba cùng lúc; S12 được gọi tiếp để cập nhật số liệu |
| **9** | `S15` | khi **mọi session trước** DONE | **một mình**; dựng bản nộp |

Bản đồ phụ thuộc:

```
S00 ───────────────────────────────────────────────────────────► (S15)
S01 ─┬─► S03 ─► S04b ─┬─► S07 ─► S08 ─► S09 ─► S10 ─► S13b/c, S14 ─► S15
S02 ─┘            ▲   │                 │      └─► S11 (tuỳ chọn)
S04a ─────────────┘   │                 ├─► S12 ─► (gọi tiếp sau S10)
S05 ─► S06 ───────────┘                 └─► S13a
```

## Thời gian dự kiến nếu chạy song song đúng như trên

Đường găng: S02 (≈1 ngày) → S03 → S04b (≈1 ngày) → S07 → S08 → S09 → S10 (≈1 ngày) → S13b/c → S15.
Ước lượng **7–9 ngày làm việc** (so với 11–12 ngày nếu tuần tự). Phần lớn thời gian chờ là việc đo và huấn luyện chạy nền.

## Những điều cần nhớ khi chạy song song

1. **Đừng chạy việc nặng của riêng bạn** (build, `npm`, game, video, trình duyệt nhiều tab) trong lúc phiên đo đang chạy. Kiểm tra `lock.ps1 status`: nếu có `BENCH LOCK`, máy đang đo.
2. Máy phải **cắm sạc**. Script đo tự dừng nếu chạy bằng pin.
3. Khi có session ghi `Trạng thái: PARTIAL` (đo hay huấn luyện chạy nền), bạn chỉ cần mở lại **cùng session** và gõ `tiếp tục`.
4. Khi có session ghi `BLOCKED`: không mở session sau đó; quay lại đây báo `S?? bị chặn`.
5. **Không sửa tay** `ml/freeze_v2.json`, `docs/PIPELINE_FREEZE_V2.md` sau S08, và **không xem hay thử** dữ liệu hold2 trước S10.
6. Trước S09 (và trước S10): đảm bảo đã có tag `freeze-v2` (`git tag`).

## Có thể bỏ session nào nếu thiếu thời gian

| Bỏ | Hậu quả | Ghi chú |
|---|---|---|
| `S11` | mất kiểm tra máy thứ hai | không ảnh hưởng gì khác; bỏ trước tiên |
| Chế độ `tinc` của ALT (S05, S06, S09) | còn một chế độ trọng số | nói với agent khi mở S05: "chỉ làm `tpeak`" |
| Đồ thị mới từ 5 xuống 3 | ít điểm cho LOGO và hoà vốn | nói với S02: "chỉ làm `ho_chi_minh`, `hai_phong`, `can_tho`" |
| `S12` (demo) | demo vẫn như cũ (2 thành phố) | vẫn nộp được; nhưng mất demo 116k/297k |
| `S14` phần video | tự quay sau | luôn cần người |

**Không bỏ:** S00, S01, S08, S09, S10, S13a/b/c, S15.

## Khi có sự cố

| Triệu chứng | Làm gì |
|---|---|
| Hai session cùng báo sửa một file | Báo tôi; không tự gộp |
| Khoá bị treo (máy tắt giữa chừng) | `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\lock.ps1 clear-stale`; nếu khoá mới <14 giờ thì xoá tay `data\benchmarks\.bench_lock` và `.heavy_lock.*` sau khi chắc chắn không có phiên nào đang chạy |
| Máy chậm bất thường khi đo | Canary sẽ báo `valid: false`; mở lại session đo và gõ `đo lại` |
| Một session làm hỏng file đóng băng | `git diff freeze-v1 -- <file>`; báo tôi |
