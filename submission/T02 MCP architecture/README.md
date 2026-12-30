# T02 MCP architecture - server tìm kiếm issue

Server MCP (stdio) cho dữ liệu issue của web app Cam Ranh Flight Analytics.

| Vai trò | Là gì trong bài này |
|---|---|
| **Host** | Ứng dụng chứa model và điều phối (Claude Code / Claude Desktop). Quyết định cho phép tool nào, hỏi người dùng. Trong demo, `client_demo.py` đóng vai host tối giản. |
| **Client** | Thành phần trong host, giữ **1 kết nối / 1 server** (`ClientSession`): `initialize`, `list_tools`, `call_tool`, `read_resource`. |
| **Server** | [issue_search_server.py](issue_search_server.py): tool `search_issues(q, status, limit)` + resource `issues://stats`. Chỉ đọc (SQLite `mode=ro`). |

Giao thức: JSON-RPC 2.0 qua **stdio** (host khởi chạy server như tiến trình con). Tham số được kiểm tra theo JSON schema trước khi hàm chạy.

- Chạy thử: `python client_demo.py` (cần `mcp`; đặt `ISSUE_DB` tới `flights.db` của web app).
- Kết quả client gọi server: ảnh [client-call.png](client-call.png), văn bản [client-output.txt](client-output.txt). Có 3 lần gọi tool (khớp, lọc 3 dòng, `status` sai bị từ chối) và 1 lần đọc resource.
- Dùng với Claude Code: `claude mcp add issue-search -- python issue_search_server.py`.
