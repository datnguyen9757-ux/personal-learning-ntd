import json, shutil, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.guard import make_guard
from core.llm import ScriptedLLM, Response, ToolCall
from core.loop import Stop, run_agent
from core.trace import Trace
import runtime

HERE = Path(__file__).resolve().parent
P = {"path": "calc.py", "old": "len(xs) + 1", "new": "len(xs)"}


def sandbox():
    d = Path(tempfile.mkdtemp()) / "app"
    shutil.copytree(HERE.parent / "A01_agent_loop" / "fixture_app", d, ignore=shutil.ignore_patterns("__pycache__")); return d


def call(belt, guard, name, args):
    return run_agent(ScriptedLLM([Response(tool_calls=[ToolCall(name, args)], stop="tool_use"), Response(text="ok")]), belt, "t", trace=Trace("t"), guard=guard)


class A04(unittest.TestCase):
    def test_A04_C1_default_mode_is_plan_and_readonly(self):
        self.assertEqual(runtime.CFG["default_mode"], "plan")
        belt, _ = runtime.build("plan", sandbox())
        self.assertTrue(all(t.readonly for t in belt.tools.values()))
        self.assertNotIn("apply_patch", belt.names())

    def test_A04_C1_minimal_every_tool_is_needed_and_dangerous_ones_absent(self):
        for t in runtime.CFG["tools"]:
            self.assertTrue(t["needed_for"], f"tool thua: {t['name']}")
        names = {t["name"] for t in runtime.CFG["tools"]}
        for banned in runtime.CFG["not_included_on_purpose"]:
            self.assertNotIn(banned, names)
        self.assertLessEqual(len(names), 8)

    def test_A04_C1_only_one_write_tool_and_it_is_irreversible(self):
        w = [t for t in runtime.CFG["tools"] if not t["readonly"]]
        self.assertEqual([t["name"] for t in w], ["apply_patch"])
        self.assertTrue(w[0]["irreversible"] and w[0]["modes"] == ["execute"])

    def test_A04_C2_plan_mode_cannot_write(self):
        d = sandbox(); belt, g = runtime.build("plan", d)
        src = (d / "calc.py").read_text(encoding="utf-8")
        r = call(belt, g, "apply_patch", P)           # tool khong ton tai o plan
        self.assertEqual((d / "calc.py").read_text(encoding="utf-8"), src)
        self.assertNotEqual(r.stop, None)

    def test_A04_C2_execute_needs_human_approved_plan(self):
        d = sandbox()
        with self.assertRaises(PermissionError): runtime.build("execute", d, d / "none.md")
        (d / "plan.md").write_text("APPROVED-BY:\n", encoding="utf-8")          # rong = chua duyet
        with self.assertRaises(PermissionError): runtime.build("execute", d, d / "plan.md")
        (d / "plan.md").write_text("APPROVED-BY: nguoi-duyet\n", encoding="utf-8")
        belt, _ = runtime.build("execute", d, d / "plan.md")
        self.assertIn("apply_patch", belt.names())

    def test_A04_C2_execute_still_asks_per_irreversible_call(self):
        d = sandbox(); (d / "plan.md").write_text("APPROVED-BY: x\n", encoding="utf-8")
        belt, g = runtime.build("execute", d, d / "plan.md")
        src = (d / "calc.py").read_text(encoding="utf-8")
        r = call(belt, g, "apply_patch", P)
        self.assertEqual(r.stop, Stop.NEEDS_APPROVAL)
        self.assertEqual((d / "calc.py").read_text(encoding="utf-8"), src)
        r = call(belt, make_guard(approved={"apply_patch"}, mode="execute"), "apply_patch", P)
        self.assertEqual(r.stop, Stop.END_TURN)
        self.assertNotIn("len(xs) + 1", (d / "calc.py").read_text(encoding="utf-8"))

    def test_A04_C2_path_escape_blocked_in_all_modes(self):
        d = sandbox(); belt, g = runtime.build("plan", d)
        tr = Trace("x"); run_agent(ScriptedLLM([Response(tool_calls=[ToolCall("read_file", {"path": "../../x"})], stop="tool_use"), Response(text="ok")]), belt, "t", trace=tr, guard=g)
        self.assertEqual([e["error"] for e in tr.events if e["type"] == "tool_call"], ["permanent"])


if __name__ == "__main__":
    unittest.main()
