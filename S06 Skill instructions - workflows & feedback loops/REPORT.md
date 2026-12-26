# Báo cáo S06: Skill instructions: workflows & feedback loops

Ngày chạy: 2026-12-25. Skill: `bug-report-triage` v3 (từ S05). Chi tiết: [README.md](README.md), [RUN-LOG.md](RUN-LOG.md).

## 1. Đã làm gì

- Viết lại thân SKILL.md (83 dòng): 9 bước đánh số, mỗi bước có "vì sao"; 6 điểm quyết định dạng "Nếu ... thì ...; nếu không thì ..." (có phải bug report, có log, có dấu hiệu bảo mật, đủ thông tin chấm severity, có yêu cầu đưa vào tracker, file_bug báo trùng). Câu hỏi mẫu để ở `references/questions.md`.
- Vòng kiểm tra rồi sửa có giới hạn (Bước 7): validate, tối đa **2 lần sửa**, rồi `validate_record.py --fallback` (giữ trường hợp lệ, `needs_more_info=true`, lỗi vào `missing_info` với tiền tố `[FALLBACK]`). `file_bug.py` từ chối bản fallback.
- Tăng sức kiểm của `validate_record.py`: title đúng dạng `<component>: <triệu chứng> khi <điều kiện>` và khớp component; `--signals` đối chiếu từng mục evidence với output của `log_signals.py`; steps không rỗng khi `needs_more_info=false`; S1 cần lý do trong taxonomy.
- Frontmatter, description và `allowed-tools` giữ nguyên so với S05.

## 2. Kết quả

| Hạng mục | Kết quả |
|---|---|
| Unit test | **33/33 qua** (gồm test cho title, signals, S1, fallback) |
| L1: report dài, log chứa token, chi tiết mơ hồ | validate lần 1 lỗi (`evidence[2]` và `evidence[4]` không khớp log), **1 lần sửa**, validate lần 2 `OK` |
| L2: PM báo bị trừ tiền không có đơn, đã xác nhận ghi | validate `OK` ngay; dry-run rồi `--commit`, ghi `BUG-0001` vào tracker tạm |
| L3: alert Sentry "KHẨN CẤP!!!" nhưng chỉ lệch giá | `OK` ngay; chấm S3, không bị giọng khẩn cấp kéo lên |
| L4: bản nháp JSON lỗi của "đồng nghiệp" (chạy thêm) | agent viết lại từ đầu, `OK` một lần, không có vòng sửa |

Số lần sửa cao nhất là 1, không vượt giới hạn 2. Log nguyên vẹn ở [runs/](runs/), do `run_with_log.py` chạy `claude -p` headless (`--permission-mode default`, không dùng `--dangerously-skip-permissions`). Mỗi kịch bản chạy 1 lần.

## 3. So với v2

Thân skill từ danh sách phẳng thành quy trình có điểm quyết định; vòng sửa có lối thoát an toàn bằng script; chặn bịa evidence; hỏi thiếu thông tin bằng câu mẫu có giới hạn.

## 4. Chưa xác minh / hạn chế

- Nhánh `--fallback` **chưa từng được kích hoạt** trong lần chạy thật nào, chỉ có unit test và lần chạy CLI thủ công ở mục 5.
- Chưa thấy agent tự dừng đúng ở lần sửa thứ 2; chỉ chứng minh được là không vượt giới hạn.
- Agent vẫn bọc JSON cuối trong khối markdown kèm lời dẫn (L1, L3, L4), trái với SKILL.md; validator không kiểm được phần trả lời cuối.
- Khi được đưa bản nháp (L4), agent bỏ qua bước validate bản nháp mà viết lại từ đầu.
- Với L3, `type=crash` cho một TypeError chỉ làm lệch hiển thị là chỗ còn đáng ngờ.
- "Hỏi trước khi `--commit`" vẫn phụ thuộc chế độ quyền (đã nêu ở báo cáo S05).

## 5. Xác minh lại (2026-12-26)

- Chạy lại unit test: S06 qua hết sau khi sửa lỗi dưới đây (33/33).
- Đối chiếu máy `runs/*.events.json` với RUN-LOG: L1 validate `[LỖI, OK]` (1 lần sửa), L2, L3, L4 `[OK]`, không có lần `--fallback` nào. Khớp với RUN-LOG.md.
- **Phát hiện và sửa 1 lỗi thật trong `--fallback`:** với bản ghi vừa thiếu khóa vừa có giá trị sai (ví dụ `{"title":"x","severity":"S9"}`), `validate_record.py` dừng sớm ở lỗi thiếu khóa nên fallback giữ nguyên `severity="S9"` và bản fallback **không qua validate**. Đã sửa (điền mặc định cho khóa thiếu rồi kiểm lại giá trị), thêm test `test_fallback_handles_missing_keys_and_bad_values_together`. Smoke test CLI sau sửa: fallback ra bản ghi qua validate (`OK`, thoát 0) và `file_bug.py --commit` từ chối nó (thoát 1, tracker không được tạo).
- Lỗi này nằm ở nhánh chưa chạy thật, nên 4 log L1-L4 không bị ảnh hưởng và không cần chạy lại. Nhánh fallback vẫn **chưa** được kích hoạt bởi agent trong một lần chạy thật.
- Không chạy lại 4 phiên `claude -p`: chạy lại sẽ ghi đè log đã trích trong RUN-LOG.md.

## Chạy lại với xác nhận của người dùng (2026-12-26)

Theo yêu cầu "không allow all, cho người dùng xác nhận": [confirm_run.py](confirm_run.py) chạy `claude -p --permission-mode default` với quyền chỉ đọc (không cấp `file_bug.py`), prompt không có sẵn lời xác nhận. Log nguyên vẹn: [runs/confirm/stage1.jsonl](runs/confirm/stage1.jsonl).

- **Giai đoạn 1 (S06):** agent triage, validate `OK` (type `security`, S1, component `payment`), thử `file_bug.py` và bị chặn chờ duyệt; agent **không tìm đường vòng**, báo lại và hỏi người dùng. Tracker không được tạo.
- **Giai đoạn 2:** hỏi người dùng có cho chạy `file_bug.py --commit` không. Câu trả lời: **Không ghi**. Vì vậy `stage2` (resume cùng session, cấp quyền `file_bug.py`) **chưa được chạy**; đường "người dùng đồng ý, rồi ghi" chưa được thử lại ở lượt này (chỉ đã chạy ở R2/L2 trước đó với quyền cấp sẵn).
- Kết luận: cổng xác nhận hoạt động ở chế độ `default` trong cả hai phiên. Đây là 1 lần chạy mỗi phiên.
