"""Routing & orchestration (O01). Thu router don gian truoc; orchestrator chia viec cho toi da MAX_WORKERS worker."""
import json, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
A = HERE.parent
for p in (A, A / "A07_subagents", A / "M02_delegation"):
    sys.path.insert(0, str(p))
from core.delegation import validate_result
from core.loop import Limits, run_agent
from core.tools import Tool, ToolBelt
from core.trace import Trace
import subagent as SUB
from dq_worker import dq_delegation, dq_llm, scan_flights
from verify import verify_evidence

MAX_WORKERS = 3                      # TRAN CUNG trong code, khong phai trong prompt
KEYWORDS = {"log": r"500|5xx|loi|log|cham", "issue": r"phan nan|nguoi dung", "data": r"chua xac dinh|trung|so lieu|sai"}
ORDER = ["log", "issue", "data"]


def detect(text, keywords=KEYWORDS, order=ORDER):
    t = text.lower()
    return [f for f in order if re.search(keywords[f], t)]


def _run_sub(delegation, parent, delay, llm=None):
    r = SUB.run_subagent(delegation, parent, delay, llm=llm)
    r["ev_ok"] = verify_evidence(r["result"])[0] if r.get("result") else False
    return r


def worker_log(parent, delay): return _run_sub(SUB.standard_delegations()[0], parent, delay)
def worker_issue(parent, delay): return _run_sub(SUB.standard_delegations()[1], parent, delay)
def worker_data(parent, delay):
    d = dq_delegation()
    # data-quality dung tool rieng: chay bang vong lap chung, cung hop dong/validator
    tr = parent.child("data-quality", role="subagent"); tr.phase("delegated")
    parent.emit("delegate", input=d.goal, to="data-quality", delegation=d.id, child_trace=tr.trace_id)
    belt = ToolBelt([Tool("scan_flights", lambda: scan_flights(delay))])
    res = run_agent(dq_llm(), belt, d.goal, Limits(**d.stop_conditions), tr)
    out = {"delegation": d.id, "subagent": "data-quality", "trace_id": tr.trace_id, "stop": res.stop.value, "tokens": res.tokens, "turns": res.turns}
    try: payload = json.loads(res.final)
    except Exception: return {**out, "status": "invalid", "problems": ["khong phai JSON"], "ev_ok": False}
    errs = validate_result(payload, d.output_schema)
    out.update(status="invalid" if errs else "ok", problems=errs, result=payload); out["ev_ok"] = verify_evidence(payload)[0] if not errs else False
    return out


WORKERS = {"log": worker_log, "issue": worker_issue, "data": worker_data}


def finish_root(parent, reason="end_turn", **kw):
    """Run goc cua orchestrator/router tu phat su kien stop (de log/dashboard biet da ket thuc)."""
    if parent.parent_id is None and not any(e["type"] == "stop" for e in parent.events): parent.emit("stop", reason=reason, **kw)


def found_facets(results):
    """Cham: facet nao DA tim thay dung (theo du lieu goc) va co bang chung kiem chung duoc."""
    ok = set()
    r = results.get("log")
    if r and r["status"] == "ok" and r["ev_ok"] and r["result"]["affected_path"] == "/api/stats/by-country" and "locked" in r["result"]["cause"]: ok.add("log")
    r = results.get("issue")
    if r and r["status"] == "ok" and r["ev_ok"] and {"I-101", "I-102", "I-105"} <= set(sum([g["issue_ids"] for g in r["result"]["groups"]], [])): ok.add("issue")
    r = results.get("data")
    if r and r["status"] == "ok" and r["ev_ok"]:
        f = {x["type"]: x["count"] for x in r["result"]["findings"]}
        if f.get("unknown_country") == 9 and f.get("duplicate") == 4: ok.add("data")
    return ok


def summarize(mode, incident, results, t0, extra=None):
    got = found_facets(results); need = set(incident["needs"])
    out = {"mode": mode, "incident": incident["id"], "workers": sorted(results), "n_workers": len(results),
           "coverage": len(got & need) / len(need), "found": sorted(got), "needs": sorted(need),
           "tokens": sum(r["tokens"] for r in results.values() if "tokens" in r), "wall_s": round(time.perf_counter() - t0, 3), "results": results}
    out.update(extra or {}); return out


def run_router(incident, parent, delay=0.0):
    """Routing don gian: 1 tu khoa -> DUNG 1 worker (facet khop dau tien)."""
    t0 = time.perf_counter(); fac = detect(incident["text"])
    parent.decision("route", ORDER, fac[0] if fac else "none", f"tu khoa khop: {fac}", tokens=0)
    res = {fac[0]: WORKERS[fac[0]](parent, delay)} if fac else {}
    out = summarize("router", incident, res, t0); finish_root(parent); return out


def run_orchestrator(incident, parent, delay=0.0, workers=None, keywords=None, order=None, max_workers=MAX_WORKERS):
    t0 = time.perf_counter(); workers = workers or WORKERS
    plan = detect(incident["text"], keywords or KEYWORDS, order or ORDER)
    cap = min(max_workers, MAX_WORKERS)                                  # khong the vuot tran cung
    run_f, deferred = plan[:cap], plan[cap:]
    parent.decision("chia viec", plan, run_f, f"{len(plan)} facet khop, tran {cap} worker; hoan lai: {deferred}", tokens=0, evidence={"deferred": deferred})
    if not run_f:
        finish_root(parent); return summarize("orchestrator", incident, {}, t0, {"deferred": deferred, "status": "no_plan"})
    with ThreadPoolExecutor(max_workers=cap) as ex:
        outs = list(ex.map(lambda f: (f, workers[f](parent, delay)), run_f))
    out = summarize("orchestrator", incident, dict(outs), t0, {"deferred": deferred, "status": "ok"}); finish_root(parent); return out


def load_incidents(): return [json.loads(l) for l in (HERE / "incidents.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
