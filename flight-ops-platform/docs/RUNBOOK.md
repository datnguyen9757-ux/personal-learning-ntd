# Vận hành

- **Chạy phân tích**: Quản trị → Điều phối agent → mô tả sự cố → Chạy. Báo cáo lưu `backend/logs/orchestrator-runs/<run_id>.json`, trace ở `backend/logs/agent-traces/`.
- **Kết quả `partial`**: một worker lỗi sau 2 lần thử, hoặc facet bị hoãn do ngân sách token (12.000). Xem thẻ worker (status `error`/`invalid`) và quyết định «kết quả» ở khung hoạt động.
- **`escalate`**: mô tả không khớp facet nào → mô tả rõ hiện tượng (lỗi/log, phàn nàn người dùng, số liệu sai).
- **Model của worker** (`agents/core/llm_mode.py`): chưa đặt gì → có `DEEPSEEK_API_KEY` thì **DeepSeek**, không có thì **Claude Agent SDK (Haiku, `claude-haiku-5-5`)**. `AGENT_LLM=claude|deepseek` để ép. **Không còn ScriptedLLM** trong luồng chạy. Chip "Model: …" ở tab *Điều phối agent* cho biết đang dùng gì.
  - **Claude Agent SDK** (`agents/core/claude_sdk.py`): dùng đăng nhập Claude Code sẵn trên máy (cần `claude` đã đăng nhập; không cần API key). Đổi model bằng `CLAUDE_AGENT_MODEL`. Phân quyền như chat: `tools=[]` + chặn mọi công cụ có sẵn, chỉ MCP in-process với tool **chỉ đọc** của worker, `can_use_tool` từ chối phần còn lại, `setting_sources=[]`, cwd rỗng, giới hạn lượt/ngân sách ($0.25/worker)/thời gian.
  - **DeepSeek** (`agents/core/deepseek.py`): `POST {base}/chat/completions` tương thích OpenAI. Lỗi 401/400 dừng ngay; 429/5xx/timeout thử lại 2 lần. Khóa không vào log/trace/lỗi.
  - **Dữ liệu rời máy** (cả hai chế độ): log/issue (đã che token, khóa, email), id và số hiệu chuyến bay được gửi tới nhà cung cấp. Không còn chế độ chạy cục bộ.
  - Cả hai: tool chỉ đọc, bằng chứng model đưa ra bị **kiểm lại với DB/log thật** (bịa → `invalid` → retry → `partial`), token lấy từ usage thật.
  - Test dùng client Claude GIẢ (`evals/fake_claude.py`, autouse trong `conftest.py`) nên không tốn lượt. Đo model thật: `python evals/run_evals.py --llm claude --n 3`; chạy nhanh bằng double: `--llm fake`.
  - Đã chạy thật 1 lần với Haiku trên DB demo: 3 worker ok, ~3.800 token, ~8 giây.
- **Thêm worker**: `agents/specs/<tên>.md` + `SCHEMAS/GOALS/make_llm` trong `agents/workers.py` + từ khóa trong `orchestrator.KEYWORDS/ORDER` + kịch bản trong `evals/tasks.jsonl`.
- **Thêm skill**: `skills/<tên>/SKILL.md`, thêm vào `skills:` của spec.
- **MCP**: `.mcp.json` ở gốc khai báo 4 server (cần `backend/.venv`).
- **Sự cố khung hoạt động trống**: server vừa khởi động lại thì bus trống (bình thường).
