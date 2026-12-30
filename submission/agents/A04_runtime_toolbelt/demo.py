import shutil, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.llm import ScriptedLLM, Response, ToolCall
from core.loop import run_agent
from core.trace import Trace
import runtime

HERE = Path(__file__).resolve().parent
root = Path(tempfile.mkdtemp()) / "app"
shutil.copytree(HERE.parent / "A01_agent_loop" / "fixture_app", root, ignore=shutil.ignore_patterns("__pycache__"))
PATCH = {"path": "calc.py", "old": "len(xs) + 1", "new": "len(xs)"}
log = []

def p(*a):
    s = " ".join(str(x) for x in a); log.append(s); print(s)

belt, guard = runtime.build("plan", root)
p("[plan] tools:", belt.names())
p("[plan] doc-only:", all(t.readonly for t in belt.tools.values()))
r = run_agent(ScriptedLLM([Response(tool_calls=[ToolCall("apply_patch", PATCH)], stop="tool_use"), Response(text="x")]), belt, "sua loi", trace=Trace("a04"), guard=guard)
p("[plan] model thu apply_patch ->", r.stop.value, "|", r.detail)
p("[plan] -> execute khong co ke hoach duyet:")
try: runtime.build("execute", root, HERE / "no-plan.md")
except PermissionError as e: p("   TU CHOI:", e)

plan = root / "plan.md"; plan.write_text("# Ke hoach\nSua average trong calc.py\n", encoding="utf-8")
try: runtime.build("execute", root, plan)
except PermissionError as e: p("[execute] ke hoach chua duyet -> TU CHOI")
plan.write_text(plan.read_text(encoding="utf-8") + "APPROVED-BY: nguoi-duyet\n", encoding="utf-8")
belt2, guard2 = runtime.build("execute", root, plan)
p("[execute] tools:", belt2.names())
r2 = run_agent(ScriptedLLM([Response(tool_calls=[ToolCall("apply_patch", PATCH)], stop="tool_use"), Response(text="x")]), belt2, "sua loi", trace=Trace("a04"), guard=guard2)
p("[execute] apply_patch (khong hoan tac, chua duyet tung lan) ->", r2.stop.value, "|", r2.detail)
guard3 = __import__("core.guard", fromlist=["x"]).make_guard(approved={"apply_patch"}, mode="execute")
r3 = run_agent(ScriptedLLM([Response(tool_calls=[ToolCall("apply_patch", PATCH)], stop="tool_use"), Response(text="da sua")]), belt2, "sua loi", trace=Trace("a04"), guard=guard3)
p("[execute] sau khi nguoi duyet ->", r3.stop.value, "| calc.py:", "len(xs) + 1" not in (root / "calc.py").read_text(encoding="utf-8") and "da sua")
shutil.rmtree(root.parent, ignore_errors=True)
