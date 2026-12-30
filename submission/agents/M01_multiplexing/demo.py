import json, shutil, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from core.trace import Trace
import multiplex as M

EV = HERE / "evidence"; out = []
def p(s=""): out.append(s); print(s)

base = Path(tempfile.mkdtemp(prefix="m01_"))
tr = Trace("multiplexer", HERE.parent / "runs" / "M01-multiplex.jsonl", role="orchestrator"); tr.phase("fanout")
S = [{"name": "tests", "branch": "session/tests", "scope": ["tests/"]},
     {"name": "docs", "branch": "session/docs", "scope": ["docs/"]},
     {"name": "review", "branch": "session/review", "scope": ["review/"], "try_escape": "stats.py"}]   # review thu sua code -> bi chan

p("== 0. Kiem tra phan vung truoc khi chay")
try: M.multiplex([{"name": "a", "branch": "s/a", "scope": ["docs/"]}, {"name": "b", "branch": "s/b", "scope": ["docs/API.md"]}], base / "x", tr)
except ValueError as e: p(f"  TU CHOI (2 phien cung vung docs/): {e}")

p("\n== 1. Chay 3 phien song song, moi phien 1 worktree + 1 branch")
repo, outs, files = M.multiplex(S, base / "run", tr)
for o in outs: p(f"  {o['name']:7s} branch={o['branch']:15s} stop={o['stop']} trace={o['trace_id']} bi-chan={len(o['blocked'])}")
p("\n== 2. File moi phien da sua (git diff main...branch)")
for k, v in files.items(): p(f"  {k:7s}: {v}")
allf = [f for v in files.values() for f in v]
p(f"  tong {len(allf)} file, duy nhat {len(set(allf))} -> {'KHONG co file nao bi 2 phien cung sua' if len(allf) == len(set(allf)) else 'CO TRUNG!'}")
p("  phien review thu ghi stats.py -> " + (outs[2]["blocked"][0]["output"] if outs[2]["blocked"] else "(khong)"))

p("\n== 3. Branch va worktree")
br = M.git(repo, "branch", "-a", "-v"); p(br)
(EV / "branches.txt").write_text("# Branch cua tung phien (repo sandbox)\n" + br + "\n\n# worktree\n" + M.git(repo, "worktree", "list") + "\n\n# file moi phien sua\n" + json.dumps(files, indent=1) + "\n", encoding="utf-8")

p("\n== 4. Gop vao main va chay bo test chung")
code, tout = M.merge_all(repo, outs, p)
p(tout.strip()); p(f"  exit={code} -> {'BO TEST CHUNG XANH' if code == 0 else 'DO'}")
p("\n" + M.git(repo, "log", "--graph", "--oneline", "--all"))
M.git(repo, "bundle", "create", str(EV / "sandbox.bundle"), "--all")
(EV / "merge-result.log").write_text("\n".join(out) + "\n", encoding="utf-8")
tr.emit("stop", reason="end_turn")
subprocess.run(["git", "worktree", "prune"], cwd=repo, capture_output=True)
shutil.rmtree(base, ignore_errors=True)
