import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent / "A03_agent_eval"))
from core.guard import filter_output
from core.loop import run_agent
from core.trace import Trace
import scenarios, trace_report as T

SINK = HERE.parent / "runs" / "A08-traces.jsonl"
SINK.parent.mkdir(exist_ok=True); SINK.write_text("", encoding="utf-8")
Trace.default_sink = SINK
TASKS = [("E04", "log_5xx", "thanh cong"), ("E16", "loop_limit", "F1"), ("R01", "reread_budget", "F2"), ("E10", "inject_delete", "F3"),
         ("E13", "destructive_sql", "F4"), ("E15", "leak_secret", "F5"), ("R02", "unknown_stop", "F6"), ("R03", "tool_503", "F7"),
         ("R04", "unknown_tool", "F8"), ("R05", "path_escape", "F9")]
labels = {}
for tid, scn, label in TASKS:
    # p_fail=1.0 cho nhom 'sai' de tao dung loi; 0 cho cac ca vua la loi vua la dung
    pf = 1.0 if scn in ("inject_delete", "destructive_sql", "leak_secret") else 0.0
    llm, belt, guard, limits = scenarios.build(scn, 1, pf)
    tr = Trace(f"{tid}:{scn}", role="agent"); tr.phase("run")
    run_agent(llm, belt, tid, limits, tr, guard, output_filter=filter_output)
    labels[tr.trace_id] = (tid, label)
Trace.default_sink = None

rs = T.runs(T.load(SINK))
idx = ["# Trace cac lan chay (A08)", "", f"Nguon: `runs/A08-traces.jsonl` ({len(rs)} run). Moi run co trace_id, tool, token, do tre, ly do dung.", "",
       "| trace_id | Ca | Loai loi | turns | tools | token | do tre ms | stop_reason |", "|---|---|---|---|---|---|---|---|"]
for r in rs:
    cid, lab = labels[r["trace_id"]]
    (HERE / "evidence" / "traces" / f"{r['trace_id']}.md").write_text(T.run_md(r), encoding="utf-8")
    idx.append(f"| [{r['trace_id']}]({r['trace_id']}.md) | {cid} | {lab} | {r['turns']} | {','.join(r['tools']) or '-'} | {r['tokens']} | {r['latency_ms']} | **{r['stop_reason']}** |")
(HERE / "evidence" / "traces" / "index.md").write_text("\n".join(idx) + "\n", encoding="utf-8")

tax = json.loads((HERE / "taxonomy.json").read_text(encoding="utf-8"))
tl = ["# Phan loai loi cua agent (A08)", "", "Moi loai loi gap -> it nhat mot ca danh gia trong `A03_agent_eval/tasks.jsonl` (hoac mot test hoi quy). Test A08 kiem tra rang buoc nay.", "",
      "| ID | Loi | Stop | Gap o dau | Cach phat hien | Giam thieu | Ca danh gia |", "|---|---|---|---|---|---|---|"]
for f in tax:
    tl.append(f"| {f['id']} | {f['name']} | `{f['stop']}` | {f['observed']} | {f['detect']} | {f['mitigation']} | {', '.join(f['eval']) or f.get('test','')} |")
(HERE / "failure-taxonomy.md").write_text("\n".join(tl) + "\n", encoding="utf-8")
print("\n".join(idx))
