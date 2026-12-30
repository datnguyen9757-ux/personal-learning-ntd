import asyncio, logging, io, math, threading, time
from pydantic import BaseModel
from datetime import date, datetime, timedelta
from logging.handlers import RotatingFileHandler
from fastapi import Request, FastAPI, Depends, Query, HTTPException, BackgroundTasks, Response, Body
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, func, desc
from sqlalchemy.orm import Session
from . import config, models as m, stats as S, exports as X
from .db import get_db, init_db, SessionLocal
from .collector import ingest
from .backup import run_backup
from . import auth, adminlog, activity

config.LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s",
                    handlers=[logging.StreamHandler(), RotatingFileHandler(config.LOG_DIR / "app.log", maxBytes=2_000_000, backupCount=3, encoding="utf8")])
log = logging.getLogger("app")
app = FastAPI(title="Cam Ranh Flight Analytics")
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"], expose_headers=["Content-Disposition"])
app.middleware("http")(auth.auth_middleware)
app.include_router(auth.router)
app.include_router(adminlog.router)
from . import opsapi; app.include_router(opsapi.router)
from . import agentapi, ticketapi; app.include_router(agentapi.router); app.include_router(ticketapi.router)
app.middleware("http")(adminlog.audit_middleware)  # registered after auth => outermost, sees 401s too
adminlog.setup_files(); activity.install_log_forwarder()


@app.on_event("startup")
def startup():
    init_db()
    with SessionLocal() as db: adminlog.purge_old(db)
    from . import models as _m
    with SessionLocal() as db:   # lịch sử cũ còn 'running' (từ thời có đồng bộ) -> đóng lại
        for r in db.query(_m.CollectionLog).filter(_m.CollectionLog.status == 'running').all(): r.status = 'stopped'
        db.commit()
    if config.SCHEDULER_ENABLED:
        from apscheduler.schedulers.background import BackgroundScheduler
        from apscheduler.triggers.cron import CronTrigger
        sch = BackgroundScheduler()
        def backup_job():
            with activity.span("job", "Sao lưu dữ liệu theo lịch", detail="run_backup"): run_backup()
        sch.add_job(backup_job, CronTrigger.from_crontab(config.BACKUP_CRON), id="backup")
        sch.start(); app.state.sch = sch


@app.exception_handler(Exception)
async def err(_, e):
    from fastapi.responses import JSONResponse
    log.exception("unhandled"); return JSONResponse({"detail": str(e)}, 500)


def filters(date_from: date | None = None, date_to: date | None = None, country: str | None = None, city: str | None = None,
            airport: str | None = None, airline: str | None = None, flight_number: str | None = None, status: str | None = None, exclude_irregular: bool = True,
            granularity: str = Query("day", pattern="^(day|week|month|quarter|year)$")) -> S.Filters:
    if date_from and date_to and date_from > date_to:
        raise HTTPException(422, "date_from phải <= date_to")
    return S.Filters(date_from, date_to, country, city, airport, airline, flight_number, granularity, status=status, exclude_irregular=exclude_irregular)


F = Depends(filters)


@app.get("/api/health")
def health(): return {"ok": True}


class ChatIn(BaseModel):
    question: str
    history: list[dict] = []


@app.post("/api/chat")  # đã nằm sau auth middleware (cần đăng nhập)
async def chat_api(b: ChatIn, request: Request):
    from . import chat
    try:
        res = await chat.ask(b.question, b.history)
    except ValueError as e:
        raise HTTPException(422, str(e))
    except asyncio.TimeoutError:
        raise HTTPException(504, f"Quá thời gian chờ ({chat.CHAT_TIMEOUT_S:g}s). Hãy hỏi cụ thể hơn.")
    except Exception as e:  # noqa
        log.exception("chat failed")
        raise HTTPException(502, f"Không gọi được Claude: {str(e)[:300]}. Kiểm tra Claude Code đã đăng nhập chưa (chạy `claude` trong terminal).")
    log.info("chat user=%s tools=%s", getattr(request.state, "user", "?"), res["tools_used"])
    return res


@app.get("/api/flights")
def flights(f: S.Filters = F, db: Session = Depends(get_db), page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=200),
            sort: str = "scheduled_at", order: str = Query("asc", pattern="^(asc|desc)$")):
    cols = {"scheduled_at": m.Flight.scheduled_at, "flight_number": m.Flight.flight_number, "airline": m.Airline.name,
            "country": m.Country.name, "city": m.City.name, "status": m.Flight.status, "arrival_date": m.Flight.arrival_date}
    if sort not in cols: raise HTTPException(422, "sort không hợp lệ")
    q = S.flights_query(f)
    total = db.scalar(select(func.count()).select_from(q.order_by(None).subquery()))
    q = q.order_by(desc(cols[sort]) if order == "desc" else cols[sort], m.Flight.id).limit(page_size).offset((page - 1) * page_size)
    items = [dict(id=r.Flight.id, flight_number=r.Flight.flight_number, arrival_date=r.Flight.arrival_date, airline=r.airline,
                  airport=r.airport, city=r.city, country=r.country, scheduled_at=r.Flight.scheduled_at,
                  estimated_at=r.Flight.estimated_at, status=r.Flight.status, source=r.Flight.source) for r in db.execute(q).all()]
    return dict(total=total, page=page, page_size=page_size, items=items)


@app.get("/api/stats/summary")
def st_summary(f: S.Filters = F, db: Session = Depends(get_db)): return S.summary(db, f)

@app.get("/api/stats/timeseries")
def st_ts(f: S.Filters = F, db: Session = Depends(get_db)): return S.growth(S.timeseries(db, f))

@app.get("/api/stats/by-day")
def st_day(f: S.Filters = F, db: Session = Depends(get_db)): return S.timeseries(db, f, "day")

@app.get("/api/stats/by-month")
def st_month(f: S.Filters = F, db: Session = Depends(get_db)): return S.growth(S.timeseries(db, f, "month"))

@app.get("/api/stats/by-year")
def st_year(f: S.Filters = F, db: Session = Depends(get_db)): return S.growth(S.timeseries(db, f, "year"))

@app.get("/api/stats/by-country")
def st_country(f: S.Filters = F, db: Session = Depends(get_db)): return S.by_country(db, f)

@app.get("/api/stats/by-city")
def st_city(f: S.Filters = F, db: Session = Depends(get_db)): return S.by_city(db, f)

@app.get("/api/stats/by-airline")
def st_airline(f: S.Filters = F, db: Session = Depends(get_db)): return S.by_airline(db, f)

@app.get("/api/stats/by-status")
def st_status(f: S.Filters = F, db: Session = Depends(get_db)): return S.by_status(db, f)

@app.get("/api/stats/top-countries")
def st_topc(f: S.Filters = F, db: Session = Depends(get_db), limit: int = 10): return S.by_country(db, f, limit)

@app.get("/api/stats/top-airlines")
def st_topa(f: S.Filters = F, db: Session = Depends(get_db), limit: int = 10): return S.by_airline(db, f, limit)


@app.get("/api/stats/compare-periods")
def st_cmp(a_from: date, a_to: date, b_from: date | None = None, b_to: date | None = None, f: S.Filters = F, db: Session = Depends(get_db)):
    return S.compare_periods(db, f, a_from, a_to, b_from, b_to)


def _range(db, f: S.Filters, default_days: int = 30):
    """Sales reports need a closed range: default = the last `default_days` days that have data."""
    hi = f.date_to or db.scalar(select(func.max(m.Flight.arrival_date)))
    if hi is None: raise HTTPException(404, "Chưa có dữ liệu")
    return (f.date_from or hi - timedelta(days=default_days - 1)), hi


@app.get("/api/stats/markets")
def st_markets(by: str = Query("country", pattern="^(country|city|airline)$"), prev_from: date | None = None, prev_to: date | None = None,
               f: S.Filters = F, db: Session = Depends(get_db)):
    lo, hi = _range(db, f)
    if (prev_from is None) != (prev_to is None) or (prev_from and prev_from > prev_to): raise HTTPException(422, "prev_from/prev_to phải đi cùng nhau và prev_from <= prev_to")
    return S.markets(db, f, by, lo, hi, (prev_from, prev_to) if prev_from else None)


@app.get("/api/stats/seasonality")
def st_season(f: S.Filters = F, db: Session = Depends(get_db)): return S.seasonality(db, f)


@app.get("/api/stats/weekday-hour")
def st_wh(f: S.Filters = F, db: Session = Depends(get_db)): return S.weekday_hour(db, f)


@app.get("/api/filters/options")
def f_opts(db: Session = Depends(get_db)): return S.options(db)


@app.get("/api/collections")
def collections(db: Session = Depends(get_db), limit: int = 50):
    rows = db.scalars(select(m.CollectionLog).order_by(m.CollectionLog.id.desc()).limit(limit)).all()
    return [{c.name: getattr(r, c.name) for c in m.CollectionLog.__table__.columns} for r in rows]


@app.post("/api/import")
def import_json(payload: list | dict = Body(...), db: Session = Depends(get_db)):
    """Import records in the source's JSON shape (FlightId, Airline, Route, City, ScheduledDatetime, EstimatedTime, StatusArr)."""
    items = payload if isinstance(payload, list) else next((v for v in payload.values() if isinstance(v, list)), [payload])
    items = [x for x in items if isinstance(x, dict)]
    if not items:
        raise HTTPException(400, "Không tìm thấy bản ghi chuyến bay nào trong JSON.")
    r = ingest(db, items, "import")
    db.add(m.CollectionLog(trigger="import", status="success", records_fetched=len(items), records_new=r.new,
                           records_updated=r.updated, finished_at=m.now()))
    db.commit()
    return dict(new=r.new, updated=r.updated, unchanged=r.unchanged, skipped=r.skipped)


@app.post("/api/admin/seed-sample")
def seed(db: Session = Depends(get_db), date_from: date = date(2025, 1, 1), date_to: date = date(2026, 12, 25)):
    from .sample import seed_sample
    r = seed_sample(db, date_from, date_to)
    return dict(new=r.new)


EXPORT_MIN_INTERVAL_S = 5
_last_export: dict[str, float] = {}
_last_hit: dict[str, float] = {}


def rate_limit(store: dict, key: str, interval: float, what: str):
    """Allow one call per `interval` seconds per key; else 429 with Retry-After."""
    now = time.monotonic(); wait = interval - (now - store.get(key, -1e9))
    if wait > 0:
        n = math.ceil(wait)
        raise HTTPException(429, f"{what} quá nhanh — thử lại sau {n} giây.", headers={"Retry-After": str(n)})
    store[key] = now


@app.get("/api/export/{fmt}")
def export(request: Request, fmt: str, f: S.Filters = F, db: Session = Depends(get_db), report: str = "all"):
    if fmt not in ("xlsx", "pdf"): raise HTTPException(404)
    if report not in X.REPORTS: raise HTTPException(422, "report không hợp lệ")
    who = getattr(request.state, "sid", None) or (request.client.host if request.client else "?")
    rate_limit(_last_export, who, EXPORT_MIN_INTERVAL_S, "Xuất")
    d = X.collect(db, f, report)
    data = X.build_xlsx(d) if fmt == "xlsx" else X.build_pdf(d)
    mt = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" if fmt == "xlsx" else "application/pdf"
    name = f"camranh-{report}-{f.date_from or 'start'}_{f.date_to or 'end'}-{datetime.now():%Y-%m-%d-%H%M%S}.{fmt}"
    return Response(data, media_type=mt, headers={"Content-Disposition": f'attachment; filename="{name}"'})
