import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from core.trace import Trace
import orchestrator as O

SINK = HERE.parent / "runs" / "O01-orchestration.jsonl"; SINK.write_text("", encoding="utf-8") if SINK.exists() else None
Trace.default_sink = SINK
out = []
def p(s=""): out.append(s); print(s)
DELAY = 0.1
inc = O.load_incidents()
p(f"== Chia viec cho nhieu worker: {inc[4]['id']} '{inc[4]['text']}'")
tr = Trace("orchestrator", role="orchestrator"); tr.phase("fanout")
r = O.run_orchestrator(inc[4], tr, DELAY)
for e in tr.events:
    if e["type"] in ("decision", "delegate"): p("  " + json.dumps({k: v for k, v in e.items() if k in ("type", "what", "chosen", "reason", "to", "delegation", "child_trace")}, ensure_ascii=False))
p(f"  workers={r['workers']} coverage={r['coverage']:.2f} found={r['found']} tokens={r['tokens']} wall={r['wall_s']}s")
(HERE / "evidence" / "fanout.log").write_text("\n".join(out) + "\n", encoding="utf-8")

rows = []
for mode in ("router", "orchestrator"):
    for i in inc:
        t = Trace(mode, role="orchestrator"); t.phase("run")
        rows.append(O.run_router(i, t, DELAY) if mode == "router" else O.run_orchestrator(i, t, DELAY))
def agg(m):
    R = [x for x in rows if x["mode"] == m]
    return {"coverage": sum(x["coverage"] for x in R) / len(R), "tokens": sum(x["tokens"] for x in R), "wall": sum(x["wall_s"] for x in R), "full": sum(x["coverage"] == 1 for x in R)}
a, b = agg("router"), agg("orchestrator")
md = ["# Router don gian vs Orchestrator (O01)", "", f"{len(inc)} su co co dap an. Model/worker mo phong; do tre moi tool = {DELAY}s. Router = 1 tu khoa -> 1 worker.", "",
      "| Su co | Can facet | Router: tim duoc | cov | Orchestrator: tim duoc | cov | worker orch |", "|---|---|---|---|---|---|---|"]
for i in inc:
    ro = next(x for x in rows if x["mode"] == "router" and x["incident"] == i["id"]); oc = next(x for x in rows if x["mode"] == "orchestrator" and x["incident"] == i["id"])
    md.append(f"| {i['id']} | {','.join(i['needs'])} | {','.join(ro['found']) or '-'} | {ro['coverage']:.2f} | {','.join(oc['found']) or '-'} | {oc['coverage']:.2f} | {oc['n_workers']} |")
md += ["", "| Phuong an | Coverage TB | Su co dat 100% | Tong token (uoc tinh) | Tong thoi gian |", "|---|---|---|---|---|",
       f"| Router | {a['coverage']:.2f} | {a['full']}/{len(inc)} | {a['tokens']} | {a['wall']:.1f}s |", f"| Orchestrator | {b['coverage']:.2f} | {b['full']}/{len(inc)} | {b['tokens']} | {b['wall']:.1f}s |", "",
       "## Ket luan (do duoc, khong phai y kien)",
       f"- Router **re hon** ({a['tokens']} vs {b['tokens']} token) va du cho su co 1 facet ({sum(1 for i in inc if len(i['needs'])==1)} su co).",
       f"- Router chi tim duoc 1 facet nen **bo sot** o su co da facet: coverage {a['coverage']:.2f} vs {b['coverage']:.2f}.",
       "- => Dung router truoc; chi bat orchestrator khi router khong du (nhieu facet khop). Day la thiet ke O04 se danh gia.",
       "- Luu y: ke hoach cua orchestrator o day la luat tu khoa (khong phai model that); so sanh phan anh co che chia viec, khong phai chat luong suy luan."]
(HERE / "evidence" / "routing-vs-orchestrator.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))
Trace.default_sink = None
