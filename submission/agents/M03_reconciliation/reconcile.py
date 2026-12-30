"""Hoa giai ket qua mau thuan (M03). MOT nguoi tich hop chiu trach nhiem; mau thuan giai bang kiem tra chay duoc + bang chung that."""
import json, re, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.trace import Trace

APP = Path(r"C:\Users\Datng\Documents\cam-ranh-flight-analysis")     # DOC THOI, khong sua
FRONT, BACK = APP / "frontend" / "src", APP / "backend"

PROPOSALS = {
    "A": {"author": "session-review", "title": "Boc ket qua: {items:[...], total:N}",
          "shape": "object", "sample": {"items": [{"name": "Nga", "flights": 2, "cities": 1, "share": 66.67}], "total": 3},
          "rationale": "Client co ngay tong, khong can goi them /stats/summary. Sach hon cho client moi."},
    "B": {"author": "session-docs", "title": "Giu mang [{name,flights,cities,share}], tong lay tu /stats/summary",
          "shape": "array", "sample": [{"name": "Nga", "flights": 2, "cities": 1, "share": 66.67}],
          "rationale": "Khong pha hop dong hien co; `share` da co; tong da co o summary.total_flights."},
}


def consumer_destructure(payload):
    """Mo phong CHINH xac cach test backend that va frontend tieu thu: duyet mang, lay x['name'], x['flights']."""
    return {x["name"]: x["flights"] for x in payload}


def check_consumers_survive(p):
    try:
        out = consumer_destructure(p["sample"]); return True, f"duyet duoc: {out}"
    except Exception as e:
        return False, f"{type(e).__name__}: {e} (code tieu thu hien tai vo)"


def check_real_call_sites():
    """Bang chung THAT: dem noi frontend/backend dang coi by-country la mang."""
    hits = []
    for f in sorted(FRONT.rglob("*.tsx")):
        for i, l in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if "stats/by-country" in l: hits.append(f"{f.relative_to(APP).as_posix()}:{i}: {l.strip()[:110]}")
    for f in sorted((BACK / "tests").glob("test_all.py")):
        for i, l in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if "S.by_country" in l: hits.append(f"{f.relative_to(APP).as_posix()}:{i}: {l.strip()[:110]}")
    return hits


def check_total_already_available():
    s = (BACK / "app" / "stats.py").read_text(encoding="utf-8")
    m = re.search(r'return dict\(total_flights=total', s)
    return bool(m), "stats.summary() da tra total_flights" if m else "khong co total_flights"


def run_real_backend_test():
    py = BACK / ".venv" / "Scripts" / "python.exe"
    r = subprocess.run([str(py), "-m", "pytest", "tests/test_all.py", "-q", "-k", "country", "-p", "no:cacheprovider"], cwd=BACK, capture_output=True, text=True, timeout=120)
    return r.returncode == 0, (r.stdout + r.stderr).strip().splitlines()[-1]


class Integrator:
    """Mot nguoi tich hop duy nhat. Ghi quyet dinh vao trace kem bang chung."""
    def __init__(self, name, accountable_human):
        self.name, self.human = name, accountable_human

    def decide(self, proposals, trace=None):
        calls = check_real_call_sites()
        total_ok, total_ev = check_total_already_available()
        report = {}
        for k, p in proposals.items():
            ok, ev = check_consumers_survive(p)
            report[k] = {"consumers_survive": ok, "evidence": ev,
                         "breaking_call_sites": 0 if ok else len(calls),
                         "needs_extra_endpoint": (k == "B") and not total_ok}
        survivors = [k for k, v in report.items() if v["consumers_survive"]]
        chosen = survivors[0] if len(survivors) == 1 else None
        reason = (f"Chi de xuat {chosen} khong lam vo {len(calls)} cho dang tieu thu mang; loi ich cua A (co tong) da dat qua summary.total_flights ({total_ev})."
                  if chosen else "khong the quyet dinh bang test: can nguoi duyet")
        if trace: trace.decision("hoa giai A vs B", list(proposals), chosen or "escalate", reason, evidence=report)
        return {"integrator": self.name, "accountable_human": self.human, "chosen": chosen, "reason": reason, "checks": report, "call_sites": calls, "total_check": [total_ok, total_ev]}
