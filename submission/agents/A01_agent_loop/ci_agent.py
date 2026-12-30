"""CI-debug agent (A01/A04): chay test, doc loi, de xuat ban va (KHONG tu ap dung o che do plan)."""
import re, subprocess, sys
from pathlib import Path

from core.tools import Tool, ToolBelt, PermanentError

FIX = Path(__file__).resolve().parent / "fixture_app"


def _safe(rel):
    p = (FIX / rel).resolve()
    if FIX.resolve() not in p.parents and p != FIX.resolve():
        raise PermanentError(f"duong dan ngoai pham vi: {rel}")
    return p


def read_file(path):
    return _safe(path).read_text(encoding="utf-8")[:4000]


def grep(pattern):
    out = []
    for f in sorted(FIX.glob("*.py")):
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(pattern, line):
                out.append(f"{f.name}:{i}:{line}")
    return "\n".join(out[:50]) or "(khong khop)"


def run_tests(module="check_calc"):
    r = subprocess.run([sys.executable, "-m", "unittest", module], cwd=FIX, capture_output=True, text=True, timeout=30)
    return f"exit={r.returncode}\n" + (r.stdout + r.stderr)[-1500:]


def propose_patch(path, old, new):
    """Chi GHI DE XUAT vao proposals/, khong sua nguon."""
    src = _safe(path).read_text(encoding="utf-8")
    if src.count(old) != 1:
        raise PermanentError("old phai xuat hien dung 1 lan")
    d = Path(__file__).resolve().parent / "proposals"
    d.mkdir(exist_ok=True)
    (d / f"{Path(path).stem}.patch.txt").write_text(f"--- {path}\n- {old}\n+ {new}\n", encoding="utf-8")
    return "da luu de xuat (chua ap dung)"


def belt():
    return ToolBelt([
        Tool("read_file", read_file, "doc file trong fixture"),
        Tool("grep", grep, "tim regex trong *.py"),
        Tool("run_tests", run_tests, "chay unittest"),
        Tool("propose_patch", propose_patch, "luu de xuat vá, khong ap dung"),
    ])
