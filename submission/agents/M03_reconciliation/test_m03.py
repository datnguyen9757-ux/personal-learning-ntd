import json, sys, unittest
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from core.trace import Trace
import reconcile as R


class M03(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tr = Trace("t"); cls.d = R.Integrator("integrator-agent", "chu du an").decide(R.PROPOSALS, cls.tr)

    # C1: mot nguoi chiu trach nhiem
    def test_M03_C1_single_named_integrator_with_accountable_human(self):
        self.assertEqual(self.d["integrator"], "integrator-agent"); self.assertTrue(self.d["accountable_human"])
        md = (HERE / "reconciliation.md").read_text(encoding="utf-8")
        self.assertEqual(md.count("Nguoi tich hop (chiu trach nhiem)"), 1)

    def test_M03_C1_decision_recorded_in_trace_with_integrator_evidence(self):
        ev = [e for e in self.tr.events if e["type"] == "decision"]
        self.assertEqual(len(ev), 1); self.assertEqual(ev[0]["chosen"], self.d["chosen"]); self.assertTrue(ev[0]["reason"])

    def test_M03_C1_conflict_that_cannot_be_decided_is_escalated_not_guessed(self):
        both_ok = {"A": R.PROPOSALS["B"], "B": R.PROPOSALS["B"]}           # ca hai deu qua test -> khong the chon bang test
        d = R.Integrator("i", "h").decide(both_ok); self.assertIsNone(d["chosen"]); self.assertIn("nguoi duyet", d["reason"])

    # C2: mau thuan xu ly bang test/bang chung, co ly do
    def test_M03_C2_proposals_actually_contradict(self):
        self.assertNotEqual(R.PROPOSALS["A"]["shape"], R.PROPOSALS["B"]["shape"])

    def test_M03_C2_decision_follows_test_results_not_opinion(self):
        c = self.d["checks"]
        self.assertTrue(c["B"]["consumers_survive"]); self.assertFalse(c["A"]["consumers_survive"])
        self.assertEqual(self.d["chosen"], "B")
        self.assertIn("TypeError", c["A"]["evidence"])

    def test_M03_C2_evidence_comes_from_real_repo(self):
        self.assertGreaterEqual(len(self.d["call_sites"]), 3, self.d["call_sites"])
        self.assertTrue(any("frontend/src" in x for x in self.d["call_sites"]) and any("backend/tests" in x for x in self.d["call_sites"]))
        self.assertTrue(self.d["total_check"][0])

    def test_M03_C2_real_backend_baseline_passes(self):
        ok, line = R.run_real_backend_test(); self.assertTrue(ok, line); self.assertIn("passed", line)

    def test_M03_C2_reason_and_rejected_alternative_documented(self):
        md = (HERE / "reconciliation.md").read_text(encoding="utf-8")
        self.assertIn("Ly do ghi lai", md); self.assertIn("API v2", md); self.assertIn("pytest -k country", md)
        self.assertTrue((HERE / "proposal-A.md").exists() and (HERE / "proposal-B.md").exists())


if __name__ == "__main__":
    unittest.main()
