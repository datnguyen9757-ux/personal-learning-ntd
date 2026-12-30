"""Chay 2 TIEN TRINH rieng biet: lan 1 dung sau 2 buoc, lan 2 resume tu checkpoint."""
import subprocess, sys, tempfile, shutil
from pathlib import Path
HERE = Path(__file__).resolve().parent
EV = HERE / "evidence"
work = Path(tempfile.mkdtemp(prefix="a02_")) / "proj"
py = [sys.executable, str(HERE / "planning_state.py")]
log = []

def sh(*a):
    r = subprocess.run(py + list(a), capture_output=True, text=True, encoding="utf-8")
    log.append(f"$ planning_state.py {' '.join(a)}  (pid rieng, exit={r.returncode})\n{r.stdout}{r.stderr}")
    print(log[-1]); return r

sh("prepare", "--work", str(work))
sh("run", "--work", str(work), "--stop-after", "2")
mid = (work / "state.json").read_text(encoding="utf-8")
log.append("--- state.json luc dung giua chung ---\n" + mid); print(log[-1])
sh("run", "--work", str(work))
final = (work / "state.json").read_text(encoding="utf-8")
(EV / "sample-plan.md").write_text((work / "plan.md").read_text(encoding="utf-8"), encoding="utf-8")
(EV / "sample-state.json").write_text(final, encoding="utf-8")
left = [p.name for p in work.glob("*.py") if "fetch_flights" in p.read_text(encoding="utf-8")]
log.append(f"--- kiem tra cuoi ---\nfile con ten cu: {left}")
print(log[-1])
(EV / "resume.log").write_text("\n".join(log), encoding="utf-8")
shutil.rmtree(work.parent, ignore_errors=True)
