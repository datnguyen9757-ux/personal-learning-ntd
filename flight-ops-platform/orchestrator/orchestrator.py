"""Orchestrator sản phẩm: mô tả sự cố -> kế hoạch (facet) -> worker song song (trần cứng) -> retry/ngân sách -> evaluator -> báo cáo.

Quyết định được ghi bằng Trace.decision (what/options/chosen/reason/tokens) nên hiện ở khung hoạt động và dashboard thống kê.
Orchestrator KHÔNG thực thi hành động có hiệu lực: phần `suggested_actions` chỉ là đề xuất cho admin.
"""
import json, re, time, unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from agents.core.trace import Trace
from agents.workers import llm_info, run_worker

MAX_WORKERS = 3                  # trần cứng trong code, không phụ thuộc prompt
MAX_ATTEMPTS = 2                 # tối đa 2 lần/worker (1 lần retry khi lỗi/ không hợp lệ)
TOKEN_BUDGET = 12_000            # ngân sách token cho cả lần chạy
# Có ranh giới từ (\b) cho mọi từ khóa: không để "hong" khớp nhầm trong "khong" (lỗi do eval P05 phát hiện).
KEYWORDS = {"log-analyst": r"\b(5\d\d|loi|log|cham|timeout|crash|treo|hong|locked|exception)\b",
            "issue-correlator": r"\b(phan nan|nguoi dung|issue|bao loi|khach|ho tro|bao cao)\b",
            "data-quality": r"\b(so lieu|du lieu|sai|trung|thieu|chua xac dinh|quoc gia|khong khop|chat luong|bao cao thong ke)\b"}
ORDER = ["log-analyst", "issue-correlator", "data-quality"]


def _norm(t: str) -> str:
    return unicodedata.normalize("NFD", t.lower().replace("đ", "d")).encode("ascii", "ignore").decode()


def plan(text: str) -> list[str]:
    t = _norm(text)
    return [w for w in ORDER if re.search(KEYWORDS[w], t)]


def _attempt(name, parent, tries):
    last = None
    for n in range(1, MAX_ATTEMPTS + 1):
        try: last = run_worker(name, parent)
        except Exception as e:  # noqa
            last = {"subagent": name, "status": "error", "problems": [f"{type(e).__name__}: {e}"], "tokens": 0, "ev_ok": False, "stop": "exception"}
        tries[name] = n
        if last["status"] == "ok": return last
        if n < MAX_ATTEMPTS: parent.emit("retry", label=f"worker:{name}", attempt=n, outcome=last["status"], reason="; ".join(last.get("problems", []))[:200])
    return last


def evaluate(results: dict) -> list[dict]:
    """Rule độc lập (không phụ thuộc nhau): E1 hợp lệ, E2 bằng chứng kiểm chứng được, E3 không bị chặn/cắt giữa chừng."""
    out = []
    for n, r in results.items():
        out.append({"worker": n, "E1_valid": "result" in r, "E2_evidence_verified": bool(r.get("ev_ok")), "E3_completed": r.get("stop") == "end_turn"})
    return out


def run(incident: str, sink: Path | None = None, budget: int = TOKEN_BUDGET) -> dict:
    t0 = time.perf_counter()
    if sink: Trace.default_sink = Path(sink)
    root = Trace("orchestrator", role="orchestrator"); root.phase("plan")
    facets = plan(incident)
    cap = min(MAX_WORKERS, len(facets))
    root.decision("chia việc", ORDER, facets, f"{len(facets)} facet khớp từ khóa trong mô tả; trần {MAX_WORKERS} worker song song", tokens=0, evidence={"incident": incident[:200]})
    if not facets:
        root.decision("kết quả", ["ok", "escalate"], "escalate", "không khớp facet nào: cần admin mô tả rõ hơn (lỗi/log, phàn nàn người dùng, số liệu sai…)")
        root.emit("stop", reason="end_turn", detail="no_plan")
        return {"llm": llm_info(), "run_id": root.run_id, "trace_id": root.trace_id, "status": "escalate", "incident": incident, "facets": [], "results": {}, "evaluation": [], "tokens": 0,
                "summary": "Không xác định được hướng phân tích từ mô tả. Hãy nêu rõ hiện tượng (lỗi, chậm, người dùng phàn nàn, số liệu sai).", "suggested_actions": [], "wall_s": round(time.perf_counter() - t0, 2)}
    root.phase("fanout"); tries: dict = {}
    est = 1300 * len(facets)                                      # ước tính 1 worker ~1300 token (đo từ các lần chạy trước)
    admitted = facets if est <= budget else facets[: max(1, budget // 1300)]
    root.decision("admit theo ngân sách", facets, admitted, f"ước tính {est} token vs ngân sách {budget}", tokens=0)
    with ThreadPoolExecutor(max_workers=cap) as ex:
        results = dict(ex.map(lambda f: (f, _attempt(f, root, tries)), admitted))
    root.phase("evaluate"); ev = evaluate(results)
    bad = [e["worker"] for e in ev if not (e["E1_valid"] and e["E2_evidence_verified"] and e["E3_completed"])]
    tokens = sum(r.get("tokens", 0) for r in results.values())
    status = "ok" if not bad and len(admitted) == len(facets) else "partial"
    root.decision("kết quả", ["ok", "partial", "escalate"], status, ("tất cả worker hợp lệ, bằng chứng kiểm chứng được" if status == "ok" else f"cần xem lại: {bad or 'facet bị hoãn do ngân sách'}"), tokens=0, evidence={"tries": tries})
    actions = _suggest(results)
    summary = " | ".join(f"[{n}] {r['result']['summary']}" for n, r in results.items() if r.get("result")) or "Không worker nào trả kết quả hợp lệ"
    root.emit("stop", reason="end_turn", detail=status, tokens_total=tokens)
    rep = {"llm": llm_info(), "run_id": root.run_id, "trace_id": root.trace_id, "status": status, "incident": incident, "facets": facets, "admitted": admitted, "deferred": [f for f in facets if f not in admitted],
           "results": {n: {k: v for k, v in r.items() if k != "messages"} for n, r in results.items()}, "evaluation": ev, "tries": tries, "tokens": tokens, "budget": budget,
           "summary": summary, "suggested_actions": actions, "wall_s": round(time.perf_counter() - t0, 2)}
    return rep


def _suggest(results) -> list[str]:
    a = []
    lg = (results.get("log-analyst") or {}).get("result")
    if lg and lg.get("affected_path"): a.append(f"Xem log và mã nguồn của {lg['affected_path']} ({lg['cause']}); cân nhắc dừng job đồng bộ nếu đang chạy.")
    ic = (results.get("issue-correlator") or {}).get("result")
    if ic and ic["groups"]: a.append(f"Gộp {ic['groups'][0]['count']} issue ở '{ic['groups'][0]['page']}' thành một và phản hồi người báo.")
    dq = (results.get("data-quality") or {}).get("result")
    if dq:
        for f in dq["findings"]:
            if f["count"]: a.append(f"Rà soát {f['count']} bản ghi '{f['type']}' (ví dụ id {f['ids'][0] if f['ids'] else '-'}) trước khi dùng cho báo cáo.")
    return a
