"""Adapter DeepSeek kiểm bằng server giả (httpx.MockTransport): KHÔNG gọi mạng thật, KHÔNG cần khóa thật."""
import json
import httpx, pytest
from datetime import date, datetime
from app import models as m
from app.db import SessionLocal, init_db, engine, Base
from app.sample import seed_sample
from agents import workers as W
from agents.core import deepseek as DS
from agents.core.trace import Trace
from agents.core.llm import ToolCall

KEY = "sk-test-FAKEKEY1234567890abcdef"


def server(script, seen):
    """script: list các hàm (body)->(status, json). Ghi lại request vào seen."""
    it = iter(script)
    def h(req: httpx.Request):
        seen.append({"auth": req.headers.get("authorization"), "url": str(req.url), "body": json.loads(req.content)})
        st, js = next(it)(seen[-1]["body"]); return httpx.Response(st, json=js)
    return httpx.MockTransport(h)


def ok(content="", tool_calls=None, total=100, finish=None):
    msg = {"role": "assistant", "content": content}
    if tool_calls: msg["tool_calls"] = [{"id": f"c{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}} for i, (n, a) in enumerate(tool_calls)]
    return lambda b: (200, {"choices": [{"message": msg, "finish_reason": finish or ("tool_calls" if tool_calls else "stop")}], "usage": {"prompt_tokens": total - 10, "completion_tokens": 10, "total_tokens": total}})


def test_request_shape_tools_auth_and_usage_tokens():
    seen = []; llm = DS.DeepSeekLLM(W.TOOL_SPECS, api_key=KEY, transport=server([ok(tool_calls=[("error_report", {"hours": 24})], total=321)], seen))
    r = llm.complete([{"role": "system", "content": "s"}, {"role": "user", "content": "u"}], ["error_report", "read_logs"])
    q = seen[0]; assert q["url"] == "https://api.deepseek.com/chat/completions" and q["auth"] == f"Bearer {KEY}"
    assert q["body"]["model"] == "deepseek-chat" and q["body"]["temperature"] == 0.0
    assert [t["function"]["name"] for t in q["body"]["tools"]] == ["error_report", "read_logs"] and q["body"]["tools"][0]["function"]["parameters"]["properties"]["hours"]
    assert r.stop == "tool_use" and r.tool_calls == [ToolCall("error_report", {"hours": 24})] and r.tokens == 321 and llm.usage["total"] == 321


def test_message_conversion_gives_tool_call_ids():
    out = DS.to_openai([{"role": "system", "content": "s"}, {"role": "user", "content": "u"},
                        {"role": "assistant", "content": "", "tool_calls": [("error_report", {"hours": 1}), ("read_logs", {"file": "server"})]},
                        {"role": "tool", "name": "error_report", "content": "A"}, {"role": "tool", "name": "read_logs", "content": "B"}])
    tc = out[2]["tool_calls"]; assert [t["id"] for t in tc] == ["call_0", "call_1"] and json.loads(tc[1]["function"]["arguments"]) == {"file": "server"}
    assert [(o["tool_call_id"], o["content"]) for o in out[3:]] == [("call_0", "A"), ("call_1", "B")]


def test_finish_reasons_map_to_loop_stops():
    for fr, want in (("stop", "end_turn"), ("length", "max_tokens"), ("content_filter", "refusal")):
        llm = DS.DeepSeekLLM(api_key=KEY, transport=server([ok("x", finish=fr)], []))
        assert llm.complete([{"role": "user", "content": "u"}]).stop == want


def test_retries_429_then_succeeds_and_gives_up_after_limit_without_leaking_key():
    sl = []; seen = []
    llm = DS.DeepSeekLLM(api_key=KEY, transport=server([lambda b: (429, {"e": 1}), lambda b: (503, {"e": 1}), ok("done")], seen), sleep=sl.append)
    assert llm.complete([{"role": "user", "content": "u"}]).text == "done" and len(seen) == 3 and sl == [1.0, 2.0]
    bad = DS.DeepSeekLLM(api_key=KEY, transport=server([lambda b: (500, {"error": f"echo {KEY}"})] * 3, []), sleep=lambda s: None)
    with pytest.raises(DS.DeepSeekError) as e: bad.complete([{"role": "user", "content": "u"}])
    assert KEY not in str(e.value) and "3 lần" in str(e.value)


def test_401_fails_fast_without_retry_and_missing_key_rejected(monkeypatch):
    seen = []; llm = DS.DeepSeekLLM(api_key=KEY, transport=server([lambda b: (401, {"error": {"message": f"bad key {KEY}"}})], seen))
    with pytest.raises(DS.DeepSeekError) as e: llm.complete([{"role": "user", "content": "u"}])
    assert len(seen) == 1 and KEY not in str(e.value)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    with pytest.raises(DS.DeepSeekError): DS.DeepSeekLLM()


def test_malformed_responses_raise_clean_errors():
    with pytest.raises(DS.DeepSeekError): DS.DeepSeekLLM(api_key=KEY, transport=server([lambda b: (200, {"nope": 1})], [])).complete([{"role": "user", "content": "u"}])
    bad = lambda b: (200, {"choices": [{"message": {"tool_calls": [{"id": "1", "function": {"name": "scan_flights", "arguments": "{oops"}}]}, "finish_reason": "tool_calls"}]})
    with pytest.raises(DS.DeepSeekError): DS.DeepSeekLLM(api_key=KEY, transport=server([bad], [])).complete([{"role": "user", "content": "u"}])


def test_parse_json_handles_fences_and_prose():
    assert DS.parse_json('```json\n{"a": 1}\n```') == {"a": 1} and DS.parse_json('Kết quả: {"a": 2} xong') == {"a": 2}


def test_default_selection_deepseek_if_key_else_claude(monkeypatch):
    from agents.core import llm_mode
    for k in ("AGENT_LLM", "DEEPSEEK_API_KEY"): monkeypatch.delenv(k, raising=False)
    assert llm_mode.mode() == "claude" and not DS.configured() and W.llm_info()["mode"] == "claude" and W.llm_info()["model"] == "claude-haiku-5-5"
    monkeypatch.setenv("DEEPSEEK_API_KEY", KEY); assert llm_mode.mode() == "deepseek" and DS.configured()           # có khóa, chưa đặt cờ -> DeepSeek
    info = W.llm_info(); assert info["mode"] == "deepseek" and KEY not in json.dumps(info)
    monkeypatch.setenv("AGENT_LLM", "scripted"); assert llm_mode.mode() == "deepseek"                                  # giá trị cũ không còn hợp lệ: bỏ qua, chọn theo khóa
    monkeypatch.setenv("AGENT_LLM", "claude"); assert llm_mode.mode() == "claude"                                    # ép Claude dù có khóa DeepSeek
    monkeypatch.delenv("DEEPSEEK_API_KEY"); monkeypatch.setenv("AGENT_LLM", "deepseek")
    assert llm_mode.mode() == "claude" and "thiếu DEEPSEEK_API_KEY" in W.llm_info()["note"]                           # chọn deepseek nhưng thiếu khóa -> Claude


@pytest.fixture()
def world():
    Base.metadata.drop_all(engine); init_db()
    with SessionLocal() as db:
        seed_sample(db, date(2026, 1, 1), date(2026, 1, 2))
        db.add(m.Issue(title="Báo cáo theo quốc gia bị 500", page="reports", reporter="u")); db.commit()
    Trace.listeners.clear()


def run_with(monkeypatch, name, script, seen):
    monkeypatch.setenv("AGENT_LLM", "deepseek"); monkeypatch.setenv("DEEPSEEK_API_KEY", KEY); monkeypatch.setattr(W, "TRANSPORT", server(script, seen))
    return W.run_worker(name, Trace("orchestrator", role="orchestrator"))


def test_worker_end_to_end_with_fake_deepseek_verified_evidence(world, monkeypatch):
    seen = []
    with SessionLocal() as db: iid, title = db.query(m.Issue.id, m.Issue.title).first()
    final = {"groups": [{"page": "reports", "issue_ids": [iid], "titles": [title], "count": 1}], "summary": "1 issue ở reports", "confidence": "high", "evidence": [{"source": "issues", "ref": f"issue#{iid}", "excerpt": title}]}
    r = run_with(monkeypatch, "issue-correlator", [ok(tool_calls=[("list_issues", {"status": "active"})], total=200), ok("```json\n" + json.dumps(final, ensure_ascii=False) + "\n```", total=300)], seen)
    assert r["status"] == "ok" and r["ev_ok"] and r["tokens"] == 500 and r["stop"] == "end_turn"
    sys_prompt = seen[0]["body"]["messages"][0]["content"]; assert "Định dạng kết quả" in sys_prompt and "Skill: incident-triage" in sys_prompt
    tool_msg = [x for x in seen[1]["body"]["messages"] if x["role"] == "tool"][0]; assert title in tool_msg["content"] and tool_msg["tool_call_id"] == "call_0"
    assert all(q["auth"] == f"Bearer {KEY}" for q in seen) and KEY not in json.dumps(r, ensure_ascii=False)


def test_fabricated_evidence_from_model_is_rejected(world, monkeypatch):
    fake = {"groups": [{"page": "reports", "issue_ids": [999], "titles": ["bịa"], "count": 1}], "summary": "x", "confidence": "high", "evidence": [{"source": "issues", "ref": "issue#999", "excerpt": "bịa"}]}
    r = run_with(monkeypatch, "issue-correlator", [ok(tool_calls=[("list_issues", {})]), ok(json.dumps(fake, ensure_ascii=False))], [])
    assert r["status"] == "invalid" and not r["ev_ok"] and r["problems"]


def test_model_calling_unknown_or_write_tool_is_not_executed(world, monkeypatch):
    r = run_with(monkeypatch, "issue-correlator", [ok(tool_calls=[("delete_issue", {"id": 1})]), ok(tool_calls=[("delete_issue", {"id": 1})]), ok(tool_calls=[("delete_issue", {"id": 1})])], [])
    with SessionLocal() as db: assert db.query(m.Issue).count() == 1
    assert r["status"] == "invalid" and r["stop"] in ("tool_error_limit", "max_turns")


def test_api_error_stops_worker_safely_and_orchestrator_reports_partial(world, monkeypatch):
    from orchestrator import orchestrator as O
    monkeypatch.setenv("AGENT_LLM", "deepseek"); monkeypatch.setenv("DEEPSEEK_API_KEY", KEY)
    monkeypatch.setattr(W, "TRANSPORT", httpx.MockTransport(lambda req: httpx.Response(401, json={"error": "invalid key"})))
    rep = O.run("Người dùng phàn nàn về báo cáo")
    assert rep["status"] == "partial" and rep["llm"]["mode"] == "deepseek" and rep["results"]["issue-correlator"]["status"] == "invalid" and rep["results"]["issue-correlator"]["stop"] == "llm_error"
    assert KEY not in json.dumps(rep, ensure_ascii=False)


def test_llm_status_endpoint_never_returns_key(monkeypatch):
    from fastapi.testclient import TestClient
    from app.main import app
    init_db(); monkeypatch.setenv("AGENT_LLM", "deepseek"); monkeypatch.setenv("DEEPSEEK_API_KEY", KEY)
    c = TestClient(app)
    r = c.get("/api/admin/orchestrator/llm"); assert r.status_code == 200 and r.json()["mode"] == "deepseek" and KEY not in r.text
