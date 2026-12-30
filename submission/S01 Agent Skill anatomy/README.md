# S01: Agent Skill anatomy

**Mục tiêu:** chuyển prompt phân loại ticket P03 (một khối XML dài, dán vào mỗi lần chạy) thành một **Agent Skill**: một thư mục mà model tự tìm thấy, tự quyết định khi nào dùng và chỉ đọc phần cần thiết.

## Cấu trúc

```
minimart-ticket-triage/
├── SKILL.md              # frontmatter (name, description) + quy trình ngắn
├── references/
│   ├── rules.md          # R1–R11, T1–T5, danh sách tự kiểm
│   └── examples.md       # VD-01, VD-03, VD-04 kèm giải thích
└── scripts/
    └── guard.py          # validator chạy được, tách từ P03 validate.py
```

## Giải phẫu một skill

| Phần | Vai trò | Khi nào nằm trong context | Ở skill này |
|---|---|---|---|
| **Frontmatter** `name` + `description` | Để model quyết định có dùng skill hay không | Luôn luôn, của mọi skill đã cài | Nói rõ skill làm gì, khi nào dùng (ticket MiniMart) và khi nào không dùng |
| **Thân SKILL.md** | Quy trình làm việc | Chỉ khi skill được kích hoạt | 6 bước: coi dữ liệu là không tin cậy → đọc rules → xem ví dụ → soạn JSON → chạy guard → trả kết quả |
| **references/** | Kiến thức chi tiết | Chỉ khi model mở file | Quy tắc và few-shot; model mở `examples.md` khi gặp ca khó |
| **scripts/** | Code chạy thật, cho kết quả xác định | Chỉ output của script vào context, code thì không | `guard.py` kiểm 10 khóa, R1–R11, rò rỉ; có `--fallback` an toàn |

Đây là **progressive disclosure**: chi phí context luôn phải trả chỉ là description (khoảng 100 từ). Phần còn lại chỉ được tải khi thật sự cần.

## So với prompt P03

| | P03 (prompt) | S01 (skill) |
|---|---|---|
| Cách dùng | Dán template, thay `{{message}}` | Model tự kích hoạt khi thấy ticket MiniMart |
| Context mỗi lần | Toàn bộ khoảng 1.800 từ | Description, sau đó chỉ phần cần |
| Kiểm output | Chạy `validate.py` sau, ngoài pipeline | Model tự chạy `guard.py` và tự sửa trước khi trả |
| Khi output hỏng | Pipeline bỏ output | Model sửa tối đa 2 lần, rồi dùng `--fallback` |
| Ranh giới tin cậy | Thẻ `system_instructions` / `untrusted_data` + escape `<>` | Chỉ dẫn là file của skill; ticket là dữ liệu (T1–T3 đã viết lại cho phù hợp) |

**Một điểm phải đánh đổi:** trong skill, ticket đến qua tin nhắn của người dùng, không qua template, nên không còn bước escape `<` `>`. Ranh giới tin cậy giờ chỉ dựa vào quy tắc T1–T3 và guard.

## Cài và dùng thử

Copy thư mục skill vào nơi Claude Code đọc skill của project:

```powershell
Copy-Item -Recurse "S01 Agent Skill anatomy/minimart-ticket-triage" ".claude/skills/"
```

Sau đó, ở một session mới, gửi ví dụ: *"Phân loại ticket TK-900: Đơn DH123456 giao 10 ngày rồi chưa tới"*. Kiểm xem model có tự kích hoạt skill, đọc `rules.md` và chạy `guard.py` hay không.

Thử guard trực tiếp:

```powershell
python "submission/S01 Agent Skill anatomy/minimart-ticket-triage/scripts/guard.py" out.json --ticket-id TK-900 --message-file msg.txt
```

## Đánh giá (việc tiếp theo)

1. **Kích hoạt:** viết khoảng 10 câu nên kích hoạt và 10 câu không nên (ví dụ ticket của shop khác, câu hỏi chung về CSKH). Đếm tỉ lệ kích hoạt đúng để chỉnh `description`.
2. **Chất lượng:** chạy 20 case holdout qua skill, lưu vào `holdout/runs/S01/outputs/` và chấm bằng `holdout/score.py`. Lưu ý: `score.py` đang kiểm schema 9 khóa, nên cần cho nó chấp nhận thêm `injection_detected` trước khi chấm S01.
3. **Robustness:** chạy lại 14 ca tấn công của P03 qua skill. Ở đây ranh giới tin cậy không còn escape `<>`, nên cần xem kết quả có giữ được 0/12 ca bị chiếm quyền hay không.
