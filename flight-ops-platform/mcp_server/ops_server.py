"""MCP server cam-ranh-ops (vận hành: issue, log, trạng thái; ghi duy nhất là dừng job đồng bộ). Mã nguồn tool nằm ở backend/app/ops_server.py (dùng chung với backend)."""
import _boot  # noqa: F401
from app.ops_server import mcp

if __name__ == "__main__":
    mcp.run()
