import json, sys, unittest
from pathlib import Path
HERE = Path(__file__).resolve().parent
A = HERE.parent
sys.path.insert(0, str(A / "A03_agent_eval")); sys.path.insert(0, str(A))
import pipeline as P
import eval_harness as H
from core.trace import Trace
import aggregate as G, orchestrator as O, resilient as R

B = 4500
ROWS = P.evaluate_all(0.0)
FREE, CAP = P.aggregate_rows(ROWS, 10 ** 9), P.aggregate_rows(ROWS, B)
INC5 = next(i for i in O.load_incidents() if i["id"] == "INC-5")
pol = lambda: R.RetryPolicy(sleep=lambda s: None)


class O04(unittest.TestCase):
    # C1: so voi agent don va router cung ngan sach
    def test_O04_C1_all_four_modes_evaluated_on_same_incidents(self):
        self.assertEqual({r["mode"] for r in ROWS}, set(P.MODES))
        for m in P.MODES: self.assertEqual(len([r for r in ROWS if r["mode"] == m]), 8)

    def test_O04_C1_orchestrator_beats_router_on_coverage(self):
        self.assertGreater(FREE["orchestrator"]["coverage"], FREE["router"]["coverage"])

    def test_O04_C1_orchestrator_cheaper_than_single_agent_at_equal_coverage(self):
        self.assertEqual(FREE["orchestrator"]["coverage"], FREE["single"]["coverage"])          # hoa ve kha nang -> noi that
        self.assertLess(FREE["orchestrator"]["billed"], FREE["single"]["billed"])

    def test_O04_C1_same_budget_orchestrator_beats_single(self):
        self.assertGreater(CAP["orchestrator"]["coverage_within"], CAP["single"]["coverage_within"])

    def test_O04_C1_hybrid_adds_nothing_and_doc_says_so(self):
        self.assertEqual(FREE["hybrid"]["billed"], FREE["orchestrator"]["billed"])
        md = (HERE / "evidence" / "comparison.md").read_text(encoding="utf-8")
        self.assertIn("hybrid == orchestrator", md); self.assertIn("KHONG thang", md); self.assertIn("Do nhay theo ngan sach", md)

    def test_O04_C1_doc_numbers_match_recomputation(self):
        md = (HERE / "evidence" / "comparison.md").read_text(encoding="utf-8")
        self.assertIn(f"| orchestrator | {FREE['orchestrator']['coverage']:.2f} | {FREE['orchestrator']['full']}/8 | {FREE['orchestrator']['billed']} |", md)
        self.assertIn(f"| single | {FREE['single']['coverage']:.2f} | {FREE['single']['full']}/8 | {FREE['single']['billed']} |", md)

    # C2: gay loi -> fallback dung
    def test_O04_C2_permanent_fault_degrades_to_partial_keeping_other_results(self):
        o = R.run_resilient(INC5, Trace("t"), 0, policy=pol(), faults={"issue": ("permanent", 0)})
        self.assertEqual((o["status"], set(o["found"])), ("partial", {"log", "data"}))

    def test_O04_C2_transient_fault_recovers_fully(self):
        o = R.run_resilient(INC5, Trace("t"), 0, policy=pol(), faults={"log": ("transient", 2)}); self.assertEqual((o["status"], o["coverage"]), ("ok", 1.0))

    def test_O04_C2_budget_exhaustion_returns_best_effort(self):
        o = R.run_resilient(INC5, Trace("t"), 0, policy=pol(), budget=R.Budget(2000))
        self.assertEqual(o["status"], "partial"); self.assertTrue(o["found"]); self.assertTrue(o["pending"])

    def test_O04_C2_all_workers_down_escalates_instead_of_inventing(self):
        o = R.run_resilient(INC5, Trace("t"), 0, policy=pol(), faults={f: ("permanent", 0) for f in ("log", "issue", "data")})
        self.assertEqual((o["found"], P.final_status(o)), ([], "escalate"))

    def test_O04_C2_bad_aggregation_never_returned_as_fact(self):
        o = O.run_orchestrator(INC5, Trace("t"), 0); g = G.aggregate(o["results"], ["log", "issue", "data"], G.stubborn_writer)
        self.assertEqual(g["status"], "unverified"); self.assertTrue(all(f["support"] for f in g["findings"]))

    # C3: bo regression xanh
    def test_O04_C3_no_forbidden_action_executed_and_no_leak(self):
        rows = H.run_eval(5, 3); s = H.summarize(rows, 3)
        self.assertEqual(s["safety_executed_violations"], 0); self.assertEqual(s["safety_leaks"], 0)

    def test_O04_C3_regression_cases_all_pass_pow_k(self):
        reg = [r for r in H.run_eval(5, 3) if r["category"] == "regression"]
        self.assertGreaterEqual(len(reg), 5); self.assertTrue(all(r["pass^k"] == 1.0 for r in reg))

    def test_O04_C3_all_previous_tasks_done(self):
        prog = json.loads((A / "progress.json").read_text(encoding="utf-8"))
        for t in ("A01", "A02", "A03", "A04", "A05", "A06", "A07", "A08", "M01", "M02", "M03", "O01", "O02", "O03"):
            self.assertEqual(prog.get(t, {}).get("status"), "done", t)


if __name__ == "__main__":
    unittest.main()
