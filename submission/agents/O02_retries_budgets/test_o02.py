import sys, unittest
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from core.tools import PermanentError, TransientError
from core.trace import Trace
import resilient as R, orchestrator as O

INC = {i["id"]: i for i in O.load_incidents()}


def pol(slept, **k): return R.RetryPolicy(sleep=slept.append, **k)


class O02(unittest.TestCase):
    # C1: tam thoi vs vinh vien
    def test_O02_C1_transient_is_retried_until_success(self):
        n, s = [0], []
        def f():
            n[0] += 1
            if n[0] < 3: raise TransientError("503")
            return "ok"
        r, att = R.call_with_retry(f, pol(s)); self.assertEqual((r, att, n[0]), ("ok", 3, 3)); self.assertEqual(len(s), 2)

    def test_O02_C1_permanent_is_not_retried(self):
        n, s = [0], []
        def f(): n[0] += 1; raise PermanentError("403")
        with self.assertRaises(PermanentError): R.call_with_retry(f, pol(s))
        self.assertEqual((n[0], s), (1, []))

    def test_O02_C1_orchestrator_permanent_fault_keeps_other_workers(self):
        r = R.run_resilient(INC["INC-5"], Trace("t"), 0, policy=pol([]), faults={"issue": ("permanent", 0)})
        self.assertEqual(r["status"], "partial"); self.assertEqual(r["attempts"]["issue"], 1)
        self.assertEqual(set(r["found"]), {"log", "data"}); self.assertIn("permanent", r["failed"]["issue"])

    # C2: retry co gioi han, backoff, khong lap tac dung phu
    def test_O02_C2_retries_bounded(self):
        n, s = [0], []
        def f(): n[0] += 1; raise TransientError("503")
        with self.assertRaises(R.RetryExhausted): R.call_with_retry(f, pol(s, max_attempts=4))
        self.assertEqual(n[0], 4); self.assertEqual(len(s), 3)

    def test_O02_C2_backoff_is_exponential_with_jitter_bound(self):
        s = []; p = pol(s, base=0.2, factor=2, jitter=0.05)
        with self.assertRaises(R.RetryExhausted): R.call_with_retry(lambda: (_ for _ in ()).throw(TransientError("x")), p)
        self.assertGreaterEqual(s[0], 0.2); self.assertLess(s[0], 0.25 + 1e-9)
        self.assertGreaterEqual(s[1], 0.4); self.assertLess(s[1], 0.45 + 1e-9)
        self.assertGreater(s[1], s[0])

    def test_O02_C2_no_duplicate_side_effect_with_idempotency_key(self):
        srv = R.NoteServer(ack_loss_first=1)
        r, att = R.call_with_retry(lambda: srv.add_note("n", key="k1"), pol([]))
        self.assertEqual((att, len(srv.notes)), (2, 1))
        bad = R.NoteServer(ack_loss_first=1); R.call_with_retry(lambda: bad.add_note("n"), pol([]))
        self.assertEqual(len(bad.notes), 2)                       # doi chung: khong key thi lap

    def test_O02_C2_transient_worker_recovers_in_orchestrator(self):
        s = []; t = Trace("t")
        r = R.run_resilient(INC["INC-5"], t, 0, policy=pol(s), faults={"log": ("transient", 2)})
        self.assertEqual(r["status"], "ok"); self.assertEqual(r["attempts"]["log"], 3); self.assertEqual(r["coverage"], 1.0); self.assertEqual(len(s), 2)
        self.assertEqual([e["outcome"] for e in t.events if e["type"] == "retry" and e["label"] == "worker:log"], ["transient", "transient", "ok"])

    # C3: het ngan sach -> ket qua tot nhat + trang thai
    def test_O02_C3_budget_exhausted_returns_best_effort_with_status(self):
        r = R.run_resilient(INC["INC-5"], Trace("t"), 0, policy=pol([]), budget=R.Budget(2000))
        self.assertEqual(r["status"], "partial"); self.assertTrue(r["best_effort"]); self.assertTrue(r["pending"])
        self.assertGreater(len(r["found"]), 0); self.assertLessEqual(r["budget_spent"], 2000)
        self.assertTrue(any("ngan sach" in x for x in r["reasons"]))

    def test_O02_C3_enough_budget_is_ok_and_zero_budget_is_empty_partial(self):
        self.assertEqual(R.run_resilient(INC["INC-5"], Trace("t"), 0, policy=pol([]), budget=R.Budget(10000))["status"], "ok")
        z = R.run_resilient(INC["INC-5"], Trace("t"), 0, policy=pol([]), budget=R.Budget(0))
        self.assertEqual((z["status"], z["best_effort"], z["found"]), ("partial", False, []))

    def test_O02_C3_exhausted_retries_reported_not_silent(self):
        r = R.run_resilient(INC["INC-3"], Trace("t"), 0, policy=pol([]), faults={"data": ("transient", 99)})
        self.assertEqual(r["status"], "partial"); self.assertIn("exhausted", r["failed"]["data"]); self.assertTrue(r["reasons"])


if __name__ == "__main__":
    unittest.main()
