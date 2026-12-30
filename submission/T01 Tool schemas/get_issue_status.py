"""T01 - Tool schema: tra trạng thái issue (chỉ đọc).

Model chỉ ĐỀ XUẤT lời gọi {tool, arguments}. Host (FastMCP/pydantic) kiểm tra
arguments theo JSON schema bên dưới; chỉ khi hợp lệ hàm mới được chạy.
Nguồn dữ liệu: bảng `issues` của web app Cam Ranh Flight Analytics (SQLite, mở mode=ro).
"""
import json
import os
import sqlite3
from typing import Annotated

from mcp.server.fastmcp import FastMCP
from pydantic import Field

DB_PATH = os.getenv("ISSUE_DB", r"C:\Users\Datng\Documents\cam-ranh-flight-analysis\backend\data\flights.db")
mcp = FastMCP("t01-issue-status")


@mcp.tool()
def get_issue_status(
    issue_id: Annotated[int, Field(ge=1, description="ID của issue, số nguyên >= 1")],
) -> str:
    """Tra trạng thái một issue/yêu cầu hỗ trợ theo ID.
    Trả JSON: id, status (open|in_progress|resolved|closed), priority (low|normal|high|urgent), title, updated_at.
    Không tìm thấy -> {"error": "..."}. Chỉ đọc, không sửa dữ liệu."""
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        row = con.execute("SELECT id,status,priority,title,updated_at FROM issues WHERE id=?", (issue_id,)).fetchone()
    finally:
        con.close()
    if not row:
        return json.dumps({"error": f"Không tìm thấy issue id={issue_id}."}, ensure_ascii=False)
    return json.dumps(dict(zip(("id", "status", "priority", "title", "updated_at"), row)), ensure_ascii=False)


if __name__ == "__main__":
    mcp.run()
