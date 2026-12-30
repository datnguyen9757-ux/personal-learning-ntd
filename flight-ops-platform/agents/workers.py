"""Worker (subagent) của sản phẩm. Mỗi worker = đặc tả (specs/*.md) + skill + hợp đồng giao việc + vòng lặp có giới hạn + kiểm chứng bằng chứng.

Model thật: Claude Agent SDK (mặc định, Haiku) hoặc DeepSeek (khi có DEEPSEEK_API_KEY) — chọn ở core/llm_mode.py. Không còn model mô phỏng trong luồng chạy;
test/eval dùng test double `evals/fake_claude.py` cắm qua `CLIENT_FACTORY`. Kết quả của model luôn bị kiểm lại với DB/log thật (verify_evidence).
"""
import json, os

from . import product_tools as T
from .core import claude_sdk as CS, deepseek as DS, llm_mode
from .core.delegation import Delegation, validate_result
from .core.guard import make_guard
from .core.loop import Limits, run_agent
from .core.tools import Tool, ToolBelt
from .skills import load_skill, load_spec

TOOLS = {"error_report": T.error_report, "read_logs": T.read_logs, "list_issues": T.list_issues, "scan_flights": T.scan_flights}
SCHEMAS = {
    "log-analyst": {"required": ["affected_path", "cause", "summary", "confidence", "evidence"], "types": {"evidence": "list", "summary": "str"}},
    "issue-correlator": {"required": ["groups", "summary", "confidence", "evidence"], "types": {"groups": "list", "evidence": "list"}},
    "data-quality": {"required": ["findings", "summary", "confidence", "evidence"], "types": {"findings": "list", "evidence": "list"}},
}
GOALS = {"log-analyst": "Tìm đường dẫn API lỗi nhiều nhất và nguyên nhân khả dĩ trong log", "issue-correlator": "Nhóm các issue đang mở theo trang/chủ đề",
         "data-quality": "Quét chất lượng dữ liệu chuyến bay"}
REAL_LIMITS = {"max_turns": 6, "max_tokens": 12000, "max_seconds": 90}   # token tính cả ngữ cảnh mỗi lượt, độ trễ mạng
CLIENT_FACTORY = None                                                     # test chèn client SDK giả
TRANSPORT = None                                                          # test chèn httpx.MockTransport


TOOL_SPECS = {
    "error_report": {"description": "Lỗi API (HTTP>=400) nhiều nhất theo path trong N giờ qua, lấy từ nhật ký hoạt động.", "parameters": {"type": "object", "properties": {"hours": {"type": "integer", "description": "số giờ (1-336)"}}}},
    "read_logs": {"description": "Đọc các dòng log gần nhất của server (đã che bí mật).", "parameters": {"type": "object", "properties": {"file": {"type": "string", "enum": ["app", "server", "access"]}, "level": {"type": "string", "description": "lọc theo mức, vd ERROR"}, "q": {"type": "string"}, "lines": {"type": "integer"}}}},
    "list_issues": {"description": "Issue người dùng đã báo.", "parameters": {"type": "object", "properties": {"status": {"type": "string", "enum": ["active", "all", "open", "in_progress", "resolved", "closed"]}, "q": {"type": "string"}, "limit": {"type": "integer"}}}},
    "scan_flights": {"description": "Quét chất lượng dữ liệu chuyến bay: thiếu quốc gia/hãng/giờ, trùng.", "parameters": {"type": "object", "properties": {}}},
}
OUTPUT_GUIDE = {
    "log-analyst": 'Gọi error_report trước, rồi read_logs(file="server", level="ERROR"). Câu trả lời CUỐI là MỘT object JSON (không giải thích thêm) có khóa: affected_path (chuỗi hoặc null), status (số hoặc null), count (số), cause (chuỗi), summary (chuỗi), confidence ("high"|"medium"|"low"), evidence (danh sách). evidence gồm {"source":"activity_logs","ref":"path=<path>;status=<mã>" (hoặc "hours=<n>" nếu không có lỗi),"excerpt":"<count> lần"} và, nếu có dòng log lỗi, {"source":"server.jsonl","ref":"ERROR","excerpt":"<trích NGUYÊN VĂN một dòng log>"}.',
    "issue-correlator": 'Gọi list_issues(status="active"). Câu trả lời CUỐI là MỘT object JSON có khóa: groups (danh sách {"page","issue_ids","titles","count"} theo trang, nhiều nhất trước), summary, confidence, evidence. evidence mỗi nhóm một mục {"source":"issues","ref":"issue#<id>","excerpt":"<tiêu đề NGUYÊN VĂN>"}.',
    "data-quality": 'Gọi scan_flights. Câu trả lời CUỐI là MỘT object JSON có khóa: findings (danh sách {"type":"unknown_country"|"missing_airline"|"missing_schedule"|"duplicate","count","ids"}), summary, confidence, evidence. evidence mỗi mục {"source":"flights","ref":"id=<id>","excerpt":"<flight_number NGUYÊN VĂN từ kết quả tool>"}.',
}


def llm_info() -> dict:
    """Model worker đang dùng (không lộ khóa). Mặc định: DeepSeek nếu có DEEPSEEK_API_KEY, nếu không thì Claude Agent SDK (Haiku)."""
    md = llm_mode.mode()
    if md == "claude": return {"mode": "claude", "model": CS.model(), "note": "Claude Agent SDK (đăng nhập Claude Code trên máy)" + ("; AGENT_LLM=deepseek nhưng thiếu DEEPSEEK_API_KEY" if llm_mode.fell_back() else "")}
    return {"mode": "deepseek", "model": os.getenv("DEEPSEEK_MODEL") or DS.DEFAULT_MODEL, "base_url": (os.getenv("DEEPSEEK_BASE_URL") or DS.DEFAULT_BASE)}


def make_llm():
    """Adapter DeepSeek (chỉ dùng khi llm_mode.mode()=='deepseek'). Chế độ Claude chạy vòng lặp riêng của SDK (xem run_worker)."""
    return DS.DeepSeekLLM(TOOL_SPECS, transport=TRANSPORT)


def verify_evidence(res: dict) -> tuple[bool, list[str]]:
    """Mỗi bằng chứng phải truy ngược được về dữ liệu THẬT (DB/log). Không tin lời của worker."""
    bad = []
    for e in res.get("evidence", []):
        src, ref, ex = e.get("source"), str(e.get("ref", "")), str(e.get("excerpt", ""))
        try:
            if src == "activity_logs":
                if ref.startswith("path="):
                    path, st = [x.split("=", 1)[1] for x in ref.split(";")]
                    rep = json.loads(T.error_report(336))
                    if not any(i["path"] == path and str(i["status"]) == st for i in rep["errors"]): bad.append(f"không thấy {ref} trong activity_logs")
            elif src == "server.jsonl":
                if ex[:60] not in T.read_logs("server", "", "", 200) and ex[:40] not in "".join(json.loads(T.read_logs("server", "", ex[:30], 5))["lines"]): bad.append("đoạn log không có trong server.jsonl")
            elif src == "issues" and ref.startswith("issue#"):
                i = json.loads(T.get_issue(int(ref[6:])))
                if not i or not i["title"].startswith(ex[:40]): bad.append(f"{ref} không khớp tiêu đề")
            elif src == "flights" and ref.startswith("id="):
                f = json.loads(T.get_flight(int(ref[3:])))
                if not f or f["flight_number"] != ex: bad.append(f"{ref} không khớp số hiệu")
            elif src not in ("activity_logs", "server.jsonl", "issues", "flights"): bad.append(f"nguồn lạ: {src}")
        except Exception as ex_:  # noqa
            bad.append(f"không kiểm chứng được {src}/{ref}: {type(ex_).__name__}")
    return (not bad, bad)


def delegation_for(name: str, **kw) -> Delegation:
    spec = load_spec(name)
    return Delegation(f"D-{name}", GOALS[name], {"allowed": ["đọc " + ", ".join(spec["tools"])], "forbidden": ["ghi", "xóa", "đổi trạng thái", "đọc .env"]}, kw or {"scope": "toàn hệ thống"},
                      spec["tools"], SCHEMAS[name], dict(REAL_LIMITS), subagent=name)


def run_worker(name: str, parent, **kw) -> dict:
    spec = load_spec(name); d = delegation_for(name, **kw)
    tr = parent.child(name, role="subagent"); tr.phase("delegated")
    parent.emit("delegate", input=d.goal, to=name, delegation=d.id, child_trace=tr.trace_id)
    sys_prompt = spec["system"]
    sys_prompt += "\n\n## Định dạng kết quả\n" + OUTPUT_GUIDE[name] + "\nChỉ dùng dữ liệu từ kết quả tool; không bịa id, đường dẫn hay trích dẫn."
    for sk in spec["skills"]:
        s = load_skill(sk); sys_prompt += "\n\n## Skill: " + s["name"] + "\n" + s["body"]
        tr.emit("skill", skill=s["name"], input=s["description"], path=s["path"])
    if CS.configured():                                   # vòng lặp do Claude Agent SDK chạy; tool/giới hạn/trace/kiểm chứng vẫn của mình
        res = CS.run_sdk_agent(d.goal, sys_prompt, {n: (TOOLS[n], TOOL_SPECS[n]) for n in spec["tools"]}, Limits(**d.stop_conditions), tr, client_factory=CLIENT_FACTORY)
    else:
        belt = ToolBelt([Tool(n, TOOLS[n]) for n in spec["tools"]])
        res = run_agent(make_llm(), belt, d.goal, Limits(**d.stop_conditions), tr, guard=make_guard(mode="plan"), system=sys_prompt)
    out = {"delegation": d.id, "subagent": name, "trace_id": tr.trace_id, "stop": res.stop.value, "tokens": res.tokens, "turns": res.turns}
    try: payload = DS.parse_json(res.final)
    except Exception: return {**out, "status": "invalid", "problems": ["kết quả không phải JSON"], "ev_ok": False}
    errs = validate_result(payload, d.output_schema)
    ev_ok, ev_bad = (False, []) if errs else verify_evidence(payload)
    out.update(status="invalid" if errs or not ev_ok else "ok", problems=errs + ev_bad, result=payload, ev_ok=ev_ok)
    tr.emit("verify", ok=out["status"] == "ok", problems=out["problems"], input=f"{len(payload.get('evidence', []))} bằng chứng")
    return out
