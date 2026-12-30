import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from core.trace import Trace
import subagent as S

tr = Trace("orchestrator-demo", HERE.parent / "runs" / "A07-delegation.jsonl", role="orchestrator"); tr.phase("delegate")
d1, d2 = S.standard_delegations()
out = []
def p(s=""): out.append(s); print(s)
p("== Hop dong giao viec D-001 (rut gon)"); p(d1.to_md().split("## Dac ta may doc")[0])
results, dt, plan = S.run_many([d1, d2], tr, delay=0.2)
p(f"== Ke hoach chay: song song={plan['parallel']} tuan tu={plan['sequential']}  (tong {dt:.2f}s, 2 viec x 0.2s/tool)")
for r in results:
    p(f"\n-- {r['delegation']} {r.get('subagent')} status={r['status']} stop={r.get('stop')} turns={r.get('turns')} tokens={r.get('tokens')} trace={r.get('trace_id')}")
    p(json.dumps(r.get("result", r.get("problems")), ensure_ascii=False, indent=1))
tr.emit("stop", reason="end_turn")
(HERE / "evidence" / "delegation.log").write_text("\n".join(out) + "\n", encoding="utf-8")
