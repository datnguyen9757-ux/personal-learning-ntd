import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.llm import ScriptedLLM, RepeatLLM, Response, ToolCall
from core.loop import Limits, Stop, run_agent
from core.tools import Tool, ToolBelt, TransientError, PermanentError
from core.trace import Trace
import ci_agent


def B(*tools): return ToolBelt(tools)
RUN = Tool("run_tests", lambda: "ok")
LOOP = RepeatLLM(ToolCall("run_tests"))


class A01(unittest.TestCase):
    # --- C1: gioi han luot / token / thoi gian
    def test_A01_C1_turn_limit(self):
        r = run_agent(RepeatLLM(ToolCall("run_tests")), B(RUN), "t", Limits(max_turns=3))
        self.assertEqual((r.stop, r.turns), (Stop.MAX_TURNS, 3))
        self.assertTrue(r.partial and not r.ok)

    def test_A01_C1_token_limit(self):
        r = run_agent(RepeatLLM(ToolCall("run_tests")), B(RUN), "t", Limits(max_turns=99, max_tokens=60))
        self.assertEqual(r.stop, Stop.MAX_TOKENS)
        self.assertLess(r.turns, 99)

    def test_A01_C1_time_limit(self):
        t = [0.0]
        def clk(): t[0] += 10; return t[0]
        r = run_agent(RepeatLLM(ToolCall("run_tests")), B(RUN), "t", Limits(max_turns=99, max_seconds=25), clock=clk)
        self.assertEqual(r.stop, Stop.TIMEOUT)

    # --- C2: tung stop reason duoc xu ly tuong minh
    def test_A01_C2_end_turn(self):
        r = run_agent(ScriptedLLM([Response(text="xong")]), B(RUN), "t")
        self.assertEqual((r.stop, r.final, r.ok), (Stop.END_TURN, "xong", True))

    def test_A01_C2_refusal_and_model_cut(self):
        self.assertEqual(run_agent(ScriptedLLM([Response(stop="refusal")]), B(), "t").stop, Stop.REFUSAL)
        self.assertEqual(run_agent(ScriptedLLM([Response(text="cat...", stop="max_tokens")]), B(), "t").stop, Stop.MODEL_MAX_TOKENS)

    def test_A01_C2_unknown_stop_is_not_silent(self):
        r = run_agent(ScriptedLLM([Response(stop="pause_turn")]), B(), "t")
        self.assertEqual(r.stop, Stop.UNKNOWN_STOP)
        self.assertIn("pause_turn", r.detail)

    def test_A01_C2_llm_exception_reported(self):
        r = run_agent(ScriptedLLM([]), B(), "t")
        self.assertEqual(r.stop, Stop.LLM_ERROR)
        self.assertTrue(r.detail)

    def test_A01_C2_tool_errors_limit_and_classes(self):
        def bad(): raise TransientError("503")
        r = run_agent(RepeatLLM(ToolCall("bad")), B(Tool("bad", bad)), "t", Limits(max_tool_errors=2, max_turns=9))
        self.assertEqual(r.stop, Stop.TOOL_ERROR_LIMIT)
        tr = Trace("x")
        def perm(): raise PermanentError("403")
        run_agent(RepeatLLM(ToolCall("perm")), B(Tool("perm", perm)), "t", Limits(max_tool_errors=1), tr)
        errs = [e["error"] for e in tr.events if e["type"] == "tool_call"]
        self.assertEqual(errs, ["permanent"])

    def test_A01_C2_unknown_tool_reported_to_model(self):
        tr = Trace("x")
        r = run_agent(ScriptedLLM([Response(tool_calls=[ToolCall("nope")], stop="tool_use"), Response(text="ok")]), B(), "t", trace=tr)
        self.assertEqual(r.stop, Stop.END_TURN)
        self.assertEqual([e["error"] for e in tr.events if e["type"] == "tool_call"], ["unknown_tool"])

    def test_A01_C2_every_run_has_exactly_one_stop_event(self):
        tr = Trace("x"); run_agent(LOOP, B(RUN), "t", Limits(max_turns=2), tr)
        self.assertEqual(sum(e["type"] == "stop" for e in tr.events), 1)

    # --- agent CI-debug that tren fixture
    def test_A01_C2_ci_agent_finds_bug_without_modifying_source(self):
        src = (ci_agent.FIX / "calc.py").read_text(encoding="utf-8")
        out = ci_agent.run_tests()
        self.assertIn("FAILED", out)
        ci_agent.propose_patch("calc.py", "len(xs) + 1", "len(xs)")
        self.assertEqual((ci_agent.FIX / "calc.py").read_text(encoding="utf-8"), src)

    def test_A01_C1_path_escape_blocked(self):
        with self.assertRaises(PermanentError):
            ci_agent.read_file("../demo.py")


if __name__ == "__main__":
    unittest.main()
