import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent / "O01_routing_orchestration"))
from core.trace import Trace
import orchestrator as O, aggregate as G

# round-2 writer: nhan feedback va sua dung (mo phong model biet nghe feedback)
def fixing_writer(results, feedback, rnd):
    return G.sloppy_writer(results, feedback, rnd) if rnd == 1 else G.good_writer(results)

tr = Trace("aggregator", HERE.parent / "runs" / "O03-aggregate.jsonl", role="orchestrator"); tr.phase("aggregate")
inc = {i["id"]: i for i in O.load_incidents()}["INC-5"]
out = O.run_orchestrator(inc, tr, 0)
agg = G.aggregate(out["results"], ["log", "issue", "data"], fixing_writer, trace=tr); L = ["# Truoc / sau khi sua (O03)", "", f"Su co: {inc['id']} - {inc['text']}", "Worker xong: " + ", ".join(sorted(out["results"])), "",
     f"Ban tong hop viet boi writer mo phong; ROUND 1 co CHU Y 3 loi de chung minh evaluator. Tran vong sua = {G.MAX_ROUNDS}.", ""]
for h in agg["history"]:
    L += [f"## Vong {h['round']}" + (" (TRUOC khi sua)" if h["round"] == 1 else " (SAU khi sua)"), "", "Findings:"]
    L += [f"- {f['claim']}   *(nguon: {f['support']}; evidence: {len(f['evidence'])})*" for f in h["findings"]]
    L += ["", "Evaluator:" + (" **dat**" if not h["violations"] else "")]
    L += [f"- `{r}` ket luan #{i}: {d}" for i, r, d in h["violations"]]
    L += [""]
L += [f"## Ket qua: status=**{agg['status']}**, so vong={agg['rounds']}, so lan sua={agg['revisions']}", ""]
(HERE / "evidence" / "before-after.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
stub = G.aggregate(out["results"], ["log", "issue", "data"], G.stubborn_writer)
print(f"[writer cung dau] status={stub['status']} rounds={stub['rounds']} (tran {G.MAX_ROUNDS} sua) bi loai={[d['claim'] for d in stub['dropped']]}")
