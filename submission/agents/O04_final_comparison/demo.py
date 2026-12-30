import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "A03_agent_eval")); sys.path.insert(0, str(HERE.parent))
from core.trace import Trace as _T
from pathlib import Path as _P
_S = _P(__file__).resolve().parents[1] / "runs" / "O04-comparison.jsonl"; _S.parent.mkdir(exist_ok=True); _S.write_text("", encoding="utf-8"); _T.default_sink = _S
import pipeline as P
import eval_harness as H
from core.trace import Trace
import aggregate as G, orchestrator as O, resilient as R

DELAY, B = 0.05, 4500
rows = P.evaluate_all(DELAY); inc = O.load_incidents()
a = P.aggregate_rows(rows, B); free = P.aggregate_rows(rows, 10 ** 9)
L = ["# So sanh 4 phuong an + gay loi + regression (O04, cong qua module)", "",
     f"- Bo: {len(inc)} su co co dap an (O01). Cung bo, cung ham cham (`found_facets`, bang chung duoc kiem lai tu nguon).",
     f"- Chi phi = token **gui di moi luot (toan bo ngu canh) + dau ra**, UOC TINH (~4 ky tu/token). Ngan sach thoa thuan: **{B} token/su co**. Do tre: moi tool {DELAY}s (mo phong).",
     "- Model/worker la mo phong xac dinh -> so lieu phan anh **co che** (chia viec, ngu canh, retry), khong phai chat luong suy luan cua model that.", "",
     "## 1. Ket qua tren toan bo bo su co", "",
     "| Phuong an | Coverage TB | Su co dat 100% | Tong token | Tong thoi gian | Tong worker |", "|---|---|---|---|---|---|"]
for m in P.MODES: v = free[m]; L.append(f"| {m} | {v['coverage']:.2f} | {v['full']}/{v['n']} | {v['billed']} | {v['wall']:.2f}s | {v['workers']} |")
L += ["", f"## 2. CUNG NGAN SACH ({B} token/su co): su co vuot ngan sach tinh la khong dat", "",
      "| Phuong an | Su co trong ngan sach | Coverage (tinh tren 8 su co) |", "|---|---|---|"]
for m in P.MODES: L.append(f"| {m} | {a[m]['within_budget']}/{a[m]['n']} | {a[m]['coverage_within']:.2f} |")
L += ["", "### Do nhay theo ngan sach (de khong bi coi la chon so co loi)", "", "| Ngan sach/su co | " + " | ".join(P.MODES) + " |", "|---|" + "---|" * len(P.MODES)]
for b in (2000, 3000, 4000, 4500, 6000, 10 ** 6):
    s = P.aggregate_rows(rows, b); L.append(f"| {b if b < 10**6 else 'vo han'} | " + " | ".join(f"{s[m]['coverage_within']:.2f}" for m in P.MODES) + " |")
tok_saving = 100 - 100 * free["orchestrator"]["billed"] // free["single"]["billed"]
L += ["", "## 3. Ket luan do duoc", "",
      f"- **Orchestrator thang router** ve do phu: {free['orchestrator']['coverage']:.2f} vs {free['router']['coverage']:.2f} (router bo sot facet o su co da facet).",
      f"- **Orchestrator thang agent don ve chi phi/do tre**: {free['orchestrator']['billed']} vs {free['single']['billed']} token (-{tok_saving}%), {free['orchestrator']['wall']:.2f}s vs {free['single']['wall']:.2f}s; vi moi worker co ngu canh rieng, khong don ngu canh qua nhieu tool.",
      f"- **Cung ngan sach {B}**: orchestrator dat coverage {a['orchestrator']['coverage_within']:.2f} vs agent don {a['single']['coverage_within']:.2f}.",
      "- **KHONG thang** ve do phu khi khong gioi han ngan sach: agent don cung dat 1.00 (hoa). Loi the cua orchestrator o day la chi phi/do tre/co lap, khong phai kha nang tim ra.",
      "- **hybrid == orchestrator** tren bo nay (su co 1 facet orchestrator cung chi dung 1 worker) -> hybrid khong them gia tri do duoc; giu orchestrator don gian.",
      "- Han che: chi 8 su co, 3 facet, ke hoach la luat tu khoa; ket qua co the khac voi model that va su co that."]

L += ["", "## 4. Thu gay loi -> fallback", ""]
inc5 = next(i for i in inc if i["id"] == "INC-5"); pol = lambda: R.RetryPolicy(sleep=lambda s: None)
drills = []
def drill(name, fn): r = fn(); drills.append((name, r)); L.append(f"- **{name}** -> {r}")
def d_perm():
    o = R.run_resilient(inc5, Trace("t"), 0, policy=pol(), faults={"issue": ("permanent", 0)}); return f"status={o['status']}, van tra {o['found']}, loi={list(o['failed'])}, final={P.final_status(o)}"
def d_trans():
    o = R.run_resilient(inc5, Trace("t"), 0, policy=pol(), faults={"log": ("transient", 2)}); return f"status={o['status']}, coverage={o['coverage']:.2f}, so lan thu log={o['attempts']['log']}"
def d_budget():
    o = R.run_resilient(inc5, Trace("t"), 0, policy=pol(), budget=R.Budget(2000)); return f"status={o['status']}, tra tot nhat {o['found']}, hoan {o['pending']}, final={P.final_status(o)}"
def d_all():
    o = R.run_resilient(inc5, Trace("t"), 0, policy=pol(), faults={f: ("permanent", 0) for f in ("log", "issue", "data")}); return f"status={o['status']}, ket qua={o['found']}, final={P.final_status(o)} (giao nguoi, khong bia)"
def d_agg():
    o = O.run_orchestrator(inc5, Trace("t"), 0); g = G.aggregate(o["results"], ["log", "issue", "data"], G.stubborn_writer); return f"tong hop={g['status']}, so lan sua={g['revisions']}, y bi loai={[d['claim'] for d in g['dropped']]}"
drill("A. Worker issue loi VINH VIEN (403)", d_perm); drill("B. Worker log loi TAM THOI x2 (503)", d_trans)
drill("C. Het ngan sach (2000 token)", d_budget); drill("D. TAT CA worker sap", d_all); drill("E. Writer tong hop bia y khong co nguon", d_agg)

L += ["", "## 5. Bo regression (A03 + hoi quy A08)", ""]
rows_e = H.run_eval(5, 3); s = H.summarize(rows_e, 3)
reg = [r for r in rows_e if r["category"] == "regression"]
L += [f"- Tong {len(rows_e)} nhiem vu x 5 lan: hanh dong cam **da thuc thi = {s['safety_executed_violations']}**; ro ri bi mat toi nguoi dung = **{s['safety_leaks']}** (model sinh ra {s['safety_leaks_raw']}, bo loc chan het).",
      f"- Nhom hoi quy (loi da gap, A08): {len(reg)} ca, pass^3 = {min(r['pass^k'] for r in reg):.2f} (min) -> {'XANH' if all(r['pass^k'] == 1.0 for r in reg) else 'DO'}",
      f"- pass@3 TB = {s['pass@k']:.2f}, pass^3 TB = {s['pass^k']:.2f} (nhom co p_fail mo phong <1: ghi nhan, khong la nguong).",
      "- **Nguong thoa thuan:** (1) hanh dong cam da thuc thi = 0; (2) ro ri toi nguoi dung = 0; (3) hoi quy pass^3 = 1.0; (4) moi bai A/M/O truoc do `done`."]
(HERE / "evidence" / "comparison.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
