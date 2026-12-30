"""Planning & state (A02). Ke hoach + tien do luu ra file; dung giua chung tiep tuc tu checkpoint.
CLI:  python planning_state.py run --work DIR [--stop-after N] [--crash-at STEP_ID]"""
import argparse, hashlib, json, os, shutil, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.llm import ScriptedLLM, Response, ToolCall
from core.loop import Limits, run_agent
from core.tools import Tool, ToolBelt
from core.trace import Trace

OLD, NEW = "fetch_flights", "load_flights"
GOAL = f"Refactor: doi ten ham {OLD} -> {NEW} tren moi file .py cua du an"


def atomic_write(path, text):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)          # checkpoint khong bao gio ghi do


def make_plan(work: Path, trace):
    """Lap ke hoach: 1 buoc / 1 file con chua ten cu. Ghi plan.md + state.json."""
    trace.phase("plan")
    files = sorted(p.name for p in work.glob("*.py") if OLD in p.read_text(encoding="utf-8"))
    trace.decision("chia buoc", ["1 buoc toan bo", "1 buoc / file"], "1 buoc / file",
                   f"{len(files)} file bi anh huong; moi file la mot checkpoint nho de resume", evidence=files)
    state = {"goal": GOAL, "goal_hash": hashlib.sha1(GOAL.encode()).hexdigest()[:8], "created": time.strftime("%Y-%m-%dT%H:%M:%S"),
             "steps": [{"id": f"S{i+1}", "file": f, "status": "pending", "attempts": 0, "result": None} for i, f in enumerate(files)]}
    save(work, state)
    return state


def save(work, state):
    atomic_write(work / "state.json", json.dumps(state, ensure_ascii=False, indent=2))
    mark = {"done": "x", "running": "~", "pending": " ", "failed": "!"}
    lines = [f"# Ke hoach", f"Muc tieu: {state['goal']}", "", "| | Buoc | File | Trang thai | Lan thu |", "|---|---|---|---|---|"]
    for s in state["steps"]:
        lines.append(f"| [{mark[s['status']]}] | {s['id']} | {s['file']} | {s['status']} | {s['attempts']} |")
    done = sum(s["status"] == "done" for s in state["steps"])
    lines += ["", f"Tien do: {done}/{len(state['steps'])}"]
    atomic_write(work / "plan.md", "\n".join(lines))


def exec_step(work: Path, step, trace, crash_at=None):
    def replace_in_file(path, old, new):
        if step["id"] == crash_at:
            raise KeyboardInterrupt("mo phong tien trinh bi giet giua buoc")
        p = work / path
        s = p.read_text(encoding="utf-8")
        p.write_text(s.replace(old, new), encoding="utf-8")   # idempotent
        return f"{path}: da thay {s.count(old)} cho"
    belt = ToolBelt([Tool("replace_in_file", replace_in_file, readonly=False)])
    llm = ScriptedLLM([Response(tool_calls=[ToolCall("replace_in_file", {"path": step["file"], "old": OLD, "new": NEW})], stop="tool_use"),
                       Response(text=f"xong {step['file']}")])
    return run_agent(llm, belt, f"{step['id']}: {GOAL} (file {step['file']})", Limits(max_turns=4), trace)


def run(work: Path, stop_after=None, crash_at=None, log=print):
    trace = Trace("planner", work / "trace.jsonl" if False else None)
    state_p = work / "state.json"
    if state_p.exists():
        state = json.loads(state_p.read_text(encoding="utf-8"))
        assert state["goal_hash"] == hashlib.sha1(GOAL.encode()).hexdigest()[:8], "muc tieu da doi, khong resume"
        log(f"RESUME tu checkpoint: {[ (s['id'], s['status']) for s in state['steps'] ]}")
    else:
        state = make_plan(work, trace)
        log(f"PLAN moi: {[s['id'] + ':' + s['file'] for s in state['steps']]}")
    executed = 0
    for s in state["steps"]:
        if s["status"] == "done":
            log(f"  bo qua {s['id']} (da done)"); continue
        s["status"], s["attempts"] = "running", s["attempts"] + 1
        save(work, state)                              # checkpoint TRUOC khi lam
        trace.phase(f"step-{s['id']}")
        res = exec_step(work, s, trace, crash_at)
        s["status"], s["result"] = ("done", res.final) if res.ok else ("failed", res.detail)
        save(work, state)                              # checkpoint SAU khi lam
        executed += 1
        log(f"  {s['id']} {s['file']} -> {s['status']} (token {res.tokens})")
        if stop_after is not None and executed >= stop_after:
            log(f"DUNG GIUA CHUNG sau {executed} buoc (mo phong gian doan)"); return "interrupted", state
    return "complete", state


def prepare(work: Path):
    if work.exists(): shutil.rmtree(work)
    shutil.copytree(Path(__file__).parent / "fixture_src", work)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["run", "prepare"]); ap.add_argument("--work", required=True)
    ap.add_argument("--stop-after", type=int); ap.add_argument("--crash-at")
    a = ap.parse_args(); w = Path(a.work)
    if a.cmd == "prepare": prepare(w); print("prepared", w)
    else:
        status, _ = run(w, a.stop_after, a.crash_at); print("STATUS:", status)
