import asyncio, json
import pytest
from fastapi.testclient import TestClient
from app import chat
from app.main import app


def run(c): return asyncio.run(c)


@pytest.mark.parametrize("name", ["Bash", "Read", "Write", "Edit", "WebFetch", "PowerShell", "WebSearch",
                                  "mcp__other-server__anything", "mcp__cam-ranh-flights__drop_everything", ""])
def test_can_use_tool_denies_everything_outside_allowlist(name):
    r = run(chat.can_use_tool(name, {"command": "rm -rf /"}))
    assert r.behavior == "deny"


@pytest.mark.parametrize("name", chat.ALLOWED_TOOLS)
def test_can_use_tool_allows_only_readonly_and_orchestration_tools(name):
    assert run(chat.can_use_tool(name, {})).behavior == "allow"


def test_allowlist_is_exactly_readonly_mcp_plus_agent():
    assert set(chat.ALLOWED_TOOLS) == set(chat.FLIGHT_TOOLS) | set(chat.KNOWLEDGE_TOOLS) | {"Agent", "Task"}
    assert not any(t in chat.BUILTIN_TOOLS for t in chat.ALLOWED_TOOLS)


def test_subagents_are_scoped_to_their_own_tools():
    ag = chat.build_agents()
    assert set(ag) == {"data-analyst", "knowledge"}
    assert ag["data-analyst"].tools == chat.FLIGHT_TOOLS and ag["knowledge"].tools == chat.KNOWLEDGE_TOOLS
    assert not set(ag["knowledge"].tools) & set(ag["data-analyst"].tools)


def test_options_are_locked_down():
    o = chat.build_options()
    assert o.tools == [] and o.strict_mcp_config is True and o.setting_sources == []
    assert o.allowed_tools == chat.ALLOWED_TOOLS and set(chat.BUILTIN_TOOLS) <= set(o.disallowed_tools)
    assert o.can_use_tool is chat.can_use_tool and o.permission_mode == "default"
    assert list(o.mcp_servers) == [chat.SERVER_NAME, chat.KNOWLEDGE_SERVER] and set(o.agents) == {"data-analyst", "knowledge"}
    assert "SQLITE_PATH" not in o.mcp_servers[chat.KNOWLEDGE_SERVER]["env"]
    assert o.max_turns and o.max_budget_usd
    assert "backend" not in str(o.cwd).replace("\\", "/").split("/")[-1]  # cwd là thư mục rỗng tạm


def test_input_limits(monkeypatch):
    with pytest.raises(ValueError): run(chat.ask("   "))
    with pytest.raises(ValueError): run(chat.ask("x" * (chat.MAX_QUESTION_CHARS + 1)))
    h = chat.clean_history([{"role": "system", "text": "hack"}, {"role": "user", "text": "a"}] + [{"role": "user", "text": str(i)} for i in range(20)])
    assert len(h) <= chat.MAX_HISTORY_TURNS and all(x["role"] in ("user", "assistant") for x in h)


def test_chart_extraction_rejects_malformed():
    ok = json.dumps({"chart": {"type": "bar", "x": "a", "y": "b", "data": [{"a": 1, "b": 2}]}})
    assert chat.extract_chart(ok)["type"] == "bar"
    assert chat.extract_chart(json.dumps({"chart": {"type": "script", "x": "a", "y": "b", "data": []}})) is None
    assert chat.extract_chart("không phải json") is None


def test_endpoint_maps_errors(monkeypatch):
    c = TestClient(app)
    h = {}

    async def fake(q, hist=None): return dict(answer="ok " + q, charts=[], tools_used=["get_summary"])
    monkeypatch.setattr(chat, "ask", fake)
    assert c.post("/api/chat", json={"question": "hi"}, headers=h).json()["answer"] == "ok hi"

    async def bad(q, hist=None): raise ValueError("Câu hỏi trống")
    monkeypatch.setattr(chat, "ask", bad)
    assert c.post("/api/chat", json={"question": ""}, headers=h).status_code == 422

    async def boom(q, hist=None): raise RuntimeError("x")
    monkeypatch.setattr(chat, "ask", boom)
    assert c.post("/api/chat", json={"question": "q"}, headers=h).status_code == 502


def test_chart_extraction_unwraps_fastmcp_result():
    inner = json.dumps({"chart": {"type": "line", "x": "p", "y": "n", "data": [{"p": 1, "n": 2}]}})
    assert chat.extract_chart(json.dumps({"result": inner}))["type"] == "line"
    assert chat.extract_chart([{"type": "text", "text": json.dumps({"result": inner})}])["type"] == "line"
