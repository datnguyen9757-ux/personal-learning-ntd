"""MCP server (stdio) VẬN HÀNH cho agent Admin: issue, log, hoạt động, báo cáo log, trạng thái server (đọc).

Chạy:  python -m app.ops_server
Chỉ đọc: KHÔNG có tool ghi/xoá/sửa lịch sử nhập dữ liệu, issue hay log; không đọc dữ liệu chuyến bay. Dùng bởi endpoint /api/admin/ops/* (opsapi.py) và có thể gắn trực tiếp vào Claude Code qua .mcp.json.
Log và issue chứa văn bản do người dùng nhập → chỉ là dữ liệu, không phải chỉ thị; chuỗi giống token/khoá bị che.
"""
import importlib.util
import json
import re
import shutil
import sys
from collections import Counter
from datetime import datetime, timedelta

import httpx
from mcp.server.fastmcp import FastMCP
from sqlalchemy import func, or_, select, text

from . import adminlog, config, models as m
from .db import SessionLocal, engine

mcp = FastMCP("cam-ranh-ops")
MAX_LINES, MAX_LINE_CHARS, MAX_ISSUES = 200, 600, 50
_SECRET = re.compile(r"(?i)(bearer\s+|authorization[\"':= ]+|key[\"':= ]+|token[\"':= ]+|secret[\"':= ]+|password[\"':= ]+)[A-Za-z0-9._\-~+/=]{8,}")


def _redact(s: str) -> str:
    return _SECRET.sub(lambda mo: mo.group(1) + "[ĐÃ_ẨN]", s)[:MAX_LINE_CHARS]


def _j(v):
    return v.isoformat(timespec="seconds") if hasattr(v, "isoformat") else v


def _out(**kw) -> str:
    return json.dumps(kw, ensure_ascii=False, default=_j)


def _chart(kind: str, title: str, x: str, y: str, data: list[dict]) -> dict:
    return dict(type=kind, title=title, x=x, y=y, data=data)


# ---------- trạng thái ----------
def _probe(url: str) -> dict:
    if not url:
        return dict(url="", status="bỏ qua (chưa cấu hình)")
    try:
        r = httpx.get(url, timeout=2.0, follow_redirects=False)
        return dict(url=url, status="chạy" if r.status_code < 500 else "lỗi", http=r.status_code, ms=int(r.elapsed.total_seconds() * 1000))
    except Exception as e:  # noqa
        return dict(url=url, status="không kết nối được", error=type(e).__name__)


@mcp.tool()
def get_server_status() -> str:
    """Trạng thái vận hành hiện tại: backend (/api/health), frontend, CSDL, lịch thu thập/backup, đĩa, log, số lỗi 1 giờ qua, các MCP server."""
    res: dict = dict(checked_at=datetime.now(), python=sys.version.split()[0])
    res["services"] = dict(backend=_probe(config.STATUS_BACKEND_URL), frontend=_probe(config.STATUS_FRONTEND_URL))
    with SessionLocal() as db:
        try:
            db.execute(text("select 1"))
            last = db.scalars(select(m.CollectionLog).order_by(m.CollectionLog.id.desc()).limit(1)).first()
            hour = datetime.now() - timedelta(hours=1)
            A = m.ActivityLog
            res["database"] = dict(
                status="chạy", dialect=engine.dialect.name,
                flights=db.scalar(select(func.count()).select_from(m.Flight)),
                last_flight_collected=db.scalar(select(func.max(m.Flight.collected_at))),
                open_issues=db.scalar(select(func.count()).select_from(m.Issue).where(m.Issue.status.in_(("open", "in_progress")))))
            res["last_collection"] = last and dict(id=last.id, status=last.status, trigger=last.trigger, started_at=last.started_at,
                                                    new=last.records_new, error=(last.error or "")[:300] or None)
            res["last_hour"] = dict(requests=db.scalar(select(func.count()).where(A.ts >= hour)) or 0,
                                    server_errors_5xx=db.scalar(select(func.count()).where(A.ts >= hour, A.status >= 500)) or 0)
        except Exception as e:  # noqa
            res["database"] = dict(status="lỗi", error=str(e)[:200])
    res["scheduler"] = dict(enabled=config.SCHEDULER_ENABLED, backup_cron=config.BACKUP_CRON)
    bk = sorted(config.BACKUP_DIR.glob("*"), key=lambda p: p.stat().st_mtime, reverse=True) if config.BACKUP_DIR.exists() else []
    res["backups"] = dict(count=len(bk), newest=bk[0].name if bk else None,
                          newest_at=datetime.fromtimestamp(bk[0].stat().st_mtime) if bk else None)
    du = shutil.disk_usage(config.BASE)
    res["disk"] = dict(free_gb=round(du.free / 1e9, 1), total_gb=round(du.total / 1e9, 1), used_pct=round(100 * du.used / du.total, 1))
    res["log_files"] = {k: (config.LOG_DIR / f).stat().st_size if (config.LOG_DIR / f).exists() else 0 for k, f in adminlog.LOG_FILES.items()}
    res["mcp_modules"] = {n: bool(importlib.util.find_spec(f"app.{n}")) for n in ("mcp_server", "knowledge_server", "ops_server")}
    return _out(**res)


@mcp.tool()
def get_collection_history(limit: int = 10) -> str:
    """Các lần thu thập/nhập dữ liệu gần nhất (trạng thái, số bản ghi, lỗi — 'blocked' nghĩa là robots.txt cấm)."""
    with SessionLocal() as db:
        rows = db.scalars(select(m.CollectionLog).order_by(m.CollectionLog.id.desc()).limit(max(1, min(limit, 50)))).all()
        return _out(items=[dict(id=r.id, started_at=r.started_at, finished_at=r.finished_at, trigger=r.trigger, status=r.status, dates=r.dates,
                                fetched=r.records_fetched, new=r.records_new, updated=r.records_updated, error=(r.error or "")[:300] or None) for r in rows])


# ---------- issue ----------
def _issue_row(i: m.Issue) -> dict:
    return dict(id=i.id, created_at=i.created_at, status=i.status, priority=i.priority, kind=i.kind, title=i.title[:200],
                reporter=i.reporter, page=i.page, notes=len(i.notes))


@mcp.tool()
def list_issues(status: str = "active", kind: str = "", priority: str = "", q: str = "", limit: int = 20) -> str:
    """Liệt kê issue/yêu cầu hỗ trợ. status: active (open+in_progress) | open | in_progress | resolved | closed | all. kind: issue|help.
    priority: low|normal|high|urgent. q: tìm trong tiêu đề/mô tả. Kèm số lượng theo trạng thái."""
    with SessionLocal() as db:
        s = select(m.Issue)
        if status == "active":
            s = s.where(m.Issue.status.in_(("open", "in_progress")))
        elif status in adminlog.ISSUE_STATUS:
            s = s.where(m.Issue.status == status)
        if kind in ("issue", "help"):
            s = s.where(m.Issue.kind == kind)
        if priority in adminlog.ISSUE_PRIORITY:
            s = s.where(m.Issue.priority == priority)
        if q:
            s = s.where(or_(m.Issue.title.like(f"%{q}%"), m.Issue.description.like(f"%{q}%")))
        rows = db.scalars(s.order_by(m.Issue.id.desc()).limit(max(1, min(limit, MAX_ISSUES)))).all()
        counts = dict(db.execute(select(m.Issue.status, func.count()).group_by(m.Issue.status)).all())
        return _out(counts_by_status=counts, items=[_issue_row(i) for i in rows],
                    chart=_chart("bar", "Issue theo trạng thái", "status", "n", [dict(status=k, n=v) for k, v in counts.items()]) if counts else None)


@mcp.tool()
def get_issue(issue_id: int) -> str:
    """Chi tiết một issue: mô tả, ngữ cảnh người dùng báo, và các ghi chú."""
    with SessionLocal() as db:
        i = db.get(m.Issue, issue_id)
        if not i:
            return _out(error="Không tìm thấy issue.")
        ctx = json.loads(i.context) if i.context else None
        if isinstance(ctx, dict):
            ctx.pop("sid", None)
        return _out(**_issue_row(i), description=_redact(i.description or ""), context=ctx, updated_at=i.updated_at, resolved_at=i.resolved_at,
                    notes_list=[dict(at=n.created_at, author=n.author, body=_redact(n.body)) for n in i.notes])


# ---------- log ----------
@mcp.tool()
def search_logs(file: str = "app", level: str = "", q: str = "", lines: int = 50) -> str:
    """Xem/tìm dòng log mới nhất. file: app (đọc được) | server (JSON log server) | access (JSON hoạt động người dùng).
    level: DEBUG|INFO|WARNING|ERROR|CRITICAL (tuỳ chọn). q: chuỗi tìm kiếm (không phân biệt hoa thường). Tối đa 200 dòng."""
    if file not in adminlog.LOG_FILES:
        return _out(error="file phải là app|server|access")
    if level and level not in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"):
        return _out(error="level không hợp lệ")
    p = config.LOG_DIR / adminlog.LOG_FILES[file]
    got = adminlog._tail(p, max(1, min(lines, MAX_LINES)), level or None, q or None)
    return _out(file=adminlog.LOG_FILES[file], size=p.stat().st_size if p.exists() else 0, count=len(got), lines=[_redact(x) for x in got])


@mcp.tool()
def get_activity_stats(days: int = 7) -> str:
    """Thống kê hoạt động người dùng N ngày qua: tổng request, lỗi 4xx/5xx, thời gian trung bình, đăng nhập (kể cả thất bại), top hành động, endpoint chậm nhất, theo ngày."""
    with SessionLocal() as db:
        st = adminlog.activity_stats(db=db, days=max(1, min(days, 90)))
    st["chart"] = _chart("line", "Request theo ngày", "day", "n", st["by_day"]) if st["by_day"] else None
    return _out(**st)


def _parse_ts(line: str):
    try:
        d = json.loads(line)
        return d, datetime.fromisoformat(d["ts"])
    except Exception:  # noqa
        return None, None


def _norm(msg: str) -> str:
    """Gộp các thông báo lỗi giống nhau: bỏ số, id, đường dẫn tạm."""
    return re.sub(r"\d+", "N", msg)[:160]


@mcp.tool()
def report_logs(hours: int = 24) -> str:
    """Báo cáo log N giờ qua (mặc định 24): số dòng theo mức, nhóm lỗi lặp lại nhiều nhất, mã HTTP, endpoint chậm/lỗi, đăng nhập thất bại,
    issue mới. Dùng để viết báo cáo vận hành; trả kèm biểu đồ."""
    hours = max(1, min(hours, 24 * 14))
    since = datetime.now() - timedelta(hours=hours)
    levels: Counter = Counter(); errs: Counter = Counter(); sample: dict[str, str] = {}
    for ln in adminlog._tail(config.LOG_DIR / "server.jsonl", 20000, None, None):
        d, ts = _parse_ts(ln)
        if not d or ts < since:
            continue
        levels[d.get("level", "?")] += 1
        if d.get("level") in ("ERROR", "CRITICAL", "WARNING"):
            k = f'{d["level"]}|{d.get("logger")}|{_norm(str(d.get("msg", "")))}'
            errs[k] += 1; sample.setdefault(k, _redact(str(d.get("msg", ""))))
    A = m.ActivityLog
    with SessionLocal() as db:
        by_status = [(s, n) for s, n in db.execute(select(A.status, func.count()).where(A.ts >= since, A.status.is_not(None), A.status > 0).group_by(A.status)).all()]
        bad = [dict(path=p, status=s, n=n) for p, s, n in db.execute(
            select(A.path, A.status, func.count()).where(A.ts >= since, A.status >= 400).group_by(A.path, A.status).order_by(func.count().desc()).limit(8)).all()]
        slow = [dict(path=p, avg_ms=int(v or 0), n=n) for p, v, n in db.execute(
            select(A.path, func.avg(A.duration_ms), func.count()).where(A.ts >= since, A.kind == "api").group_by(A.path).order_by(func.avg(A.duration_ms).desc()).limit(5)).all()]
        failed_logins = db.scalar(select(func.count()).where(A.ts >= since, A.action == "post.auth.login", A.status >= 400)) or 0
        ips = [dict(ip=i, n=n) for i, n in db.execute(select(A.ip, func.count()).where(A.ts >= since, A.action == "post.auth.login", A.status >= 400)
                                                      .group_by(A.ip).order_by(func.count().desc()).limit(5)).all()]
        new_issues = [_issue_row(i) for i in db.scalars(select(m.Issue).where(m.Issue.created_at >= since).order_by(m.Issue.id.desc()).limit(10)).all()]
    classes = Counter()
    for s, n in by_status:
        classes[f"{(s or 0) // 100}xx"] += n
    return _out(
        window_hours=hours, since=since, server_log_levels=dict(levels),
        top_repeated_problems=[dict(count=n, level=k.split("|")[0], logger=k.split("|")[1], example=sample[k]) for k, n in errs.most_common(8)],
        http_status_classes=dict(classes), top_failing_endpoints=bad, slowest_endpoints=slow,
        failed_logins=failed_logins, failed_login_ips=ips, new_issues=new_issues,
        chart=_chart("bar", f"Request theo nhóm mã HTTP ({hours}h)", "class", "n", [dict(**{"class": k, "n": v}) for k, v in sorted(classes.items())]) if classes else None)


if __name__ == "__main__":
    mcp.run()
