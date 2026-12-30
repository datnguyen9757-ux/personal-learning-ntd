"""TEST DOUBLE (không thuộc luồng chạy thật): client Claude Agent SDK giả, xác định, để test/eval chạy không tốn lượt và không gửi dữ liệu ra ngoài.

Cắm vào `agents.workers.CLIENT_FACTORY`. Mỗi worker được nhận ra từ bộ tool được cấp, gọi các tool THẬT qua handler (đọc DB/log thật) rồi tổng hợp kết quả
từ output của tool theo quy tắc cố định. Nó chứng minh cơ chế quanh model (giới hạn, kiểm chứng bằng chứng, retry, orchestrator, trace) — KHÔNG chứng minh chất lượng của Haiku.
"""
import json
from collections import defaultdict
from contextlib import asynccontextmanager

from claude_agent_sdk import AssistantMessage, ResultMessage, TextBlock, ToolUseBlock


def _msg(*blocks, tok=(300, 60)): return AssistantMessage(content=list(blocks), model="fake-claude", usage={"input_tokens": tok[0], "output_tokens": tok[1]})
def _call(i, name, args): return _msg(ToolUseBlock(id=str(i), name=f"mcp__wk__{name}", input=args), tok=(250, 30))
def _out(o): return json.loads(o["content"][0]["text"])


async def _log(h, hours=24):
    yield _call(1, "error_report", {"hours": hours}); rep = _out(await h["error_report"]({"hours": hours}))
    yield _call(2, "read_logs", {"file": "server", "level": "ERROR", "lines": 20}); srv = _out(await h["read_logs"]({"file": "server", "level": "ERROR", "lines": 20}))
    errs = rep["errors"]; top = next((e for e in errs if e["status"] >= 500), errs[0] if errs else None)
    lines = srv["lines"]; text = " ".join(lines).lower()
    cause = ("khóa CSDL SQLite (database is locked)" if "database is locked" in text else "timeout nguồn/ngoài" if "timeout" in text else
             "có lỗi ở server (xem log)" if lines else "chưa rõ: không có dòng log lỗi khớp") if top else "không có lỗi API trong khoảng thời gian"
    ev = [{"source": "activity_logs", "ref": f"path={top['path']};status={top['status']}" if top else f"hours={rep['hours']}", "excerpt": f"{top['count']} lần" if top else f"0 lỗi / {rep['requests']} request"}]
    if lines: ev.append({"source": "server.jsonl", "ref": "ERROR", "excerpt": lines[-1][:200]})
    yield {"affected_path": top["path"] if top else None, "status": top["status"] if top else None, "count": top["count"] if top else 0, "cause": cause,
           "summary": (f"{top['path']} trả {top['status']} {top['count']} lần/{hours}h; nguyên nhân khả dĩ: {cause}" if top else f"Không có lỗi API trong {hours}h ({rep['requests']} request)"),
           "confidence": "high" if (top and lines) else "medium" if top else "high", "evidence": ev}


async def _issue(h):
    yield _call(1, "list_issues", {"status": "active"}); d = _out(await h["list_issues"]({"status": "active"})); by = defaultdict(list)
    for i in d["items"]: by[i["page"] or "khác"].append(i)
    groups = [{"page": p, "issue_ids": [i["id"] for i in v], "titles": [i["title"] for i in v][:3], "count": len(v)} for p, v in sorted(by.items(), key=lambda kv: -len(kv[1]))]
    ev = [{"source": "issues", "ref": f"issue#{g['issue_ids'][0]}", "excerpt": g["titles"][0][:80]} for g in groups][:6]
    yield {"groups": groups, "summary": (f"{len(d['items'])} issue đang mở, {len(groups)} nhóm; nhiều nhất: {groups[0]['page']} ({groups[0]['count']})" if groups else "Không có issue đang mở"),
           "confidence": "high", "evidence": ev or [{"source": "issues", "ref": "status=active", "excerpt": "0 issue"}]}


async def _dq(h):
    yield _call(1, "scan_flights", {}); d = _out(await h["scan_flights"]({}))
    f = [{"type": "unknown_country", "count": len(d["unknown_country_ids"]), "ids": d["unknown_country_ids"][:10]}, {"type": "missing_airline", "count": len(d["missing_airline_ids"]), "ids": d["missing_airline_ids"][:10]},
         {"type": "missing_schedule", "count": len(d["missing_schedule_ids"]), "ids": d["missing_schedule_ids"][:10]}, {"type": "duplicate", "count": d["duplicate_groups"], "ids": d["duplicate_ids"][:10]}]
    ev = [{"source": "flights", "ref": f"id={s['id']}", "excerpt": s["flight_number"]} for s in d["sample"].values()] or [{"source": "flights", "ref": f"total={d['total']}", "excerpt": "không phát hiện bản ghi lỗi"}]
    bad = [x for x in f if x["count"]]
    yield {"findings": f, "summary": (f"{d['total']} chuyến; vấn đề: " + ", ".join(f"{x['type']}={x['count']}" for x in bad)) if bad else f"{d['total']} chuyến, không phát hiện vấn đề", "confidence": "high", "evidence": ev}


ALIAS_OLD = '"russian federation": "Russian Federation"}'
ALIAS_NEW = '"russian federation": "Russian Federation", "russia": "Russian Federation"}'
NORM = "flight-ops-platform/backend/app/normalize.py"


async def _rootcause(h):
    yield _call(1, "search_code", {"pattern": "COUNTRY_ALIASES ="}); hits = _out(await h["search_code"]({"pattern": "COUNTRY_ALIASES ="}))["hits"]
    hit = next(x for x in hits if x["file"] == NORM)
    yield _call(2, "read_file", {"path": NORM, "start": hit["line"], "end": hit["line"] + 3}); await h["read_file"]({"path": NORM, "start": hit["line"], "end": hit["line"] + 3})
    yield {"root_cause": "Bảng COUNTRY_ALIASES thiếu ánh xạ 'russia' -> 'Russian Federation': nguồn gửi cùng một nước bằng hai tên nên báo cáo theo quốc gia tách làm hai dòng.",
           "files": [{"path": NORM, "lines": str(hit["line"])}], "fix_plan": "Thêm 'russia' vào COUNTRY_ALIASES và một test hồi quy chứng minh hai tên cho cùng một quốc gia.",
           "needs_business_decision": "Chọn tên chuẩn: 'Russian Federation' (đang chiếm đa số) hay 'Russia'.", "confidence": "high",
           "evidence": [{"source": "code", "ref": f"{NORM}:{hit['line']}", "excerpt": hit["text"][:100]}]}


async def _fixer(h):
    yield _call(1, "search_code", {"pattern": "COUNTRY_ALIASES ="}); await h["search_code"]({"pattern": "COUNTRY_ALIASES ="})
    yield _call(2, "replace_in_file", {}); r = _out(await h["replace_in_file"]({"path": NORM, "old": ALIAS_OLD, "new": ALIAS_NEW})); assert r["ok"]
    test = ('from app.normalize import resolve_origin\n\n\ndef test_russia_and_russian_federation_are_one_country():\n'
            '    a = resolve_origin("SVO", "Moscow", country="RUSSIA", airport="Sheremetyevo")["country"]\n'
            '    b = resolve_origin("LED", "St Petersburg", country="RUSSIAN FEDERATION", airport="Pulkovo")["country"]\n    assert a == b == "Russian Federation"\n')
    yield _call(3, "create_file", {}); await h["create_file"]({"path": "flight-ops-platform/backend/tests/test_country_alias_russia.py", "content": test})
    yield _call(4, "run_tests", {}); t = _out(await h["run_tests"]({}))
    hit = next(x for x in _out(await h["search_code"]({"pattern": '"russia": "Russian Federation"'}))["hits"] if x["file"] == NORM)
    yield {"evidence": [{"source": "code", "ref": f"{NORM}:{hit['line']}", "excerpt": hit["text"][:100]}], "summary": "Thêm alias 'russia' và test hồi quy; test " + ("pass" if t["passed"] else "FAIL"), "changed_files": [NORM, "flight-ops-platform/backend/tests/test_country_alias_russia.py"],
           "tests_added": ["test_russia_and_russian_federation_are_one_country"], "confidence": "high", "notes": None}


async def _reviewer(h):
    yield _call(1, "get_diff", {}); diff = (await h["get_diff"]({}))["content"][0]["text"]
    yield _call(2, "get_checks", {}); chk = _out(await h["get_checks"]({}))
    bad = [c for c in chk["checks"] if c["status"] == "fail"]; warn = [c for c in chk["checks"] if c["status"] == "warn"]
    line = next((l[1:].strip() for l in diff.splitlines() if l.startswith("+") and not l.startswith("+++")), "")
    asp = lambda area: {"verdict": "fail" if any(c["area"] == area for c in bad) else "warn" if any(c["area"] == area for c in warn) else "pass",
                        "findings": [c["name"] + ": " + c["detail"][:120] for c in chk["checks"] if c["area"] == area and c["status"] != "pass"] or ["không có vấn đề"]}
    yield {"verdict": "reject" if bad else "approve_with_notes" if warn else "approve", "aspects": {"code_review": asp("code"), "security": asp("security"), "tests": asp("tests"), "deploy": asp("deploy")},
           "summary": f"{len(chk['checks'])} kiểm tra: {len(bad)} fail, {len(warn)} cảnh báo.", "confidence": "high", "evidence": [{"source": "diff", "ref": "diff", "excerpt": line[:80]}]}


async def _script(handlers):
    names = set(handlers); gen = _reviewer(handlers) if "get_checks" in names else _fixer(handlers) if "replace_in_file" in names else _rootcause(handlers) if "read_file" in names else _log(handlers) if "error_report" in names else _issue(handlers) if "list_issues" in names else _dq(handlers)
    final = None
    async for x in gen:
        if isinstance(x, dict): final = x
        else: yield x
    yield _msg(TextBlock(text=json.dumps(final, ensure_ascii=False)))
    yield ResultMessage(subtype="success", duration_ms=5, duration_api_ms=4, is_error=False, num_turns=3, session_id="fake", stop_reason="end_turn", total_cost_usd=0.0, usage={"input_tokens": 800, "output_tokens": 150}, result=None)


@asynccontextmanager
async def fake_client(options, handlers):
    class C:
        async def query(self, prompt): pass
        def receive_response(self): return _script(handlers)
    yield C()
