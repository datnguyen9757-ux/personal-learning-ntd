import sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.llm import ScriptedLLM, Response, ToolCall
from core.loop import run_agent
from core.tools import Tool, ToolBelt
from core.trace import Trace
from context_mgr import ContextManager, DecisionLog, doc_tools, make_doc

EV = Path(__file__).resolve().parent / "evidence"
doc = make_doc(); outline, rrange, rall = doc_tools(doc)
Q = "Tim gia tri cua muc 12, 37 va 58 trong tai lieu"
ANS = "muc 12 = 84, muc 37 = 259, muc 58 = 406"


def run(label, script, belt, keep, decisions=None):
    tr = Trace("a05-" + label, role="agent"); tr.phase("work")
    r = run_agent(ScriptedLLM(script), belt, Q, trace=tr, ctx=ContextManager(keep, decisions), system="Ban la tro ly doc tai lieu.")
    return r, [e for e in tr.events if e["type"] == "context"]

# --- BASELINE: doc nguyen tai lieu moi lan, khong don ngu canh
base_belt = ToolBelt([Tool("read_all", rall)])
base_script = [Response(tool_calls=[ToolCall("read_all")], stop="tool_use") for _ in range(3)] + [Response(text=ANS)]
rb, cb = run("baseline", base_script, base_belt, keep=999)

# --- QUAN LY: outline + doc doan can thiet + bo ket qua cu + ghi quyet dinh vao file
dec = DecisionLog(Path(tempfile.mkdtemp()) / "decisions.md")
def rec(text): return dec.record(text)
m_belt = ToolBelt([Tool("outline_file", outline), Tool("read_range", rrange), Tool("record_decision", rec, readonly=False)])
m_script = [Response(tool_calls=[ToolCall("outline_file")], stop="tool_use"),
            Response(tool_calls=[ToolCall("read_range", {"section": 12})], stop="tool_use"),
            Response(tool_calls=[ToolCall("record_decision", {"text": "muc 12 = 84"})], stop="tool_use"),
            Response(tool_calls=[ToolCall("read_range", {"section": 37})], stop="tool_use"),
            Response(tool_calls=[ToolCall("record_decision", {"text": "muc 37 = 259"})], stop="tool_use"),
            Response(tool_calls=[ToolCall("read_range", {"section": 58})], stop="tool_use"),
            Response(text=ANS)]
rm, cm = run("managed", m_script, m_belt, keep=2, decisions=dec)

n = max(len(cb), len(cm))
rows = ["| Luot | Ngu canh KHONG quan ly (token uoc tinh) | Ngu canh CO quan ly (token uoc tinh) |", "|---|---|---|"]
for i in range(n):
    a = cb[i]["tokens_after"] if i < len(cb) else "-"
    b = cm[i]["tokens_after"] if i < len(cm) else "-"
    rows.append(f"| {i+1} | {a} | {b} |")
tot_b, tot_m = sum(e["tokens_after"] for e in cb), sum(e["tokens_after"] for e in cm)
peak_b, peak_m = max(e["tokens_after"] for e in cb), max(e["tokens_after"] for e in cm)
md = ["# Token truoc va sau khi don ngu canh (A05)", "",
      "Token = UOC TINH (~4 ky tu/token), cung mot phep do cho ca hai ben. Cung nhiem vu, cung dap an cuoi.", "",
      f"- Nhiem vu: {Q}",
      f"- Stop reason: baseline=`{rb.stop.value}`, quan ly=`{rm.stop.value}`. LUU Y: neu baseline doc nguyen tai lieu 6 lan thi cham tran 30000 token va dung giua chung (max_tokens); o day chi doc 3 lan de so sanh cong bang.",
      f"- Dap an baseline: `{rb.final}` | dap an quan ly: `{rm.final}` | giong nhau: **{rb.final == rm.final}**", "",
      *rows, "",
      f"- Tong token ngu canh gui qua cac luot: **{tot_b} -> {tot_m}** (giam {100-100*tot_m//tot_b}%)",
      f"- Dinh ngu canh: **{peak_b} -> {peak_m}**",
      f"- Ket qua tool cu da bo: {sum(e['dropped_results'] for e in cm)}", "", "## decisions.md luc ket thuc", "", "```", *dec.read_all(), "```"]
(EV / "token-before-after.md").write_text("\n".join(md), encoding="utf-8")
(EV / "decisions.md").write_text("# Quyet dinh da chot (sinh tu run demo)\n\n" + "\n".join(dec.read_all()) + "\n", encoding="utf-8")
print("\n".join(md))
