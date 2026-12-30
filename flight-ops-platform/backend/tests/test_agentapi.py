"""API orchestrator + thống kê agent + khung hoạt động hiển thị toàn bộ chuỗi agent/tool/quyết định."""
import time
from datetime import date
from fastapi.testclient import TestClient
from app import activity, config, models as m
from app.db import SessionLocal, init_db, engine, Base
from app.main import app
from app.sample import seed_sample


def admin():
    Base.metadata.drop_all(engine); init_db(); activity.reset()
    with SessionLocal() as db:
        seed_sample(db, date(2026, 1, 1), date(2026, 1, 2)); db.add(m.Issue(title="Báo cáo lỗi", page="reports", reporter="u")); db.commit()
    return TestClient(app)


def wait(c, rid, timeout=20):
    t = time.time()
    while time.time() - t < timeout:
        r = c.get(f"/api/admin/orchestrator/runs/{rid}").json()
        if r["status"] != "running": return r
        time.sleep(0.1)
    raise AssertionError("orchestrator không xong")


def test_run_via_api_streams_agent_tool_and_decision_events_to_live_panel():
    c = admin()
    r = c.post("/api/admin/orchestrator/run", json={"incident": "báo lỗi 500, người dùng phàn nàn, số liệu sai"}); assert r.status_code == 202
    run = wait(c, r.json()["run_id"]); assert run["status"] in ("ok", "partial") and run["report"]["tokens"] > 0
    ev = c.get("/api/admin/live", params={"limit": 1000}).json()
    kinds = {e["kind"] for e in ev["events"]}
    assert {"request", "job", "agent", "tool", "decision", "skill"} <= kinds
    titles = " | ".join(e["title"] for e in ev["events"])
    for needle in ("Orchestrator phân tích sự cố", "giao việc cho log-analyst", "chạy tool scan_flights", "quyết định «chia việc»", "nạp skill 'incident-triage'"): assert needle in titles, needle
    assert ev["active"] == []
    job_end = [e for e in ev["events"] if e["kind"] == "job" and e["status"] != "start"][-1]; assert job_end["tokens"] == run["report"]["tokens"] and job_end["ms"] >= 0


def test_active_shows_running_orchestrator_then_second_run_is_rejected(monkeypatch):
    c = admin()
    import app.agentapi as A, threading
    gate = threading.Event(); real = A.ORCH.run
    monkeypatch.setattr(A.ORCH, "run", lambda *a, **k: (gate.wait(5), real(*a, **k))[1])
    rid = c.post("/api/admin/orchestrator/run", json={"incident": "lỗi 500"}).json()["run_id"]
    time.sleep(0.2)
    assert [a["title"] for a in c.get("/api/admin/live").json()["active"]] == ["Orchestrator phân tích sự cố"]
    assert c.post("/api/admin/orchestrator/run", json={"incident": "lỗi 500"}).status_code == 409
    gate.set(); wait(c, rid)


def test_validation():
    c = admin()
    assert c.post("/api/admin/orchestrator/run", json={"incident": "x"}).status_code == 422


def test_agent_stats_endpoints_after_a_run_and_unknown_key_404():
    c = admin()
    import shutil; shutil.rmtree(config.LOG_DIR / "agent-traces", ignore_errors=True)
    assert c.get("/api/admin/agent-stats").json() == {"empty": True}
    wait(c, c.post("/api/admin/orchestrator/run", json={"incident": "lỗi 500 và số liệu sai"}).json()["run_id"])
    d = c.get("/api/admin/agent-stats").json()
    assert d["summary"]["runs"] >= 3 and d["summary"]["decisions"] >= 3 and d["bad_lines"] == []
    key = next(r["key"] for r in d["runs"] if r["agent"] == "orchestrator")
    ev = c.get("/api/admin/agent-stats/events", params={"key": key}).json(); assert any(e["type"] == "decision" for e in ev)
    assert c.get("/api/admin/agent-stats/events", params={"key": "../../x"}).status_code == 404


def test_report_is_persisted_to_disk():
    c = admin(); rid = c.post("/api/admin/orchestrator/run", json={"incident": "người dùng phàn nàn"}).json()["run_id"]; wait(c, rid)
    assert (config.LOG_DIR / "orchestrator-runs" / f"{rid}.json").exists()
