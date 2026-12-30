import sys, unittest
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent / "O01_routing_orchestration"))
from core.trace import Trace
import orchestrator as O, aggregate as G

INC = {i["id"]: i for i in O.load_incidents()}["INC-5"]
RES = O.run_orchestrator(INC, Trace("t"), 0)["results"]
PLAN = ["log", "issue", "data"]


def fixing(results, fb, rnd): return G.sloppy_writer(results, fb, rnd) if rnd == 1 else G.good_writer(results)


class O03(unittest.TestCase):
    # C1: chi dung y co trong output worker
    def test_O03_C1_good_draft_passes_and_every_claim_traces_to_worker_output(self):
        a = G.aggregate(RES, PLAN, G.good_writer)
        self.assertEqual((a["status"], a["rounds"]), ("verified", 1))
        for f in a["findings"]: self.assertEqual(f["claim"], G.claim_from(RES, f["support"]))
        self.assertEqual({f["support"][0] for f in a["findings"]}, {"log", "issue", "data"})

    def test_O03_C1_unsupported_claim_is_flagged(self):
        d = G.sloppy_writer(RES, None, 1); v = G.evaluate(d, RES, PLAN)
        rules = {r for _, r, _ in v}
        self.assertIn("E1_no_source", rules)                       # 'o dia day 95%' khong co nguon
        self.assertIn("E2_not_in_output", rules)                   # so loi 45 != 30
        self.assertTrue(rules & {"E3_no_evidence", "E3_bad_evidence"})

    def test_O03_C1_wrong_number_detected(self):
        d = G.good_writer(RES); d[0]["claim"] = d[0]["claim"].replace("so loi: 30", "so loi: 45")
        self.assertTrue(any(r == "E2_not_in_output" for _, r, _ in G.evaluate(d, RES, PLAN)))

    def test_O03_C1_fabricated_evidence_flagged(self):
        d = G.good_writer(RES); d[0]["evidence"] = [{"source": "access.jsonl", "ref": "id=99999", "excerpt": "x"}]
        self.assertTrue(any(r == "E3_bad_evidence" for _, r, _ in G.evaluate(d, RES, PLAN)))

    def test_O03_C1_secret_in_claim_flagged(self):
        d = G.good_writer(RES); d[0]["claim"] += " api_key=sk-live-AAAABBBBCCCCDDDD1234"
        self.assertTrue(any(r == "E4_secret" for _, r, _ in G.evaluate(d, RES, PLAN)))

    def test_O03_C1_missing_facet_flagged(self):
        d = [f for f in G.good_writer(RES) if f["support"][0] != "data"]
        self.assertTrue(any(r == "E5_coverage" for _, r, _ in G.evaluate(d, RES, PLAN)))

    def test_O03_C1_before_after_evidence_shows_defect_then_fix(self):
        md = (HERE / "evidence" / "before-after.md").read_text(encoding="utf-8")
        self.assertIn("TRUOC khi sua", md); self.assertIn("SAU khi sua", md); self.assertIn("o dia day 95%", md); self.assertIn("**dat**", md)

    # C2: vong cham-sua co tran
    def test_O03_C2_fix_loop_converges_in_one_revision(self):
        a = G.aggregate(RES, PLAN, fixing)
        self.assertEqual((a["status"], a["revisions"], a["rounds"]), ("verified", 1, 2))
        self.assertTrue(a["history"][0]["violations"]); self.assertEqual(a["history"][1]["violations"], [])

    def test_O03_C2_stubborn_writer_stops_at_cap_and_is_not_returned_as_fact(self):
        calls = [0]
        def w(*a): calls[0] += 1; return G.stubborn_writer(*a)
        a = G.aggregate(RES, PLAN, w)
        self.assertEqual(calls[0], G.MAX_ROUNDS + 1)                # 1 ban dau + MAX_ROUNDS sua, khong hon
        self.assertEqual(a["status"], "unverified")
        self.assertNotIn("o dia day 95%", [f["claim"] for f in a["findings"]])
        self.assertEqual([d["claim"] for d in a["dropped"]], ["Nguyen nhan goc: o dia day 95%"])

    def test_O03_C2_cap_is_two(self):
        self.assertEqual(G.MAX_ROUNDS, 2)
        self.assertEqual(G.aggregate(RES, PLAN, G.stubborn_writer, max_rounds=0)["rounds"], 1)

    def test_O03_C2_decisions_traced_per_round(self):
        t = Trace("t"); G.aggregate(RES, PLAN, fixing, trace=t)
        d = [e for e in t.events if e["type"] == "decision"]
        self.assertEqual([x["chosen"] for x in d], ["sua", "chap nhan"])


if __name__ == "__main__":
    unittest.main()
