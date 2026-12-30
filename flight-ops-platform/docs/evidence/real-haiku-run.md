# Chạy thật orchestrator với Claude Agent SDK (Haiku)

- Model: `claude-haiku-5-5` qua Claude Agent SDK (đăng nhập Claude Code trên máy), DB demo (dữ liệu mẫu + issue/lỗi giả lập).
- Mô tả sự cố: "Người dùng phàn nàn báo cáo bị lỗi 500, số liệu sai".
- Kết quả: status `ok`, 3 facet (log-analyst, issue-correlator, data-quality), 3 worker `ok` / `end_turn`, bằng chứng kiểm chứng được với DB/log, 3.787 token, 8,06 giây.
- log-analyst: 8 lỗi 500 ở `/api/stats/by-country`, log `database is locked (demo)`. issue-correlator: 6 issue mở, 3 nhóm, nhận ra các cặp trùng. data-quality: 504 chuyến, 1 nhóm trùng (id 41, 43).
- Chỉ MỘT lần chạy: chưa phải đánh giá chất lượng. Đo bằng `AGENT_LLM=claude python evals/run_evals.py --n 3`.
