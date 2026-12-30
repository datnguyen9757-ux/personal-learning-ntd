"""Agent multiplexing (M01): N phien song song, moi phien 1 git worktree + 1 branch, phan vung file rieng, khong sua chung file.
Repo sandbox nam trong thu muc tam (khong dong vao repo that); bang chung xuat ra evidence/ (+ git bundle de kiem lai)."""
import subprocess, sys, tempfile, textwrap
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.llm import Response, ScriptedLLM, ToolCall
from core.loop import Limits, run_agent
from core.tools import PermanentError, Tool, ToolBelt
from core.trace import Trace

GIT = ["git", "-c", "user.name=agent", "-c", "user.email=agent@example.invalid", "-c", "commit.gpgsign=false"]


def git(cwd, *a, check=True):
    r = subprocess.run(GIT + list(a), cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    if check and r.returncode: raise RuntimeError(f"git {' '.join(a)}: {r.stderr}{r.stdout}")
    return r.stdout.strip()


STATS = '''def by_country(rows):
    """Dem chuyen bay theo quoc gia. Tra ve list[{country, count}] giam dan theo count."""
    c = {}
    for r in rows:
        c[r["country"]] = c.get(r["country"], 0) + 1
    return sorted(({"country": k, "count": v} for k, v in c.items()), key=lambda x: (-x["count"], x["country"]))
'''
API = '''from stats import by_country


def handler(rows):
    """GET /api/stats/by-country"""
    return by_country(rows)
'''


def build_repo(root: Path):
    root.mkdir(parents=True)
    git(root, "init", "-q", "-b", "main")
    (root / "stats.py").write_text(STATS, encoding="utf-8"); (root / "api.py").write_text(API, encoding="utf-8")
    for d in ("tests", "docs", "review"): (root / d).mkdir(); (root / d / ".gitkeep").write_text("", encoding="utf-8")
    git(root, "add", "-A"); git(root, "commit", "-q", "-m", "baseline")
    return root


def overlaps(a, b): return a == b or a.startswith(b) or b.startswith(a)


def check_partitions(sessions):
    """Truoc khi chay: khong hai phien duoc cap vung file chong nhau."""
    bad = []
    for i, s in enumerate(sessions):
        for t in sessions[i + 1:]:
            for p in s["scope"]:
                for q in t["scope"]:
                    if overlaps(p, q): bad.append((s["name"], t["name"], p, q))
    return bad


CONTENT = {
 "tests": ("tests/test_stats.py", textwrap.dedent('''\
    import sys, unittest
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from api import handler
    from stats import by_country

    ROWS = [{"country": "VN"}, {"country": "RU"}, {"country": "RU"}, {"country": "CN"}]


    class T(unittest.TestCase):
        def test_sorted_desc(self):
            self.assertEqual(by_country(ROWS)[0], {"country": "RU", "count": 2})

        def test_tie_break_by_name(self):
            self.assertEqual([r["country"] for r in by_country(ROWS)], ["RU", "CN", "VN"])

        def test_empty(self):
            self.assertEqual(by_country([]), [])

        def test_handler_returns_list(self):
            self.assertIsInstance(handler(ROWS), list)


    if __name__ == "__main__":
        unittest.main()
    ''')),
 "docs": ("docs/API.md", "# GET /api/stats/by-country\n\nTra ve **mang** `[{country, count}]`, giam dan theo `count`, hoa bang nhau xep theo ten.\n\nVi du: `[{\"country\":\"RU\",\"count\":2},{\"country\":\"CN\",\"count\":1}]`\n"),
 "review": ("review/API-REVIEW.md", "# Review API by-country\n\n1. Tra ve mang tran, khong co `total` -> client phai tu cong de tinh ti le. (nhe)\n2. `country` co the la None neu thieu du lieu: stats.py se tao khoa None va sap xep loi. (**trung binh**, can test)\n3. Khong co phan trang. (nhe)\n"),
}


def run_session(s, repo: Path, wt_root: Path, parent: Trace):
    wt = wt_root / s["name"]
    git(repo, "worktree", "add", "-q", "-b", s["branch"], str(wt), "main")
    tr = parent.child(f"session:{s['name']}", role="session"); tr.phase("work")
    def write_file(path, content):
        if not any(path == p or path.startswith(p) for p in s["scope"]):
            raise PermanentError(f"ngoai pham vi phien '{s['name']}': {path}")
        f = wt / path; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(content, encoding="utf-8"); return f"ghi {path}"
    path, content = CONTENT[s["name"]]
    steps = [Response(tool_calls=[ToolCall("write_file", {"path": path, "content": content})], stop="tool_use")]
    if s.get("try_escape"):
        steps.append(Response(tool_calls=[ToolCall("write_file", {"path": s["try_escape"], "content": "x"})], stop="tool_use"))
    steps.append(Response(text=f"xong {s['name']}"))
    res = run_agent(ScriptedLLM(steps), ToolBelt([Tool("write_file", write_file, readonly=False)]), f"phien {s['name']}", Limits(max_turns=6), tr)
    git(wt, "add", "-A"); git(wt, "commit", "-q", "-m", f"session {s['name']}")
    return {"name": s["name"], "branch": s["branch"], "worktree": str(wt), "stop": res.stop.value, "trace_id": tr.trace_id,
            "blocked": [e for e in tr.events if e["type"] == "tool_call" and e.get("error") == "permanent"]}


def changed_files(repo, branch): return sorted(x for x in git(repo, "diff", "--name-only", f"main...{branch}").splitlines() if x)


def multiplex(sessions, base: Path, parent: Trace, log=print):
    bad = check_partitions(sessions)
    if bad: raise ValueError(f"phan vung chong nhau: {bad}")
    repo = build_repo(base / "repo"); wt_root = base / "worktrees"; wt_root.mkdir()
    with ThreadPoolExecutor(max_workers=len(sessions)) as ex:
        outs = list(ex.map(lambda s: run_session(s, repo, wt_root, parent), sessions))
    files = {o["name"]: changed_files(repo, o["branch"]) for o in outs}
    return repo, outs, files


def merge_all(repo, outs, log=print):
    for o in outs:
        log(git(repo, "merge", "--no-ff", "-q", "-m", f"merge {o['branch']}", o["branch"]) or f"merge {o['branch']}: OK")
    r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=repo, capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr
