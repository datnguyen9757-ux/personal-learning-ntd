"""Worker data-quality: quet flights.json tim thieu quoc gia + trung lap. Ket luan tinh tu DU LIEU."""
import json, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from core.delegation import Delegation
from core.llm import Response, ScriptedLLM, ToolCall

FLIGHTS = HERE / "fixtures" / "flights.json"


def scan_flights(delay=0.0):
    time.sleep(delay)
    rows = json.loads(FLIGHTS.read_text(encoding="utf-8"))
    seen, dup = {}, []
    for r in rows:
        k = (r["flight_id"], r["date"])
        if k in seen: dup.append(r["id"])
        seen.setdefault(k, r["id"])
    fid = {r["id"]: r["flight_id"] for r in rows}
    return json.dumps({"total": len(rows), "null_country_ids": [r["id"] for r in rows if r["country"] is None], "duplicate_ids": dup,
                       "flight_of": {str(i): fid[i] for i in ([r["id"] for r in rows if r["country"] is None][:1] + dup[:1])}})


def dq_llm():
    def finish(msgs):
        d = json.loads([m for m in msgs if m["role"] == "tool"][-1]["content"])
        nulls, dups = d["null_country_ids"], d["duplicate_ids"]
        fo = d["flight_of"]
        ev = [{"source": "flights.json", "ref": f"id={nulls[0]}", "excerpt": fo[str(nulls[0])]}] if nulls else []
        ev += [{"source": "flights.json", "ref": f"id={dups[0]}", "excerpt": fo[str(dups[0])]}] if dups else []
        res = {"findings": [{"type": "unknown_country", "count": len(nulls), "ids": nulls}, {"type": "duplicate", "count": len(dups), "ids": dups}],
               "confidence": "high" if ev else "low", "summary": f"{len(nulls)}/{d['total']} dong thieu quoc gia; {len(dups)} dong trung", "evidence": ev or [{"source": "flights.json", "ref": "-", "excerpt": "sach"}]}
        return Response(text=json.dumps(res, ensure_ascii=False))
    return ScriptedLLM([Response(tool_calls=[ToolCall("scan_flights")], stop="tool_use"), finish])


def dq_delegation():
    return Delegation("D-003", "Quet du lieu chuyen bay: thieu quoc gia va trung lap", {"allowed": ["fixtures/flights.json"], "forbidden": ["ghi", "xoa dong"]},
                      {"table": "flights"}, ["scan_flights"],
                      {"required": ["findings", "confidence", "summary", "evidence"], "types": {"findings": "list", "evidence": "list"}},
                      {"max_turns": 4, "max_tokens": 3000, "max_seconds": 30}, subagent="data-quality")
