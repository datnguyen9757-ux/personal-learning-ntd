import sys, unittest
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from core.trace import Trace
import orchestrator as O

INC = {i["id"]: i for i in O.load_incidents()}


def tr(): t = Trace("t", role="orchestrator"); return t


class O01(unittest.TestCase):
    # C1: da thu routing don gian truoc
    def test_O01_C1_router_handles_single_facet_incidents_fully(self):
        for k in ("INC-1", "INC-2", "INC-3", "INC-6"):
            r = O.run_router(INC[k], tr()); self.assertEqual(r["coverage"], 1.0, k); self.assertEqual(r["n_workers"], 1)

    def test_O01_C1_router_misses_multi_facet_so_orchestrator_is_justified(self):
        r = O.run_router(INC["INC-5"], tr())
        self.assertEqual(r["n_workers"], 1); self.assertLess(r["coverage"], 1.0)
        self.assertEqual(O.run_orchestrator(INC["INC-5"], tr())["coverage"], 1.0)

    def test_O01_C1_comparison_evidence_written_with_both_modes(self):
        md = (HERE / "evidence" / "routing-vs-orchestrator.md").read_text(encoding="utf-8")
        self.assertIn("| Router |", md); self.assertIn("| Orchestrator |", md); self.assertIn("Ket luan", md)

    def test_O01_C1_router_cheaper_than_orchestrator_on_tokens(self):
        a = sum(O.run_router(i, tr())["tokens"] for i in INC.values()); b = sum(O.run_orchestrator(i, tr())["tokens"] for i in INC.values())
        self.assertLess(a, b)

    # C2: so worker co gioi han cung
    def test_O01_C2_hard_cap_constant_is_three(self):
        self.assertEqual(O.MAX_WORKERS, 3)

    def test_O01_C2_cap_enforced_even_if_caller_asks_for_more(self):
        spawned = []
        def mk(n): 
            def w(parent, delay): spawned.append(n); return {"status": "ok", "tokens": 1, "ev_ok": True, "result": {}}
            return w
        ws = {f"f{i}": mk(f"f{i}") for i in range(5)}
        kw = {f"f{i}": f"k{i}" for i in range(5)}
        t = tr(); r = O.run_orchestrator({"id": "X", "text": "k0 k1 k2 k3 k4", "needs": ["f0"]}, t, workers=ws, keywords=kw, order=list(ws), max_workers=99)
        self.assertEqual(len(spawned), 3); self.assertEqual(r["deferred"], ["f3", "f4"])
        d = [e for e in t.events if e["type"] == "decision"][0]; self.assertEqual(d["evidence"]["deferred"], ["f3", "f4"])

    def test_O01_C2_workers_run_in_parallel_and_each_has_child_trace(self):
        t = tr(); r = O.run_orchestrator(INC["INC-5"], t, delay=0.1)
        self.assertEqual(r["n_workers"], 3); self.assertEqual(len([e for e in t.events if e["type"] == "delegate"]), 3)
        self.assertLess(r["wall_s"], 0.1 * 2 * 3 * 0.8)                  # tuan tu ~0.1*(2+1+1)=0.4+; song song nho hon
        self.assertEqual(len({e["child_trace"] for e in t.events if e["type"] == "delegate"}), 3)

    def test_O01_C2_fanout_log_exists_and_shows_decision(self):
        s = (HERE / "evidence" / "fanout.log").read_text(encoding="utf-8")
        self.assertIn("chia viec", s); self.assertIn("coverage=1.00", s)


if __name__ == "__main__":
    unittest.main()
