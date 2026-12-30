"""MCP server (stdio) cho phép hỏi đáp dữ liệu chuyến bay đến Cam Ranh bằng ngôn ngữ tự nhiên.

Chạy:  python -m app.mcp_server
Chỉ ĐỌC dữ liệu. Không đi qua đăng nhập của web API (chạy local, cùng máy với CSDL).
"""
import json
import re
import sqlite3
from datetime import date
from pathlib import Path

import sqlglot
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from mcp.server.fastmcp import FastMCP

from . import config, stats as S
from .db import SessionLocal

MAX_ROWS = 1000
SQL_TIMEOUT_S = 10
# Bảng được phép truy vấn bằng SQL tự do (không lộ bảng log nội bộ).
ALLOWED_TABLES = {"flights", "airports", "cities", "countries", "airlines", "flight_snapshots"}

mcp = FastMCP("cam-ranh-flights")


# ---------- SQL read-only ----------
class SqlRejected(ValueError):
    pass


def validate_sql(sql: str) -> str:
    """Chỉ nhận đúng 1 câu SELECT/WITH trên các bảng cho phép. Trả về SQL đã chuẩn hoá."""
    sql = sql.strip().rstrip(";").strip()
    if not sql:
        raise SqlRejected("SQL rỗng")
    try:
        trees = sqlglot.parse(sql, read="sqlite")
    except sqlglot.errors.ParseError as e:
        raise SqlRejected(f"Không parse được SQL: {e}")
    if len(trees) != 1 or trees[0] is None:
        raise SqlRejected("Chỉ cho phép đúng một câu lệnh")
    tree = trees[0]
    if not isinstance(tree, (sqlglot.exp.Select, sqlglot.exp.Union, sqlglot.exp.With)):
        raise SqlRejected("Chỉ cho phép SELECT")
    banned = (sqlglot.exp.Insert, sqlglot.exp.Update, sqlglot.exp.Delete, sqlglot.exp.Drop, sqlglot.exp.Create,
              sqlglot.exp.Alter, sqlglot.exp.Command, sqlglot.exp.Pragma, sqlglot.exp.Attach, sqlglot.exp.Into)
    if any(tree.find(b) for b in banned):
        raise SqlRejected("Câu lệnh chứa thao tác không được phép")
    ctes = {c.alias_or_name.lower() for c in tree.find_all(sqlglot.exp.CTE)}
    for t in tree.find_all(sqlglot.exp.Table):
        name = t.name.lower()
        if name not in ctes and name not in ALLOWED_TABLES:
            raise SqlRejected(f"Bảng '{t.name}' không được phép. Cho phép: {sorted(ALLOWED_TABLES)}")
    return sql


def _readonly_engine():
    url = make_url(config.DATABASE_URL)
    if url.get_backend_name() == "sqlite":
        path = Path(url.database).resolve().as_posix()

        def creator():
            c = sqlite3.connect(f"file:{path}?mode=ro", uri=True, check_same_thread=False)
            return c
        return create_engine("sqlite://", creator=creator)
    # PostgreSQL & khác: ép transaction chỉ đọc
    return create_engine(url, connect_args={"options": "-c default_transaction_read_only=on"}
                         if url.get_backend_name().startswith("postgres") else {})


_ro_engine = None


def run_readonly(sql: str, max_rows: int = MAX_ROWS) -> dict:
    global _ro_engine
    sql = validate_sql(sql)
    _ro_engine = _ro_engine or _readonly_engine()
    with _ro_engine.connect() as conn:
        raw = conn.connection.driver_connection
        if isinstance(raw, sqlite3.Connection):
            import time
            t0 = time.monotonic()
            raw.set_progress_handler(lambda: 1 if time.monotonic() - t0 > SQL_TIMEOUT_S else 0, 10000)
        res = conn.execute(text(sql))
        cols = list(res.keys())
        rows = res.fetchmany(max_rows + 1)
    truncated = len(rows) > max_rows
    rows = rows[:max_rows]
    return dict(columns=cols, rows=[[_j(v) for v in r] for r in rows], row_count=len(rows), truncated=truncated)


def _j(v):
    return v.isoformat() if hasattr(v, "isoformat") else v


# ---------- helpers ----------
def _d(v: str | None):
    return date.fromisoformat(v) if v else None


def _filters(date_from=None, date_to=None, country=None, city=None, airport=None, airline=None,
             flight_number=None, granularity="day", include_irregular=False) -> S.Filters:
    f = S.Filters(_d(date_from), _d(date_to), country, city, airport, airline, flight_number, granularity,
                  exclude_irregular=not include_irregular)
    if f.date_from and f.date_to and f.date_from > f.date_to:
        raise ValueError("date_from phải <= date_to")
    return f


def _data_note(db: Session) -> str | None:
    from sqlalchemy import select, func
    from . import models as m
    n = db.scalar(select(func.count()).select_from(m.Flight).where(m.Flight.source == "sample")) or 0
    return ("CẢNH BÁO: CSDL chứa dữ liệu MẪU (source='sample'), không phải dữ liệu thật. Hãy nói rõ điều này khi trả lời."
            if n else None)


def _out(db: Session, **payload) -> str:
    payload["data_warning"] = _data_note(db)
    return json.dumps(payload, ensure_ascii=False, default=_j)


def _chart(kind: str, title: str, x: str, y: str, data: list[dict]) -> dict:
    """Spec biểu đồ đơn giản để client/frontend (Recharts, Claude...) vẽ."""
    return dict(type=kind, title=title, x=x, y=y, data=data)


# ---------- tools ----------
@mcp.tool()
def describe_schema() -> str:
    """Mô tả bảng/cột của CSDL để viết SQL cho query_sql. Gọi trước khi viết SQL."""
    insp = inspect(_readonly_engine())
    out = {t: [f"{c['name']} {c['type']}" for c in insp.get_columns(t)] for t in sorted(ALLOWED_TABLES) if insp.has_table(t)}
    notes = ["flights.arrival_date là ngày đến (Date). flights.origin_airport_id → airports.id → cities.id → countries.id.",
             "flights.status có thể chứa 'cancel'/'delay'; báo cáo mặc định loại các chuyến này (query_sql thì không tự loại).",
             "flights.source: 'sample' = dữ liệu mẫu, 'web'/'import' = dữ liệu thật. Quốc gia có thể NULL (chưa xác định).",
             "Chỉ SELECT, tối đa 1000 dòng, SQL kiểu SQLite."]
    return json.dumps(dict(tables=out, notes=notes), ensure_ascii=False)


@mcp.tool()
def list_filter_options() -> str:
    """Danh sách quốc gia, thành phố, sân bay, hãng bay, trạng thái và khoảng ngày có dữ liệu. Dùng để chọn đúng tên tham số."""
    with SessionLocal() as db:
        return _out(db, **S.options(db))


@mcp.tool()
def get_summary(date_from: str | None = None, date_to: str | None = None, country: str | None = None,
                city: str | None = None, airport: str | None = None, airline: str | None = None,
                flight_number: str | None = None, include_irregular: bool = False) -> str:
    """Tổng quan: tổng số chuyến đến, số chuyến hủy/hoãn, số quốc gia/hãng, TB/ngày.
    Ngày dạng YYYY-MM-DD. Tên quốc gia/hãng phải khớp list_filter_options.
    include_irregular=True thì tính cả chuyến hủy/hoãn."""
    f = _filters(date_from, date_to, country, city, airport, airline, flight_number, include_irregular=include_irregular)
    with SessionLocal() as db:
        return _out(db, summary=S.summary(db, f))


@mcp.tool()
def get_timeseries(granularity: str = "month", date_from: str | None = None, date_to: str | None = None,
                   country: str | None = None, city: str | None = None, airport: str | None = None,
                   airline: str | None = None, include_irregular: bool = False) -> str:
    """Số chuyến theo thời gian (granularity: day|week|month|quarter|year), kèm % tăng trưởng và spec biểu đồ đường."""
    if granularity not in ("day", "week", "month", "quarter", "year"):
        raise ValueError("granularity phải là day|week|month|quarter|year")
    f = _filters(date_from, date_to, country, city, airport, airline, granularity=granularity, include_irregular=include_irregular)
    with SessionLocal() as db:
        rows = S.growth(S.timeseries(db, f))
        return _out(db, rows=rows, chart=_chart("line", "Số chuyến theo thời gian", "period", "flights", rows))


@mcp.tool()
def get_breakdown(by: str, limit: int = 20, date_from: str | None = None, date_to: str | None = None,
                  country: str | None = None, city: str | None = None, airport: str | None = None,
                  airline: str | None = None, include_irregular: bool = False) -> str:
    """Xếp hạng số chuyến theo `by` = country | city | airline | status, kèm tỷ trọng và spec biểu đồ cột."""
    fn = dict(country=S.by_country, city=S.by_city, airline=S.by_airline).get(by)
    f = _filters(date_from, date_to, country, city, airport, airline, include_irregular=include_irregular)
    limit = max(1, min(limit, 200))
    with SessionLocal() as db:
        if by == "status":
            rows = S.by_status(db, f)[:limit]
        elif fn:
            rows = fn(db, f, limit)
        else:
            raise ValueError("by phải là country|city|airline|status")
        return _out(db, rows=rows, chart=_chart("bar", f"Số chuyến theo {by}", "name", "flights", rows))


@mcp.tool()
def compare_periods(a_from: str, a_to: str, b_from: str | None = None, b_to: str | None = None,
                    country: str | None = None, airline: str | None = None) -> str:
    """So sánh kỳ A với kỳ B (mặc định B = cùng kỳ năm trước), kèm tăng trưởng theo quốc gia."""
    f = _filters(country=country, airline=airline)
    with SessionLocal() as db:
        return _out(db, comparison=S.compare_periods(db, f, _d(a_from), _d(a_to), _d(b_from), _d(b_to)))


@mcp.tool()
def query_sql(sql: str, chart_type: str | None = None, x: str | None = None, y: str | None = None, title: str | None = None) -> str:
    """Chạy một câu SELECT tuỳ ý (SQLite, chỉ đọc, tối đa 1000 dòng, timeout 10s). Dùng khi các tool khác không đáp ứng được;
    gọi describe_schema trước. Nếu muốn biểu đồ, truyền chart_type (bar|line|pie) cùng x, y là tên cột."""
    try:
        res = run_readonly(sql)
    except SqlRejected as e:
        return json.dumps(dict(error=str(e)), ensure_ascii=False)
    except Exception as e:  # lỗi SQL từ DB: trả lại để LLM tự sửa
        return json.dumps(dict(error=f"Lỗi khi chạy SQL: {str(e).splitlines()[0]}"), ensure_ascii=False)
    if chart_type:
        if chart_type not in ("bar", "line", "pie") or x not in res["columns"] or y not in res["columns"]:
            res["chart_error"] = "chart_type phải là bar|line|pie và x, y phải là tên cột trong kết quả"
        else:
            data = [dict(zip(res["columns"], r)) for r in res["rows"]]
            res["chart"] = _chart(chart_type, title or "Kết quả truy vấn", x, y, data)
    with SessionLocal() as db:
        res["data_warning"] = _data_note(db)
    return json.dumps(res, ensure_ascii=False, default=_j)


if __name__ == "__main__":
    mcp.run()
