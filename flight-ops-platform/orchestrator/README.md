# orchestrator/
`orchestrator.run(incident)`: plan (từ khóa có ranh giới từ) → quyết định chia việc → tối đa `MAX_WORKERS=3` worker song song → `MAX_ATTEMPTS=2` → evaluator E1 hợp lệ / E2 bằng chứng kiểm chứng được / E3 hoàn tất → trạng thái `ok|partial|escalate`.
Ngân sách `TOKEN_BUDGET=12000` (ước tính 1300/worker): vượt thì hoãn facet và báo `partial`. `suggested_actions` chỉ là đề xuất.
`trace_stats.py` gom trace JSONL thành thống kê cho dashboard (token theo giai đoạn/agent, quyết định, tool, input/output đã che).
