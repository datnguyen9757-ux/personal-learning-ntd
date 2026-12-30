"""Công cụ CHỈ ĐỌC của agent trên dữ liệu thật của sản phẩm (DB + log). Không tool nào ghi/xóa; đầu ra luôn qua redact."""
import json, re
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import func, select

from app import config, models as m
from app.db import SessionLocal
from .core.redact import redact

FILES = {"app": "app.log", "server": "server.jsonl", "access": "access.jsonl"}


def read_logs(file: str = "server", level: str = "", q: str = "", lines: int = 50) -> str:
    if file not in FILES: raise ValueError(f"file phải là một trong {sorted(FILES)}")
    p: Path = config.LOG_DIR / FILES[file]
    if not p.exists(): return json.dumps({"file": file, "lines": []})
    out = []
    for ln in p.read_text(encoding="utf-8", errors="replace").splitlines()[-2000:]:
        if level and level.upper() not in ln.upper(): continue
        if q and q.lower() not in ln.lower(): continue
        out.append(redact(ln, limit=300))
    return json.dumps({"file": file, "lines": out[-max(1, min(lines, 200)):]}, ensure_ascii=False)


def error_report(hours: int = 24) -> str:
    """Lỗi API (>=500) và 4xx nhiều nhất theo path trong N giờ qua, lấy từ bảng activity_logs."""
    since = datetime.now() - timedelta(hours=max(1, min(hours, 336))); A = m.ActivityLog
    with SessionLocal() as db:
        rows = db.execute(select(A.path, A.status, func.count()).where(A.ts >= since, A.status >= 400).group_by(A.path, A.status).order_by(func.count().desc()).limit(15)).all()
        total = db.scalar(select(func.count()).where(A.ts >= since)) or 0
    items = [{"path": r[0], "status": r[1], "count": r[2]} for r in rows]
    return json.dumps({"hours": hours, "requests": total, "errors": items, "server_errors": sum(i["count"] for i in items if i["status"] >= 500)}, ensure_ascii=False)


def list_issues(status: str = "active", q: str = "", limit: int = 30) -> str:
    with SessionLocal() as db:
        s = select(m.Issue).order_by(m.Issue.id.desc()).limit(max(1, min(limit, 100)))
        if status == "active": s = s.where(m.Issue.status.in_(("open", "in_progress")))
        elif status != "all": s = s.where(m.Issue.status == status)
        rows = db.scalars(s).all()
        items = [{"id": i.id, "title": redact(i.title, limit=160), "page": i.page, "status": i.status, "priority": i.priority, "kind": i.kind,
                  "description": redact(i.description or "", limit=300), "created_at": i.created_at.isoformat(timespec="seconds")} for i in rows
                 if not q or q.lower() in ((i.title or "") + " " + (i.description or "")).lower()]
    return json.dumps({"items": items}, ensure_ascii=False)


def scan_flights() -> str:
    """Chất lượng dữ liệu: thiếu hãng bay, thiếu giờ dự kiến, thiếu quốc gia của sân bay đi, chuyến trùng (cùng số hiệu + ngày)."""
    with SessionLocal() as db:
        total = db.scalar(select(func.count()).select_from(m.Flight)) or 0
        no_airline = [r for r in db.scalars(select(m.Flight.id).where(m.Flight.airline_id.is_(None)).limit(500))]
        no_sched = [r for r in db.scalars(select(m.Flight.id).where(m.Flight.scheduled_at.is_(None)).limit(500))]
        no_country = [r for r in db.scalars(select(m.Flight.id).join(m.Airport, m.Flight.origin_airport_id == m.Airport.id).outerjoin(m.City, m.Airport.city_id == m.City.id)
                                            .where((m.City.id.is_(None)) | (m.City.country_id.is_(None))).limit(500))]
        dup = db.execute(select(m.Flight.flight_number, m.Flight.arrival_date, func.count()).group_by(m.Flight.flight_number, m.Flight.arrival_date).having(func.count() > 1).limit(500)).all()
        dup_ids = []
        for fn, d, _ in dup[:5]:
            dup_ids += [r for r in db.scalars(select(m.Flight.id).where(m.Flight.flight_number == fn, m.Flight.arrival_date == d))]
        sample = {}
        for key, ids in (("unknown_country", no_country), ("missing_airline", no_airline), ("missing_schedule", no_sched), ("duplicate", dup_ids)):
            if ids:
                f = db.get(m.Flight, ids[0]); sample[key] = {"id": f.id, "flight_number": f.flight_number, "arrival_date": f.arrival_date.isoformat()}
    return json.dumps({"total": total, "unknown_country_ids": no_country, "missing_airline_ids": no_airline, "missing_schedule_ids": no_sched,
                       "duplicate_groups": len(dup), "duplicate_ids": dup_ids, "sample": sample}, ensure_ascii=False)


def get_flight(flight_id: int) -> str:
    """Tra một chuyến theo id (dùng để KIỂM CHỨNG bằng chứng)."""
    with SessionLocal() as db:
        f = db.get(m.Flight, int(flight_id))
        return json.dumps(None if not f else {"id": f.id, "flight_number": f.flight_number, "arrival_date": f.arrival_date.isoformat()})


def get_issue(issue_id: int) -> str:
    with SessionLocal() as db:
        i = db.get(m.Issue, int(issue_id))
        return json.dumps(None if not i else {"id": i.id, "title": i.title, "page": i.page})
