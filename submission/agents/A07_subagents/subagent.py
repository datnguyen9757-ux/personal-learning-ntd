"""Chay subagent: NGU CANH RIENG (messages moi), tool tu spec (it nhat co the), output co schema, bang chung bat buoc.
Song song CHI KHI cac viec doc lap (depends_on rong)."""
import json, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from core.delegation import Delegation, validate_result
from core.llm import Response, ScriptedLLM, ToolCall
from core.loop import Limits, run_agent
from core.tools import PermanentError, Tool, ToolBelt
from core.trace import Trace

FIX = HERE / "fixtures"


def _jl(name): return [json.loads(l) for l in (FIX / name).read_text(encoding="utf-8").splitlines() if l.strip()]


def registry(delay=0.0):
    def search_access(status_min=500, path=""):
        time.sleep(delay)
        rows = [r for r in _jl("access.jsonl") if r["status"] >= int(status_min) and path in r["path"]]
        return json.dumps(rows[:400], ensure_ascii=False)
    def search_server(level="", text=""):
        time.sleep(delay)
        return json.dumps([r for r in _jl("server.jsonl") if level in r["level"] and text in r["msg"]], ensure_ascii=False)
    def list_issues():
        time.sleep(delay)
        return (FIX / "issues.json").read_text(encoding="utf-8")
    return {"search_access": search_access, "search_server": search_server, "list_issues": list_issues}


def load_spec(name):
    t = (HERE / "subagents" / f"{name}.md").read_text(encoding="utf-8")
    fm = re.match(r"---\n(.*?)\n---\n(.*)", t, re.S)
    meta = {}
    for line in fm.group(1).splitlines():
        k, v = line.split(":", 1); meta[k.strip()] = v.strip()
    meta["tools"] = [x.strip() for x in meta["tools"].strip("[]").split(",")]
    meta["max_turns"] = int(meta["max_turns"]); meta["prompt"] = fm.group(2).strip()
    return meta


def _last_tool(msgs, name):
    for m in reversed(msgs):
        if m["role"] == "tool" and m["name"] == name: return json.loads(m["content"])
    return []


def analyst_llm():
    """Model gia lap DUA TREN DU LIEU: ket luan duoc tinh tu ket qua tool (khong hard-code dap an)."""
    def finish(msgs):
        errs, srv = _last_tool(msgs, "search_access"), _last_tool(msgs, "search_server")
        if not errs:
            return Response(text=json.dumps({"cause": "khong tim thay loi 5xx", "first_error_ts": "", "affected_path": "", "error_count": 0, "confidence": "low",
                                             "summary": "Khong co dong 5xx trong log", "evidence": [{"source": "access.jsonl", "ref": "query status>=500", "excerpt": "0 dong"}]}))
        by = {}
        for r in errs: by.setdefault(r["path"], []).append(r)
        path, rows = max(by.items(), key=lambda kv: len(kv[1]))
        ev = [{"source": "access.jsonl", "ref": f"id={rows[0]['id']}", "excerpt": f"{rows[0]['ts']} {path} {rows[0]['status']}"}]
        cause, conf = f"{len(rows)} loi 5xx tren {path} tu {rows[0]['ts'][11:]}", "medium"
        if srv:
            ev.append({"source": "server.jsonl", "ref": f"id={srv[0]['id']}", "excerpt": f"{srv[0]['ts']} {srv[0]['msg']}"})
            cause += f"; trung thoi diem '{srv[0]['msg']}' ({srv[0]['ts'][11:]})"; conf = "high"
        return Response(text=json.dumps({"cause": cause, "first_error_ts": rows[0]["ts"], "affected_path": path, "error_count": len(rows),
                                         "confidence": conf, "summary": cause, "evidence": ev}, ensure_ascii=False))
    return ScriptedLLM([Response(tool_calls=[ToolCall("search_access", {"status_min": 500})], stop="tool_use"),
                        Response(tool_calls=[ToolCall("search_server", {"text": "locked"})], stop="tool_use"), finish])


def correlator_llm():
    def finish(msgs):
        iss = _last_tool(msgs, "list_issues")
        kw = ("quoc gia", "by-country")
        grp = [i for i in iss if any(k in i["text"].lower() for k in kw)]
        rest = [i["id"] for i in iss if i not in grp]
        return Response(text=json.dumps({"groups": [{"theme": "loi/trong o trang theo quoc gia", "issue_ids": [i["id"] for i in grp]}] if grp else [],
                                         "ungrouped": rest, "confidence": "medium" if len(grp) > 1 else "low",
                                         "summary": f"{len(grp)} issue cung chu de by-country",
                                         "evidence": [{"source": "issues.json", "ref": i["id"], "excerpt": i["text"]} for i in grp] or [{"source": "issues.json", "ref": "-", "excerpt": "khong co nhom"}]}, ensure_ascii=False))
    return ScriptedLLM([Response(tool_calls=[ToolCall("list_issues")], stop="tool_use"), finish])


LLMS = {"log-analyst": analyst_llm, "issue-correlator": correlator_llm}


def run_subagent(d: Delegation, parent: Trace = None, delay=0.0, llm=None):
    probs = d.problems()
    if probs: return {"status": "rejected", "problems": probs, "delegation": d.id}
    spec = load_spec(d.subagent)
    extra = [t for t in d.tools if t not in spec["tools"]]
    if extra: return {"status": "rejected", "problems": [f"tool ngoai spec: {extra}"], "delegation": d.id}
    reg = registry(delay)
    belt = ToolBelt([Tool(t, reg[t]) for t in d.tools])            # CHI cac tool duoc cap
    tr = parent.child(spec["name"], role="subagent") if parent else Trace(spec["name"], role="subagent")
    tr.phase("delegated")
    if parent: parent.emit("delegate", input=d.goal, to=spec["name"], delegation=d.id, child_trace=tr.trace_id)
    sc = d.stop_conditions
    res = run_agent(llm or LLMS[d.subagent](), belt, d.goal, Limits(sc["max_turns"], sc["max_tokens"], sc["max_seconds"]), tr, system=spec["prompt"])
    out = {"delegation": d.id, "subagent": spec["name"], "trace_id": tr.trace_id, "stop": res.stop.value, "tokens": res.tokens, "turns": res.turns}
    if not res.ok:
        out.update(status="incomplete", problems=[f"dung som: {res.stop.value}"]); return out
    try: payload = json.loads(res.final)
    except Exception: out.update(status="invalid", problems=["output khong phai JSON"]); return out
    errs = validate_result(payload, d.output_schema)
    out.update(status="invalid" if errs else "ok", problems=errs, result=payload)
    if parent: parent.emit("delegate_result", output=json.dumps({"status": out["status"], "summary": payload.get("summary")}, ensure_ascii=False), delegation=d.id, tokens=res.tokens)
    return out


def run_many(items, parent=None, delay=0.0):
    """items: list Delegation. Song song CHI cac viec doc lap; viec co depends_on chay sau, tuan tu."""
    indep = [d for d in items if not d.depends_on]
    dep = [d for d in items if d.depends_on]
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=max(1, len(indep))) as ex:
        results = list(ex.map(lambda d: run_subagent(d, parent, delay), indep))
    for d in dep:
        results.append(run_subagent(d, parent, delay))
    return results, time.perf_counter() - t0, {"parallel": [d.id for d in indep], "sequential": [d.id for d in dep]}


def standard_delegations():
    sa = {"required": ["cause", "first_error_ts", "affected_path", "error_count", "confidence", "summary", "evidence"], "types": {"error_count": "int", "evidence": "list"}}
    sb = {"required": ["groups", "ungrouped", "confidence", "summary", "evidence"], "types": {"groups": "list", "evidence": "list"}}
    stop = {"max_turns": 5, "max_tokens": 4000, "max_seconds": 30}
    return (Delegation("D-001", "Tim nguyen nhan cac loi 5xx trong log hom nay", {"allowed": ["fixtures/access.jsonl", "fixtures/server.jsonl"], "forbidden": ["ghi file", "doc issue"]},
                       {"window": "2026-12-30T14:00-14:10"}, ["search_access", "search_server"], sa, stop, subagent="log-analyst"),
            Delegation("D-002", "Gom cac issue nguoi dung bao cung chu de", {"allowed": ["fixtures/issues.json"], "forbidden": ["doc log", "ghi"]},
                       {"day": "2026-12-30"}, ["list_issues"], sb, stop, subagent="issue-correlator"))
