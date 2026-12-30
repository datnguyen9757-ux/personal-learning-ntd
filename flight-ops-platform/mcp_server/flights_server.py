"""MCP server cam-ranh-flights (truy vấn dữ liệu chuyến bay, chỉ SELECT). Mã nguồn tool nằm ở backend/app/mcp_server.py (dùng chung với backend)."""
import _boot  # noqa: F401
from app.mcp_server import mcp

if __name__ == "__main__":
    mcp.run()
