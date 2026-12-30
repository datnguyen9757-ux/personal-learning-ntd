"""T02 - MCP server (stdio): tìm kiếm issue của web app Cam Ranh Flight Analytics. Chỉ đọc."""
import json
import os
import sqlite3
from typing import Annotated, Literal

from mcp.server.fastmcp import FastMCP
from pydantic import Field

DB_PATH = os.getenv("ISSUE_DB", r"C:\Users\Datng\Documents\cam-ranh-flight-analysis\backend\data\flights.db")
mcp = FastMCP("issue-search")


def _query(sql: str, args: tuple) -> list[dict]:
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in con.execute(sql, args)]
    finally:
        con.close()


@mcp.tool()
def search_issues(
    q: Annotated[str, Field(max_length=100, description="Từ khoá trong tiêu đề/mô tả; rỗng = không lọc")] = "",
    status: Literal["any", "open", "in_progress", "resolved", "closed"] = "any",
    limit: Annotated[int, Field(ge=1, le=50)] = 10,
) -> str:
    """Tìm issue theo từ khoá và trạng thái. Trả JSON {count, items:[{id,status,priority,title}]}."""
    sql, args = "SELECT id,status,priority,title FROM issues WHERE (title LIKE ? OR description LIKE ?)", [f"%{q}%"] * 2
    if status != "any":
        sql += " AND status=?"; args.append(status)
    rows = _query(sql + " ORDER BY id DESC LIMIT ?", (*args, limit))
    return json.dumps({"count": len(rows), "items": rows}, ensure_ascii=False)


@mcp.resource("issues://stats")
def stats() -> str:
    """Số issue theo trạng thái."""
    return json.dumps({r["status"]: r["n"] for r in _query("SELECT status, COUNT(*) n FROM issues GROUP BY status", ())}, ensure_ascii=False)


if __name__ == "__main__":
    mcp.run()
