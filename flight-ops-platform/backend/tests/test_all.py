import io, copy
from datetime import date, datetime, timedelta
import pytest
from openpyxl import load_workbook
from fastapi.testclient import TestClient
from sqlalchemy import select, func
from app import models as m, stats as S, exports as X
from app.collector import ingest
from app.main import app


def test_upsert_dedup_and_snapshots(db, items):
    r1 = ingest(db, items, "web")
    assert (r1.new, r1.skipped) == (4, 1)  # blank flight id skipped
    r2 = ingest(db, items, "web")
    assert (r2.new, r2.updated, r2.unchanged) == (0, 0, 4)
    assert db.scalar(select(func.count()).select_from(m.Flight)) == 4
    assert db.scalar(select(func.count()).select_from(m.FlightSnapshot)) == 4  # no new snapshot when unchanged
    it = copy.deepcopy(items); it[0]["StatusArr"] = "Landed"
    r3 = ingest(db, it, "web")
    assert r3.updated == 1
    assert db.scalar(select(func.count()).select_from(m.FlightSnapshot)) == 5
    assert db.scalar(select(func.count()).select_from(m.Flight)) == 4


def test_normalization_and_unknown_country(db, items):
    ingest(db, items, "web")
    f = db.scalar(select(m.Flight).where(m.Flight.flight_number == "VN1234"))
    assert f.airline.name == "Vietnam Airlines"
    o = {x["name"]: x["flights"] for x in S.by_country(db, S.Filters())}
    assert o == {"South Korea": 1, "Việt Nam": 1, S.UNKNOWN: 1}  # Atlantis unknown, never guessed; delayed VJ500 not counted


def test_stats_hand_computed(db, items):
    ingest(db, items, "web")
    s = S.summary(db, S.Filters())
    assert (s["total_flights"], s["international_flights"], s["unknown_country_flights"], s["countries"], s["airlines"]) == (3, 1, 1, 2, 3)  # 4 flights minus the Delayed VJ500
    assert s["delayed_flights"] == 1 and s["span_days"] == 2 and s["avg_per_day"] == 1.5
    assert S.timeseries(db, S.Filters(), "day") == [dict(period="2026-01-10", flights=2), dict(period="2026-01-11", flights=1)]
    assert S.timeseries(db, S.Filters(), "month") == [dict(period="2026-01", flights=3)]
    s2 = S.summary(db, S.Filters(country="South Korea", airline="Korean Air"))
    assert s2["total_flights"] == 1
    assert S.summary(db, S.Filters(date_from=date(2026, 1, 11)))["total_flights"] == 1
    assert S.summary(db, S.Filters(flight_number="vj500"))["total_flights"] == 0          # delayed -> not in totals
    assert S.summary(db, S.Filters(flight_number="vj500", status="Delayed"))["total_flights"] == 1


def test_compare_periods(db, items):
    ingest(db, items, "web")
    c = S.compare_periods(db, S.Filters(), date(2027, 1, 10), date(2027, 1, 11), date(2026, 1, 10), date(2026, 1, 11))
    assert c["a"]["total"] == 0 and c["b"]["total"] == 3 and c["growth_pct"] == -100.0
    y = S.compare_periods(db, S.Filters(), date(2026, 1, 10), date(2026, 1, 11))  # default = previous year
    assert y["b"]["total"] == 0 and y["growth_pct"] is None


def _fake_days(monkeypatch, calls):
    monkeypatch.setattr(collector, "_fetch_for_sync", lambda client, d, retries=2: (calls.append(d), [])[1])
    monkeypatch.setattr(collector.config, "SYNC_DELAY_S", 0)
    monkeypatch.setattr(collector, "SessionLocal", __import__("app.db", fromlist=["x"]).SessionLocal)


def test_init_db_adds_missing_columns(tmp_path):
    from sqlalchemy import create_engine, text, inspect
    from app.db import init_db
    eng = create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    with eng.begin() as c:
        c.execute(text("CREATE TABLE collection_logs (id INTEGER PRIMARY KEY, started_at DATETIME, finished_at DATETIME, trigger VARCHAR(20), status VARCHAR(20), dates VARCHAR(200), records_fetched INTEGER, records_new INTEGER, records_updated INTEGER, error TEXT)"))
        c.execute(text("INSERT INTO collection_logs (id, status) VALUES (1, 'running')"))
    init_db(eng)
    assert {"resume_count", "done_through"} <= {c["name"] for c in inspect(eng).get_columns("collection_logs")}
    with eng.connect() as c: assert c.execute(text("SELECT resume_count FROM collection_logs")).scalar() == 0   # old rows get the default


def test_sales_views(db, items):
    ingest(db, items, "web")
    mk = S.markets(db, S.Filters(), "country", date(2026, 1, 10), date(2026, 1, 11))
    r = {x["name"]: x for x in mk["rows"]}
    assert mk["summary"]["total"] == 3 and r["South Korea"]["flights"] == 1 and r["South Korea"]["status"] == "new"  # nothing before / last year
    assert mk["summary"]["intl"] == 1 and mk["summary"]["yoy_available"] is False
    later = S.markets(db, S.Filters(), "country", date(2026, 1, 12), date(2026, 1, 13))  # previous equal period = the data above
    assert later["summary"]["total"] == 0 and {x["status"] for x in later["rows"]} == {"lost"} and later["summary"]["prev_pct"] == -100.0
    assert {x["name"] for x in S.markets(db, S.Filters(), "city", date(2026, 1, 10), date(2026, 1, 11))["rows"]}
    custom = S.markets(db, S.Filters(), "country", date(2026, 1, 12), date(2026, 1, 12), prev=(date(2026, 1, 10), date(2026, 1, 11)))  # explicit previous period
    assert (custom["prev_from"], custom["prev_to"]) == (date(2026, 1, 10), date(2026, 1, 11)) and custom["summary"]["prev"] == 3
    se = S.seasonality(db, S.Filters(), min_days=1)
    assert se["cells"] == [dict(year=2026, month=1, flights=3, days=2, per_day=1.5, partial=False)] and se["months"][0]["index"] == 100
    wh = S.weekday_hour(db, S.Filters())
    assert sum(x["flights"] for x in wh["weekday"]) == 3 and sum(x["flights"] for x in wh["hours"]) <= 3 and len(wh["heatmap"]) == 7


def test_sales_api(db, items):
    c = TestClient(app)
    c.post("/api/import", json=items)
    j = c.get("/api/stats/markets", params={"by": "airline"}).json()  # default range = last 30 days of data
    assert j["by"] == "airline" and j["summary"]["total"] == 3 and j["date_to"] == "2026-01-11"
    assert c.get("/api/stats/markets", params={"by": "x"}).status_code == 422
    assert c.get("/api/stats/seasonality").json()["months"][0]["month"] == 1
    assert len(c.get("/api/stats/weekday-hour").json()["heatmap"]) == 7


def test_export_matches_db_and_range(db, items):
    ingest(db, items, "web")
    f = S.Filters(date_from=date(2026, 1, 10), date_to=date(2026, 1, 10))
    wb = load_workbook(io.BytesIO(X.build_xlsx(X.collect(db, f, "all"))))
    assert wb.sheetnames[0] == "Executive Summary" and "Flight Details" in wb.sheetnames
    fd = wb["Flight Details"]
    assert fd.max_row - 1 == 2 and fd.freeze_panes == "A2" and fd.auto_filter.ref
    assert {r[0].value for r in fd.iter_rows(min_row=2)} == {datetime(2026, 1, 10)}
    kv = {r[0].value: r[1].value for r in wb["Executive Summary"].iter_rows() if r[0].value}
    assert kv["Tổng chuyến bay"] == S.summary(db, f)["total_flights"] == 2
    assert wb["Country Analytics"]._charts
    pdf = X.build_pdf(X.collect(db, f, "all"))
    assert pdf[:5] == b"%PDF-" and len(pdf) > 3000


def test_api(db, items):
    c = TestClient(app)
    assert c.post("/api/import", json=items).json()["new"] == 4
    assert c.post("/api/import", json=items).json()["new"] == 0
    j = c.get("/api/flights", params={"country": "South Korea", "page_size": 1}).json()
    assert j["total"] == 1 and len(j["items"]) == 1
    assert c.get("/api/stats/summary", params={"date_from": "2026-01-11"}).json()["total_flights"] == 1
    assert c.get("/api/stats/summary", params={"date_from": "2026-02-01", "date_to": "2026-01-01"}).status_code == 422
    r = c.get("/api/export/xlsx", params={"report": "time", "date_from": "2026-01-10", "date_to": "2026-01-10"})
    assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
    __import__("app.main", fromlist=["x"])._last_export.clear()  # export is rate-limited to 1 per 5s
    assert c.get("/api/export/pdf").content[:4] == b"%PDF"
    assert "South Korea" in c.get("/api/filters/options").json()["countries"]


def test_status_filter(db, items):
    from app.collector import ingest
    from app import stats as S
    ingest(db, items, "import")
    all_n = len(db.execute(S.flights_query(S.Filters(exclude_irregular=False))).all())
    st = S.options(db)["statuses"]
    assert st
    got = sum(len(db.execute(S.flights_query(S.Filters(status=x))).all()) for x in st)
    assert got == all_n


def test_reports_exclude_irregular(db, items):
    from app.collector import ingest
    from app import stats as S
    items = items + [{**items[0], "FlightId": "ZZ9999", "StatusArr": "Cancelled"}, {**items[1], "FlightId": "ZZ9998", "StatusArr": "Canceled"}]
    ingest(db, items, "import")
    allf = S.Filters(exclude_irregular=False)
    n_all = S.summary(db, allf)["total_flights"]
    n_irr = sum(r["flights"] for r in S.by_status(db, S.Filters()) if any(k in r["name"].lower() for k in S.IRREGULAR))
    assert n_irr >= 3, "2 cancelled + the fixture's delayed flight"
    assert S.summary(db, S.Filters())["total_flights"] == n_all - n_irr
    assert sum(r["flights"] for r in S.by_country(db, S.Filters())) == n_all - n_irr
    assert len(db.execute(S.flights_query(allf)).all()) == n_all          # flight list can still show them


def test_cancelled_count_shown_not_in_total(db, items):
    from app.collector import ingest
    from app import stats as S
    ingest(db, items + [{**items[0], "FlightId": "ZZ9997", "StatusArr": "Cancelled"}], "import")
    a, b = S.summary(db, S.Filters()), S.summary(db, S.Filters(exclude_irregular=False))
    assert a["cancelled_flights"] == 1 and b["total_flights"] == a["total_flights"] + 1 + a["delayed_flights"]


def test_delayed_shown_not_in_total(db, items):
    from app.collector import ingest
    from app import stats as S
    ingest(db, items + [{**items[0], "FlightId": "ZZ9996", "StatusArr": "Delayed"}, {**items[1], "FlightId": "ZZ9995", "StatusArr": "Cancelled"}], "import")
    a, b = S.summary(db, S.Filters()), S.summary(db, S.Filters(exclude_irregular=False))
    assert a["delayed_flights"] == 2 and a["cancelled_flights"] == 1      # fixture already has 1 delayed
    assert b["total_flights"] == a["total_flights"] + 3
    assert S.summary(db, S.Filters(status="Delayed"))["total_flights"] == 2        # explicit status filter still works


def test_import_dir_loads_source_json_files_idempotently(db, items, tmp_path):
    import json
    from app.collector import import_dir
    (tmp_path / "2026-01-10.json").write_text(json.dumps(items), encoding="utf8"); (tmp_path / "bad.json").write_text("{không phải json", encoding="utf8")
    r = import_dir(db, tmp_path)
    assert (r["files"], r["unreadable"], r["new"]) == (2, 1, 4)
    assert import_dir(db, tmp_path)["new"] == 0 and db.scalar(select(func.count()).select_from(m.Flight)) == 4


def test_sync_and_collect_endpoints_are_gone():
    c = TestClient(app)
    for method, u in (("post", "/api/sync"), ("post", "/api/sync/stop"), ("post", "/api/collect"), ("post", "/api/admin/ops/stop-sync")):
        assert getattr(c, method)(u).status_code in (404, 405), u
    assert c.get("/api/collections").status_code == 200          # lịch sử nhập dữ liệu vẫn xem được
