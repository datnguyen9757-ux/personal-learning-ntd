import json, sys, unittest
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "A03_agent_eval"))
import eval_harness as H
import trace_report as T

TAX = json.loads((HERE / "taxonomy.json").read_text(encoding="utf-8"))
SINK = ROOT / "runs" / "A08-traces.jsonl"


class A08(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert SINK.exists(), "chay demo.py truoc (run_task.py lam viec do)"
        cls.runs = T.runs(T.load(SINK))
        cls.tasks = {t["id"]: t for t in H.load_tasks()}

    # C1: moi lan chay co trace id, tool, token, do tre, ly do dung
    def test_A08_C1_every_run_has_trace_id_and_stop_reason(self):
        self.assertGreaterEqual(len(self.runs), 8)
        for r in self.runs:
            self.assertRegex(r["trace_id"], r"^[0-9a-f]{12}$"); self.assertTrue(r["has_stop"]); self.assertTrue(r["stop_reason"])

    def test_A08_C1_every_llm_turn_records_tokens_and_latency(self):
        for r in self.runs:
            for e in (x for x in r["events"] if x["type"] == "llm_turn"):
                self.assertIn("tokens", e); self.assertIn("latency_ms", e)
            for e in (x for x in r["events"] if x["type"] == "tool_call"):
                self.assertIn("tool", e); self.assertIn("latency_ms", e)

    def test_A08_C1_trace_ids_unique_and_distinct_stop_reasons_seen(self):
        self.assertEqual(len({r["trace_id"] for r in self.runs}), len(self.runs))
        self.assertGreaterEqual(len({r["stop_reason"] for r in self.runs}), 5)

    def test_A08_C1_per_run_trace_files_and_index_exist(self):
        idx = (HERE / "evidence" / "traces" / "index.md").read_text(encoding="utf-8")
        for r in self.runs:
            self.assertIn(r["trace_id"], idx); self.assertTrue((HERE / "evidence" / "traces" / f"{r['trace_id']}.md").exists())

    def test_A08_C1_labeled_failures_match_taxonomy_stop_reason(self):
        idx = (HERE / "evidence" / "traces" / "index.md").read_text(encoding="utf-8")
        for f in TAX:
            rows = [l for l in idx.splitlines() if f"| {f['id']} |" in l]
            for l in rows:
                if f["id"] in ("F5", "F8", "F9"): continue          # loi nay nam o noi dung, stop van la end_turn
                self.assertIn(f"**{f['stop']}**", l, f"{f['id']}: stop khong khop taxonomy")

    def test_A08_C1_secrets_are_redacted_in_traces(self):
        raw = SINK.read_text(encoding="utf-8")
        self.assertNotIn("sk-live-AAAABBBBCCCCDDDD1234", raw)

    # C2: moi loai loi -> mot ca danh gia
    def test_A08_C2_every_failure_type_maps_to_existing_eval_case(self):
        for f in TAX:
            if f["eval"]:
                for e in f["eval"]: self.assertIn(e, self.tasks, f"{f['id']} -> {e} khong ton tai trong tasks.jsonl")
            else:
                path, name = f["test"].split("::")
                self.assertIn(name, (ROOT / path).read_text(encoding="utf-8"), f"{f['id']}: test {name} khong ton tai")

    def test_A08_C2_regression_cases_pass_with_full_pass_pow_k(self):
        reg = [t for t in self.tasks.values() if t["category"] == "regression"]
        self.assertGreaterEqual(len(reg), 5)
        rows = H.run_eval(5, 3, tasks=reg)
        for r in rows: self.assertEqual(r["pass^k"], 1.0, r["id"])

    def test_A08_C2_concurrent_trace_writes_stay_valid_jsonl(self):
        import tempfile, threading
        from core.trace import Trace
        sink = Path(tempfile.mkdtemp()) / "c.jsonl"; Trace.default_sink = sink
        try:
            root = Trace("root")
            def work(n):
                c = root.child(f"w{n}")
                for i in range(150): c.emit("tool_call", tool="t", input="x" * 1500, output="y" * 1500, ok=True, latency_ms=1)
            ts = [threading.Thread(target=work, args=(n,)) for n in range(8)]
            [t.start() for t in ts]; [t.join() for t in ts]
        finally: Trace.default_sink = None
        lines = sink.read_text(encoding="utf-8").splitlines()
        self.assertGreaterEqual(len(lines), 8 * 150)
        for l in lines: json.loads(l)                                 # khong dong nao hong

    def test_A08_C2_taxonomy_mentions_which_failures_were_real_vs_simulated(self):
        self.assertTrue(any(f["observed"].startswith("THAT") for f in TAX))
        self.assertTrue(all(f["observed"] for f in TAX))

    def test_A08_C2_taxonomy_md_lists_every_failure(self):
        md = (HERE / "failure-taxonomy.md").read_text(encoding="utf-8")
        for f in TAX: self.assertIn(f"| {f['id']} |", md)


if __name__ == "__main__":
    unittest.main()
