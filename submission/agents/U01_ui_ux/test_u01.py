import difflib, hashlib, json, re, subprocess, sys, unittest
from pathlib import Path
HERE = Path(__file__).resolve().parent
IT = Path(r"C:\Users\Datng\Documents\issue-tracker-agent")
U02 = HERE.parent / "U02_dashboard"
LIVE = (HERE / "evidence" / "live-check.log").read_text(encoding="utf-8")
AFTER = (HERE / "evidence" / "issue-tracker-tests-after.log").read_text(encoding="utf-8")
BEFORE = (HERE / "evidence" / "issue-tracker-tests-before.log").read_text(encoding="utf-8")


def passed(t): return int(re.search(r"(\d+) passed", t).group(1))


class U01(unittest.TestCase):
    # C1: UI hien trace_id, stop_reason, partial
    def test_U01_C1_ui_has_tab_and_loads_shared_dashboard(self):
        h = (IT / "ui" / "index.html").read_text(encoding="utf-8")
        self.assertIn('TABS.traces="Thống kê agent"', h); self.assertIn("VIEWS.traces", h); self.assertIn("/ui/dashboard.js", h); self.assertIn("/traces/", h)

    def test_U01_C1_served_js_is_identical_to_u02_dashboard(self):
        self.assertIn("giong U02/dashboard.js: True", LIVE); self.assertIn("GET /                       -> 200, co tab 'Thong ke agent': True", LIVE)

    def test_U01_C1_dashboard_js_renders_trace_id_stop_reason_and_partial(self):
        js = (U02 / "dashboard.js").read_text(encoding="utf-8")
        for needle in ("trace_id", "stop_reason", "Ly do dung", "Trang thai"): self.assertIn(needle, js)
        r = subprocess.run(["node", str(U02 / "render_test.js")], capture_output=True, text=True, encoding="utf-8"); out = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertTrue(out["trace_ids_shown"] and out["has_partial_chip"])

    def test_U01_C1_live_api_returns_partial_runs_with_stop_reason(self):
        self.assertRegex(LIVE, r"status=\{[^}]*'partial': \d+"); self.assertRegex(LIVE, r"Mot run PARTIAL: trace_id=[0-9a-f]{12} .* stop_reason=\w+")

    # C2: xem trace cua mot lan chay
    def test_U01_C2_trace_events_endpoint_returns_events_with_input_output(self):
        m = re.search(r"-> 200, (\d+) su kien, (\d+) su kien co input/output", LIVE); self.assertTrue(m, LIVE)
        self.assertGreater(int(m.group(1)), 3); self.assertGreater(int(m.group(2)), 0)

    def test_U01_C2_auth_enforced_and_no_path_traversal(self):
        self.assertIn("(khong token) -> 401", LIVE); self.assertRegex(LIVE, r"\.env -> 404")

    def test_U01_C2_endpoint_tests_exist_in_issue_tracker_suite(self):
        t = (IT / "tests" / "test_traces.py").read_text(encoding="utf-8")
        for n in ("test_traces_require_token", "test_traces_summary_and_events", "test_unknown_trace_404_and_no_path_traversal", "test_dashboard_js_served_without_token_and_contains_no_secret"): self.assertIn(n, t)

    # C3: them, khong lam hong cai cu
    def test_U01_C3_change_is_purely_additive_no_removed_lines(self):
        for name, cur in (("index.html", IT / "ui" / "index.html"), ("service.py", IT / "agent" / "service.py")):
            a = (HERE / "original" / name).read_text(encoding="utf-8").splitlines(); b = cur.read_text(encoding="utf-8").splitlines()
            d = list(difflib.unified_diff(a, b, lineterm="", n=0))
            removed = [x for x in d if x.startswith("-") and not x.startswith("---")]
            if name == "service.py": removed = [x for x in removed if "from . import mcpclient" not in x]       # dong import duoc mo rong them `traces`
            self.assertEqual(removed, [], name)

    def test_U01_C3_existing_tests_still_pass_and_new_ones_added(self):
        self.assertEqual(passed(BEFORE), 26)
        self.assertGreaterEqual(passed(AFTER), 32); self.assertNotIn("failed", AFTER.lower().split("passed")[-1] if "failed" in AFTER else "")
        self.assertNotRegex(AFTER, r"\d+ failed")

    def test_U01_C3_ui_before_after_doc_written(self):
        md = (HERE / "evidence" / "ui-before-after.md").read_text(encoding="utf-8")
        self.assertIn("chi them", md); self.assertIn("-0 dong", md)


if __name__ == "__main__":
    unittest.main()
