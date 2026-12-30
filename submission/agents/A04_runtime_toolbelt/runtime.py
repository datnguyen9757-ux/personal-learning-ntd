import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.guard import make_guard
from core.tools import PermanentError, Tool, ToolBelt

CFG = json.loads((Path(__file__).parent / "runtime.json").read_text(encoding="utf-8"))
LOGS = {"web": "14:02 GET /api/stats/by-country 500", "db": "14:02 database is locked"}
ISSUES = {"I-1": "Bieu do loi 500"}


def _impl(root: Path):
    root = Path(root).resolve()
    def safe(rel):
        p = (root / rel).resolve()
        if root not in p.parents and p != root: raise PermanentError("ngoai pham vi")
        return p
    def propose_patch(path, old, new):
        src = safe(path).read_text(encoding="utf-8")
        if src.count(old) != 1: raise PermanentError("old phai xuat hien dung 1 lan")
        (root / "proposals").mkdir(exist_ok=True)
        (root / "proposals" / (Path(path).stem + ".patch.txt")).write_text(f"{path}\n- {old}\n+ {new}\n", encoding="utf-8")
        return "da luu de xuat"
    def apply_patch(path, old, new):
        p = safe(path); src = p.read_text(encoding="utf-8")
        if src.count(old) != 1: raise PermanentError("old phai xuat hien dung 1 lan")
        p.write_text(src.replace(old, new), encoding="utf-8"); return f"da ap dung vao {path}"
    return {
        "read_file": lambda path: safe(path).read_text(encoding="utf-8")[:3000],
        "grep": lambda pattern: "\n".join(f"{f.name}:{l}" for f in root.glob("*.py") for l in f.read_text(encoding="utf-8").splitlines() if pattern in l) or "(khong khop)",
        "run_tests": lambda: "exit=1 FAILED",
        "read_logs": lambda service: LOGS.get(service, "(trong)"),
        "get_issue": lambda id: ISSUES.get(id, "(khong co)"),
        "propose_patch": propose_patch, "apply_patch": apply_patch,
    }


def plan_is_approved(plan_path):
    p = Path(plan_path)
    return p.exists() and any(l.startswith("APPROVED-BY:") and l.split(":", 1)[1].strip() for l in p.read_text(encoding="utf-8").splitlines())


def build(mode, root, plan_path=None):
    """Tra ve (belt, guard). execute chi khi ke hoach da duoc nguoi duyet."""
    if mode not in CFG["modes"]: raise ValueError(mode)
    if mode == "execute" and not plan_is_approved(plan_path or ""):
        raise PermissionError("che do execute can file ke hoach co dong 'APPROVED-BY: <ten>'")
    impl = _impl(root)
    tools = [Tool(t["name"], impl[t["name"]], readonly=t["readonly"], irreversible=t["irreversible"])
             for t in CFG["tools"] if mode in t["modes"]]
    return ToolBelt(tools), make_guard(mode=mode)
