"""Admin: user-activity log, server log access, issue / help-request tracker.

Files in LOG_DIR (all machine-readable so external log tools can tail them):
  access.jsonl  one JSON object per API request / UI event  (same data as the activity_logs table)
  server.jsonl  one JSON object per server log record (python logging)
  app.log       human-readable server log (written in main.py)
"""
import csv, io, json, logging, re, sys, threading, time
from datetime import date, datetime, timedelta
from logging.handlers import RotatingFileHandler
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field
from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session
from . import activity as bus, config, models as m
from .db import get_db, SessionLocal

router = APIRouter()
log = logging.getLogger("adminlog")
_access = logging.getLogger("access"); _access.propagate = False
ISSUE_STATUS = ("open", "in_progress", "resolved", "closed")
ISSUE_PRIORITY = ("low", "normal", "high", "urgent")


class JsonFormatter(logging.Formatter):
    def format(self, r: logging.LogRecord) -> str:
        d = {"ts": datetime.fromtimestamp(r.created).isoformat(timespec="milliseconds"), "level": r.levelname, "logger": r.name, "msg": r.getMessage()}
        if r.exc_info: d["exc"] = self.formatException(r.exc_info)
        return json.dumps(d, ensure_ascii=False)


def setup_files():
    """Attach JSON-lines handlers. Idempotent."""
    config.LOG_DIR.mkdir(parents=True, exist_ok=True)
    root = logging.getLogger()
    if not any(getattr(h, "_srv_json", False) for h in root.handlers):
        h = RotatingFileHandler(config.LOG_DIR / "server.jsonl", maxBytes=5_000_000, backupCount=3, encoding="utf8")
        h.setFormatter(JsonFormatter()); h._srv_json = True; root.addHandler(h)
    # uvicorn loggers have propagate=False and their own handlers: attach ours so nothing it prints escapes the files
    files = [h for h in root.handlers if isinstance(h, RotatingFileHandler)]
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        lg = logging.getLogger(name)
        for h in files:
            if h not in lg.handlers: lg.addHandler(h)
    logging.captureWarnings(True)  # warnings.warn -> logger "py.warnings"
    _hook_exceptions(); _tee_std()
    if not _access.handlers:
        h = RotatingFileHandler(config.LOG_DIR / "access.jsonl", maxBytes=5_000_000, backupCount=3, encoding="utf8")
        h.setFormatter(logging.Formatter("%(message)s")); _access.addHandler(h); _access.setLevel(logging.INFO)


class _Tee:
    """Pass-through for sys.stdout/stderr that also logs each completed line (print(), tracebacks from libraries...)."""
    def __init__(self, orig, name, level):
        self._o, self._lg, self._lvl, self._buf, self._busy = orig, logging.getLogger(name), level, "", False
    def write(self, t):
        n = self._o.write(t)
        if self._busy: return n
        self._busy = True
        try:
            self._buf += t
            while "\n" in self._buf:
                ln, self._buf = self._buf.split("\n", 1)
                if ln.strip(): self._lg.log(self._lvl, ln.rstrip())
        finally: self._busy = False
        return n
    def __getattr__(self, a): return getattr(self._o, a)


def _tee_std():
    if not isinstance(sys.stdout, _Tee) and sys.stdout: sys.stdout = _Tee(sys.stdout, "stdout", logging.INFO)
    if not isinstance(sys.stderr, _Tee) and sys.stderr: sys.stderr = _Tee(sys.stderr, "stderr", logging.WARNING)


def _hook_exceptions():
    """Uncaught exceptions in the main thread and in background threads (scheduler jobs, collection tasks)."""
    if getattr(sys.excepthook, "_adm", False): return
    def eh(t, v, tb):
        if not issubclass(t, KeyboardInterrupt): logging.getLogger("uncaught").critical("uncaught exception", exc_info=(t, v, tb))
        sys.__excepthook__(t, v, tb)
    eh._adm = True; sys.excepthook = eh
    def th(a):
        logging.getLogger("uncaught").critical("uncaught exception in thread %s", getattr(a.thread, "name", "?"), exc_info=(a.exc_type, a.exc_value, a.exc_traceback))
    threading.excepthook = th


def purge_old(db: Session):
    db.query(m.ActivityLog).filter(m.ActivityLog.ts < datetime.now() - timedelta(days=config.LOG_RETENTION_DAYS)).delete()
    db.commit()


def _row_dict(r: m.ActivityLog) -> dict:
    return {c.name: (getattr(r, c.name).isoformat(timespec="seconds") if c.name == "ts" else getattr(r, c.name)) for c in m.ActivityLog.__table__.columns}


def record(kind: str, **kw):
    """Write one activity row + JSONL line. Never raises: logging must not break a request."""
    try:
        with SessionLocal() as db:
            row = m.ActivityLog(kind=kind, **kw); db.add(row); db.commit()
            _access.info(json.dumps(_row_dict(row), ensure_ascii=False))
    except Exception:  # noqa
        log.exception("activity log failed")


def _action_for(method: str, path: str) -> str:
    p = path.removeprefix("/api/").strip("/")
    if p.startswith("export/"): return "export." + p.split("/")[1]
    return f"{method.lower()}.{p.replace('/', '.')}" if p else method.lower()


async def audit_middleware(request: Request, call_next):
    """Outermost middleware (registered after auth): logs EVERY request incl. rejected (401), unknown paths and health checks."""
    p = request.url.path
    t0 = time.perf_counter(); status = 500
    live = p != "/api/admin/live" and p.startswith("/api")                # khung hoạt động tự poll: không tự ghi chính nó
    act = _action_for(request.method, p); span = bus.begin("request", bus.label(act, request.method, p), action=act, path=p, method=request.method) if live and request.method not in ("GET", "OPTIONS") else None
    try:
        resp = await call_next(request); status = resp.status_code; return resp
    finally:
        if live:
            st_ = getattr(request.state, "user", None) or getattr(request.state, "login_user", None); ok = status < 400
            kw = dict(user=st_, http=status, action=act, path=p, method=request.method, minor=request.method == "GET" and (not p.startswith("/api/admin/") or "/orchestrator/runs" in p))
            if span is not None: bus.end(span, "ok" if ok else "error", **kw)
            elif request.method != "OPTIONS": bus.publish("request", bus.label(act, request.method, p), "ok" if ok else "error", ms=int((time.perf_counter() - t0) * 1000), **kw)
        if True:  # every request is recorded (health checks, admin views, CORS preflight, 404s included)
            st = request.state
            ip = request.client.host if request.client else None
            record("auth" if p.startswith("/api/auth/") else "api" if p.startswith("/api") else "http", user=getattr(st, "user", None) or getattr(st, "login_user", None),
                   sid=getattr(st, "sid", None), ip=ip, method=request.method, path=p[:300], query=(request.url.query or None) and request.url.query[:1000],
                   status=status, duration_ms=int((time.perf_counter() - t0) * 1000), action=_action_for(request.method, p), detail=getattr(st, "detail", None))


# ---------- UI events reported by the frontend ----------
class UiEvent(BaseModel):
    action: str = Field(max_length=80, pattern=r"^[\w.\-:]+$")
    detail: str | None = Field(None, max_length=1000)
    page: str | None = Field(None, max_length=60)


@router.post("/api/events", status_code=202)
def ui_event(e: UiEvent, request: Request):
    bus.publish("ui", bus.label(e.action), "info", user=request.state.user, action=e.action, page=e.page, detail=e.detail, minor=e.action.startswith("view."))
    record("ui", user=request.state.user, sid=request.state.sid, ip=request.client.host if request.client else None,
           method="UI", path=e.page, action=e.action, detail=e.detail)
    return {"ok": True}


# ---------- activity ----------
def _activity_query(kind, user, q, status_min, status_max, date_from, date_to, action, sid=None, ts_from=None, ts_to=None):
    s = select(m.ActivityLog)
    if sid: s = s.where(m.ActivityLog.sid == sid)
    if ts_from: s = s.where(m.ActivityLog.ts >= ts_from)
    if ts_to: s = s.where(m.ActivityLog.ts <= ts_to)
    if kind: s = s.where(m.ActivityLog.kind == kind)
    if user: s = s.where(m.ActivityLog.user == user)
    if action: s = s.where(m.ActivityLog.action.like(f"{action}%"))
    if status_min is not None: s = s.where(m.ActivityLog.status >= status_min)
    if status_max is not None: s = s.where(m.ActivityLog.status <= status_max)
    if date_from: s = s.where(m.ActivityLog.ts >= datetime.combine(date_from, datetime.min.time()))
    if date_to: s = s.where(m.ActivityLog.ts < datetime.combine(date_to, datetime.min.time()) + timedelta(days=1))
    if q:
        like = f"%{q}%"; s = s.where(or_(m.ActivityLog.path.like(like), m.ActivityLog.detail.like(like), m.ActivityLog.query.like(like), m.ActivityLog.action.like(like), m.ActivityLog.ip.like(like)))
    return s


def _f(kind: str | None = None, user: str | None = None, q: str | None = None, status_min: int | None = None, status_max: int | None = None,
       date_from: date | None = None, date_to: date | None = None, action: str | None = None,
       sid: str | None = None, ts_from: datetime | None = None, ts_to: datetime | None = None):
    return (kind, user, q, status_min, status_max, date_from, date_to, action, sid, ts_from, ts_to)


@router.get("/api/admin/activity")
def activity(f=Depends(_f), db: Session = Depends(get_db), page: int = Query(1, ge=1), page_size: int = Query(50, ge=1, le=200)):
    s = _activity_query(*f)
    total = db.scalar(select(func.count()).select_from(s.subquery()))
    rows = db.scalars(s.order_by(m.ActivityLog.id.desc()).limit(page_size).offset((page - 1) * page_size)).all()
    return dict(total=total, page=page, page_size=page_size, items=[_row_dict(r) for r in rows])


@router.get("/api/admin/activity/stats")
def activity_stats(db: Session = Depends(get_db), days: int = Query(7, ge=1, le=90)):
    since = datetime.now() - timedelta(days=days); A = m.ActivityLog
    base = lambda *c: select(*c).where(A.ts >= since)  # noqa: E731
    return dict(
        days=days, total=db.scalar(base(func.count())) or 0,
        errors=db.scalar(base(func.count()).where(A.status >= 500)) or 0, client_errors=db.scalar(base(func.count()).where(A.status >= 400, A.status < 500)) or 0,
        avg_ms=db.scalar(base(func.avg(A.duration_ms)).where(A.kind == "api")),
        logins=db.scalar(base(func.count()).where(A.action == "post.auth.login", A.status == 200)) or 0,
        failed_logins=db.scalar(base(func.count()).where(A.action == "post.auth.login", A.status >= 400)) or 0,
        by_day=[dict(day=d, n=n) for d, n in db.execute(base(func.date(A.ts), func.count()).group_by(func.date(A.ts)).order_by(func.date(A.ts))).all()],
        top_actions=[dict(action=a, n=n) for a, n in db.execute(base(A.action, func.count().label("n")).group_by(A.action).order_by(func.count().desc()).limit(10)).all()],
        slowest=[dict(path=p, avg_ms=int(v or 0), n=n) for p, v, n in db.execute(base(A.path, func.avg(A.duration_ms), func.count()).where(A.kind == "api").group_by(A.path).order_by(func.avg(A.duration_ms).desc()).limit(5)).all()])


@router.get("/api/admin/activity/export")
def activity_export(f=Depends(_f), db: Session = Depends(get_db), fmt: str = Query("jsonl", pattern="^(jsonl|csv)$"), limit: int = Query(50000, le=200000)):
    rows = [_row_dict(r) for r in db.scalars(_activity_query(*f).order_by(m.ActivityLog.id.desc()).limit(limit)).all()]
    if fmt == "jsonl":
        body, mt = "\n".join(json.dumps(r, ensure_ascii=False) for r in rows), "application/x-ndjson"
    else:
        buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=[c.name for c in m.ActivityLog.__table__.columns]); w.writeheader(); w.writerows(rows)
        body, mt = "\ufeff" + buf.getvalue(), "text/csv"
    return Response(body, media_type=mt, headers={"Content-Disposition": f'attachment; filename="activity-{datetime.now():%Y%m%d-%H%M%S}.{fmt}"'})


# ---------- server log ----------
LOG_FILES = {"app": "app.log", "server": "server.jsonl", "access": "access.jsonl"}


def _tail(path, n: int, level: str | None, q: str | None) -> list[str]:
    if not path.exists(): return []
    out: list[str] = []
    lvl = re.compile(rf"\b{level}\b") if level else None
    with open(path, "rb") as fh:  # read only the last ~4 MB: enough for any reasonable n
        fh.seek(0, 2); size = fh.tell(); fh.seek(max(0, size - 4_000_000))
        lines = fh.read().decode("utf8", "replace").splitlines()
    for ln in reversed(lines):
        if lvl and not lvl.search(ln): continue
        if q and q.lower() not in ln.lower(): continue
        out.append(ln)
        if len(out) >= n: break
    return out[::-1]


@router.get("/api/admin/server-log")
def server_log(file: str = Query("app", pattern="^(app|server|access)$"), lines: int = Query(200, ge=1, le=2000),
               level: str | None = Query(None, pattern="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$"), q: str | None = None):
    p = config.LOG_DIR / LOG_FILES[file]
    return dict(file=LOG_FILES[file], size=p.stat().st_size if p.exists() else 0, lines=_tail(p, lines, level, q))


@router.get("/api/admin/server-log/download")
def server_log_download(file: str = Query("app", pattern="^(app|server|access)$")):
    p = config.LOG_DIR / LOG_FILES[file]
    if not p.exists(): raise HTTPException(404, "Chưa có file log này.")
    return FileResponse(p, filename=p.name, media_type="text/plain")


# ---------- issues / help requests ----------
class IssueIn(BaseModel):
    kind: str = Field("issue", pattern="^(issue|help)$")
    title: str = Field(min_length=3, max_length=200)
    description: str | None = Field(None, max_length=5000)
    page: str | None = Field(None, max_length=60)
    context: dict | None = None


class IssuePatch(BaseModel):
    status: str | None = None
    priority: str | None = None
    note: str | None = Field(None, max_length=5000)


def _issue(i: m.Issue, notes=False) -> dict:
    d = {c.name: (getattr(i, c.name).isoformat(timespec="seconds") if isinstance(getattr(i, c.name), datetime) else getattr(i, c.name)) for c in m.Issue.__table__.columns}
    d["context"] = json.loads(i.context) if i.context else None
    d["notes_count"] = len(i.notes)
    if notes: d["notes"] = [dict(id=n.id, created_at=n.created_at.isoformat(timespec="seconds"), author=n.author, body=n.body) for n in i.notes]
    return d


@router.post("/api/issues", status_code=201)
def create_issue(b: IssueIn, request: Request, db: Session = Depends(get_db)):
    ctx = dict(b.context or {}); ctx["sid"] = request.state.sid; ctx["user_agent"] = request.headers.get("user-agent", "")[:200]
    i = m.Issue(reporter=request.state.user, kind=b.kind, title=b.title.strip(), description=(b.description or "").strip() or None, page=b.page, context=json.dumps(ctx, ensure_ascii=False)[:4000])
    db.add(i); db.commit()
    request.state.detail = f"issue #{i.id} [{i.kind}] {i.title[:120]}"
    log.warning("ISSUE #%s (%s) reported by %s: %s", i.id, i.kind, i.reporter, i.title)
    from . import issuehook; issuehook.dispatch(i.id)
    from . import ticketapi; ticketapi.on_issue_created(i.id, i.kind)   # orchestrator tự nhận ticket (nếu TICKET_AUTOPILOT=true)
    return _issue(i)


@router.get("/api/admin/issues")
def list_issues(db: Session = Depends(get_db), status: str | None = None, kind: str | None = None, priority: str | None = None, q: str | None = None,
                page: int = Query(1, ge=1), page_size: int = Query(50, ge=1, le=200)):
    s = select(m.Issue)
    if status == "active": s = s.where(m.Issue.status.in_(("open", "in_progress")))
    elif status: s = s.where(m.Issue.status == status)
    if kind: s = s.where(m.Issue.kind == kind)
    if priority: s = s.where(m.Issue.priority == priority)
    if q: s = s.where(or_(m.Issue.title.like(f"%{q}%"), m.Issue.description.like(f"%{q}%")))
    total = db.scalar(select(func.count()).select_from(s.subquery()))
    order = {"urgent": 0, "high": 1, "normal": 2, "low": 3}
    rows = db.scalars(s.order_by(m.Issue.id.desc())).all()
    rows.sort(key=lambda i: (i.status in ("resolved", "closed"), order.get(i.priority, 2)))  # active & urgent first (stable: newest first within)
    counts = dict(db.execute(select(m.Issue.status, func.count()).group_by(m.Issue.status)).all())
    return dict(total=total, counts=counts, items=[_issue(i) for i in rows[(page - 1) * page_size: page * page_size]])


@router.get("/api/admin/issues/{iid}")
def get_issue(iid: int, db: Session = Depends(get_db)):
    i = db.get(m.Issue, iid)
    if not i: raise HTTPException(404, "Không tìm thấy issue.")
    return _issue(i, notes=True)


@router.patch("/api/admin/issues/{iid}")
def patch_issue(iid: int, b: IssuePatch, request: Request, db: Session = Depends(get_db)):
    i = db.get(m.Issue, iid)
    if not i: raise HTTPException(404, "Không tìm thấy issue.")
    ch = []
    if b.status is not None:
        if getattr(request.state, "scope", "") == "agent": raise HTTPException(403, "Agent không được đổi trạng thái issue.")
        if b.status not in ISSUE_STATUS: raise HTTPException(422, "status không hợp lệ")
        if b.status != i.status:
            ch.append(f"status {i.status}→{b.status}"); i.status = b.status
            i.resolved_at = datetime.now() if b.status in ("resolved", "closed") else None
    if b.priority is not None:
        if b.priority not in ISSUE_PRIORITY: raise HTTPException(422, "priority không hợp lệ")
        if b.priority != i.priority: ch.append(f"priority {i.priority}→{b.priority}"); i.priority = b.priority
    if b.note and b.note.strip():
        i.notes.append(m.IssueNote(author=request.state.user, body=b.note.strip())); ch.append("note")
    if ch: i.updated_at = datetime.now()
    db.commit(); request.state.detail = f"issue #{iid}: " + ", ".join(ch)
    return _issue(i, notes=True)


@router.delete("/api/admin/issues/{iid}")
def delete_issue(iid: int, request: Request, db: Session = Depends(get_db)):
    i = db.get(m.Issue, iid)
    if not i: raise HTTPException(404, "Không tìm thấy issue.")
    request.state.detail = f"deleted issue #{iid} {i.title[:80]}"; db.delete(i); db.commit()
    return {"ok": True}


# ---------- khung hoạt động trực tiếp (admin) ----------
@router.get("/api/admin/live")
def live_activity(since: int = Query(0, ge=0), limit: int = Query(300, ge=1, le=1000)):
    """Sự kiện mới hơn `since` + danh sách việc đang chạy. Chỉ admin (prefix /api/admin/)."""
    return bus.snapshot(since, limit)
