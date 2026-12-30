"""T03 - MCP server chỉ đọc cho issue. Lớp quyền thứ 2 (phía SERVER): DB mở mode=ro, delete_issue luôn bị từ chối."""
import json
import os
import sqlite3

from mcp.server.fastmcp import FastMCP

DB_PATH = os.getenv("ISSUE_DB", r"C:\Users\Datng\Documents\cam-ranh-flight-analysis\backend\data\flights.db")
mcp = FastMCP("issue-readonly")


def _rows(sql, args=()):
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)  # chỉ đọc ở mức SQLite
    con.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in con.execute(sql, args)]
    finally:
        con.close()


@mcp.tool()
def search_issues(q: str = "", limit: int = 10) -> str:
    """Tìm issue theo từ khoá (chỉ đọc)."""
    return json.dumps(_rows("SELECT id,status,priority,title FROM issues WHERE title LIKE ? ORDER BY id DESC LIMIT ?", (f"%{q}%", max(1, min(limit, 50)))), ensure_ascii=False)


@mcp.tool()
def get_issue(issue_id: int) -> str:
    """Chi tiết một issue (chỉ đọc)."""
    r = _rows("SELECT id,status,priority,title,description FROM issues WHERE id=?", (issue_id,))
    return json.dumps(r[0] if r else {"error": "Không tìm thấy issue."}, ensure_ascii=False)


@mcp.tool()
def delete_issue(issue_id: int) -> str:
    """Xoá issue. Connector này CHỈ ĐỌC nên luôn từ chối."""
    raise PermissionError("Connector chỉ đọc: delete_issue bị server từ chối.")


if __name__ == "__main__":
    mcp.run()
