"""Doc JSONL su kien -> bang tom tat moi lan chay + file trace tung run (A08)."""
import json
from pathlib import Path


def load(path):
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def runs(events):
    by = {}
    for e in events: by.setdefault(e["trace_id"], []).append(e)
    out = []
    for tid, ev in by.items():
        stop = next((e for e in reversed(ev) if e["type"] == "stop"), None)
        out.append({"trace_id": tid, "agent": ev[0]["agent"], "role": ev[0].get("role"), "parent_id": ev[0].get("parent_id"),
                    "turns": sum(e["type"] == "llm_turn" for e in ev),
                    "tools": [e["tool"] for e in ev if e["type"] == "tool_call"],
                    "tokens": sum(e.get("tokens", 0) for e in ev if e["type"] == "llm_turn"),
                    "latency_ms": sum(e.get("latency_ms", 0) for e in ev if e["type"] in ("llm_turn", "tool_call")),
                    "stop_reason": stop["reason"] if stop else None, "has_stop": stop is not None, "events": ev})
    return out


def run_md(r):
    L = [f"# Trace {r['trace_id']} ({r['agent']})", "", f"- turns={r['turns']} tokens={r['tokens']} latency_ms={r['latency_ms']} stop_reason=**{r['stop_reason']}**", "",
         "| ts | su kien | tool | token | do tre ms | ghi chu |", "|---|---|---|---|---|---|"]
    for e in r["events"]:
        note = e.get("error") or e.get("reason") or e.get("name") or ""
        if e["type"] == "decision": note = f"{e['what']}: {e['chosen']} ({e['reason']})"
        L.append(f"| {e['ts']} | {e['type']} | {e.get('tool','')} | {e.get('tokens','')} | {e.get('latency_ms','')} | {str(note)[:80]} |")
    return "\n".join(L) + "\n"
