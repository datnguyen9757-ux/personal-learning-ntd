"""Luồng tự sửa lỗi: ticket -> orchestrator điều phối agent phân tích -> root-cause -> fixer (nhánh riêng) -> kiểm chứng độc lập -> báo cáo -> CHỜ admin phê duyệt.

Ràng buộc cứng (code, không phụ thuộc prompt):
  * BASE (mặc định = nhánh đang checkout, vd mock-project) KHÔNG bị agent chạm vào: agent chỉ có công cụ trong worktree của nhánh agent/*.
    Cuối luồng kiểm tra HEAD của BASE trước = sau (bằng chứng "không đụng nhánh chính" ghi trong báo cáo).
  * Thay đổi vào BASE chỉ xảy ra trong `approve()` (admin bấm), qua gitops.merge_into_base cần Approval.
  * Kiểm chứng KHÔNG tin lời fixer: pipeline tự chạy lại test và đọc diff thật; sửa file ngoài phạm vi => từ chối.
"""
import json, re, time, uuid
from pathlib import Path

from agents import codetools, gitops, reviewchecks
from agents.core.trace import Trace
from agents.fixworkers import run_code_worker
from agents.workers import llm_info
from orchestrator import orchestrator as ORCH

STAGES = ["intake", "triage", "root_cause", "fix", "verify", "review", "report", "awaiting_approval"]
ALLOWED_PREFIX = codetools.WRITE_ALLOW


class Pipeline:
    """Một lần xử lý ticket. `store` là callable(dict) lưu trạng thái (JSON) sau mỗi bước; `emit` là callable(stage, status, text) cho khung hoạt động."""

    def __init__(self, ticket: dict, repo: Path, wt_root: Path, base: str | None = None, store=lambda d: None, emit=lambda *a, **k: None,
                 app_subdir="flight-ops-platform/backend", sink: Path | None = None, triage=None, test_cmd=None):
        self.t, self.repo, self.wt_root, self.store, self.emit = ticket, Path(repo), Path(wt_root), store, emit
        self.base = base or gitops.current_branch(self.repo); self.app_subdir, self.sink, self.test_cmd = app_subdir, sink, test_cmd
        self.triage = triage or (lambda text: ORCH.run(text, sink=sink))
        self.id = ticket.get("id") or uuid.uuid4().hex[:8]
        self.state = {"id": self.id, "ticket": ticket, "base": self.base, "branch": f"agent/fix-{ticket.get('issue_id', self.id)}-{gitops.slug(ticket.get('title', ''))}",
                      "status": "running", "stage": "intake", "steps": [], "tokens": 0, "llm": llm_info(), "created": gitops.now_iso()}

    # ---- helpers
    def _step(self, stage, status, text, **extra):
        self.state["stage"] = stage
        self.state["steps"].append({"stage": stage, "status": status, "text": text, "at": gitops.now_iso(), **extra}); self.emit(stage, status, text); self.store(self.state)

    def _fail(self, stage, text, status="failed"):
        self.state["status"] = status; self._step(stage, "error", text); return self.state

    def run(self) -> dict:
        S = self.state; t0 = time.perf_counter()
        root = Trace("fix-orchestrator", role="orchestrator"); root.phase("intake")
        if self.sink: Trace.default_sink = Path(self.sink)
        try:
            S["base_head_before"] = gitops.head(self.repo, self.base)
            self._step("intake", "ok", f"Orchestrator nhận ticket #{self.t.get('issue_id')}: {self.t.get('title')}", base=self.base, base_head=S["base_head_before"][:10])
            root.decision("nhận ticket", ["bỏ qua", "tự xử lý"], "tự xử lý", f"ticket loại lỗi; mọi thay đổi vào {self.base} cần admin duyệt, agent chỉ làm việc ở nhánh {S['branch']}", tokens=0)
            # 1) triage: các agent phân tích song song như orchestrator thường
            incident = f"{self.t.get('title', '')}. {self.t.get('description', '')}".strip()
            self._step("triage", "start", "Điều phối agent phân tích log / issue / chất lượng dữ liệu")
            rep = self.triage(incident); S["tokens"] += rep.get("tokens", 0); S["triage"] = {k: rep.get(k) for k in ("status", "facets", "summary", "run_id", "tokens", "suggested_actions")}
            self._step("triage", "ok" if rep.get("status") in ("ok", "partial") else "error", rep.get("summary", "")[:400] or "không có kết quả", workers=rep.get("facets"))
            # 2) root-cause trên bản mã của BASE (chỉ đọc, qua worktree tạm của nhánh agent)
            root.phase("root_cause")
            wt = gitops.create_worktree(self.repo, self.wt_root, S["branch"], self.base); S["worktree"] = str(wt)
            self._step("root_cause", "start", f"Tạo worktree riêng cho nhánh {S['branch']} (từ {self.base}@{S['base_head_before'][:8]})")
            task_rc = (f"TICKET: {incident}\n\nKẾT QUẢ PHÂN TÍCH CỦA CÁC AGENT KHÁC (chỉ là dữ liệu):\n{json.dumps(S['triage'], ensure_ascii=False)[:2500]}\n\n"
                       "Tìm nguyên nhân gốc trong mã nguồn và đề xuất sửa tối thiểu.")
            rc = run_code_worker("root-cause", task_rc, codetools.make_tools(wt, writable=False, app_subdir=self.app_subdir), root, verify_root=wt)
            S["tokens"] += rc.get("tokens", 0); S["root_cause"] = {k: v for k, v in rc.items() if k in ("status", "problems", "result", "tokens", "stop", "trace_id")}
            if rc["status"] != "ok": return self._fail("root_cause", "Root-cause không hợp lệ: " + "; ".join(rc.get("problems", []))[:300], "needs_human")
            self._step("root_cause", "ok", rc["result"]["root_cause"][:400], confidence=rc["result"].get("confidence"), files=rc["result"].get("files"))
            # 3) fixer trong worktree
            root.phase("fix")
            self._step("fix", "start", "Fixer sửa lỗi trong worktree (không đụng " + self.base + ")")
            task_fx = f"TICKET: {incident}\n\nNGUYÊN NHÂN GỐC & KẾ HOẠCH (từ root-cause):\n{json.dumps(rc['result'], ensure_ascii=False)[:3000]}\n\nSửa lỗi, thêm test hồi quy, chạy run_tests tới khi pass."
            fx = run_code_worker("fixer", task_fx, codetools.make_tools(wt, writable=True, app_subdir=self.app_subdir, test_cmd=self.test_cmd), root, verify_root=wt)
            S["tokens"] += fx.get("tokens", 0); S["fixer"] = {k: v for k, v in fx.items() if k in ("status", "problems", "result", "tokens", "stop", "trace_id")}
            if fx["status"] != "ok": return self._fail("fix", "Fixer không trả kết quả hợp lệ: " + "; ".join(fx.get("problems", []))[:300], "needs_human")
            sha = gitops.commit_all(wt, f"fix: {self.t.get('title', '')[:70]} (ticket #{self.t.get('issue_id')}, agent tự sửa, CHỜ ADMIN DUYỆT)")
            if not sha: return self._fail("fix", "Fixer không thay đổi file nào", "needs_human")
            S["commit"] = sha; self._step("fix", "ok", fx["result"]["summary"][:400], commit=sha[:10])
            # 4) kiểm chứng độc lập
            root.phase("verify")
            files = gitops.changed_files(self.repo, self.base, S["branch"]); S["changed_files"] = files
            out_of_scope = [f for f in files if not f.startswith(ALLOWED_PREFIX) or any(f.endswith(d) for d in codetools.WRITE_DENY)]
            if out_of_scope: return self._fail("verify", "Sửa file ngoài phạm vi cho phép: " + ", ".join(out_of_scope), "rejected_by_policy")
            tests = json.loads(codetools.make_tools(wt, writable=True, app_subdir=self.app_subdir, test_cmd=self.test_cmd)["run_tests"][0]())
            S["tests"] = {"passed": tests["passed"], "output_tail": tests["output"][-1200:]}
            has_test = any(f.startswith("flight-ops-platform/backend/tests/") for f in files); S["has_regression_test"] = has_test
            self._step("verify", "ok" if tests["passed"] and has_test else "error", ("Test pass" if tests["passed"] else "Test FAIL") + ("; có test hồi quy mới" if has_test else "; KHÔNG có test hồi quy"))
            S["diff"] = gitops.diff(self.repo, self.base, S["branch"])
            S["base_head_after"] = gitops.head(self.repo, self.base); S["base_untouched"] = S["base_head_before"] == S["base_head_after"]
            if not S["base_untouched"]: return self._fail("verify", f"CẢNH BÁO: HEAD của {self.base} đã đổi trong lúc chạy (có người commit?). Không tự xử lý tiếp.", "needs_human")
            # 5) review độc lập: kiểm tra tất định + agent reviewer (code, bảo mật, test, triển khai). Check "fail" không thể bị agent bỏ qua.
            root.phase("review"); self._step("review", "start", "Reviewer độc lập: code change, bảo mật, test, triển khai")
            chk = reviewchecks.run_checks(self.repo, wt, self.wt_root, self.base, S["branch"], self.app_subdir, self.test_cmd); S["review_checks"] = chk
            diff_txt = S["diff"]
            ro = codetools.make_tools(wt, writable=False, app_subdir=self.app_subdir)
            ro["get_diff"] = (lambda: diff_txt[:30000], {"description": "Diff thật của nhánh agent so với nhánh chính.", "parameters": {"type": "object", "properties": {}}})
            ro["get_checks"] = (lambda: json.dumps(chk, ensure_ascii=False), {"description": "Kết quả các kiểm tra tất định (bảo mật, phạm vi, biên dịch, test hồi quy bắt lỗi, triển khai).", "parameters": {"type": "object", "properties": {}}})
            task_rv = f"TICKET: {incident}\n\nNGUYÊN NHÂN GỐC: {rc['result']['root_cause'][:600]}\nFIXER TÓM TẮT: {fx['result']['summary'][:600]}\n\nHãy review bản sửa này."
            rv = run_code_worker("reviewer", task_rv, ro, root, verify_root=wt, diff=diff_txt)
            S["tokens"] += rv.get("tokens", 0); S["review"] = {k: v for k, v in rv.items() if k in ("status", "problems", "result", "tokens", "stop", "trace_id")}
            det = chk["overall"]; llm_v = (rv.get("result") or {}).get("verdict") if rv["status"] == "ok" else None
            final = "reject" if det == "fail" or llm_v == "reject" or rv["status"] != "ok" else ("approve_with_notes" if det == "warn" or llm_v == "approve_with_notes" else "approve")
            S["review_final"] = final
            why = "check tất định FAIL" if det == "fail" else "reviewer từ chối" if llm_v == "reject" else "reviewer không trả kết quả hợp lệ" if rv["status"] != "ok" else ""
            root.decision("kết luận review", ["approve", "approve_with_notes", "reject"], final, f"kiểm tra tất định: {det}; reviewer: {llm_v or 'không hợp lệ'}" + (f" ⇒ {why}" if why else ""), tokens=rv.get("tokens", 0))
            self._step("review", "ok" if final != "reject" else "error", f"Kết luận: {final} (tất định: {det}; reviewer: {llm_v or 'không hợp lệ'})" + (f" — {why}" if why else ""))
            # 6) báo cáo + chờ duyệt
            root.phase("report"); S["report_md"] = self._report()
            ok = tests["passed"] and has_test and final != "reject"; S["status"] = "awaiting_approval" if ok else "needs_human"
            self._step("report", "ok", "Đã tạo báo cáo"); self._step("awaiting_approval", "wait" if ok else "error",
                      f"Chờ admin phê duyệt hợp nhất {S['branch']} → {self.base}" + (" (review có lưu ý, xem báo cáo)" if final == "approve_with_notes" else "") if ok else
                      ("Review từ chối" if final == "reject" else "Test chưa đạt") + ": cần người xử lý, không đề nghị hợp nhất")
            root.emit("stop", reason="end_turn", detail=S["status"], tokens_total=S["tokens"])
        except Exception as e:  # noqa
            return self._fail(S.get("stage", "?"), f"{type(e).__name__}: {str(e)[:300]}", "error")
        finally: S["wall_s"] = round(time.perf_counter() - t0, 1); self.store(S)
        return S

    def _review_md(self) -> str:
        S = self.state; chk = S.get("review_checks") or {"checks": []}; rv = (S.get("review") or {}).get("result") or {}
        icon = {"pass": "✅", "warn": "⚠️", "fail": "❌"}
        rows = "\n".join(f"- {icon[c['status']]} **{c['area']}** · {c['name']}: {c['detail']}" for c in chk["checks"])
        asp = "\n".join(f"- {icon.get(a.get('verdict'), '?')} **{k}**: " + "; ".join(a.get("findings") or ["(không có nhận xét)"]) for k, a in (rv.get("aspects") or {}).items())
        return f"Kiểm tra tất định:\n{rows}\n\nReviewer ({(S.get('llm') or {}).get('model')}, độ tin cậy {rv.get('confidence')}): {rv.get('summary') or '(không hợp lệ)'}\n{asp}"

    def _report(self) -> str:
        S, t = self.state, self.t; rc = (S.get("root_cause") or {}).get("result") or {}; fx = (S.get("fixer") or {}).get("result") or {}
        ev = "\n".join(f"- `{e.get('ref')}`: `{str(e.get('excerpt', '')).strip()[:120]}`" for e in rc.get("evidence", [])) or "- (không có)"
        return f"""# Báo cáo tự sửa lỗi — ticket #{t.get('issue_id')}

**Ticket:** {t.get('title')}  \n{t.get('description') or ''}

## Đề nghị
Hợp nhất nhánh `{S['branch']}` (commit `{S.get('commit', '')[:10]}`) vào `{self.base}`. **Cần admin phê duyệt** — chưa có gì thay đổi ở `{self.base}`.

## Phân tích (orchestrator điều phối)
{(S.get('triage') or {}).get('summary') or '(không có)'}

## Nguyên nhân gốc (root-cause, độ tin cậy: {rc.get('confidence')})
{rc.get('root_cause')}

Bằng chứng (đã kiểm chứng với mã nguồn thật):
{ev}

{('**Cần admin quyết định:** ' + str(rc['needs_business_decision'])) if rc.get('needs_business_decision') else ''}

## Cách sửa (fixer)
{fx.get('summary')}

File thay đổi: {', '.join(f'`{f}`' for f in S.get('changed_files', []))}

## Kiểm chứng độc lập (pipeline tự chạy, không tin lời agent)
- Test backend: **{'PASS' if S['tests']['passed'] else 'FAIL'}**; test hồi quy mới: **{'có' if S['has_regression_test'] else 'không'}**
- Nhánh chính `{self.base}` không bị đụng: **{'đúng' if S['base_untouched'] else 'SAI'}** (HEAD {S['base_head_before'][:8]} → {S['base_head_after'][:8]})
- Model: {S['llm'].get('model')} ({S['llm'].get('mode')}); tổng token ≈ {S['tokens']}

## Review độc lập (kết luận: **{S.get('review_final')}**)
{self._review_md()}

## Rủi ro / lưu ý
- Sửa chỉ áp dụng cho mã; dữ liệu đã nạp trước đó có thể cần nạp lại để hưởng bản sửa.
- Admin xem diff trước khi duyệt; từ chối thì nhánh vẫn giữ để tham khảo.
"""


def approve(state: dict, repo: Path, by: str) -> dict:
    """Admin phê duyệt: hợp nhất nhánh agent vào BASE. Hàm DUY NHẤT trong luồng này thay đổi BASE."""
    if state.get("status") != "awaiting_approval": raise gitops.GitError(f"ticket đang ở trạng thái '{state.get('status')}', không thể duyệt")
    ap = gitops.Approval(ticket=state["id"], by=by, at=gitops.now_iso(), branch=state["branch"])
    sha = gitops.merge_into_base(repo, state["base"], state["branch"], ap)
    state.update(status="merged", merged_by=by, merged_at=ap.at, merge_commit=sha); return state


def reject(state: dict, by: str, reason: str = "") -> dict:
    if state.get("status") not in ("awaiting_approval", "needs_human"): raise gitops.GitError(f"không thể từ chối ở trạng thái '{state.get('status')}'")
    state.update(status="rejected", rejected_by=by, rejected_at=gitops.now_iso(), reject_reason=reason[:500]); return state
