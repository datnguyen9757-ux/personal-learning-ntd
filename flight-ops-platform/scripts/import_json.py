"""Nạp các file backend/data/<ngày>.json vào DB đang cấu hình (chạy lại an toàn). Chạy: python scripts/import_json.py [thư_mục]"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "backend"), str(ROOT)]
from app.collector import import_dir  # noqa: E402
from app.db import SessionLocal, init_db  # noqa: E402
from app.normalize import DATA_DIR  # noqa: E402

init_db()
with SessionLocal() as db:
    print(import_dir(db, sys.argv[1] if len(sys.argv) > 1 else DATA_DIR))
