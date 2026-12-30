"""Nạp dữ liệu DEMO vào DB đang cấu hình (.env / biến môi trường): chuyến bay THẬT từ backend/data/*.json (do người dùng cung cấp), vài issue và lỗi API mẫu để thử orchestrator.
KHÔNG dùng với DB thật. Chạy: python scripts/seed_demo.py"""
import sys
from datetime import date, datetime
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "backend"), str(ROOT)]
from app import config, models as m  # noqa: E402
from app.db import SessionLocal, init_db  # noqa: E402
from app.collector import import_dir  # noqa: E402
from app.normalize import DATA_DIR  # noqa: E402

init_db()
with SessionLocal() as db:
    r = import_dir(db, DATA_DIR)
    for _ in range(4): db.add(m.ActivityLog(kind="api", user="demo", method="GET", path="/api/stats/by-country", status=500, action="get.stats.by-country", ts=datetime.now()))
    db.add(m.ActivityLog(kind="api", user="demo", method="GET", path="/api/flights", status=404, action="get.flights", ts=datetime.now()))
    for t, d, p in (("Báo cáo theo quốc gia bị lỗi 500", "mở trang báo cáo là lỗi", "reports"), ("Số liệu quốc gia có vẻ sai", "tổng không khớp", "reports"), ("Xuất PDF chậm", "", "dash")):
        db.add(m.Issue(title=t, description=d, page=p, reporter="demo"))
    db.commit()
config.LOG_DIR.mkdir(parents=True, exist_ok=True)
(config.LOG_DIR / "server.jsonl").open("a", encoding="utf-8").write('{"level": "ERROR", "msg": "sqlite3.OperationalError: database is locked (demo)"}\n')
print(f"Đã nạp demo: {r['records']} bản ghi từ {r['files']} file JSON ({r['new']} mới), 5 hoạt động lỗi, 3 issue vào {config.DATABASE_URL}")
