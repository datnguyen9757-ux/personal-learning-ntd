"""Kiem chung bang chung: moi evidence.ref phai tro toi dong that trong nguon va excerpt phai khop (M02/M03)."""
import json, re, sys
from pathlib import Path
FIX = Path(__file__).resolve().parents[1] / "A07_subagents" / "fixtures"
FLIGHTS = Path(__file__).resolve().parents[1] / "O01_routing_orchestration" / "fixtures" / "flights.json"


def _jl(n): return {r["id"]: r for r in (json.loads(l) for l in (FIX / n).read_text(encoding="utf-8").splitlines() if l.strip())}


def verify_evidence(result):
    """Tra ve (ok, [loi]). Khong tin agent con: tu doc lai nguon."""
    errs, src = [], {"access.jsonl": _jl("access.jsonl"), "server.jsonl": _jl("server.jsonl"),
                     "issues.json": {i["id"]: i for i in json.loads((FIX / "issues.json").read_text(encoding="utf-8"))}}
    if FLIGHTS.exists(): src["flights.json"] = {r["id"]: r for r in json.loads(FLIGHTS.read_text(encoding="utf-8"))}
    for e in result.get("evidence", []):
        s, ref = e.get("source"), e.get("ref", "")
        if s not in src: errs.append(f"nguon la: {s}"); continue
        if ref in ("-",) or ref.startswith("query"): continue
        key = int(ref.split("=")[1]) if ref.startswith("id=") else ref
        row = src[s].get(key)
        if row is None: errs.append(f"{s}:{ref} khong ton tai"); continue
        text = row.get("msg") or row.get("text") or row.get("path", "")
        tok = re.sub(r"^\d{4}-\d\d-\d\dT[\d:]+\s*", "", e.get("excerpt", "")).split(" ")[0]
        if tok and tok not in json.dumps(row, ensure_ascii=False) and tok not in text: errs.append(f"{s}:{ref} excerpt khong khop dong goc")
    return (not errs), errs
