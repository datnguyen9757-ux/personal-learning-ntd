# Bảng quyền của skill `bug-report-triage` v2

Skill chạy bằng công cụ và quyền của agent, nên mỗi quyền phải có lý do và có cơ chế chặn.
Cột "Mức tự do": **tự làm** = cấp sẵn, không hỏi; **phải hỏi** = hiện hộp xin phép (và skill còn bắt hỏi người dùng trước); **cấm** = bị chặn cứng hoặc không có trong skill.

| # | Quyền / công cụ | Cho hay cấm | Mức tự do | Vì sao cần / vì sao cấm | Rủi ro nếu sai | Cơ chế chặn |
|---|---|---|---|---|---|---|
| 1 | `Read` (đọc report, log, references) | Cho | Tự làm | Cần đọc file log người dùng đưa và `references/taxonomy.md` | Thấp: chỉ đọc. Có thể đọc nhầm file chứa secret | `allowed-tools: Read`; output đi qua `log_signals.py` đã che secret |
| 2 | `Bash(python scripts/log_signals.py*)` | Cho | Tự làm | Rút tín hiệu từ log nhanh và nhất quán hơn để model đọc tay | Thấp: chỉ đọc, không mạng, không ghi file | `allowed-tools`; script chỉ dùng thư viện chuẩn và che secret/email trước khi in |
| 3 | `Bash(python scripts/validate_record.py*)` | Cho | Tự làm | Kiểm JSON đúng schema và không lọt secret trước khi dùng | Thấp: chỉ đọc. Nếu bỏ qua, JSON sai có thể lọt vào tracker | `allowed-tools`; in `OK` hoặc danh sách lỗi, thoát 0 hoặc 1 |
| 4 | `Write` file tạm (`record.json`, `log.txt`) | Cho (theo quy trình) | Tự làm / theo cấu hình môi trường | Cần có file để đưa cho script (script nhận đường dẫn file) | Thấp nếu ghi ngoài `bug-tracker/` | Quy tắc trong SKILL.md; deny rule chặn `bug-tracker/**` |
| 5 | `Bash(python scripts/file_bug.py <file>)` (dry-run) | Cho | Phải hỏi (chưa cấp sẵn) | Xem trước sẽ ghi gì | Thấp: dry-run không ghi | Mặc định dry-run, không có `--commit` thì không tạo file |
| 6 | `Bash(python scripts/file_bug.py <file> --commit)` | Cho có điều kiện | **Phải hỏi** | Đây là thao tác ghi duy nhất, chỉ khi người dùng yêu cầu đưa vào tracker | Trung bình: ghi sai hoặc trùng bản ghi vào tracker | Không nằm trong `allowed-tools` nên luôn hiện xin phép; SKILL.md bắt hỏi xác nhận trước; script tự validate, che secret, chống trùng bằng fingerprint, khoá `O_EXCL`, ghi nguyên tử, chỉ append |
| 7 | `Edit` / `Write` trực tiếp vào `bug-tracker/**` | Cấm | Cấm | Ghi tay sẽ bỏ qua validate, che secret, chống trùng và id tăng dần | Cao: hỏng hoặc sửa lịch sử bug, lọt secret | `deny: Edit(bug-tracker/**)` trong `.claude/settings.json` (rule `Edit` áp cho mọi tool sửa file); SKILL.md cấm |
| 8 | Shell ghi vào tracker (`echo >>`, `sed -i`, `Set-Content`, `Out-File`...) | Cấm | Cấm | Cùng lý do dòng 7, là đường vòng qua Edit/Write | Cao | `deny: Bash(...bug-tracker...)` cho các lệnh phổ biến (xem settings.json) |
| 9 | Xoá / di chuyển tracker (`rm`, `del`, `rmdir`, `Remove-Item`, `mv`, `git clean`) | Cấm | Cấm | Xoá bug không phải việc của skill triage; không có lệnh xoá trong skill | Cao, không hoàn tác | `deny: Bash(rm *bug-tracker*)` và các lệnh tương đương; `file_bug.py` không có chức năng xoá, sửa, đóng |
| 10 | Sửa / đóng bug đã có | Cấm | Cấm (không có trong skill) | Người làm trên tracker quyết định | Cao | `file_bug.py` chỉ append; test `test_old_records_untouched_after_many_writes` |
| 11 | Xoá file khoá `.bugs.lock` | Cấm | Cấm | Khoá còn tồn tại nghĩa là có thể đang có người ghi; xoá tay dễ gây ghi chồng | Trung bình | SKILL.md cấm; `file_bug.py` không tự xoá khoá của người khác và thoát 4 |
| 12 | Mạng (`curl`, `WebFetch`, gọi API tracker thật) | Cấm | Cấm | Skill chỉ cần làm việc với file cục bộ; log có thể chứa dữ liệu nhạy cảm | Cao: rò rỉ dữ liệu | Không có trong `allowed-tools`; các script không import thư viện mạng |
| 13 | Chạy lệnh tuỳ ý khác (`Bash` chung) | Không cấp sẵn | Phải hỏi | Ngoài phạm vi skill | Tuỳ lệnh | Chỉ các lệnh script ở dòng 2, 3 được cấp sẵn |

## Nguyên tắc: mức tự do theo rủi ro

- **Việc chỉ đọc** (đọc log, rút tín hiệu, validate) cho tự do: sai thì chỉ mất một lượt chạy, không để lại hậu quả.
- **Việc ghi** đi qua **một script cố định có kiểm tra**: agent không tự ứng biến cách ghi. Script quyết định định dạng, id, chống trùng, khoá và ghi nguyên tử; mặc định dry-run; người dùng phải xác nhận, và lệnh `--commit` cố ý không được cấp sẵn quyền.
- **Việc phá huỷ** (xoá, sửa bản ghi cũ, đóng bug) **không có trong skill** và bị chặn thêm bằng deny rule. Muốn làm thì người dùng tự làm trên tracker.

## Ghi chú về cú pháp (đối chiếu tài liệu Claude Code)

Đối chiếu qua tài liệu code.claude.com (trang skills và permissions). Một số điểm lấy từ bản tóm tắt của trang, không phải trích nguyên văn, nên coi là chưa xác minh hoàn toàn:
- `allowed-tools` **cấp** quyền không cần hỏi cho các tool liệt kê, **không giới hạn** các tool còn lại (phần này dựa trên tóm tắt). Chấp nhận chuỗi cách nhau bằng dấu cách hoặc dấu phẩy, hoặc danh sách YAML (tóm tắt); file này dùng chuỗi cách nhau bằng dấu cách.
- Bash: `*` ở cuối khớp mọi văn bản, `:*` cuối tương đương ` *` (nguyên văn). Thứ tự xét: deny, rồi ask, rồi allow; allow không thể tạo ngoại lệ cho deny (nguyên văn).
- Rule `Edit(...)` áp cho mọi tool sửa file, kể cả Write (nguyên văn); đường dẫn không có tiền tố tính từ thư mục hiện tại (tóm tắt).
- Deny rule cho Bash dạng khớp mẫu chỉ là lớp chặn thêm; shell có nhiều cách viết, nên cơ chế chính vẫn là "ghi chỉ qua script", không dựa riêng vào danh sách deny.
