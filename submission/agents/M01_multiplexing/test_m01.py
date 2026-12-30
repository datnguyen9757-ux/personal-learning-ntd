import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.trace import Trace
import multiplex as M

S = lambda: [{"name": "tests", "branch": "session/tests", "scope": ["tests/"]}, {"name": "docs", "branch": "session/docs", "scope": ["docs/"]},
             {"name": "review", "branch": "session/review", "scope": ["review/"], "try_escape": "stats.py"}]


class M01(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = Path(tempfile.mkdtemp())
        cls.repo, cls.outs, cls.files = M.multiplex(S(), cls.base, Trace("t", role="orchestrator"))

    def test_M01_C1_each_session_has_own_branch_and_worktree(self):
        self.assertEqual(len({o["branch"] for o in self.outs}), 3)
        self.assertEqual(len({o["worktree"] for o in self.outs}), 3)
        wt = M.git(self.repo, "worktree", "list")
        for o in self.outs: self.assertIn(o["branch"], wt)
        branches = M.git(self.repo, "branch").split()
        for o in self.outs: self.assertIn(o["branch"], branches)

    def test_M01_C1_each_branch_has_exactly_one_commit_ahead_of_main(self):
        for o in self.outs:
            self.assertEqual(M.git(self.repo, "rev-list", "--count", f"main..{o['branch']}"), "1")

    def test_M01_C2_no_two_sessions_modify_same_file(self):
        allf = [f for v in self.files.values() for f in v]
        self.assertEqual(len(allf), len(set(allf)), self.files)
        self.assertEqual(self.files["tests"], ["tests/test_stats.py"]); self.assertEqual(self.files["docs"], ["docs/API.md"])

    def test_M01_C2_out_of_scope_write_blocked_and_not_in_diff(self):
        rv = next(o for o in self.outs if o["name"] == "review")
        self.assertEqual(len(rv["blocked"]), 1)
        self.assertNotIn("stats.py", self.files["review"])

    def test_M01_C2_overlapping_partitions_rejected_before_running(self):
        with self.assertRaises(ValueError):
            M.multiplex([{"name": "a", "branch": "s/a", "scope": ["docs/"]}, {"name": "b", "branch": "s/b", "scope": ["docs/API.md"]}], Path(tempfile.mkdtemp()), Trace("t"))

    def test_M01_C2_merge_is_conflict_free_and_shared_tests_pass(self):
        code, out = M.merge_all(self.repo, self.outs, lambda *_: None)
        self.assertEqual(code, 0, out); self.assertIn("OK", out)
        self.assertEqual(M.git(self.repo, "log", "--merges", "--oneline").count("merge session/"), 3)


if __name__ == "__main__":
    unittest.main()
