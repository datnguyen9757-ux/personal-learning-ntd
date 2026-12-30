# Roadmap AIM: kế hoạch bài nộp cho project Cam Ranh Flight Analytics

Trạng thái: **KẾ HOẠCH, chưa thực hiện.** Cập nhật lần cuối: 2026-12-26.
Nguồn: trang `/roadmap` của AIM (6 bậc) và code hiện có của project.

## 1. Vị trí hiện tại

| Bậc | Tên | Tiến độ |
|---|---|---|
| 1 | Prompt & Skill | 12/12, đã qua |
| 2 | Tool & MCP | 0/3, đang ở **T01 Tool schemas** |
| 3 | Agent | 14 bài, chưa mở |
| 4 | Workflow & RAG | 7 bài, chưa mở |
| 5 | Mock Project | 3 mục, chưa mở |
| 6 | L3+ | đỉnh lộ trình, không có checkpoint |

## 2. Chẩn đoán MCP

- Cả 3 server (`cam-ranh-flights`, `cam-ranh-knowledge`, `cam-ranh-ops`) bắt tay MCP thành công khi chạy riêng (đã thử bằng client `mcp`).
- `pytest` hiện có: 86 test, tất cả đạt.
- Lỗi `CONNECTION_CLOSED` trong session Claude Code nhiều khả năng do `.mcp.json` dùng `command` đường dẫn tương đối (`backend/.venv/Scripts/python.exe`) cùng `cwd: backend`. **Đây là suy đoán, chưa kiểm chứng trong app.**
- Hướng sửa: đổi `command` sang đường dẫn tuyệt đối. Nhược điểm: không dùng được nếu chuyển repo sang máy khác.

## 3. Bảng bài nộp theo từng bài

Cột "Có sẵn" là những gì đã có trong repo, theo README và code đã đọc. Cột "Cần làm" là phần phải bổ sung.

### Bậc 2: Tool & MCP

| Bài | Cần nộp (roadmap) | Có sẵn | Cần làm |
|---|---|---|---|
| T01 Tool schemas | Link code định nghĩa tool; log một lần gọi đúng và một lần trả lỗi | `backend/app/mcp_server.py` (7 tool, tham số có kiểu; `query_sql` trả `{error: ...}` kèm lý do) | Chụp log gọi `get_summary` đúng và `query_sql` bị từ chối; viết `docs/submissions/T01.md` |
| T02 MCP architecture | Repo MCP server; ảnh hoặc video client gọi được server | 3 MCP server stdio, `.mcp.json` | Sửa `.mcp.json`; quay video hỏi đáp; giải thích stdio so với Streamable HTTP |
| T03 MCP permissions | Cấu hình quyền; log lần gọi bị từ chối | SQLite `mode=ro`, sqlglot chỉ SELECT, whitelist bảng, 1000 dòng, timeout 10s; allowlist/denylist trong `chat.py`; `ops_server.py` che chuỗi giống khoá | Chụp log từ chối (ghi bảng, đọc bảng ngoài whitelist); chứng minh token không lọt vào trace |

### Bậc 3: Agent

| Bài | Cần nộp | Có sẵn | Cần làm |
|---|---|---|---|
| A01 Agent loop | Code vòng lặp; log dừng đúng giới hạn | `CHAT_MAX_TURNS=8`, `CHAT_TIMEOUT_S=90`, `CHAT_MAX_BUDGET_USD=0.5` | Log một lần chạm giới hạn; xử lý rõ từng stop reason |
| A02 Planning & state | File kế hoạch/trạng thái; log chạy tiếp sau khi dừng | Chưa có | **Thêm mới** `agent_state.py` |
| A03 Agent evaluation | Bộ nhiệm vụ, cách chấm, bảng kết quả | Chưa có | **Thêm mới** `backend/evals/`; đo pass@k và pass^k |
| A04 Runtime & tool belt | Cấu hình runtime, danh sách tool, lý do chọn | Tắt Bash/Read/Write/Edit/Web, chỉ 7 tool đọc | Viết lý do chọn Claude Agent SDK thay vì tự viết loop; chế độ plan so với execute |
| A05 Context & memory | Bản ghi token trước và sau khi dọn | `MAX_HISTORY_TURNS=6`, cắt 2000 ký tự | Rút gọn kết quả tool; đo token trước và sau |
| A06 Guardrails | Hook/cấu hình quyền; log hành động bị chặn | `can_use_tool` từ chối mặc định, `strict_mcp_config`, `setting_sources=[]` | Log một hành động bị chặn; nêu hành động không hoàn tác cần người duyệt (trong project: xoá issue ở trang Quản trị) |
| A07 Subagents | Mô tả subagent; log giao việc | `data-analyst`, `knowledge` trong `chat.py` | Log một lần giao việc và kết quả trả về |
| A08 Observability | Trace vài lần chạy; bảng phân loại lỗi | `access.jsonl`, `server.jsonl`, `activity_logs` | Thêm `trace_id`, độ trễ, token, lý do dừng; lập bảng lỗi |
| M01 Agent multiplexing | Link các branch từng phiên; kết quả sau gộp | Chưa có | **Bạn tự chạy** 2 đến 4 phiên, mỗi phiên một worktree/branch, không trùng file |
| M02 Delegation contracts | Bản giao việc; kết quả agent con | Prompt của subagent | Viết bản giao việc có mục tiêu, phạm vi, input, tool, output, điều kiện dừng |
| M03 Result reconciliation | Hai kết quả mâu thuẫn, quyết định cuối | Chưa có | Dựng một ca mâu thuẫn số liệu và giải quyết bằng test |
| O01 Routing & worker | Code điều phối; log chia việc | Orchestrator trong `chat.py` | Log câu "vì sao..." gọi cả hai worker; nêu đã thử routing đơn giản trước |
| O02 Retries & budgets | Retry và ngân sách; log khi tool lỗi | Chỉ có ngân sách USD | **Thêm mới** `resilience.py` |
| O03 Evaluator & aggregation | Bước tổng hợp và tiêu chí chấm; trước và sau | Chưa có | **Thêm mới** bước evaluator, tối đa 2 vòng sửa |

### Bậc 4: Workflow & RAG

| Bài | Cần nộp | Có sẵn | Cần làm |
|---|---|---|---|
| W01 Chaining & routing | Workflow; log dừng ở bước giữa | Một phần trong orchestrator | Thêm nhánh dự phòng khi router không chắc; log dừng giữa chừng |
| W02 Parallel & evaluator | Workflow song song và rubric; kết quả gộp | Chưa có | Chạy `data-analyst` và `knowledge` song song, timeout riêng, bước gộp có đối chiếu |
| W03 Shipped solution | Giải pháp đang chạy; cách theo dõi; rollback | Web app chạy local | Ghi người phụ trách, cách theo dõi, rollback, ghim `CHAT_MODEL` |
| H01 Harness basics | Sơ đồ harness; cấu hình quyền đã thử | `chat.py` | Sơ đồ: phần model đề xuất, phần harness thực thi |
| H02 Skills trong harness | Log skill được tìm, chọn, nạp | Chưa có skill trong project | Dùng một skill trong Claude Code và chụp log (xem lại P/S bậc 1) |
| R01 Retrieval pipeline | Repo pipeline; 3 câu trả lời có trích nguồn | `rag.py` (BM25, chia đoạn theo tiêu đề), `knowledge_server.py` | Lấy 3 câu trả lời có nguồn dạng `(tên_file › mục)` |
| R02 Groundedness | Bộ câu hỏi; bảng recall@k, độ bám nguồn | Chưa có | **Thêm mới** (chung bộ eval với A03); có câu hỏi không có đáp án |

### Bậc 5: Mock Project

| Mục | Cần nộp | Ghi chú |
|---|---|---|
| Chốt đề bài | Bản mô tả một trang: ai dùng, giải việc gì, cách làm | Đề xuất: "Hỏi đáp số liệu chuyến bay đến Cam Ranh" |
| Chạy được trên máy local | Repo có README chạy được; video demo ngắn | Dùng đủ 4 nhóm nội dung; có giới hạn vòng lặp, retry, quyền theo Gateway standard |
| Demo & Interview 1:1 | Demo trực tiếp; giải thích thiết kế và giới hạn | Chuẩn bị nói rõ dữ liệu là **mẫu** |

## 4. Kế hoạch thực hiện (6 bước)

Quy ước: chỉ **thêm** file mới; sửa `chat.py` ở mức tối thiểu; không đổi hành vi hiện có; không đụng `.env`.

### Bước 1. Sửa `.mcp.json` (T01–T03)
- Đổi `command` sang đường dẫn tuyệt đối tới `python.exe` của venv.
- Bạn khởi động lại app để kiểm tra kết nối.

### Bước 2. Bộ đánh giá (A03, R02)
- `backend/evals/cases.jsonl`: khoảng 20 câu số liệu (đáp án tính bằng SQL trên DB mẫu), 10 câu RAG có nguồn đúng, 3 câu không có đáp án.
- `backend/evals/run_eval.py`: tính pass@k, pass^k, recall@k, độ bám nguồn. Phần RAG và tool chạy offline; phần gọi LLM thật chỉ chạy khi bật cờ.
- `docs/submissions/A03.md`, `R02.md`.

### Bước 3. Planning và state (A02, A05)
- `backend/app/agent_state.py`: ghi kế hoạch và tiến độ ra `backend/logs/agent_state/<run_id>.json`; tiếp tục từ checkpoint.
- Bộ rút gọn kết quả tool và bộ đếm token trước và sau.
- Test dừng giữa chừng rồi chạy tiếp.

### Bước 4. Retry, ngân sách, evaluator (O02, O03, A01)
- `backend/app/resilience.py`: phân loại lỗi tạm thời và vĩnh viễn; retry có backoff và giới hạn; hết ngân sách thì trả kết quả tốt nhất kèm trạng thái.
- Bước evaluator: chỉ giữ ý có trong output của worker, tối đa 2 vòng sửa.
- Sửa nhỏ `chat.py` để gọi các module trên.

### Bước 5. Observability (A08)
- `trace_id`, độ trễ, token, lý do dừng cho mỗi lượt chạy, ghi vào `logs/server.jsonl`.
- Bảng phân loại lỗi.

### Bước 6. Tài liệu bài nộp và kiểm tra
- Mỗi bài một file trong `docs/submissions/` theo mục "Cần nộp" và "Tiêu chí" của roadmap.
- Chạy toàn bộ `pytest`, báo kết quả thật, kể cả test lỗi.

## 5. Việc bạn phải tự làm

- **M01:** chạy song song nhiều phiên bằng worktree rồi ghi lại branch.
- Quay video demo, chụp ảnh, đẩy lên GitHub và điền link vào trang nộp bài.
- Mở quyền xem repo cho mentor (Nguyễn Văn Quân).
- Chạy eval bằng LLM thật: tốn quota tài khoản Claude Code, chỉ chạy khi bạn đồng ý.

## 6. Rủi ro và lưu ý

- **Dữ liệu là mẫu.** Nguồn `beta.camranh.aero/api/adapters/arrivals` bị `robots.txt` cấm, nên DB chứa dữ liệu `source='sample'`. Khi nộp hoặc demo phải nói rõ, không trình bày như số thật.
- **Bí mật.** Thư mục có file `.env`. Kiểm tra `.gitignore` loại `.env` trước khi đẩy lên GitHub. Không đưa log chứa token vào bài nộp.
- **Bậc 3 trở lên đang khoá** trên trang AIM. Có thể chuẩn bị trước, nhưng chỉ nộp được khi bậc mở.
- **Không bịa bằng chứng.** Mọi log, ảnh chụp, bảng kết quả phải từ lần chạy thật. Bài nào chưa chạy thì ghi "chưa có".

## 7. Câu hỏi chờ duyệt

1. Đổi `.mcp.json` sang đường dẫn tuyệt đối có được không?
2. Tài liệu bài nộp viết bằng tiếng Việt hay tiếng Anh?
3. Làm đủ 6 bước, hay chỉ Bậc 2 (T01–T03) trước?
