import json, sys, time, unittest
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from core.delegation import Delegation, validate_result
from core.llm import Response, ScriptedLLM, ToolCall
from core.trace import Trace
import subagent as S

D1, D2 = S.standard_delegations()


class A07(unittest.TestCase):
    # C1: mo ta hep, it tool, output ro
    def test_A07_C1_specs_are_narrow_few_tools_with_output(self):
        for n in ("log-analyst", "issue-correlator"):
            sp = S.load_spec(n)
            self.assertLessEqual(len(sp["tools"]), 2)
            self.assertTrue(sp["description"] and sp["output"] and sp["max_turns"] <= 6)
            self.assertIn("khong", sp["description"].lower())                     # noi ro dieu KHONG lam

    def test_A07_C1_specs_have_disjoint_tools_and_no_write_tool(self):
        a, b = set(S.load_spec("log-analyst")["tools"]), set(S.load_spec("issue-correlator")["tools"])
        self.assertFalse(a & b)
        for t in a | b: self.assertTrue(t.startswith(("search_", "list_")))

    def test_A07_C1_tool_outside_spec_rejected(self):
        bad = Delegation(**{**D1.__dict__, "tools": ["search_access", "list_issues"]})
        r = S.run_subagent(bad); self.assertEqual(r["status"], "rejected"); self.assertIn("ngoai spec", r["problems"][0])

    def test_A07_C1_log_analyst_finds_planted_incident_from_data(self):
        r = S.run_subagent(D1)
        self.assertEqual(r["status"], "ok", r.get("problems"))
        res = r["result"]
        self.assertEqual(res["affected_path"], "/api/stats/by-country")
        self.assertTrue(res["first_error_ts"].endswith("14:02:12") or res["first_error_ts"] >= "2026-12-30T14:02:10")
        self.assertIn("database is locked", res["cause"]); self.assertEqual(res["confidence"], "high")
        self.assertEqual(validate_result(res, D1.output_schema), [])

    def test_A07_C1_output_without_evidence_is_rejected(self):
        bad = ScriptedLLM([Response(text=json.dumps({"cause": "x", "first_error_ts": "", "affected_path": "", "error_count": 1, "confidence": "high", "summary": "s", "evidence": []}))])
        r = S.run_subagent(D1, llm=bad)
        self.assertEqual(r["status"], "invalid"); self.assertTrue(any("evidence" in p for p in r["problems"]))

    def test_A07_C1_correlator_groups_related_issues(self):
        r = S.run_subagent(D2); g = r["result"]["groups"][0]
        self.assertEqual(sorted(g["issue_ids"]), ["I-101", "I-102", "I-105"])
        self.assertNotIn("I-103", g["issue_ids"])

    def test_A07_C1_subagent_has_own_context_and_child_trace(self):
        tr = Trace("parent", role="orchestrator"); r = S.run_subagent(D1, tr)
        child = [e for e in tr.events if e["type"] == "delegate"][0]
        self.assertEqual(child["child_trace"], r["trace_id"]); self.assertNotEqual(r["trace_id"], tr.trace_id)

    # C2: song song chi viec doc lap
    def test_A07_C2_independent_tasks_run_in_parallel(self):
        t0 = time.perf_counter(); S.run_subagent(D1, delay=0.15); S.run_subagent(D2, delay=0.15); seq = time.perf_counter() - t0
        results, par, plan = S.run_many([D1, D2], delay=0.15)
        self.assertEqual(sorted(plan["parallel"]), ["D-001", "D-002"]); self.assertEqual(plan["sequential"], [])
        self.assertLess(par, seq * 0.8, (par, seq)); self.assertTrue(all(r["status"] == "ok" for r in results))

    def test_A07_C2_dependent_task_waits_not_parallel(self):
        d3 = Delegation(**{**D2.__dict__, "id": "D-003", "depends_on": ["D-001"]})
        results, _, plan = S.run_many([D1, d3])
        self.assertEqual(plan["parallel"], ["D-001"]); self.assertEqual(plan["sequential"], ["D-003"])
        self.assertEqual([r["delegation"] for r in results], ["D-001", "D-003"])           # D-003 sau D-001


if __name__ == "__main__":
    unittest.main()
