"""Worker chạy bằng Claude Agent SDK, kiểm bằng client giả (không gọi Claude thật)."""
import json
from contextlib import asynccontextmanager
from datetime import date
import pytest
from claude_agent_sdk import AssistantMessage, ResultMessage, TextBlock, ToolUseBlock
from app import models as m
from app.db import SessionLocal, init_db, engine, Base
from app.sample import seed_sample
from agents import workers as W
from agents.core import claude_sdk as CS
from agents.core.loop import Limits, Stop
from agents.core.trace import Trace


@pytest.fixture()
def world(monkeypatch):
    Base.metadata.drop_all(engine); init_db()
    with SessionLocal() as db:
        seed_sample(db, date(2026, 1, 1), date(2026, 1, 2)); db.add(m.Issue(title="Báo cáo theo quốc gia bị 500", page="reports", reporter="u")); db.commit()
    Trace.listeners.clear(); monkeypatch.setenv("AGENT_LLM", "claude"); monkeypatch.delenv("CLAUDE_AGENT_MODEL", raising=False)


def result(subtype="success", is_error=False, text=None, usage=None):
    return ResultMessage(subtype=subtype, duration_ms=5, duration_api_ms=4, is_error=is_error, num_turns=2, session_id="s", stop_reason="end_turn", total_cost_usd=0.001, usage=usage or {"input_tokens": 900, "output_tokens": 100}, result=text)


def asst(*blocks, usage=None): return AssistantMessage(content=list(blocks), model="claude-haiku-5-5", usage=usage or {"input_tokens": 400, "output_tokens": 50})


def factory(script, seen=None):
    """script(handlers) -> async generator of messages. Ghi lại options."""
    @asynccontextmanager
    async def f(options, handlers):
        if seen is not None: seen.append(options)
        class C:
            async def query(self, p): self.p = p
            def receive_response(self): return script(handlers)
        yield C()
    return f


def test_default_model_is_haiku_and_overridable(monkeypatch):
    monkeypatch.delenv("CLAUDE_AGENT_MODEL", raising=False); assert CS.model() == "claude-haiku-5-5"
    monkeypatch.setenv("CLAUDE_AGENT_MODEL", "claude-sonnet-5-6"); assert CS.model() == "claude-sonnet-5-6"


def test_mode_flags_and_info(monkeypatch):
    monkeypatch.setenv("AGENT_LLM", "deepseek"); monkeypatch.setenv("DEEPSEEK_API_KEY", "k"); assert not CS.configured() and W.llm_info()["mode"] == "deepseek"
    monkeypatch.delenv("AGENT_LLM", raising=False); monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False); assert CS.configured()      # mặc định khi chưa có khóa DeepSeek
    monkeypatch.setenv("AGENT_LLM", "claude"); i = W.llm_info(); assert CS.configured() and i["mode"] == "claude" and i["model"] == "claude-haiku-5-5"


def test_options_lock_down_builtins_and_allow_only_worker_tools(world):
    seen = []; tr = Trace("w")
    async def script(h): yield result(text="x")
    CS.run_sdk_agent("t", "sys", {"list_issues": (W.TOOLS["list_issues"], W.TOOL_SPECS["list_issues"])}, Limits(max_turns=5), tr, client_factory=factory(script, seen))
    o = seen[0]
    assert o.tools == [] and "Bash" in o.disallowed_tools and "Write" in o.disallowed_tools and o.allowed_tools == ["mcp__wk__list_issues"]
    assert o.setting_sources == [] and o.model == "claude-haiku-5-5" and o.max_turns == 5 and o.system_prompt == "sys" and "worker-cwd-" in str(o.cwd)


def test_worker_end_to_end_via_sdk_with_verified_evidence(world):
    with SessionLocal() as db: iid, title = db.query(m.Issue.id, m.Issue.title).first()
    final = {"groups": [{"page": "reports", "issue_ids": [iid], "titles": [title], "count": 1}], "summary": "1 issue ở reports", "confidence": "high", "evidence": [{"source": "issues", "ref": f"issue#{iid}", "excerpt": title}]}
    async def script(h):
        yield asst(ToolUseBlock(id="1", name="mcp__wk__list_issues", input={"status": "active"}))
        out = await h["list_issues"]({"status": "active"}); assert title in out["content"][0]["text"]
        yield asst(TextBlock(text="```json\n" + json.dumps(final, ensure_ascii=False) + "\n```"))
        yield result()
    W.CLIENT_FACTORY = factory(script)
    try: r = W.run_worker("issue-correlator", Trace("orchestrator", role="orchestrator"))
    finally: W.CLIENT_FACTORY = None
    assert r["status"] == "ok" and r["ev_ok"] and r["stop"] == "end_turn" and r["tokens"] == 1000 and r["turns"] == 2


def test_trace_has_llm_turns_tool_calls_and_stop(world, tmp_path):
    sink = tmp_path / "t.jsonl"; Trace.default_sink = sink
    async def script(h):
        yield asst(ToolUseBlock(id="1", name="mcp__wk__scan_flights", input={})); await h["scan_flights"]({}); yield asst(TextBlock(text="{}")); yield result(text="{}")
    try:
        W.CLIENT_FACTORY = factory(script); W.run_worker("data-quality", Trace("orchestrator", role="orchestrator"))
    finally: W.CLIENT_FACTORY = None; Trace.default_sink = None
    ev = [json.loads(l) for l in sink.read_text(encoding="utf-8").splitlines()]
    assert any(e["type"] == "tool_call" and e["tool"] == "scan_flights" and e["ok"] for e in ev) and sum(e["type"] == "llm_turn" for e in ev) == 2
    assert {"skill", "stop", "sdk_result"} <= {e["type"] for e in ev}


def test_fabricated_evidence_rejected_and_sdk_errors_map_to_stops(world):
    fake = {"groups": [{"page": "x", "issue_ids": [999], "titles": ["bịa"], "count": 1}], "summary": "x", "confidence": "high", "evidence": [{"source": "issues", "ref": "issue#999", "excerpt": "bịa"}]}
    async def lie(h): yield asst(TextBlock(text=json.dumps(fake, ensure_ascii=False))); yield result()
    W.CLIENT_FACTORY = factory(lie)
    try: r = W.run_worker("issue-correlator", Trace("o"))
    finally: W.CLIENT_FACTORY = None
    assert r["status"] == "invalid" and not r["ev_ok"]
    for sub, want in (("error_max_turns", Stop.MAX_TURNS), ("error_max_budget_usd", Stop.MAX_TOKENS), ("error_during_execution", Stop.LLM_ERROR)):
        async def err(h, _s=sub): yield result(subtype=_s, is_error=True, text="x")
        assert CS.run_sdk_agent("t", "s", {}, Limits(), Trace("w"), client_factory=factory(err)).stop == want


def test_exception_and_timeout_are_contained(world):
    async def boom(h): raise RuntimeError("CLI not found"); yield
    r = CS.run_sdk_agent("t", "s", {}, Limits(), Trace("w"), client_factory=factory(boom)); assert r.stop == Stop.LLM_ERROR and "CLI not found" in r.detail
    import asyncio
    async def slow(h): await asyncio.sleep(2); yield result()
    assert CS.run_sdk_agent("t", "s", {}, Limits(max_seconds=0.2), Trace("w"), client_factory=factory(slow)).stop == Stop.TIMEOUT


def test_tool_error_becomes_is_error_not_exception(world):
    tr = Trace("w"); h = CS.build_handlers({"read_logs": (W.TOOLS["read_logs"], {})}, tr)
    import asyncio
    out = asyncio.run(h["read_logs"]({"file": "../../.env"})); assert out["is_error"] and "lỗi tool" in out["content"][0]["text"]
    assert any(e["type"] == "tool_call" and not e["ok"] for e in tr.events)
