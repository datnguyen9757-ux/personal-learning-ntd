"""Gom log JSONL cua moi agent/subagent/orchestrator -> data.json (thong ke) + events.json (chi tiet tung run, co input/output da che bi mat)
+ dashboard.html (doc lap, nhung san du lieu). Chay: python build.py [thu_muc_runs]"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE.parent / "runs"
PARTIAL = {"max_turns", "max_tokens", "timeout", "tool_error_limit", "model_max_tokens"}
BLOCKED = {"blocked", "needs_approval"}
FAILED = {"refusal", "llm_error", "unknown_stop"}


def status_of(stop, evs):
    if any(e["type"] == "decision" and e.get("what") in ("ket qua", "kết quả") and e.get("chosen") == "partial" for e in evs): return "partial"
    if stop in PARTIAL: return "partial"
    if stop in BLOCKED: return "blocked"
    if stop in FAILED: return "failed"
    return "ok" if stop else "unfinished"


def load(dir_):
    events, skipped, bad = [], [], []
    for f in sorted(Path(dir_).glob("*.jsonl")):
        n = 0
        for ln, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip(): continue
            try: e = json.loads(line)
            except ValueError: bad.append(f"{f.name}:{ln}"); continue            # dem va BAO, khong nuot im lang
            if "trace_id" not in e: skipped.append(f.name); break           # vd blocked.jsonl cua hook: khac dinh dang
            e["_src"] = f.stem; events.append(e); n += 1
    return events, sorted(set(skipped)), bad


def build(dir_=RUNS):
    events, skipped, bad = load(dir_)
    by = {}
    for e in events: by.setdefault((e["_src"], e["trace_id"]), []).append(e)
    runs, ev_map, decisions, tools = [], {}, [], {}
    by_agent, by_phase, stops = {}, {}, {}
    for (src, tid), evs in by.items():
        evs.sort(key=lambda e: e["ts"])
        stop = next((e for e in reversed(evs) if e["type"] == "stop"), None)
        turns = [e for e in evs if e["type"] == "llm_turn"]
        tok = sum(e.get("tokens", 0) for e in turns); billed = sum(e.get("ctx_tokens", 0) + e.get("tokens", 0) for e in turns)
        agent = evs[0]["agent"]; st = status_of(stop["reason"] if stop else None, evs)
        phases = {}
        for e in turns:
            p = phases.setdefault(e["phase"], {"tokens": 0, "billed": 0, "turns": 0}); p["tokens"] += e.get("tokens", 0); p["billed"] += e.get("ctx_tokens", 0) + e.get("tokens", 0); p["turns"] += 1
        calls = [e for e in evs if e["type"] == "tool_call"]
        run = {"key": f"{src}:{tid}", "trace_id": tid, "run_id": evs[0].get("run_id", tid), "parent_id": evs[0].get("parent_id"), "agent": agent, "role": evs[0].get("role") or next((e.get("role") for e in evs if e["type"] == "run_start"), None),
               "source": src, "turns": len(turns), "tokens": tok, "billed": billed, "latency_ms": sum(e.get("latency_ms", 0) for e in evs if e["type"] in ("llm_turn", "tool_call")),
               "stop_reason": stop["reason"] if stop else None, "status": st, "n_events": len(evs), "tools": [c["tool"] for c in calls],
               "n_decisions": sum(e["type"] == "decision" for e in evs), "phases": phases, "n_retries": sum(1 for e in evs if e["type"] == "retry" and e.get("retry")),
               "t_start": evs[0]["ts"]}
        runs.append(run)
        ev_map[run["key"]] = [{k: v for k, v in e.items() if k != "_src"} for e in evs]
        since = 0
        for e in evs:                                    # token cua 'cua so' truoc moi quyet dinh: tinh tu quyet dinh/giai doan truoc
            if e["type"] == "llm_turn": since += e.get("tokens", 0)
            if e["type"] == "decision":
                decisions.append({"run": run["key"], "trace_id": tid, "agent": agent, "source": src, "ts": e["ts"], "phase": e["phase"], "what": e.get("what"), "options": e.get("options"),
                                  "chosen": e.get("chosen"), "reason": e.get("reason"), "evidence": e.get("evidence"), "tokens_decl": e.get("tokens", 0), "tokens_window": since})
                since = 0
        for c in calls:
            t = tools.setdefault(c["tool"], {"tool": c["tool"], "calls": 0, "errors": 0, "blocked": 0, "ms": 0}); t["calls"] += 1; t["ms"] += c.get("latency_ms", 0)
            t["errors"] += 0 if c.get("ok") else 1; t["blocked"] += 1 if c.get("blocked") else 0
        gk = "case-run (A08)" if __import__("re").match(r"^[ER]\d+:", agent) else agent.split(":")[0]
        a = by_agent.setdefault(gk, {"agent": gk, "runs": 0, "tokens": 0, "billed": 0})
        a["runs"] += 1; a["tokens"] += tok; a["billed"] += billed
        for p, v in phases.items():
            q = by_phase.setdefault(p, {"phase": p, "tokens": 0, "billed": 0, "turns": 0, "runs": 0}); q["tokens"] += v["tokens"]; q["billed"] += v["billed"]; q["turns"] += v["turns"]; q["runs"] += 1
        stops[run["stop_reason"] or "(chua ket thuc)"] = stops.get(run["stop_reason"] or "(chua ket thuc)", 0) + 1
    for t in tools.values(): t["avg_ms"] = round(t["ms"] / t["calls"], 1) if t["calls"] else 0; del t["ms"]
    roots = [r for r in runs if not r["parent_id"]]
    st_count = {}
    for r in runs: st_count[r["status"]] = st_count.get(r["status"], 0) + 1
    data = {"generated": __import__("time").strftime("%Y-%m-%dT%H:%M:%S"), "sources": sorted({r["source"] for r in runs}), "skipped_files": skipped, "bad_lines": bad,
            "summary": {"runs": len(runs), "root_runs": len(roots), "events": len(events), "tokens": sum(r["tokens"] for r in runs), "billed": sum(r["billed"] for r in runs),
                        "decisions": len(decisions), "tool_calls": sum(t["calls"] for t in tools.values()), "blocked": sum(t["blocked"] for t in tools.values()),
                        "retries": sum(r["n_retries"] for r in runs), "status": st_count, "stops": dict(sorted(stops.items(), key=lambda kv: -kv[1]))},
            "by_agent": sorted(by_agent.values(), key=lambda x: -x["billed"])[:40], "by_phase": sorted(by_phase.values(), key=lambda x: -x["billed"]),
            "tools": sorted(tools.values(), key=lambda x: -x["calls"]), "decisions": decisions, "runs": sorted(runs, key=lambda r: (r["source"], r["t_start"]))}
    return data, ev_map


def write_all(dir_=RUNS, out=HERE):
    data, ev = build(dir_)
    (out / "data.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    (out / "events.json").write_text(json.dumps(ev, ensure_ascii=False), encoding="utf-8")
    js = (out / "dashboard.js").read_text(encoding="utf-8")
    html = ('<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Agent Dashboard</title></head><body style="margin:0;background:#f8fafc">'
            '<div id="root"></div><script>' + js + '</script><script>const DATA=' + json_script(data) + ',EVENTS=' + json_script(ev) +
            ';renderDashboard(document.getElementById("root"),DATA,{getEvents:k=>Promise.resolve(EVENTS[k]||[])});</script></body></html>')
    (out / "dashboard.html").write_text(html, encoding="utf-8")
    return data, ev


def json_script(o): return json.dumps(o, ensure_ascii=False).replace("</", "<\\/")


if __name__ == "__main__":
    d, e = write_all(Path(sys.argv[1]) if len(sys.argv) > 1 else RUNS)
    print(json.dumps(d["summary"], ensure_ascii=False, indent=1))
