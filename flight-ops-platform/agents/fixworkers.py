"""Worker "code": root-cause (đọc mã) và fixer (sửa trong worktree). Dùng chung vòng lặp với workers.py (Claude Agent SDK mặc định, DeepSeek nếu có khóa)."""
import re
from pathlib import Path

from . import workers as W
from .core import claude_sdk as CS, deepseek as DS
from .core.delegation import validate_result
from .core.guard import make_guard
from .core.loop import Limits, run_agent
from .core.tools import Tool, ToolBelt
from .skills import load_skill, load_spec

WRITE_TOOLS = {"replace_in_file", "create_file"}
CODE_LIMITS = {"root-cause": {"max_turns": 12, "max_tokens": 60000, "max_seconds": 180}, "fixer": {"max_turns": 18, "max_tokens": 90000, "max_seconds": 420},
              "reviewer": {"max_turns": 10, "max_tokens": 50000, "max_seconds": 180}}
BUDGET_USD = {"root-cause": 0.30, "fixer": 0.60, "reviewer": 0.30}
SCHEMAS = {"reviewer": {"required": ["verdict", "aspects", "summary", "confidence", "evidence"], "types": {"aspects": "dict", "evidence": "list"}},
           "root-cause": {"required": ["root_cause", "files", "fix_plan", "confidence", "evidence"], "types": {"files": "list", "evidence": "list"}},
           "fixer": {"required": ["summary", "changed_files", "confidence", "evidence"], "types": {"changed_files": "list", "evidence": "list"}}}
ASPECTS = ("code_review", "security", "tests", "deploy")
GUIDE = {
    "reviewer": 'Gọi get_diff và get_checks trước. Câu trả lời CUỐI là MỘT object JSON: verdict ("approve"|"approve_with_notes"|"reject"), aspects (object có ĐỦ 4 khóa code_review, security, tests, deploy; mỗi khóa là {"verdict":"pass"|"warn"|"fail","findings":[chuỗi]}), '
                'summary (chuỗi), confidence (high|medium|low), evidence (danh sách {"source":"code"|"diff","ref":"đường/dẫn.py:SỐ_DÒNG" hoặc "đường/dẫn.py","excerpt":"trích ĐÚNG nội dung từ file hiện tại (source code) hoặc từ diff (source diff)"}).',
    "root-cause": 'Câu trả lời CUỐI là MỘT object JSON: root_cause (chuỗi: nguyên nhân gốc, nói rõ vì sao), files (danh sách {"path","lines"}), fix_plan (chuỗi: sửa tối thiểu gì, ở đâu, và test hồi quy nào), '
                  'needs_business_decision (chuỗi hoặc null: điểm cần admin quyết định), confidence (high|medium|low), evidence (danh sách {"source":"code","ref":"đường/dẫn.py:SỐ_DÒNG","excerpt":"trích ĐÚNG nội dung dòng đó"}).',
    "fixer": 'Câu trả lời CUỐI là MỘT object JSON: summary (chuỗi), changed_files (danh sách đường dẫn đã sửa/tạo), tests_added (danh sách), confidence (high|medium|low), notes (chuỗi hoặc null), evidence (danh sách {"source":"code","ref":"đường/dẫn.py:SỐ_DÒNG","excerpt":"trích ĐÚNG dòng ĐÃ SỬA/THÊM trong file hiện tại"}).',
}


def verify_code_evidence(root: Path, payload: dict, diff: str = "") -> tuple[bool, list[str]]:
    """Mỗi bằng chứng 'code' phải có thật: file tồn tại, dòng tồn tại và chứa excerpt."""
    bad = []
    for e in payload.get("evidence", []):
        if e.get("source") == "diff" and diff:
            if str(e.get("excerpt", "")).strip()[:80] not in diff or not str(e.get("excerpt", "")).strip(): bad.append(f"diff không chứa trích dẫn của {e.get('ref')}")
            continue
        if e.get("source") != "code": bad.append(f"nguồn lạ: {e.get('source')}"); continue
        m = re.fullmatch(r"(.+):(\d+)", str(e.get("ref", "")))
        if not m: bad.append(f"ref sai định dạng: {e.get('ref')}"); continue
        try:
            f = (root / m.group(1)).resolve()
            if root.resolve() not in f.parents: raise OSError
            line = f.read_text(encoding="utf-8").splitlines()[int(m.group(2)) - 1]
        except (OSError, IndexError): bad.append(f"không có {e.get('ref')}"); continue
        if str(e.get("excerpt", "")).strip()[:80] not in line: bad.append(f"{e.get('ref')} không chứa trích dẫn")
    return (not bad and bool(payload.get("evidence"))), bad


def run_code_worker(name: str, task: str, tools: dict, parent, verify_root: Path | None = None, diff: str = "") -> dict:
    spec = load_spec(name); lim = CODE_LIMITS[name]
    tr = parent.child(name, role="subagent"); tr.phase("delegated")
    parent.emit("delegate", input=task[:300], to=name, child_trace=tr.trace_id)
    system = spec["system"] + "\n\n## Định dạng kết quả\n" + GUIDE[name] + "\nChỉ dùng dữ liệu từ kết quả tool; không bịa đường dẫn, số dòng hay trích dẫn."
    for sk in spec["skills"]:
        s = load_skill(sk); system += "\n\n## Skill: " + s["name"] + "\n" + s["body"]; tr.emit("skill", skill=s["name"], input=s["description"], path=s["path"])
    if CS.configured():
        res = CS.run_sdk_agent(task, system, tools, Limits(**lim), tr, client_factory=W.CLIENT_FACTORY, budget_usd=BUDGET_USD[name])
    else:
        llm = DS.DeepSeekLLM({n: sp for n, (_, sp) in tools.items()}, transport=W.TRANSPORT)
        res = run_agent(llm, ToolBelt([Tool(n, f, readonly=n not in WRITE_TOOLS) for n, (f, _) in tools.items()]), task, Limits(**lim), tr, guard=make_guard(mode="execute" if name == "fixer" else "plan"), system=system)
    out = {"subagent": name, "trace_id": tr.trace_id, "stop": res.stop.value, "tokens": res.tokens, "turns": res.turns}
    try: payload = DS.parse_json(res.final)
    except Exception: return {**out, "status": "invalid", "problems": ["kết quả không phải JSON"], "ev_ok": False}
    errs = validate_result(payload, SCHEMAS[name])
    if name == "reviewer" and not errs:
        asp = payload.get("aspects", {}); errs += [f"thiếu khía cạnh '{k}'" for k in ASPECTS if not isinstance(asp.get(k), dict) or asp[k].get("verdict") not in ("pass", "warn", "fail")]
        if payload.get("verdict") not in ("approve", "approve_with_notes", "reject"): errs.append("verdict sai")
    ev_ok, bad = (False, []) if errs else verify_code_evidence(verify_root, payload, diff)
    out.update(status="invalid" if errs or not ev_ok else "ok", problems=errs + bad, result=payload, ev_ok=ev_ok)
    tr.emit("verify", ok=out["status"] == "ok", problems=out["problems"], input=f"{len(payload.get('evidence', []))} bằng chứng")
    return out
