"""API admin cho agent/orchestrator: chạy phân tích sự cố, xem báo cáo, thống kê trace. Mọi đường dẫn /api/admin/* đã bị auth chặn với user thường.

Chạy orchestrator trong thread nền (trả 202 + run_id ngay); mọi sự kiện của agent/worker/tool/quyết định đi vào khung hoạt động qua Trace.listeners.
"""
import json, sys, threading, time, uuid
from pathlib import Path
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from . import activity, config

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from agents.core.trace import Trace                       # noqa: E402
from orchestrator import orchestrator as ORCH, trace_stats  # noqa: E402
from agents.workers import llm_info  # noqa: E402

router = APIRouter()
TRACE_DIR = lambda: config.LOG_DIR / "agent-traces"
REPORT_DIR = lambda: config.LOG_DIR / "orchestrator-runs"
_runs: dict[str, dict] = {}; _lock = threading.Lock(); _MAX_PARALLEL = 1; _running = threading.Semaphore(_MAX_PARALLEL)


def _on_event(ev: dict):
    """Trace event -> khung hoạt động (dịch sang ngôn ngữ dễ hiểu)."""
    t, a = ev["type"], ev["agent"]
    base = dict(agent=a, trace_id=ev["trace_id"])
    if t == "run_start": activity.publish("agent", f"{a} bắt đầu ({ev.get('role', 'agent')})", "info", **base)
    elif t == "delegate": activity.publish("agent", f"{a} giao việc cho {ev.get('to')}", "info", detail=ev.get("input"), **base)
    elif t == "skill": activity.publish("skill", f"{a} nạp skill '{ev.get('skill')}'", "info", detail=ev.get("input"), **base)
    elif t == "llm_turn": activity.publish("agent", f"{a}: model lượt {ev.get('turn')}", "error" if ev.get("error") else "info", tokens=ev.get("tokens"), detail=str(ev.get("output", ""))[:160], **base)
    elif t == "tool_call": activity.publish("tool", f"{a} chạy tool {ev.get('tool')}", "ok" if ev.get("ok") else "error", ms=ev.get("latency_ms"), detail=str(ev.get("input", ""))[:200], **base)
    elif t == "decision": activity.publish("decision", f"{a} quyết định «{ev.get('what')}» → {ev.get('chosen')}", "info", detail=ev.get("reason"), tokens=ev.get("tokens"), **base)
    elif t == "verify": activity.publish("agent", f"{a}: kiểm chứng bằng chứng", "ok" if ev.get("ok") else "error", detail="; ".join(ev.get("problems") or []) or ev.get("input"), **base)
    elif t == "retry": activity.publish("agent", f"{a}: thử lại {ev.get('label')} (lần {ev.get('attempt')})", "warn", detail=ev.get("reason"), **base)
    elif t == "stop": activity.publish("agent", f"{a} dừng: {ev.get('reason')}", "ok" if ev.get("reason") == "end_turn" else "warn", detail=ev.get("detail"), tokens=ev.get("tokens_total"), **base)


if _on_event not in Trace.listeners: Trace.listeners.append(_on_event)


class RunIn(BaseModel):
    incident: str = Field(min_length=3, max_length=1000)


@router.post("/api/admin/orchestrator/run", status_code=202)
def run_orchestrator(b: RunIn):
    if not _running.acquire(blocking=False): raise HTTPException(409, "Đang có một lần chạy orchestrator khác.")
    rid = uuid.uuid4().hex[:10]
    with _lock: _runs[rid] = {"id": rid, "status": "running", "incident": b.incident, "started": time.time()}

    def job():
        sp = activity.begin("job", "Orchestrator phân tích sự cố", detail=b.incident[:160], run=rid)
        try:
            rep = ORCH.run(b.incident, sink=TRACE_DIR() / "orchestrator.jsonl")
            REPORT_DIR().mkdir(parents=True, exist_ok=True); (REPORT_DIR() / f"{rid}.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
            with _lock: _runs[rid].update(status=rep["status"], report=rep)
            activity.end(sp, "ok" if rep["status"] == "ok" else "warn", detail=rep["summary"][:300], tokens=rep["tokens"])
        except Exception as e:  # noqa
            with _lock: _runs[rid].update(status="error", error=f"{type(e).__name__}: {e}")
            activity.end(sp, "error", detail=f"{type(e).__name__}: {e}")
        finally: _running.release()
    threading.Thread(target=job, name=f"orchestrator-{rid}", daemon=True).start()
    return {"accepted": True, "run_id": rid}


@router.get("/api/admin/orchestrator/llm")
def get_llm():
    """Chế độ model của worker: claude (Claude Agent SDK) hoặc deepseek. Không bao giờ trả khóa."""
    return llm_info()


@router.get("/api/admin/orchestrator/runs")
def list_runs():
    with _lock: items = [{k: v for k, v in r.items() if k != "report"} | ({"tokens": r["report"]["tokens"], "facets": r["report"]["facets"]} if "report" in r else {}) for r in _runs.values()]
    return {"items": sorted(items, key=lambda r: -r["started"])}


@router.get("/api/admin/orchestrator/runs/{rid}")
def get_run(rid: str):
    with _lock: r = _runs.get(rid)
    if r is None: raise HTTPException(404, "Không có lần chạy này (chỉ giữ trong bộ nhớ; báo cáo cũ nằm ở logs/orchestrator-runs/).")
    return r


@router.get("/api/admin/agent-stats")
def agent_stats():
    d = TRACE_DIR()
    if not d.exists() or not list(d.glob("*.jsonl")): return {"empty": True}
    data, _ = trace_stats.build(d); return data


@router.get("/api/admin/agent-stats/events")
def agent_events(key: str = Query(..., max_length=80)):
    d = TRACE_DIR()
    if not d.exists(): raise HTTPException(404)
    _, ev = trace_stats.build(d)
    if key not in ev: raise HTTPException(404, "Không có trace này.")
    return ev[key]
