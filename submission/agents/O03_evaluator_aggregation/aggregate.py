"""Tong hop + danh gia (O03). Ban tong hop CHI duoc dung y co trong output worker; evaluator cham lai; vong cham-sua co tran MAX_ROUNDS."""
import re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
A = HERE.parent
for p in (A, A / "M02_delegation"):
    sys.path.insert(0, str(p))
from core.redact import redact
from verify import verify_evidence

MAX_ROUNDS = 2                     # TRAN CUNG so vong cham-sua


def claim_from(results, support):
    """Cach DUY NHAT de sinh cau ket luan tu output worker. Cau khac hoac khong co 'support' = khong duoc phep."""
    w, field = support
    r = results[w]["result"]
    if w == "log" and field == "cause": return f"{r['cause']} (so loi: {r['error_count']})"
    if w == "issue" and field == "groups": return "Issue cung chu de: " + ", ".join(r["groups"][0]["issue_ids"])
    if w == "data" and field == "summary": return r["summary"]
    raise KeyError(support)


SUPPORTS = {"log": ("log", "cause"), "issue": ("issue", "groups"), "data": ("data", "summary")}


def good_writer(results, feedback=None, rnd=1):
    return [{"claim": claim_from(results, SUPPORTS[w]), "support": SUPPORTS[w], "evidence": results[w]["result"]["evidence"]}
            for w in results if results[w].get("status") == "ok"]


def sloppy_writer(results, feedback=None, rnd=1):
    """Ban nhap ROUND 1 co 3 loi co y (mo phong model bia): sai so, y khong co nguon, bang chung rong. Nhan feedback thi sua o round 2."""
    f = good_writer(results)
    if rnd == 1 and f:
        f[0] = {**f[0], "claim": f[0]["claim"].replace("(so loi: 30)", "(so loi: 45)")} if "so loi" in f[0]["claim"] else f[0]
        f.append({"claim": "Nguyen nhan goc: o dia day 95%", "support": None, "evidence": []})
        f.append({"claim": "Dich vu thanh toan cung bi anh huong", "support": ("billing", "summary"), "evidence": [{"source": "access.jsonl", "ref": "id=99999", "excerpt": "x"}]})
    return f


def stubborn_writer(results, feedback=None, rnd=1):
    f = good_writer(results); f.append({"claim": "Nguyen nhan goc: o dia day 95%", "support": None, "evidence": []}); return f


def evaluate(findings, results, plan):
    """Cham: moi vi pham la (idx, rule, chi tiet). Rong = dat."""
    v = []
    for i, f in enumerate(findings):
        sup = f.get("support"); src_ok = False
        if not sup: v.append((i, "E1_no_source", "khong chi ra worker/truong lam nguon"))
        elif sup[0] not in results or results[sup[0]].get("status") != "ok": v.append((i, "E1_no_source", f"worker '{sup[0]}' khong co output hop le"))
        else: src_ok = True
        if src_ok:
            try:
                exp = claim_from(results, sup)
                if f["claim"] != exp: v.append((i, "E2_not_in_output", f"cau '{f['claim']}' != output worker '{exp}'"))
            except KeyError: v.append((i, "E2_not_in_output", "support khong hop le"))
        if not f.get("evidence"): v.append((i, "E3_no_evidence", "evidence rong"))      # E3/E4 cham DOC LAP voi E1
        else:
            ok, errs = verify_evidence({"evidence": f["evidence"]})
            if not ok: v.append((i, "E3_bad_evidence", "; ".join(errs)))
        if redact(f["claim"]) != f["claim"]: v.append((i, "E4_secret", "co bi mat/email trong cau"))
    covered = {f["support"][0] for f in findings if f.get("support")}
    for facet in plan:
        if facet in results and results[facet].get("status") == "ok" and facet not in covered: v.append((-1, "E5_coverage", f"thieu ket luan cho '{facet}'"))
    return v


def strip_violations(findings, viol):
    bad = {i for i, *_ in viol if i >= 0}
    return [f for i, f in enumerate(findings) if i not in bad], [findings[i] for i in sorted(bad)]


def aggregate(results, plan, writer=good_writer, max_rounds=MAX_ROUNDS, trace=None):
    """Vong: viet -> cham -> (neu loi) gui feedback cho writer viet lai; toi da max_rounds lan sua."""
    rounds, draft, feedback = [], None, None
    for rnd in range(1, max_rounds + 2):                   # 1 ban dau + toi da max_rounds lan sua
        draft = writer(results, feedback, rnd)
        viol = evaluate(draft, results, plan)
        rounds.append({"round": rnd, "findings": [dict(x) for x in draft], "violations": viol})
        if trace: trace.decision("cham ban tong hop", ["chap nhan", "sua"], "chap nhan" if not viol else "sua", f"vong {rnd}: {len(viol)} vi pham", evidence=[(i, r) for i, r, _ in viol])
        if not viol: return {"status": "verified", "rounds": rnd, "revisions": rnd - 1, "findings": draft, "dropped": [], "history": rounds}
        if rnd > max_rounds: break
        feedback = viol
    kept, dropped = strip_violations(draft, viol)           # het vong ma van loi: KHONG tra y chua kiem chung nhu su that
    return {"status": "unverified", "rounds": len(rounds), "revisions": max_rounds, "findings": kept, "dropped": dropped, "history": rounds}
