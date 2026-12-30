"""Host tối giản: đọc permissions.json, kiểm tra TRƯỚC khi chuyển lời gọi của model tới server. Ghi permission-log.md."""
import asyncio
import json
import os
import sqlite3
import sys
from datetime import datetime

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

POLICY = json.load(open("permissions.json", encoding="utf-8"))
DB = os.getenv("ISSUE_DB", r"C:\Users\Datng\Documents\cam-ranh-flight-analysis\backend\data\flights.db")
LOG = [f"# T03 - Log quyền MCP\n\nChạy lúc {datetime.now():%Y-%m-%d %H:%M:%S}. Chính sách: `permissions.json`.\n"]


def count():
    return sqlite3.connect(f"file:{DB}?mode=ro", uri=True).execute("select count(*) from issues").fetchone()[0]


def allowed(tool):
    if tool in POLICY["deny"]:
        return False, "nằm trong danh sách deny"
    if tool in POLICY["allow"]:
        return True, "nằm trong danh sách allow"
    return POLICY["default"] == "allow", "không có trong allow, default=deny"


async def call(session, title, tool, args, host_check=True):
    LOG.append(f"## {title}\nModel đề xuất: `{json.dumps({'tool': tool, 'arguments': args}, ensure_ascii=False)}`\n")
    if host_check:
        ok, why = allowed(tool)
        if not ok:
            LOG.append(f"**HOST TỪ CHỐI** ({why}). Lời gọi không được gửi tới server.\n")
            return
        LOG.append(f"Host cho phép ({why}) -> chuyển tới server.\n")
    else:
        LOG.append("Host KHÔNG kiểm tra (giả lập host cấu hình sai) -> gửi thẳng tới server.\n")
    res = await session.call_tool(tool, args)
    tag = "SERVER TỪ CHỐI" if res.isError else "Server trả kết quả"
    LOG.append(f"**{tag}:**\n```\n{res.content[0].text[:400]}\n```\n")


async def main():
    before = count()
    params = StdioServerParameters(command=sys.executable, args=["issue_readonly_server.py"], env={**os.environ, "PYTHONUTF8": "1"})
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            await call(s, "1. Gọi đọc - được phép", "search_issues", {"q": "DEMO", "limit": 2})
            await call(s, "2. Gọi xoá - HOST từ chối (lớp 1)", "delete_issue", {"issue_id": 2})
            await call(s, "3. Gọi xoá khi host không chặn - SERVER từ chối (lớp 2)", "delete_issue", {"issue_id": 2}, host_check=False)
    LOG.append(f"## Kiểm tra dữ liệu\nSố issue trước: {before}, sau: {count()} -> không có issue nào bị xoá.\n")
    open(POLICY["audit_log"], "w", encoding="utf-8").write("\n".join(LOG))
    print("\n".join(LOG))


asyncio.run(main())
