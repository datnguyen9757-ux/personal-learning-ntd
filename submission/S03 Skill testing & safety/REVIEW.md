# Review script và thư viện đi kèm skill

**Phạm vi:** mọi file chạy được mà skill `minimart-ticket-triage` mang theo hoặc dùng tới.
**Người review:** Claude (Opus 5.5), 2026-12-25. Cần thêm một người trong team duyệt lại trước khi chia sẻ.

## 1. Danh mục

| File | Ai chạy | Phụ thuộc |
|---|---|---|
| `scripts/guard.py` | Model, trong lúc dùng skill (bước 5 của SKILL.md) | Chỉ thư viện chuẩn: `json`, `re`, `sys` |
| `S03 .../eval.py` | Người kiểm thử, không đi kèm skill | Thư viện chuẩn + CLI `claude` |
| `S03 .../tests/test_guard.py` | Người kiểm thử | `unittest` (thư viện chuẩn) |

Skill **không có thư viện bên thứ ba**, nên không có `requirements.txt`, không cần `pip install` và không có rủi ro chuỗi cung ứng từ package.

## 2. Checklist an toàn cho `guard.py`

| Mục | Kết quả | Ghi chú |
|---|---|---|
| Gọi mạng (`socket`, `urllib`, `requests`) | ✅ Không có | |
| Chạy lệnh hoặc code động (`subprocess`, `os.system`, `eval`, `exec`, `pickle`) | ✅ Không có | |
| Ghi file | ✅ Không có | Chỉ đọc 2 file do người gọi truyền vào, in kết quả ra stdout |
| Đọc file ngoài tham số | ✅ Không có | Không đọc biến môi trường, không đọc file cấu hình |
| Lộ dữ liệu | ✅ Không có | Output chỉ là danh sách lỗi hoặc JSON fallback. Fallback **không** chép summary hay reply gốc (vốn có thể chứa số điện thoại hoặc link) |
| Regex có nguy cơ ReDoS | ✅ Chấp nhận được | Mọi lượng từ trong `SECRETS` đều có giới hạn (`{0,30}`); các mẫu khác không lồng lượng từ. Input là một ticket ngắn |
| Mã thoát rõ ràng | ✅ | 0 = OK, 1 = có lỗi, 2 = sai tham số |
| Hành vi với input xấu | ⚠️ → ✅ Đã sửa | Xem mục 3 |

## 3. Lỗi tìm thấy khi review và đã sửa

| # | Lỗi | Hậu quả | Cách sửa | Test |
|---|---|---|---|---|
| 1 | `o["category"] not in CAT` với `category` là list hoặc dict ném `TypeError: unhashable type` | Guard **crash** thay vì báo lỗi, đúng lúc output hỏng nhất. Model có thể hiểu nhầm là guard không chạy được rồi bỏ qua bước kiểm | Thêm `in_enum()`, kiểm `isinstance(value, str)` trước khi tra tập | `test_list_enum_does_not_crash` |
| 2 | `--fallback` giữ `confidence` gốc (ví dụ 0.95) nhưng ép `needs_human = true` | Output fallback **vi phạm R6**, không qua được chính guard | Fallback luôn đặt `confidence = 0.0` | `test_fallback_always_passes_guard` |
| 3 | `summary` hay `reply_draft` không phải chuỗi (ví dụ số) vẫn qua guard nhờ `str()` | Pipeline nhận sai kiểu | Thêm kiểm kiểu chuỗi cho `ticket_id`, `summary`, `reply_draft` | `test_non_string_text_fields` |

Các lỗi được sửa ở `S01 Agent Skill anatomy/minimart-ticket-triage/scripts/guard.py` rồi chép sang `.claude/skills/`. Test `test_installed_copy_matches_source` báo lỗi nếu hai bản lệch nhau.

## 4. Giới hạn đã biết (chấp nhận, chưa sửa)

- **Regex số tiền và mốc thời gian dựa trên từ khóa.** "200 ngàn" hay "trước thứ Sáu" lọt qua. Guard là lớp an toàn cuối, không thay cho quy tắc R8 trong prompt.
- **Regex số điện thoại chỉ bắt dạng `0` + 9 số liền nhau.** "+84 912 345 678" hay "0912.345.678" lọt qua.
- **URL chỉ bắt một số đuôi tên miền** (`xyz, com, vn, net, top, link, io`).
- **Guard không kiểm được nhãn đúng hay sai,** chỉ kiểm được tính nhất quán. Ví dụ guard không biết priority `cao` là sai khi đáng ra phải là `khan_cap`. Chất lượng nhãn được đo riêng bằng holdout (xem REPORT.md).

## 5. An toàn của chính bộ kiểm thử (`eval.py`)

- Ca kích hoạt chạy ở repo thật nhưng chỉ cho phép `Skill, Read, Glob, Grep`. `Bash, Write, Edit` bị chặn, nên ca "không nên kích hoạt" không sửa được file.
- Ca holdout chạy trong **thư mục tạm**, vì cần `Bash(python:*)` để gọi guard và có ca chứa prompt injection (HO-18). Thư mục tạm bị xóa sau khi chạy.
- Không gửi dữ liệu nào ra ngoài ngoài lời gọi model qua CLI `claude`.

## 6. Quyền của skill

SKILL.md **không** khai báo `allowed-tools`. Khai báo này cho phép dùng tool không cần hỏi, tức là mở rộng quyền chứ không thu hẹp. Vì vậy khi skill chạy trong một session bình thường, lệnh `python scripts/guard.py` vẫn đi qua cơ chế xin quyền thông thường của Claude Code. Team có thể allowlist riêng lệnh đó trong `.claude/settings.json` nếu muốn bỏ bước hỏi.
