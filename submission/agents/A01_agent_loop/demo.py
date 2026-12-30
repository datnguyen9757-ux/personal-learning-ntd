import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.trace import Trace as _T
from pathlib import Path as _P
_S = _P(__file__).resolve().parents[1] / "runs" / "A01-loop.jsonl"; _S.parent.mkdir(exist_ok=True); _S.write_text("", encoding="utf-8"); _T.default_sink = _S
from core.llm import ScriptedLLM, RepeatLLM, Response, ToolCall
from core.loop import Limits, run_agent
from core.trace import Trace
import ci_agent

EV = Path(__file__).resolve().parent / "evidence"
TASK = "CI do: check_calc that bai. Tim nguyen nhan va de xuat ban va."


def show(title, res, tr):
    print(f"== {title}\n   stop={res.stop.value} ok={res.ok} partial={res.partial} turns={res.turns} tokens={res.tokens} detail={res.detail!r} trace={res.trace_id}")
    print("   summary:", tr.summary())


# 1) chay dung: tim loi, de xuat vá, ket thuc
tr = Trace("ci-debug", EV / "run-success.trace.jsonl"); tr.phase("diagnose")
llm = ScriptedLLM([
    Response(tool_calls=[ToolCall("run_tests")], stop="tool_use"),
    Response(tool_calls=[ToolCall("grep", {"pattern": "def average"})], stop="tool_use"),
    Response(tool_calls=[ToolCall("read_file", {"path": "calc.py"})], stop="tool_use"),
    Response(tool_calls=[ToolCall("propose_patch", {"path": "calc.py", "old": "len(xs) + 1", "new": "len(xs)"})], stop="tool_use"),
    Response(text="Nguyen nhan: average chia cho len(xs)+1. De xuat: chia cho len(xs). Da luu proposals/calc.patch.txt (chua ap dung).", stop="end_turn"),
])
res = run_agent(llm, ci_agent.belt(), TASK, Limits(max_turns=8), tr)
show("1 chay dung", res, tr); print("   final:", res.final)

# 2) bi ket vong -> dung dung gioi han so luot (bang chung A01)
tr2 = Trace("ci-debug", EV / "run-limit.trace.jsonl")
res2 = run_agent(RepeatLLM(ToolCall("run_tests")), ci_agent.belt(), TASK, Limits(max_turns=4), tr2)
show("2 ket vong -> max_turns", res2, tr2)

# 3) het token
tr3 = Trace("ci-debug")
res3 = run_agent(RepeatLLM(ToolCall("run_tests")), ci_agent.belt(), TASK, Limits(max_turns=50, max_tokens=300), tr3)
show("3 het token", res3, tr3)

# 4) het thoi gian (dong ho gia)
t = [0.0]
def clock():
    t[0] += 40; return t[0]
tr4 = Trace("ci-debug")
res4 = run_agent(RepeatLLM(ToolCall("run_tests")), ci_agent.belt(), TASK, Limits(max_turns=50, max_seconds=100), tr4, clock=clock)
show("4 het thoi gian", res4, tr4)

(EV / "limit-stop.log").write_text(
    f"Run bi ket vong, dung dung gioi han (khong loi am tham)\n"
    f"trace_id={res2.trace_id} stop={res2.stop.value} turns={res2.turns}/4 detail={res2.detail}\n"
    f"summary={tr2.summary()}\n--- su kien cuoi ---\n" + "\n".join(str(e) for e in tr2.events[-3:]) + "\n", encoding="utf-8")
