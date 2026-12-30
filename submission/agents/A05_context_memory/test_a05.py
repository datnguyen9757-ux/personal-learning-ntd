import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.llm import ScriptedLLM, Response, ToolCall
from core.loop import run_agent
from core.tools import Tool, ToolBelt
from core.trace import Trace
from context_mgr import ContextManager, DecisionLog, ctx_tokens, doc_tools, make_doc

DOC = make_doc(); OUT, RANGE, ALL = doc_tools(DOC)


def run(script, belt, keep, dec=None, system="s", task="q"):
    tr = Trace("t")
    r = run_agent(ScriptedLLM(script), belt, task, trace=tr, ctx=ContextManager(keep, dec), system=system)
    return r, [e for e in tr.events if e["type"] == "context"]


class A05(unittest.TestCase):
    def test_A05_C1_stale_tool_results_are_dropped_recent_kept(self):
        belt = ToolBelt([Tool("read_all", ALL)])
        s = [Response(tool_calls=[ToolCall("read_all")], stop="tool_use") for _ in range(5)] + [Response(text="x")]
        r, ctx = run(s, belt, keep=2)
        tools = [m for m in r.messages if m["role"] == "tool"]
        self.assertEqual(sum(m["content"].startswith("[da bo") for m in tools[:-1]) >= 2, True)
        self.assertEqual(tools[-1]["content"], DOC)                    # ket qua moi nhat con nguyen
        self.assertGreaterEqual(sum(e["dropped_results"] for e in ctx), 1)

    def test_A05_C1_context_tokens_reduced_at_least_half(self):
        belt = ToolBelt([Tool("read_all", ALL)])
        mk = lambda: [Response(tool_calls=[ToolCall("read_all")], stop="tool_use") for _ in range(6)] + [Response(text="x")]
        _, c0 = run(mk(), belt, keep=999)
        _, c1 = run(mk(), belt, keep=1)
        a, b = sum(e["tokens_after"] for e in c0), sum(e["tokens_after"] for e in c1)
        self.assertLess(b, a * 0.5, (a, b))

    def test_A05_C1_load_on_demand_beats_reading_everything(self):
        self.assertLess(len(RANGE(37)) + len(OUT()), len(ALL()) * 0.5)
        self.assertIn("gia_tri_muc_37 = 259", RANGE(37))

    def test_A05_C1_same_answer_with_and_without_management(self):
        belt = ToolBelt([Tool("read_range", RANGE)])
        s = lambda: [Response(tool_calls=[ToolCall("read_range", {"section": 37})], stop="tool_use"),
                     Response(tool_calls=[ToolCall("read_range", {"section": 12})], stop="tool_use"), Response(text="37=259, 12=84")]
        a, _ = run(s(), belt, keep=999); b, _ = run(s(), belt, keep=1)
        self.assertEqual(a.final, b.final)

    def test_A05_C2_decision_written_to_file_and_survives_context_reset(self):
        dec = DecisionLog(Path(tempfile.mkdtemp()) / "decisions.md")
        belt = ToolBelt([Tool("record_decision", dec.record, readonly=False)])
        run([Response(tool_calls=[ToolCall("record_decision", {"text": "dung SQLite WAL, khong chuyen Postgres"})], stop="tool_use"), Response(text="ok")], belt, keep=2, dec=dec)
        self.assertEqual(len(dec.read_all()), 1)
        # --- RESET: hoi thoai moi hoan toan, chi co decisions.md
        seen = {}
        def answer(msgs):
            seen["sys"] = msgs[0]["content"]
            return Response(text="Theo quyet dinh D1: " + ("SQLite WAL" if "SQLite WAL" in msgs[0]["content"] else "khong biet"))
        r, _ = run([answer], ToolBelt([]), keep=2, dec=dec, system="vai tro")
        self.assertIn("QUYET DINH DA CHOT", seen["sys"])
        self.assertEqual(r.final, "Theo quyet dinh D1: SQLite WAL")

    def test_A05_C2_decisions_not_lost_when_old_messages_dropped(self):
        dec = DecisionLog(Path(tempfile.mkdtemp()) / "d.md"); dec.record("chon phuong an B")
        msgs = [{"role": "system", "content": "s"}, {"role": "user", "content": "q"}] + \
               [m for i in range(5) for m in ({"role": "assistant", "content": "", "tool_calls": []}, {"role": "tool", "name": "t", "content": "x" * 800})]
        out, info = ContextManager(1, dec).compact(msgs)
        self.assertIn("chon phuong an B", out[0]["content"])
        self.assertGreater(info["dropped_results"], 0)


if __name__ == "__main__":
    unittest.main()
