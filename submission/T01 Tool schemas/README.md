# T01 Tool schemas - tra trạng thái issue

Tool `get_issue_status(issue_id)` cho web app Cam Ranh Flight Analytics (trang Quản trị > Issue / Hỗ trợ).

**Luồng:** model đề xuất `{tool, arguments}` -> host (FastMCP + pydantic) kiểm tra `arguments` theo `inputSchema` -> hợp lệ mới chạy hàm; sai thì từ chối, hàm không chạy.

- Định nghĩa tool: [get_issue_status.py](get_issue_status.py) (`issue_id` integer, `minimum: 1`, chỉ đọc, SQLite `mode=ro`).
- Log gọi đúng + gọi lỗi: [call-log.md](call-log.md) (đúng: issue #2; lỗi schema: `0` và `"abc"`; lỗi nghiệp vụ: `99999`).
- Chạy lại: `python run_demo.py` (cần `mcp`; đặt `ISSUE_DB` trỏ tới `flights.db` của web app).
- Dữ liệu ảo: 5 issue `[DEMO]` thêm vào DB của web app, hiện trong trang Quản trị.
