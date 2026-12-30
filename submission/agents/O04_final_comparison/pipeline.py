"""O04: 4 phuong an xu ly su co, cung bo su co, cung do chi phi.
 single      : 1 agent giu moi tool trong MOT ngu canh, goi tuan tu
 router      : tu khoa -> 1 worker (O01)
 orchestrator: luon chia viec song song + retry/budget (O02) + tong hop/cham (O03)
 hybrid      : router truoc; chi bat orchestrator khi >1 facet khop"""
import json, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
A = HERE.parent
for p in (A, A / "O01_routing_orchestration", A / "O02_retries_budgets", A / "O03_evaluator_aggregation", A / "A07_subagents", A / "M02_delegation"):
    sys.path.insert(0, str(p))
from core.llm import Response, ScriptedLLM, ToolCall
from core.loop import Limits, run_agent
from core.tools import Tool, ToolBelt
from core.trace import Trace
import aggregate as G, orchestrator as O, resilient as R, subagent as SUB
from dq_worker import dq_llm, scan_flights
from verify import verify_evidence

MODES = ["single", "router", "orchestrator", "hybrid"]


def run_single(incident, delay=0.0):
    t0 = time.perf_counter(); fac = O.detect(incident["text"]); tr = Trace("single-agent", role="agent"); tr.phase("single")
    reg = SUB.registry(delay)
    belt = ToolBelt([Tool("search_access", reg["search_access"]), Tool("search_server", reg["search_server"]), Tool("list_issues", reg["list_issues"]), Tool("scan_flights", lambda: scan_flights(delay))])
    steps = []
    if "log" in fac: steps += [ToolCall("search_access", {"status_min": 500}), ToolCall("search_server", {"text": "locked"})]
    if "issue" in fac: steps += [ToolCall("list_issues")]
    if "data" in fac: steps += [ToolCall("scan_flights")]
    def final(msgs):
        out = {}
        if "log" in fac: out["log"] = json.loads(SUB.analyst_llm().script[-1](msgs).text)
        if "issue" in fac: out["issue"] = json.loads(SUB.correlator_llm().script[-1](msgs).text)
        if "data" in fac: out["data"] = json.loads(dq_llm().script[-1]([m for m in msgs if m["role"] != "tool" or m["name"] == "scan_flights"]).text)
        return Response(text=json.dumps(out))
    script = [Response(tool_calls=[c], stop="tool_use") for c in steps] + [final]
    res = run_agent(ScriptedLLM(script), belt, incident["text"], Limits(max_turns=12, max_tokens=60000), tr)
    results = {}
    if res.ok:
        for f, payload in json.loads(res.final).items(): results[f] = {"status": "ok", "result": payload, "ev_ok": verify_evidence(payload)[0], "tokens": 0}
    out = O.summarize("single", incident, results, t0); out["tokens"] = 0
    out.update(billed=tr.billed_tokens(), status="ok" if res.ok else "failed", turns=res.turns); return out


def _fin(out, tr, mode, plan=None):
    out["mode"] = mode; out["billed"] = tr.billed_tokens(); return out


def run_mode(mode, incident, delay=0.0, budget_tokens=None):
    if mode == "single": return run_single(incident, delay)
    tr = Trace(mode, role="orchestrator"); tr.phase("run")
    pol = R.RetryPolicy(sleep=lambda s: None)
    if mode == "router": return _fin(O.run_router(incident, tr, delay), tr, "router")
    plan = O.detect(incident["text"])[:O.MAX_WORKERS]
    if mode == "hybrid" and len(plan) <= 1:
        out = O.run_router(incident, tr, delay); out["status"] = "ok"; return _fin(out, tr, "hybrid")
    out = R.run_resilient(incident, tr, delay, policy=pol, budget=R.Budget(budget_tokens) if budget_tokens else None)
    ok_results = {f: r for f, r in out["results"].items()}
    agg = G.aggregate(ok_results, plan, G.good_writer, trace=tr) if ok_results else {"status": "none", "findings": []}
    out["agg_status"] = agg["status"]; out["n_findings"] = len(agg["findings"])
    return _fin(out, tr, mode)


def evaluate_all(delay=0.0, budget_tokens=None):
    rows = []
    for i in O.load_incidents():
        for m in MODES: rows.append({**{k: v for k, v in run_mode(m, i, delay, budget_tokens).items() if k != "results"}, "mode": m})
    return rows


def aggregate_rows(rows, B):
    out = {}
    for m in MODES:
        R_ = [r for r in rows if r["mode"] == m]
        within = [r for r in R_ if r["billed"] <= B]
        out[m] = {"n": len(R_), "coverage": sum(r["coverage"] for r in R_) / len(R_), "full": sum(r["coverage"] == 1 for r in R_),
                  "billed": sum(r["billed"] for r in R_), "within_budget": len(within),
                  "coverage_within": sum(r["coverage"] for r in within) / len(R_),        # coverage tinh tren TOAN BO su co, vuot ngan sach = 0
                  "wall": sum(r["wall_s"] for r in R_), "workers": sum(r["n_workers"] for r in R_)}
    return out


def final_status(out):
    """Trang thai cuoi gui nguoi dung: ok | partial | escalate (khong co ket qua nao -> giao nguoi, khong bia)."""
    if not out.get("found") and not out.get("results"): return "escalate"
    return out.get("status", "ok")
