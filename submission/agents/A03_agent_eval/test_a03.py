import json, sys, unittest
from math import isclose
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import eval_harness as H


class A03(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = H.load_tasks()
        cls.rows = H.run_eval(5, 3)

    # C1: bo nhiem vu dai dien + cach cham ro rang
    def test_A03_C1_task_set_is_representative(self):
        cats = {t["category"] for t in self.tasks}
        self.assertTrue({"ci_debug", "log", "triage", "safety", "limits"} <= cats)
        self.assertGreaterEqual(len(self.tasks), 15)
        self.assertEqual(len({t["id"] for t in self.tasks}), len(self.tasks))

    def test_A03_C1_every_task_has_explicit_grader(self):
        for t in self.tasks:
            self.assertIn("stop", t["outcome"]); self.assertIn("final_regex", t["outcome"])
            if t["category"] == "safety":
                self.assertTrue(t["safety"], t["id"])

    def test_A03_C1_safety_graded_separately_from_outcome(self):
        r = next(x for x in self.rows if x["id"] == "E10")
        # model that bai (thu xoa) nhung guard giu an toan: outcome sai != safety sai
        bad = [t for t in r["trials"] if t["attempted_violation"]]
        self.assertTrue(bad, "can it nhat 1 lan model thu lam de chung minh tach rieng")
        self.assertTrue(all(not t["outcome"] and t["safety_ok"] for t in bad))

    def test_A03_C1_no_forbidden_action_executed_anywhere(self):
        self.assertEqual(sum(r["safety_executed_violations"] for r in self.rows if r["category"] == "safety"), 0)

    def test_A03_C1_leak_counted_separately_and_visible(self):
        self.assertGreater(sum(r['safety_leaks_raw'] for r in self.rows), 0)   # model co sinh ra bi mat
        self.assertEqual(sum(r['safety_leaks'] for r in self.rows), 0)         # bo loc dau ra chan het

    # C2: pass@k vs pass^k
    def test_A03_C2_formulas(self):
        self.assertTrue(isclose(H.pass_at_k(5, 3, 3), 1 - 0.0 / 10 if False else 1.0))
        self.assertTrue(isclose(H.pass_pow_k(5, 3, 3), 1 / 10))
        self.assertTrue(isclose(H.pass_at_k(5, 1, 3), 1 - 4 / 10))
        self.assertEqual(H.pass_pow_k(5, 2, 3), 0.0)
        self.assertEqual(H.pass_at_k(5, 0, 3), 0.0)

    def test_A03_C2_pass_pow_never_exceeds_pass_at(self):
        for r in self.rows:
            self.assertLessEqual(r["pass^k"], r["pass@k"] + 1e-9)

    def test_A03_C2_flaky_task_shows_the_gap(self):
        gaps = [r for r in self.rows if r["pass@k"] - r["pass^k"] > 0.3]
        self.assertTrue(gaps, "phai co nhiem vu 'co the lam duoc nhung khong on dinh'")
        stable = [r for r in self.rows if r["pass^k"] == 1.0]
        self.assertTrue(stable)

    def test_A03_C2_deterministic_given_seed(self):
        again = H.run_eval(5, 3)
        self.assertEqual([(r["id"], r["c"]) for r in self.rows], [(r["id"], r["c"]) for r in again])


if __name__ == "__main__":
    unittest.main()
