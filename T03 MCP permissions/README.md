# T03 MCP permissions - connector chỉ đọc, từ chối lệnh xoá

Quyền do **host** và **server** quyết định, không phải model. Model chỉ đề xuất lời gọi; hai lớp chặn độc lập:

1. **Host** - [permissions.json](permissions.json): `default: deny`, `allow: [search_issues, get_issue]`, `deny: [delete_issue]`. Lời gọi bị chặn không bao giờ tới server.
2. **Server** - [issue_readonly_server.py](issue_readonly_server.py): SQLite mở `mode=ro`, `delete_issue` luôn từ chối. Vẫn an toàn nếu host cấu hình sai.

- Log: [permission-log.md](permission-log.md) (1 gọi đọc chạy được, 1 gọi xoá bị host từ chối, 1 gọi xoá bị server từ chối, số issue không đổi 6 -> 6).
- Chạy lại: `python demo_host.py` (cần `mcp`, đặt `ISSUE_DB` nếu cần).
