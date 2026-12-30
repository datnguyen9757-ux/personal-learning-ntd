"""Client thật: khởi chạy server qua stdio, initialize, liệt kê tool/resource, gọi tool. Ghi client-output.txt."""
import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

LINES = []


def p(s=""):
    LINES.append(s); print(s)


async def main():
    params = StdioServerParameters(command=sys.executable, args=["issue_search_server.py"], env={"PYTHONUTF8": "1", **__import__("os").environ})
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            init = await s.initialize()
            p(f"[client] connected to server '{init.serverInfo.name}' (protocol {init.protocolVersion})")
            p("[client] tools: " + ", ".join(t.name for t in (await s.list_tools()).tools))
            p("[client] resources: " + ", ".join(str(x.uri) for x in (await s.list_resources()).resources))
            for args in ({"q": "Đăng nhập", "status": "open"}, {"q": "DEMO", "limit": 3}, {"status": "bogus"}):
                p(f"\n[client] call search_issues {args}")
                res = await s.call_tool("search_issues", args)
                p(("[server ERROR] " if res.isError else "[server] ") + res.content[0].text.splitlines()[0])
            p("\n[client] read issues://stats -> " + (await s.read_resource("issues://stats")).contents[0].text)
    open("client-output.txt", "w", encoding="utf-8").write("\n".join(LINES))


asyncio.run(main())
