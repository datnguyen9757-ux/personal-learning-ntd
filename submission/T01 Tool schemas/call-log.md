# T01 - Log gọi tool `get_issue_status`

Chạy lúc 2026-12-30 09:27:14

## Tool schema (host dùng để kiểm tra)
```json
{
  "name": "get_issue_status",
  "description": "Tra trạng thái một issue/yêu cầu hỗ trợ theo ID.\n    Trả JSON: id, status (open|in_progress|resolved|closed), priority (low|normal|high|urgent), title, updated_at.\n    Không tìm thấy -> {\"error\": \"...\"}. Chỉ đọc, không sửa dữ liệu.",
  "inputSchema": {
    "properties": {
      "issue_id": {
        "description": "ID của issue, số nguyên >= 1",
        "minimum": 1,
        "title": "Issue Id",
        "type": "integer"
      }
    },
    "required": [
      "issue_id"
    ],
    "title": "get_issue_statusArguments",
    "type": "object"
  }
}
```

## 1. Gọi đúng
Model đề xuất: `{"tool": "get_issue_status", "arguments": {"issue_id": 2}}`

Host: schema hợp lệ -> chạy tool
```json
{"id": 2, "status": "open", "priority": "high", "title": "[DEMO] Biểu đồ theo quốc gia không hiện dữ liệu tháng 7", "updated_at": "2026-12-30 09:26:54.597303"}
```

## 2. Lỗi - sai schema (issue_id = 0, vi phạm ge=1)
Model đề xuất: `{"tool": "get_issue_status", "arguments": {"issue_id": 0}}`

Host: TỪ CHỐI, tool không chạy (ToolError)
```
Error executing tool get_issue_status: 1 validation error for get_issue_statusArguments
issue_id
  Input should be greater than or equal to 1 [type=greater_than_equal, input_value=0, input_type=int]
    For further information visit https://errors.pydantic.dev/2.14/v/greater_than_equal
```

## 3. Lỗi - sai kiểu (issue_id = "abc")
Model đề xuất: `{"tool": "get_issue_status", "arguments": {"issue_id": "abc"}}`

Host: TỪ CHỐI, tool không chạy (ToolError)
```
Error executing tool get_issue_status: 1 validation error for get_issue_statusArguments
issue_id
  Input should be a valid integer, unable to parse string as an integer [type=int_parsing, input_value='abc', input_type=str]
    For further information visit https://errors.pydantic.dev/2.14/v/int_parsing
```

## 4. Lỗi nghiệp vụ - issue không tồn tại
Model đề xuất: `{"tool": "get_issue_status", "arguments": {"issue_id": 99999}}`

Host: schema hợp lệ -> chạy tool
```json
{"error": "Không tìm thấy issue id=99999."}
```
