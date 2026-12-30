# mcp_server/
| Entry | Tên MCP | Tool chính | Quyền |
|---|---|---|---|
| flights_server.py | cam-ranh-flights | truy vấn chuyến bay, thống kê | chỉ SELECT (kiểm tra SQL) |
| knowledge_server.py | cam-ranh-knowledge | tìm tài liệu nghiệp vụ (RAG) | chỉ đọc |
| ops_server.py | cam-ranh-ops | issue, log, trạng thái, báo cáo log | chỉ đọc |
| agent_traces_server.py | cam-ranh-agent-traces | `list_agent_runs`, `get_agent_run`, `agent_stats_summary` | chỉ đọc |

Mã tool của ba server đầu ở `backend/app/*_server.py` (dùng chung với backend, đã có test); các file ở đây là entrypoint chạy được từ mọi cwd (`_boot.py` thêm sys.path). Khai báo ở `../.mcp.json`.
