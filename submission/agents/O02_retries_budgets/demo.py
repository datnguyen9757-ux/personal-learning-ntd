import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from core.trace import Trace
from core.trace import Trace as _T
from pathlib import Path as _P
_S = _P(__file__).resolve().parents[1] / "runs" / "O02-resilient.jsonl"; _S.parent.mkdir(exist_ok=True); _S.write_text("", encoding="utf-8"); _T.default_sink = _S
import resilient as R, orchestrator as O

slept = []
pol = lambda: R.RetryPolicy(max_attempts=3, base=0.2, sleep=slept.append)
inc = {i["id"]: i for i in O.load_incidents()}
out = []
def p(s=""): out.append(s); print(s)
def show(tr):
    for e in tr.events:
        if e["type"] == "retry": p(f"  [retry] {e['label']} lan {e['attempt']}: {e['outcome']}" + (f" ({e['error']})" if e.get("error") else "") + (f" backoff={e['backoff_s']}s" if e.get("backoff_s") else ""))
        if e["type"] == "decision": p(f"  [decision] {e['what']}: {e['chosen']} - {e['reason']}")

p("== A. Loi TAM THOI: worker log tra 503 hai lan roi phuc hoi (retry + backoff)")
tr = Trace("resilient", role="orchestrator"); r = R.run_resilient(inc["INC-5"], tr, 0, policy=pol(), faults={"log": ("transient", 2)})
show(tr); p(f"  -> status={r['status']} coverage={r['coverage']:.2f} attempts={r['attempts']} backoff da ngu={[round(x,2) for x in slept]}")

p("\n== B. Loi VINH VIEN: worker issue bi 403 -> KHONG retry, cac worker khac van tra ket qua")
slept.clear(); tr = Trace("resilient", role="orchestrator"); r = R.run_resilient(inc["INC-5"], tr, 0, policy=pol(), faults={"issue": ("permanent", 0)})
show(tr); p(f"  -> status={r['status']} found={r['found']} failed={r['failed']} attempts={r['attempts']} so lan ngu={len(slept)}")

p("\n== C. Het luot retry: worker data 503 mai mai")
slept.clear(); tr = Trace("resilient", role="orchestrator"); r = R.run_resilient(inc["INC-3"], tr, 0, policy=pol(), faults={"data": ("transient", 99)})
show(tr); p(f"  -> status={r['status']} best_effort={r['best_effort']} reasons={r['reasons']}")

p("\n== D. Khong lap tac dung phu: ghi chu 'ack bi mat', retry CO idempotency key")
srv = R.NoteServer(ack_loss_first=1)
res, n = R.call_with_retry(lambda: srv.add_note("S2 high by-country", key="INC-5:note"), pol(), None, "add_note")
p(f"  co key  : {n} lan goi, server co {len(srv.notes)} ghi chu {srv.notes}")
srv2 = R.NoteServer(ack_loss_first=1)
R.call_with_retry(lambda: srv2.add_note("S2 high by-country"), pol(), None, "add_note")
p(f"  KHONG key: server co {len(srv2.notes)} ghi chu (lap!) {srv2.notes}")

p("\n== E. Het ngan sach -> ket qua tot nhat + trang thai (ngan sach 2000 token cho su co 3 facet)")
tr = Trace("resilient", role="orchestrator"); b = R.Budget(2000)
r = R.run_resilient(inc["INC-5"], tr, 0, policy=pol(), budget=b)
show(tr); p(f"  -> status={r['status']} found={r['found']} pending={r['pending']} da dung={r['budget_spent']}/2000 reasons={r['reasons']}")
(HERE / "evidence" / "tool-failure.log").write_text("\n".join(out) + "\n", encoding="utf-8")
