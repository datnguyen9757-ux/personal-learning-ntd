"""Khung hoạt động trực tiếp: bus, redact, span, log forwarder, API /api/admin/live, quyền, phiên."""
import logging, time
from datetime import datetime
from fastapi.testclient import TestClient
from app import activity, config
from app.main import app


def admin():
    from app.db import init_db; init_db(); activity.reset()
    c = TestClient(app)
    return c


def titles(c, since=0): return [e["title"] for e in c.get("/api/admin/live", params={"since": since}).json()["events"]]


def test_publish_redacts_secrets_and_emails():
    activity.reset()
    activity.publish("log", "token=abcdefghijklmnop gửi cho a.b@example.com sk-live-AAAABBBBCCCC", "info", detail="Bearer abcdefghijklmnop1234")
    e = activity.snapshot()["events"][-1]
    blob = str(e)
    assert "abcdefghijklmnop" not in blob and "example.com" not in blob and "sk-live" not in blob and "ĐÃ_ẨN" in blob


def test_ring_buffer_is_bounded_and_seq_increases():
    activity.reset()
    for i in range(activity.MAX_EVENTS + 50): activity.publish("system", f"e{i}")
    s = activity.snapshot(limit=1000)
    assert len(s["events"]) <= 1000 and s["seq"] > activity.MAX_EVENTS
    assert [e["seq"] for e in s["events"]] == sorted(e["seq"] for e in s["events"])
    assert activity.snapshot(since=s["seq"])["events"] == []


def test_span_shows_active_then_ends_with_duration_and_error_status():
    activity.reset()
    with activity.span("job", "việc dài") as sp:
        a = activity.snapshot()["active"]
        assert [x["title"] for x in a] == ["việc dài"] and a[0]["span"] == sp
    snap = activity.snapshot(); assert snap["active"] == [] and snap["events"][-1]["status"] == "ok" and snap["events"][-1]["ms"] >= 0
    try:
        with activity.span("job", "hỏng"): raise ValueError("boom")
    except ValueError: pass
    last = activity.snapshot()["events"][-1]; assert last["status"] == "error" and "boom" in last["detail"] and activity.snapshot()["active"] == []


def test_log_forwarder_forwards_app_logs_only():
    activity.reset(); activity.install_log_forwarder()
    logging.getLogger("app.collector").info("nhập 2026-01-02 xong")
    logging.getLogger("httpx").info("không liên quan")
    logging.getLogger("app").error("lỗi thật")
    ev = activity.snapshot()["events"]
    assert [e["title"] for e in ev] == ["nhập 2026-01-02 xong", "lỗi thật"] and ev[1]["status"] == "error"


def test_admin_action_appears_with_labels_user_and_status(items):
    c = admin()
    c.post("/api/import", json=items)
    c.post("/api/events", json={"action": "view.collect", "page": "collect"})
    ev = c.get("/api/admin/live").json()["events"]
    imp = next(e for e in ev if e.get("action") == "post.import" and e["status"] != "start")
    assert imp["title"] == "Nhập dữ liệu JSON" and imp["status"] == "ok" and imp["user"] == "local" and imp["http"] == 200 and "ms" in imp
    assert any(e["kind"] == "ui" and e["title"] == "Mở màn hình collect" and e["minor"] for e in ev)


def test_view_requests_are_marked_minor_but_admin_views_are_not():
    c = admin(); c.get("/api/filters/options"); c.get("/api/admin/issues")
    ev = {e["path"]: e for e in c.get("/api/admin/live").json()["events"] if e["kind"] == "request"}
    assert ev["/api/filters/options"]["minor"] is True and ev["/api/admin/issues"]["minor"] is False


def test_live_polling_does_not_log_itself():
    c = admin()
    for _ in range(3): c.get("/api/admin/live")
    assert all(e.get("path") != "/api/admin/live" for e in c.get("/api/admin/live").json()["events"])


def test_since_returns_only_new_events():
    c = admin(); c.get("/api/admin/issues"); s = c.get("/api/admin/live").json()["seq"]
    c.get("/api/admin/server-log")
    new = c.get("/api/admin/live", params={"since": s}).json()["events"]
    assert new and all(e["seq"] > s for e in new) and any("log server" in e["title"].lower() for e in new)
