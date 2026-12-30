from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app
from app import auth, config


def client():
    from app.db import init_db; init_db()
    c = TestClient(app)
    return c


def test_no_login_needed_everything_is_open_as_local_admin():
    from app.db import init_db; init_db()
    c = TestClient(app)
    for u in ("/api/admin/activity", "/api/admin/server-log", "/api/admin/issues", "/api/stats/summary"):
        assert c.get(u).status_code == 200, u
    assert c.post("/api/issues", json={"title": "abc"}).status_code in (200, 201)
    assert c.get("/api/auth/me").json() == {"username": "local", "role": "admin"}
    assert c.post("/api/auth/login", json={"username": "admin", "key": "x"}).status_code in (404, 405)  # endpoint đăng nhập đã bỏ


def test_activity_logged_and_filterable():
    c = client()
    c.get("/api/filters/options")
    c.post("/api/events", json={"action": "view.dash", "page": "dash", "detail": "x"})
    d = c.get("/api/admin/activity", params={"page_size": 200}).json()
    acts = {(r["kind"], r["action"]) for r in d["items"]}
    assert ("api", "get.filters.options") in acts and ("ui", "view.dash") in acts
    assert all(r["user"] == "local" for r in d["items"] if r["kind"] == "api")
    assert c.get("/api/health").status_code == 200 and c.get("/nope").status_code in (404, 401)
    d2 = c.get("/api/admin/activity", params={"page_size": 200}).json()["items"]
    assert any(r["path"] == "/api/health" for r in d2) and any(r["path"] == "/nope" for r in d2) and any(r["path"] == "/api/admin/activity" for r in d2)  # everything is logged
    assert all(r["kind"] == "ui" for r in c.get("/api/admin/activity", params={"kind": "ui"}).json()["items"])
    assert c.get("/api/admin/activity/stats").json()["total"] > 0
    assert c.get("/api/admin/activity/export", params={"fmt": "csv"}).status_code == 200
    assert (config.LOG_DIR / "access.jsonl").read_text(encoding="utf8").count("\n") > 0


def test_server_log():
    c = client()
    import logging; logging.getLogger("t").error("boom-marker")
    j = c.get("/api/admin/server-log", params={"file": "server", "q": "boom-marker"}).json()
    assert j["lines"] and "boom-marker" in j["lines"][-1]
    assert c.get("/api/admin/server-log", params={"file": "../x"}).status_code == 422


def test_issue_lifecycle():
    c = client()
    r = c.post("/api/issues", json={"title": "Sai số liệu", "kind": "issue", "description": "d", "page": "dash", "context": {"filters": "x"}})
    assert r.status_code == 201; iid = r.json()["id"]
    assert c.post("/api/issues", json={"title": "ab"}).status_code == 422
    assert c.get("/api/admin/issues", params={"status": "active"}).json()["total"] >= 1
    p = c.patch(f"/api/admin/issues/{iid}", json={"status": "resolved", "priority": "high", "note": "đã sửa"}).json()
    assert p["status"] == "resolved" and p["resolved_at"] and p["notes"][0]["body"] == "đã sửa"
    assert c.patch(f"/api/admin/issues/{iid}", json={"status": "bogus"}).status_code == 422
    assert c.get(f"/api/admin/issues/{iid}").json()["context"]["filters"] == "x"
    assert c.delete(f"/api/admin/issues/{iid}").status_code == 200
    assert c.get(f"/api/admin/issues/{iid}").status_code == 404


def test_thread_errors_reach_server_log():
    import sys, threading, warnings
    c = client()
    import logging; logging.getLogger().setLevel(logging.INFO)  # pytest leaves root at WARNING
    from app import adminlog; adminlog._tee_std()  # pytest swaps sys.stdout per test
    print("print-marker-xyz")
    t = threading.Thread(target=lambda: 1 / 0, name="boom"); t.start(); t.join()
    txt = "\n".join(c.get("/api/admin/server-log", params={"file": "server", "lines": 500}).json()["lines"])
    assert "ZeroDivisionError" in txt


def test_issue_hook_runs_with_payload(tmp_path, monkeypatch):
    import time, sys
    from app import config
    out = tmp_path / "got.json"
    script = tmp_path / "h.py"; script.write_text(f"import sys; open(r'{out.as_posix()}','wb').write(sys.stdin.buffer.read())")
    monkeypatch.setattr(config, "ISSUE_HOOK_COMMAND", f'"{Path(sys.executable).as_posix()}" "{script.as_posix()}"')
    c = client(); c.headers["X-Session-Id"] = "tab-test-123"; c.get("/api/filters/options")
    iid = c.post("/api/issues", json={"title": "hook test", "page": "dash"}).json()["id"]
    for _ in range(50):
        if out.exists() and out.stat().st_size: break
        time.sleep(0.1)
    d = __import__("json").loads(out.read_text(encoding="utf8"))
    assert d["event"] == "issue.created" and d["issue"]["id"] == iid and d["activity_before"]
    monkeypatch.setattr(config, "ISSUE_HOOK_COMMAND", "")
