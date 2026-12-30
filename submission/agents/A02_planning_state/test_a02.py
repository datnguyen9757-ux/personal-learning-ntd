import json, subprocess, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import planning_state as P

PY = [sys.executable, str(Path(P.__file__))]


def fresh():
    w = Path(tempfile.mkdtemp()) / "p"; P.prepare(w); return w


class A02(unittest.TestCase):
    def test_A02_C1_plan_and_state_written_to_files(self):
        w = fresh(); st, _ = P.run(w, stop_after=1, log=lambda *_: None)
        self.assertEqual(st, "interrupted")
        s = json.loads((w / "state.json").read_text(encoding="utf-8"))
        self.assertEqual([x["status"] for x in s["steps"]], ["done", "pending", "pending", "pending"])
        md = (w / "plan.md").read_text(encoding="utf-8")
        self.assertIn("Tien do: 1/4", md); self.assertIn(P.GOAL, md)

    def test_A02_C1_atomic_checkpoint_no_tmp_left(self):
        w = fresh(); P.run(w, log=lambda *_: None)
        self.assertEqual([p.name for p in w.glob("*.tmp")], [])

    def test_A02_C2_resume_in_separate_process_skips_done_steps(self):
        w = fresh()
        r1 = subprocess.run(PY + ["run", "--work", str(w), "--stop-after", "2"], capture_output=True, text=True)
        self.assertIn("interrupted", r1.stdout)
        r2 = subprocess.run(PY + ["run", "--work", str(w)], capture_output=True, text=True)
        self.assertIn("RESUME", r2.stdout)
        self.assertEqual(r2.stdout.count("bo qua"), 2)           # khong lam lai 2 buoc da xong
        self.assertIn("complete", r2.stdout)
        left = [p.name for p in w.glob("*.py") if P.OLD in p.read_text(encoding="utf-8")]
        self.assertEqual(left, [])
        s = json.loads((w / "state.json").read_text(encoding="utf-8"))
        self.assertTrue(all(x["status"] == "done" and x["attempts"] == 1 for x in s["steps"]))

    def test_A02_C2_crash_mid_step_reruns_only_that_step(self):
        w = fresh()
        with self.assertRaises(KeyboardInterrupt):
            P.run(w, crash_at="S2", log=lambda *_: None)
        s = json.loads((w / "state.json").read_text(encoding="utf-8"))
        self.assertEqual([x["status"] for x in s["steps"]], ["done", "running", "pending", "pending"])
        st, s2 = P.run(w, log=lambda *_: None)
        self.assertEqual(st, "complete")
        self.assertEqual([x["attempts"] for x in s2["steps"]], [1, 2, 1, 1])   # chi S2 thu lai

    def test_A02_C2_changed_goal_refuses_resume(self):
        w = fresh(); P.run(w, stop_after=1, log=lambda *_: None)
        old = P.GOAL; P.GOAL = "muc tieu khac"
        try:
            with self.assertRaises(AssertionError): P.run(w, log=lambda *_: None)
        finally: P.GOAL = old


if __name__ == "__main__":
    unittest.main()
