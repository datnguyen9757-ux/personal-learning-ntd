# agents/
- `core/` vòng lặp có giới hạn (luợt/token/thời gian, stop reason tường minh), guard (deny/ask/allow, chế độ plan = tool ghi bị cấm), trace JSONL (có `listeners`), hợp đồng giao việc + validator bằng chứng.
- `product_tools.py` tool **chỉ đọc** trên dữ liệu thật: `read_logs`, `error_report`, `list_issues`, `scan_flights`, `get_flight`, `get_issue`.
- `workers.py` log-analyst · issue-correlator · data-quality: spec + skill + hợp đồng + vòng lặp + `verify_evidence` (kiểm lại bằng chứng với DB/log thật).
- `specs/*.md` đặc tả (frontmatter: name, tools, skills).
- `core/llm_mode.py` chọn model: có `DEEPSEEK_API_KEY` → `core/deepseek.py`; không có → `core/claude_sdk.py` (Claude Agent SDK, Haiku). Không còn model mô phỏng; test dùng `evals/fake_claude.py`. Xem `docs/RUNBOOK.md`.
