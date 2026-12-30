"""Kịch bản demo: user báo lỗi -> orchestrator điều phối -> root-cause -> fixer ở nhánh agent/* -> báo cáo -> chờ admin duyệt -> merge vào nhánh chính.
Chạy trên một repo git tạm (nhánh chính 'mock-project'), client Claude GIẢ (evals/fake_claude.py)."""
import json, shutil, subprocess, time
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from agents import codetools, gitops
from agents.fixworkers import verify_code_evidence
from orchestrator import fixflow
from app import ticketapi
from app.main import app

PRODUCT = Path(__file__).resolve().parents[2]
NORM = "flight-ops-platform/backend/app/normalize.py"
TICKET = dict(id="fix-1", issue_id=1, title="Báo cáo quốc gia hiện Russia và Russian Federation thành 2 dòng", description="thị phần bị tách đôi")
STUB_TRIAGE = lambda text: {"status": "ok", "facets": ["data-quality"], "summary": "[data-quality] 2 tên quốc gia cho cùng một nước", "tokens": 100, "run_id": "r", "suggested_actions": []}


def sh(repo, *a): return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


@pytest.fixture()
def repo(tmp_path):
    r = tmp_path / "repo"; (r / "flight-ops-platform/backend/app").mkdir(parents=True); (r / "flight-ops-platform/backend/tests").mkdir(parents=True)
    shutil.copy(PRODUCT / "backend/tests/fixtures/normalize_buggy.py.txt", r / NORM)   # bản ĐÓNG BĂNG có lỗi (thiếu alias russia): không phụ thuộc mã sản phẩm hiện tại, nên vẫn đúng sau khi lỗi được sửa thật
    (r / "flight-ops-platform/backend/app/__init__.py").write_text("")
    (r / "flight-ops-platform/backend/tests/test_smoke.py").write_text("from app.normalize import clean\n\n\ndef test_clean():\n    assert clean('  a   b ') == 'a b'\n")
    sh(r.parent, "init", "-q", "-b", "mock-project", str(r)); sh(r, "config", "user.name", "dev"); sh(r, "config", "user.email", "d@x")
    sh(r, "add", "-A"); sh(r, "commit", "-q", "-m", "base"); return r


def pipeline(repo, tmp_path, **kw):
    return fixflow.Pipeline(dict(TICKET), repo, tmp_path / "wt", base="mock-project", triage=STUB_TRIAGE, **kw)


def test_agents_fix_on_another_branch_and_wait_for_admin(repo, tmp_path):
    before = sh(repo, "rev-parse", "mock-project"); src_before = (repo / NORM).read_text(encoding="utf-8")
    st = pipeline(repo, tmp_path).run()
    assert st["status"] == "awaiting_approval", (st["steps"][-3:], st.get("review"))
    assert [s["stage"] for s in st["steps"] if s["status"] in ("ok", "wait")][:2] == ["intake", "triage"] and st["steps"][-1]["stage"] == "awaiting_approval"
    assert st["branch"].startswith("agent/fix-1-") and sh(repo, "rev-parse", "--verify", "refs/heads/" + st["branch"])
    # nhánh chính nguyên vẹn: cùng HEAD, cùng nội dung file, bằng chứng nằm trong báo cáo
    assert sh(repo, "rev-parse", "mock-project") == before and (repo / NORM).read_text(encoding="utf-8") == src_before and st["base_untouched"]
    assert "russia" in sh(repo, "show", st["branch"] + ":" + NORM) and '"russia"' not in src_before
    assert st["tests"]["passed"] and st["has_regression_test"] and NORM in st["changed_files"]
    assert "Cần admin phê duyệt" in st["report_md"] and "Nguyên nhân gốc" in st["report_md"] and "không bị đụng" in st["report_md"]
    assert st["root_cause"]["result"]["evidence"][0]["source"] == "code" and "alias" in st["diff"].lower()


def test_approve_merges_into_base_with_signature_and_reject_keeps_base(repo, tmp_path):
    st = pipeline(repo, tmp_path).run(); before = sh(repo, "rev-parse", "mock-project")
    st2 = fixflow.reject(json.loads(json.dumps(st)), "admin", "để xem lại"); assert st2["status"] == "rejected" and sh(repo, "rev-parse", "mock-project") == before
    assert sh(repo, "rev-parse", "--verify", "refs/heads/" + st["branch"])                      # từ chối: nhánh vẫn còn
    st3 = fixflow.approve(st, repo, "admin")
    assert st3["status"] == "merged" and sh(repo, "rev-parse", "mock-project") == st3["merge_commit"] != before
    assert '"russia"' in (repo / NORM).read_text(encoding="utf-8") and (repo / "flight-ops-platform/backend/tests/test_country_alias_russia.py").exists()
    msg = sh(repo, "log", "-1", "--format=%B"); assert "admin" in msg and "phê duyệt" in msg and st["branch"] in msg


def test_merge_requires_a_genuine_approval(repo, tmp_path):
    st = pipeline(repo, tmp_path).run(); before = sh(repo, "rev-parse", "mock-project")
    for bad in (None, "admin", gitops.Approval("fix-1", "", "t", st["branch"]), gitops.Approval("fix-1", "admin", "t", "agent/other")):
        with pytest.raises(gitops.NotApproved): gitops.merge_into_base(repo, "mock-project", st["branch"], bad)
    assert sh(repo, "rev-parse", "mock-project") == before
    st["status"] = "rejected"
    with pytest.raises(gitops.GitError): fixflow.approve(st, repo, "admin")                        # đã từ chối thì không duyệt được
    with pytest.raises(gitops.GitError): gitops.merge_into_base(repo, "mock-project", "mock-project", gitops.Approval("x", "admin", "t", "mock-project"))  # nguồn phải là agent/*


def test_merge_refused_when_base_has_uncommitted_overlap_or_wrong_branch(repo, tmp_path):
    st = pipeline(repo, tmp_path).run()
    (repo / NORM).write_text((repo / NORM).read_text(encoding="utf-8") + "\n# sửa dở\n", encoding="utf-8")
    with pytest.raises(gitops.GitError, match="chưa commit"): fixflow.approve(dict(st), repo, "admin")
    sh(repo, "checkout", "-q", "--", NORM); sh(repo, "checkout", "-q", "-b", "other")
    with pytest.raises(gitops.GitError, match="không phải"): fixflow.approve(dict(st), repo, "admin")


def test_agent_tools_are_sandboxed_to_the_worktree(repo, tmp_path):
    wt = gitops.create_worktree(repo, tmp_path / "wt", "agent/t", "mock-project"); T = codetools.make_tools(wt, writable=True)
    ro = codetools.make_tools(wt, writable=False); assert "replace_in_file" not in ro and "run_tests" not in ro
    for path in ("../x.py", "flight-ops-platform/../../etc/passwd", "C:/Windows/win.ini", "/etc/passwd", "flight-ops-platform/.env", "flight-ops-platform/backend/data/a.json", "README.md"):
        with pytest.raises(codetools.ToolError): T["read_file"][0](path)
    for path in ("flight-ops-platform/backend/tests/conftest.py", "flight-ops-platform/backend/app/auth.py", "flight-ops-platform/agents/gitops.py", "flight-ops-platform/backend/app/x.sh", "flight-ops-platform/frontend/package.json", "flight-ops-platform/scripts/s.py"):
        with pytest.raises(codetools.ToolError): T["create_file"][0](path, "x")
    with pytest.raises(codetools.ToolError, match="đúng 1 lần"): T["replace_in_file"][0](NORM, "a", "b")      # 'a' xuất hiện nhiều lần
    with pytest.raises(codetools.ToolError): T["run_tests"][0]("x; rm -rf /")
    assert json.loads(T["read_file"][0](NORM, 1, 3))["total_lines"] > 10 and json.loads(T["search_code"][0]("COUNTRY_ALIASES"))["hits"]
    assert not (repo / "flight-ops-platform/backend/tests/hack.py").exists()


def test_git_guards(repo, tmp_path):
    with pytest.raises(gitops.GitError, match="agent/"): gitops.create_worktree(repo, tmp_path / "wt", "feature/x", "mock-project")
    with pytest.raises(gitops.GitError, match="không phải nhánh agent"): gitops.commit_all(repo, "oops")      # thư mục chính ở mock-project
    gitops.create_worktree(repo, tmp_path / "wt", "agent/a", "mock-project")
    with pytest.raises(gitops.GitError, match="đã tồn tại"): gitops.create_worktree(repo, tmp_path / "wt2", "agent/a", "mock-project")


def test_fabricated_code_evidence_is_rejected(repo):
    good = {"evidence": [{"source": "code", "ref": f"{NORM}:1", "excerpt": (repo / NORM).read_text(encoding="utf-8").splitlines()[0][:40]}]}
    assert verify_code_evidence(repo, good)[0]
    for bad in ({"evidence": []}, {"evidence": [{"source": "code", "ref": f"{NORM}:1", "excerpt": "không có dòng này"}]}, {"evidence": [{"source": "code", "ref": f"{NORM}:99999", "excerpt": "x"}]},
                {"evidence": [{"source": "code", "ref": "../../etc/passwd:1", "excerpt": "root"}]}, {"evidence": [{"source": "log", "ref": "x:1", "excerpt": "x"}]}):
        assert not verify_code_evidence(repo, bad)[0]


# ---------- API: user báo lỗi -> autopilot -> chờ duyệt -> admin duyệt ----------
@pytest.fixture()
def api(repo, tmp_path, monkeypatch):
    from app.db import init_db; init_db()
    monkeypatch.setenv("TICKET_AUTOPILOT", "true"); monkeypatch.setattr(ticketapi.config, "LOG_DIR", tmp_path / "logs")
    ticketapi._cfg.update(repo=repo, wt_root=tmp_path / "wt", base="mock-project", triage=STUB_TRIAGE); yield TestClient(app)
    ticketapi._cfg.clear()


def wait_status(c, fid, want, timeout=90):
    for _ in range(timeout * 4):
        r = c.get(f"/api/admin/fixes/{fid}")
        if r.status_code == 200 and r.json()["status"] in want: return r.json()
        time.sleep(0.25)
    raise AssertionError(r.text[:300])


def test_user_ticket_triggers_orchestrator_and_admin_approval_flow(api, repo):
    before = sh(repo, "rev-parse", "mock-project")
    iid = api.post("/api/issues", json={"title": TICKET["title"], "description": TICKET["description"], "kind": "issue", "page": "reports"}).json()["id"]
    st = wait_status(api, f"fix-{iid}", ("awaiting_approval", "needs_human", "error", "failed"))
    assert st["status"] == "awaiting_approval" and sh(repo, "rev-parse", "mock-project") == before                  # chưa ai duyệt -> nhánh chính chưa đổi
    assert any(i["id"] == f"fix-{iid}" for i in api.get("/api/admin/fixes").json()) and api.get("/api/admin/fixes/config").json()["base"] == "mock-project"
    notes = api.get(f"/api/admin/issues/{iid}").json()["notes"]; assert any("CHỜ admin duyệt" in n["body"] for n in notes)
    assert api.post(f"/api/admin/fixes/fix-{iid}/approve", json={}).status_code == 400                               # thiếu xác nhận
    assert sh(repo, "rev-parse", "mock-project") == before
    r = api.post(f"/api/admin/fixes/fix-{iid}/approve", json={"confirm": True}); assert r.status_code == 200 and r.json()["status"] == "merged"
    assert sh(repo, "rev-parse", "mock-project") != before and '"russia"' in (repo / NORM).read_text(encoding="utf-8")
    assert api.post(f"/api/admin/fixes/fix-{iid}/approve", json={"confirm": True}).status_code == 409               # không duyệt hai lần


def test_help_requests_and_disabled_autopilot_do_not_start_anything(api, monkeypatch):
    iid = api.post("/api/issues", json={"title": "cần hỗ trợ dùng báo cáo", "kind": "help"}).json()["id"]
    assert api.get(f"/api/admin/fixes/fix-{iid}").status_code == 404
    monkeypatch.setenv("TICKET_AUTOPILOT", "false")
    iid = api.post("/api/issues", json={"title": "lỗi nào đó", "kind": "issue"}).json()["id"]; time.sleep(0.5)
    assert api.get(f"/api/admin/fixes/fix-{iid}").status_code == 404


def test_reject_via_api_keeps_base(api, repo):
    before = sh(repo, "rev-parse", "mock-project")
    iid = api.post("/api/issues", json={"title": TICKET["title"], "kind": "issue"}).json()["id"]; wait_status(api, f"fix-{iid}", ("awaiting_approval",))
    r = api.post(f"/api/admin/fixes/fix-{iid}/reject", json={"reason": "chưa chốt tên chuẩn"}); assert r.status_code == 200 and r.json()["status"] == "rejected"
    assert sh(repo, "rev-parse", "mock-project") == before and api.post(f"/api/admin/fixes/fix-{iid}/approve", json={"confirm": True}).status_code == 409


# ---- stage review: chạy TRƯỚC khi báo cáo hiện cho admin ----
def test_review_stage_runs_before_report_and_covers_four_aspects(repo, tmp_path):
    st = pipeline(repo, tmp_path).run()
    stages = [s["stage"] for s in st["steps"]]
    assert stages.index("review") < stages.index("report") < stages.index("awaiting_approval")
    areas = {c["area"] for c in st["review_checks"]["checks"]}; assert areas == {"security", "code", "tests", "deploy"}
    assert set(st["review"]["result"]["aspects"]) == {"code_review", "security", "tests", "deploy"}
    names = {c["name"]: c["status"] for c in st["review_checks"]["checks"]}
    assert names["test mới FAIL trên mã gốc (bắt đúng lỗi)"] == "pass"      # test hồi quy thật sự tái hiện lỗi
    assert "## Review độc lập" in st["report_md"] and st["review_final"] in ("approve", "approve_with_notes")
    assert not list((tmp_path / "wt").glob("tmp__*"))                       # checkout tạm đã dọn


def test_review_rejects_secret_in_diff_and_blocks_approval(repo, tmp_path, monkeypatch):
    from agents import reviewchecks
    orig = reviewchecks.run_checks
    def with_secret(*a, **k):   # bơm một dòng giống khóa API vào diff mà reviewer thấy
        r = orig(*a, **k); r["checks"].append({"area": "security", "name": "quét dòng thêm vào", "status": "fail", "detail": "giống khóa API"}); r["overall"] = "fail"; return r
    monkeypatch.setattr(reviewchecks, "run_checks", with_secret)
    st = pipeline(repo, tmp_path).run()
    assert st["status"] == "needs_human" and st["review_final"] == "reject"


def test_security_scan_flags_secrets_and_unsafe_calls():
    from agents.reviewchecks import added_lines, SEC
    import re
    diff = "+++ b/flight-ops-platform/backend/app/x.py\n@@ -1,1 +1,3 @@\n+API_KEY = 'abcd1234efgh5678'\n+eval(user)\n+requests.get(u, verify=False)\n"
    hit = {why for _, _, t in added_lines(diff) for rx, sev, why in SEC if re.search(rx, t) and sev == "fail"}
    assert {"hằng số giống bí mật", "eval/exec trên dữ liệu động", "tắt kiểm tra TLS"} <= hit


def test_review_flags_regression_test_that_passes_on_buggy_code(repo, tmp_path, monkeypatch):
    import evals.fake_claude as F
    monkeypatch.setattr(F, "ALIAS_NEW", F.ALIAS_NEW)  # giữ sửa đúng, nhưng thay test bằng test luôn pass
    async def weak(h):   # sửa đúng nhưng test hồi quy vô dụng (luôn pass, kể cả trên mã còn lỗi)
        yield F._call(1, "replace_in_file", {}); await h["replace_in_file"]({"path": F.NORM, "old": F.ALIAS_OLD, "new": F.ALIAS_NEW})
        await h["create_file"]({"path": "flight-ops-platform/backend/tests/test_country_alias_russia.py", "content": "def test_ok():\n    assert True\n"})
        hit = next(x for x in json.loads((await h["search_code"]({"pattern": '"russia": "Russian Federation"'}))["content"][0]["text"])["hits"] if x["file"] == F.NORM)
        yield {"evidence": [{"source": "code", "ref": f"{F.NORM}:{hit['line']}", "excerpt": hit["text"][:100]}], "summary": "sửa alias", "changed_files": [F.NORM], "tests_added": ["test_ok"], "confidence": "high", "notes": None}
    monkeypatch.setattr(F, "_fixer", weak)
    st = pipeline(repo, tmp_path).run()
    c = {x["name"]: x for x in st["review_checks"]["checks"]}["test mới FAIL trên mã gốc (bắt đúng lỗi)"]
    assert c["status"] == "fail" and st["review_final"] == "reject" and st["status"] == "needs_human"
