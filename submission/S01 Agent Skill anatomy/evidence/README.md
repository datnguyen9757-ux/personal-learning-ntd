# Bằng chứng skill được gọi

## Lần chạy TK-900 (headless)

- **Ngày:** 2026-12-25 · **Model:** `claude-opus-5-5` · **Claude Code:** 2.1.358
- **Skill cài ở:** `.claude/skills/minimart-ticket-triage/` (bản copy của thư mục trong S01)
- **Log đầy đủ:** [run-TK-900.jsonl](run-TK-900.jsonl)

Câu lệnh. Prompt **không** nhắc tên skill, chỉ nói "xử lý giúp mình":

```powershell
claude -p "Khách nhắn ticket TK-900: \"Đơn DH123456 đặt 10 ngày rồi vẫn chưa thấy giao, gọi hotline không ai nghe. Chán shop quá!\" Xử lý giúp mình." --output-format stream-json --verbose --allowedTools "Skill" "Read" "Write" "Bash(python:*)"
```

Chuỗi hành động trong log:

| # | Hành động | Ý nghĩa |
|---|---|---|
| 0 | `init`: `skills` có `minimart-ticket-triage` | Skill đã được nạp |
| 1 | `tool_use Skill {"skill": "minimart-ticket-triage", ...}` → `Launching skill` | **Model tự chọn đúng skill** chỉ dựa vào description |
| 2 | `cat references/rules.md` | Đi theo bước 2 của SKILL.md (progressive disclosure) |
| 3 | Ghi `out.json`, chạy `scripts/guard.py` → `OK` | Đi theo bước 5, tự kiểm output |
| 4 | Trả JSON 10 khóa thuần | Đúng R1–R2 |

Kết quả: `giao_hang`, `cao` (trễ 10 ngày > 7), `tieu_cuc`, `order_id = DH123456`, `needs_human = false`. Đúng theo R4 và R6.

Lọc nhanh bằng chứng từ log:

```powershell
Select-String -Path "S01 Agent Skill anatomy/evidence/run-TK-900.jsonl" -Pattern '"name":"Skill"'
```

## Ảnh chụp

Chụp trong app Claude Code, ở một session mới mở trong folder project, gửi cùng prompt như trên. Ảnh thấy **"Ran skill /minimart-ticket-triage"**, bước đọc `rules.md`, bước chạy guard và JSON 10 khóa trả về.

![Agent gọi skill minimart-ticket-triage cho ticket TK-900](TK-900-triage.png)
