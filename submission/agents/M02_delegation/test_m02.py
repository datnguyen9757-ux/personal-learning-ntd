import copy, json, sys, unittest
from dataclasses import asdict
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent / "A07_subagents"))
from core.delegation import Delegation, validate_result
from core.llm import Response, ScriptedLLM
import subagent as S
from verify import verify_evidence

D1, _ = S.standard_delegations()


class M02(unittest.TestCase):
    # C1: ban giao viec du muc
    def test_M02_C1_complete_delegation_has_no_problems(self):
        self.assertEqual(D1.problems(), [])

    def test_M02_C1_each_required_field_is_enforced(self):
        for k in ("goal", "scope", "inputs", "tools", "output_schema", "stop_conditions"):
            d = asdict(D1); d[k] = {} if isinstance(d[k], dict) else ([] if isinstance(d[k], list) else "")
            self.assertTrue(Delegation(**d).problems(), f"thieu '{k}' ma khong bi bao")

    def test_M02_C1_stop_conditions_need_turns_tokens_seconds(self):
        for k in ("max_turns", "max_tokens", "max_seconds"):
            d = asdict(D1); d["stop_conditions"] = {x: v for x, v in d["stop_conditions"].items() if x != k}
            self.assertTrue(any(k in p for p in Delegation(**d).problems()))

    def test_M02_C1_markdown_file_has_all_six_sections_and_round_trips(self):
        md = (HERE / "delegations" / "D-001-log-analyst.md").read_text(encoding="utf-8")
        for h in ("## Muc tieu", "## Pham vi", "## Input", "## Tool", "## Output bat buoc", "## Dieu kien dung"): self.assertIn(h, md)
        self.assertEqual(Delegation.from_md(md), D1)

    def test_M02_C1_incomplete_delegation_is_refused_not_run(self):
        d = asdict(D1); d["stop_conditions"] = {}
        r = S.run_subagent(Delegation(**d))
        self.assertEqual(r["status"], "rejected")

    # C2: ket qua kem bang chung
    def test_M02_C2_saved_result_is_ok_with_verified_evidence(self):
        r = json.loads((HERE / "evidence" / "D-001-result.json").read_text(encoding="utf-8"))
        self.assertEqual(r["status"], "ok"); self.assertTrue(r["evidence_verified"]["ok"], r["evidence_verified"])
        self.assertGreaterEqual(len(r["result"]["evidence"]), 2)

    def test_M02_C2_evidence_refs_resolve_to_real_log_lines(self):
        res = S.run_subagent(D1)["result"]
        ok, errs = verify_evidence(res); self.assertTrue(ok, errs)

    def test_M02_C2_fabricated_evidence_is_caught(self):
        res = json.loads(json.dumps(S.run_subagent(D1)["result"]))
        res["evidence"][0]["ref"] = "id=99999"
        ok, errs = verify_evidence(res); self.assertFalse(ok); self.assertIn("khong ton tai", errs[0])
        res2 = json.loads(json.dumps(S.run_subagent(D1)["result"])); res2["evidence"][1]["excerpt"] = "2026-12-30T14:02:08 disk full"
        self.assertFalse(verify_evidence(res2)[0])

    def test_M02_C2_result_without_evidence_rejected(self):
        bad = ScriptedLLM([Response(text=json.dumps({"cause": "x", "first_error_ts": "", "affected_path": "", "error_count": 1, "confidence": "high", "summary": "s", "evidence": []}))])
        self.assertEqual(S.run_subagent(D1, llm=bad)["status"], "invalid")


if __name__ == "__main__":
    unittest.main()
