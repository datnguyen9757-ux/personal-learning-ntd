# T03 - Log quyền MCP

Chạy lúc 2026-12-30 09:31:27. Chính sách: `permissions.json`.

## 1. Gọi đọc - được phép
Model đề xuất: `{"tool": "search_issues", "arguments": {"q": "DEMO", "limit": 2}}`

Host cho phép (nằm trong danh sách allow) -> chuyển tới server.

**Server trả kết quả:**
```
[{"id": 6, "status": "closed", "priority": "low", "title": "[DEMO] Dữ liệu mẫu nghĩa là gì?"}, {"id": 5, "status": "open", "priority": "urgent", "title": "[DEMO] Đăng nhập báo lỗi 401 sau 10 phút"}]
```

## 2. Gọi xoá - HOST từ chối (lớp 1)
Model đề xuất: `{"tool": "delete_issue", "arguments": {"issue_id": 2}}`

**HOST TỪ CHỐI** (nằm trong danh sách deny). Lời gọi không được gửi tới server.

## 3. Gọi xoá khi host không chặn - SERVER từ chối (lớp 2)
Model đề xuất: `{"tool": "delete_issue", "arguments": {"issue_id": 2}}`

Host KHÔNG kiểm tra (giả lập host cấu hình sai) -> gửi thẳng tới server.

**SERVER TỪ CHỐI:**
```
Error executing tool delete_issue: Connector chỉ đọc: delete_issue bị server từ chối.
```

## Kiểm tra dữ liệu
Số issue trước: 6, sau: 6 -> không có issue nào bị xoá.
