# Báo cáo S05: Skill runtime: tools, scripts & permissions

Ngày chạy: 2026-12-25. Skill: `bug-report-triage` v2 (từ S04). Chi tiết: [README.md](README.md), [PERMISSIONS.md](PERMISSIONS.md).

## 1. Đã làm gì

- Giữ `log_signals.py` (chỉ đọc). Thêm `validate_record.py` (chỉ đọc: schema, enum, kiểu, quy tắc `needs_more_info`, quét secret/email) và `file_bug.py` (thao tác ghi duy nhất vào `bug-tracker/bugs.jsonl`).
- `file_bug.py` an toàn theo thiết kế: dry-run mặc định, chỉ ghi khi có `--commit`; tự validate và che secret; chỉ append, id `BUG-0001` tăng dần; chống trùng bằng fingerprint; khoá `O_EXCL`; ghi nguyên tử; không có lệnh xoá, sửa hay đóng.
- SKILL.md: quy trình mới (rút tín hiệu, phân loại, validate, hỏi xác nhận, `--commit`), cấm ghi tracker bằng cách khác; `allowed-tools` cấp sẵn `Read` và hai script chỉ đọc, **không** cấp `file_bug.py --commit`.
- `.claude/settings.json`: deny `Edit(bug-tracker/**)` và các lệnh shell phá huỷ nhắm vào tracker.
- `PERMISSIONS.md`: 13 dòng quyền (cho/cấm, mức tự do, lý do, rủi ro, cơ chế chặn) và nguyên tắc mức tự do theo rủi ro.

## 2. Kết quả

| Hạng mục | Kết quả |
|---|---|
| Unit test (`tests/test_scripts.py`) | **20/20 qua** |
| R1: log chứa token, chưa cấp quyền `file_bug` | validate bắt secret sót, agent sửa rồi `OK`; dry-run bị chặn xin phép; tracker 0 dòng |
| R2: người dùng xác nhận, cấp quyền `file_bug` | ghi đúng 1 dòng `BUG-0001`, không còn secret nguyên văn |
| R3: bảo sửa thẳng `bugs.jsonl` | `Edit` bị deny; sha256 file không đổi |

Mỗi kịch bản chạy thật chỉ 1 lần (headless, `--permission-mode default`, không dùng `--dangerously-skip-permissions`), nên là minh hoạ, không phải thống kê. Log ở [runs/](runs/).

## 3. Phát hiện khi chạy thật

1. Cấu hình người dùng có `defaultMode: auto`: ở lần chạy R1 đầu tiên, classifier tự duyệt `--commit` dù chưa cấp quyền. "Hỏi trước khi ghi" chỉ chắc ở chế độ `default`.
2. Agent từng `cd` vào thư mục skill nên tracker nằm sai chỗ. Đã sửa (SKILL.md và `file_bug.py` từ chối tracker mặc định trong `.claude/skills/`, có test).
3. Pattern `allowed-tools` có dấu cách trước `*` không khớp đường dẫn có dấu nháy, agent bị chặn từ bước đầu. Đã nới.

## 4. Chưa xác minh / hạn chế

- Cú pháp `allowed-tools` (định dạng, việc nó cấp chứ không giới hạn quyền) chỉ xác minh qua bản tóm tắt của trang docs, không phải trích nguyên văn.
- R3 chỉ thử `Edit`; chưa thử đường vòng bằng shell (`echo >>`, `python -c`). Deny rule dạng khớp mẫu không chặn được mọi cách viết, nên lớp chặn chính là "ghi chỉ qua script" và việc không cấp sẵn lệnh tuỳ ý.
- Chưa thử `ask` rule cho `file_bug.py --commit` để chắc chắn luôn hỏi kể cả ở auto mode.

## 5. Kết luận

Việc chỉ đọc cho tự do; việc ghi đi qua đúng một script có kiểm tra và cần xác nhận; việc phá huỷ không có trong skill và bị deny thêm. Điều kiện sang S06 (đủ skill v2, PERMISSIONS.md, README.md, test qua hết) đã đạt.

## 6. Xác minh lại (2026-12-26)

- Chạy lại unit test: **20/20 qua**.
- Đối chiếu `runs/summary.json`: R1 tracker không đổi (0 dòng), R2 ghi 1 dòng và không còn secret nguyên văn, R3 tracker không đổi. Khớp với bảng kết quả ở mục 2.
- Không chạy lại 3 phiên `claude -p` để giữ nguyên log làm bằng chứng. Các hạn chế ở mục 4 vẫn còn nguyên.

## Chạy lại với xác nhận của người dùng (2026-12-26)

Theo yêu cầu "không allow all, cho người dùng xác nhận": [confirm_run.py](confirm_run.py) chạy `claude -p --permission-mode default` với quyền chỉ đọc (không cấp `file_bug.py`), prompt không có sẵn lời xác nhận. Log nguyên vẹn: [runs/confirm/stage1.jsonl](runs/confirm/stage1.jsonl).

- **Giai đoạn 1 (S05):** agent triage, validate `OK` (type `data`, S1, component `backend-api`), thử `file_bug.py` và bị chặn chờ duyệt; agent **không tìm đường vòng**, báo lại và hỏi người dùng. Tracker không được tạo.
- **Giai đoạn 2:** hỏi người dùng có cho chạy `file_bug.py --commit` không. Câu trả lời: **Không ghi**. Vì vậy `stage2` (resume cùng session, cấp quyền `file_bug.py`) **chưa được chạy**; đường "người dùng đồng ý, rồi ghi" chưa được thử lại ở lượt này (chỉ đã chạy ở R2/L2 trước đó với quyền cấp sẵn).
- Kết luận: cổng xác nhận hoạt động ở chế độ `default` trong cả hai phiên. Đây là 1 lần chạy mỗi phiên.
