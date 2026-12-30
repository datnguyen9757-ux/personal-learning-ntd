"""MCP server cam-ranh-knowledge (RAG tài liệu nghiệp vụ). Mã nguồn tool nằm ở backend/app/knowledge_server.py (dùng chung với backend)."""
import _boot  # noqa: F401
from app.knowledge_server import mcp

if __name__ == "__main__":
    mcp.run()
