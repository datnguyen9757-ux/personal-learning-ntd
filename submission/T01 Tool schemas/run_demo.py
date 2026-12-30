"""Chạy thử tool: in schema + 3 lời gọi (đúng / sai schema / không tồn tại) ra call-log.md."""
import asyncio
import json
from datetime import datetime

from get_issue_status import mcp

CALLS = [
    ("1. Gọi đúng", {"issue_id": 2}),
    ("2. Lỗi - sai schema (issue_id = 0, vi phạm ge=1)", {"issue_id": 0}),
    ("3. Lỗi - sai kiểu (issue_id = \"abc\")", {"issue_id": "abc"}),
    ("4. Lỗi nghiệp vụ - issue không tồn tại", {"issue_id": 99999}),
]


async def main():
    out = [f"# T01 - Log gọi tool `get_issue_status`\n\nChạy lúc {datetime.now():%Y-%m-%d %H:%M:%S}\n"]
    tool = (await mcp.list_tools())[0]
    out.append("## Tool schema (host dùng để kiểm tra)\n```json\n" + json.dumps(
        {"name": tool.name, "description": tool.description, "inputSchema": tool.inputSchema}, ensure_ascii=False, indent=2) + "\n```\n")
    for title, args in CALLS:
        out.append(f"## {title}\nModel đề xuất: `{json.dumps({'tool': 'get_issue_status', 'arguments': args}, ensure_ascii=False)}`\n")
        try:
            res = await mcp.call_tool("get_issue_status", args)
            text = res[0][0].text if isinstance(res, tuple) else res[0].text
            out.append("Host: schema hợp lệ -> chạy tool\n```json\n" + text + "\n```\n")
        except Exception as e:
            out.append(f"Host: TỪ CHỐI, tool không chạy ({type(e).__name__})\n```\n{e}\n```\n")
    open("call-log.md", "w", encoding="utf-8").write("\n".join(out))
    print("\n".join(out))


asyncio.run(main())
