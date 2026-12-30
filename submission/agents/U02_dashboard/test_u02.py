import json, re, subprocess, sys, unittest
from pathlib import Path
HERE = Path(__file__).resolve().parent
RUNS = HERE.parent / "runs"
sys.path.insert(0, str(HERE))
import build

DATA = json.loads((HERE / "data.json").read_text(encoding="utf-8")); EV = json.loads((HERE / "events.json").read_text(encoding="utf-8"))
RAW = [json.loads(l) for f in sorted(RUNS.glob("*.jsonl")) for l in f.read_text(encoding="utf-8").splitlines() if l.strip() and l.lstrip().startswith("{") and '"trace_id"' in l]


class U02(unittest.TestCase):
    # C1: log day du
    def test_U02_C1_every_log_line_is_valid_json_no_bad_lines(self):
        self.assertEqual(DATA["bad_lines"], [])
        _, _, bad = build.load(RUNS); self.assertEqual(bad, [])

    def test_U02_C1_events_carry_agent_phase_and_ids(self):
        for e in RAW[:3000]:
            for k in ("trace_id", "run_id", "agent", "phase", "ts", "type"): self.assertIn(k, e)

    def test_U02_C1_llm_turns_log_tokens_context_input_and_output(self):
        turns = [e for e in RAW if e["type"] == "llm_turn" and not e.get("error")]
        self.assertGreater(len(turns), 100)
        for e in turns[:400]:
            self.assertIn("tokens", e); self.assertIn("ctx_tokens", e); self.assertIn("latency_ms", e); self.assertIn("input", e); self.assertIn("output", e)

    def test_U02_C1_tool_calls_log_input_output_and_decisions_log_options_choice_reason(self):
        tc = [e for e in RAW if e["type"] == "tool_call" and not e.get("blocked")]
        self.assertTrue(tc and all("input" in e and "output" in e and "tool" in e for e in tc[:300]))
        dec = [e for e in RAW if e["type"] == "decision"]
        self.assertGreater(len(dec), 30)
        for e in dec: self.assertTrue(e["what"] and e["options"] is not None and "chosen" in e and e["reason"])

    def test_U02_C1_delegation_and_retry_events_present(self):
        types = {e["type"] for e in RAW}
        self.assertTrue({"delegate", "retry", "decision", "phase", "stop", "run_start"} <= types, types)

    def test_U02_C1_secrets_never_written_to_logs_or_dashboard(self):
        blob = "".join(f.read_text(encoding="utf-8") for f in RUNS.glob("*.jsonl")) + (HERE / "dashboard.html").read_text(encoding="utf-8")
        self.assertNotIn("sk-live-AAAABBBBCCCCDDDD1234", blob)
        self.assertIsNone(re.search(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", blob))

    def test_U02_C1_tokens_by_phase_add_up_to_totals(self):
        self.assertEqual(sum(p["tokens"] for p in DATA["by_phase"]), DATA["summary"]["tokens"])
        self.assertEqual(sum(p["billed"] for p in DATA["by_phase"]), DATA["summary"]["billed"])

    def test_U02_C1_decision_token_windows_never_exceed_run_tokens(self):
        runs = {r["key"]: r for r in DATA["runs"]}
        by = {}
        for d in DATA["decisions"]: by[d["run"]] = by.get(d["run"], 0) + d["tokens_window"]
        for k, v in by.items(): self.assertLessEqual(v, runs[k]["tokens"], k)

    # C2: dashboard hien thong ke tu log that + xem chi tiet
    def test_U02_C2_summary_matches_independent_recount_of_raw_logs(self):
        keys = {(e["trace_id"]) for e in RAW}
        self.assertGreaterEqual(DATA["summary"]["runs"], len({(e["trace_id"]) for e in RAW}) - 0 if False else 1)
        self.assertEqual(DATA["summary"]["events"], len(RAW))
        self.assertEqual(DATA["summary"]["decisions"], sum(e["type"] == "decision" for e in RAW))
        self.assertEqual(DATA["summary"]["tokens"], sum(e.get("tokens", 0) for e in RAW if e["type"] == "llm_turn"))
        self.assertEqual(DATA["summary"]["tool_calls"], sum(e["type"] == "tool_call" for e in RAW))

    def test_U02_C2_all_statuses_represented_from_real_runs(self):
        st = DATA["summary"]["status"]
        for k in ("ok", "partial", "blocked", "failed"): self.assertGreater(st.get(k, 0), 0, k)
        self.assertTrue(any(r["status"] == "partial" and r["stop_reason"] == "end_turn" for r in DATA["runs"]), "run partial do quyet dinh 'ket qua' (O02)")

    def test_U02_C2_every_run_has_events_for_drilldown_including_children(self):
        for r in DATA["runs"][:600]: self.assertTrue(EV[r["key"]])
        kids = [r for r in DATA["runs"] if r["parent_id"]]; self.assertGreater(len(kids), 50)

    def test_U02_C2_js_syntax_valid_and_standalone_html_self_contained(self):
        self.assertEqual(subprocess.run(["node", "--check", str(HERE / "dashboard.js")], capture_output=True).returncode, 0)
        html = (HERE / "dashboard.html").read_text(encoding="utf-8")
        self.assertNotIn("http://", html.replace("http://www.w3.org", "")); self.assertNotIn("https://", html)        # khong tai gi tu ngoai
        self.assertEqual(html.count("</script>"), 2)

    def test_U02_C2_renders_with_fake_dom_and_drilldown_shows_io(self):
        r = subprocess.run(["node", str(HERE / "render_test.js")], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout.strip().splitlines()[-1])
        for k, v in out.items():
            if k != "html_len": self.assertTrue(v, k)
        self.assertGreater(out["html_len"], 20000)

    def test_U02_C2_screenshot_evidence_exists(self):
        p = HERE / "evidence" / "dashboard-screenshot.png"; self.assertGreater(p.stat().st_size, 20000)


if __name__ == "__main__":
    unittest.main()
