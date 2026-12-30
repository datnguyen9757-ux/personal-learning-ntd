import json
import pytest
from fastapi.testclient import TestClient
from app import config, ops_server as ops, models as m
from app.main import app
from app.db import SessionLocal


OPS = ["/api/admin/ops/status", "/api/admin/ops/collections", "/api/admin/ops/report?hours=2"]


def test_ops_and_admin_endpoints_open_without_login():
    c = TestClient(app)
    assert c.get("/api/auth/me").json() == {"username": "local", "role": "admin"}
    for path in ["/api/admin/issues", "/api/admin/activity", "/api/admin/server-log"] + OPS:
        assert c.get(path).status_code == 200, path
    st = c.get("/api/admin/ops/status").json(); assert st["database"]["status"] == "chạy" and "disk" in st
    assert c.get("/api/filters/options").status_code == 200
    assert c.post("/api/issues", json={"title": "loi gi do", "kind": "issue"}).status_code == 201


def test_ops_tool_list_is_readonly():
    import asyncio
    names = {t.name for t in asyncio.run(ops.mcp.list_tools())}
    assert names == {"get_server_status", "get_collection_history", "list_issues", "get_issue", "search_logs", "get_activity_stats", "report_logs"}
    assert not any(w in n for n in names for w in ("delete", "remove", "clear", "purge", "update", "set_", "patch", "write", "restart"))  # toàn bộ là tool đọc lịch sử


def test_ops_tools_return_json_and_redact(db):
    with SessionLocal() as s:
        s.add(m.Issue(title="Trang bao cao cham", description="token=abcdefghijkl1234 lỗi", priority="high")); s.commit()
    iss = json.loads(ops.list_issues())
    assert iss["items"] and iss["counts_by_status"]["open"] >= 1
    detail = json.loads(ops.get_issue(iss["items"][0]["id"]))
    assert "abcdefghijkl1234" not in detail["description"]
    assert "error" in json.loads(ops.get_issue(999999)) and "error" in json.loads(ops.search_logs("passwd"))
    assert json.loads(ops.report_logs(1))["window_hours"] == 1 and json.loads(ops.get_activity_stats(1))["days"] == 1
    assert "supersecretvalue1" not in ops._redact("Authorization: Bearer supersecretvalue1")
