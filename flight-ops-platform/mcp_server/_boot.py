"""Đưa backend/ và thư mục gốc sản phẩm vào sys.path để các entrypoint MCP chạy được từ bất kỳ cwd."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
for p in (ROOT / "backend", ROOT):
    if str(p) not in sys.path: sys.path.insert(0, str(p))
