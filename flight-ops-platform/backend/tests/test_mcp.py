import json
import pytest
from app.collector import ingest
from app import mcp_server as M


@pytest.fixture()
def loaded(db, items):
    ingest(db, items, "web")
    M._ro_engine = None  # engine đọc-chỉ phải mở lại sau khi tạo lại bảng
    return db


@pytest.mark.parametrize("sql", [
    "DELETE FROM flights", "DROP TABLE flights", "UPDATE flights SET status='x'",
    "SELECT 1; DELETE FROM flights", "PRAGMA table_info(flights)", "ATTACH DATABASE 'x.db' AS x",
    "SELECT * FROM collection_logs", "SELECT * FROM sqlite_master", "INSERT INTO airlines(name) VALUES('x')",
    "WITH x AS (SELECT 1) DELETE FROM flights", "", "SELECT * FROM flights INTO OUTFILE 'a'",
])
def test_rejects_unsafe_sql(loaded, sql):
    with pytest.raises(M.SqlRejected):
        M.run_readonly(sql)


def test_select_and_cte_work(loaded):
    r = M.run_readonly("WITH t AS (SELECT * FROM flights) SELECT count(*) AS n FROM t")
    assert r["columns"] == ["n"] and r["rows"] == [[4]]
    r = M.run_readonly("SELECT c.name, count(*) n FROM flights f JOIN airports a ON a.id=f.origin_airport_id "
                       "LEFT JOIN cities ci ON ci.id=a.city_id LEFT JOIN countries c ON c.id=ci.country_id GROUP BY c.name")
    assert sum(x[1] for x in r["rows"]) == 4


def test_connection_is_really_read_only(loaded):
    # Kể cả khi bỏ qua validate_sql, kết nối mode=ro phải từ chối ghi.
    M._ro_engine = M._ro_engine or M._readonly_engine()
    from sqlalchemy import text
    with pytest.raises(Exception):
        with M._readonly_engine().connect() as c:
            c.execute(text("DELETE FROM flights"))


def test_row_limit(loaded):
    r = M.run_readonly("SELECT * FROM flights", max_rows=2)
    assert r["row_count"] == 2 and r["truncated"] is True


def test_tools_return_json_with_chart_and_warning(loaded):
    out = json.loads(M.get_timeseries("month"))
    assert out["rows"][0]["period"] == "2026-01" and out["chart"]["type"] == "line"
    out = json.loads(M.get_breakdown("country"))
    assert {r["name"] for r in out["rows"]} >= {"South Korea"}
    out = json.loads(M.get_summary(date_from="2026-01-10", date_to="2026-01-10"))
    assert out["summary"]["total_flights"] == 2
    out = json.loads(M.query_sql("SELECT arrival_date d, count(*) n FROM flights GROUP BY d", "bar", "d", "n"))
    assert out["chart"]["y"] == "n" and len(out["chart"]["data"]) == 2
    assert "error" in json.loads(M.query_sql("DROP TABLE flights"))
    assert "chart_error" in json.loads(M.query_sql("SELECT 1 a", "bar", "zz", "a"))
    assert "tables" in json.loads(M.describe_schema())
    with pytest.raises(ValueError):
        M.get_breakdown("nope")
