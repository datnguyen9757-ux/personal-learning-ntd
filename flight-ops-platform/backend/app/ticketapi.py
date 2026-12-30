"""Ticket tự động: user báo lỗi -> orchestrator nhận -> agent phân tích / tìm nguyên nhân / sửa ở nhánh agent/* -> báo cáo -> CHỜ admin phê duyệt hợp nhất vào nhánh chính.

Nhánh chính (FIX_BASE_BRANCH, mặc định = nhánh đang checkout) chỉ thay đổi trong endpoint /approve (admin bấm). Agent không có đường nào khác để ghi vào nó (xem orchestrator/fixflow.py, agents/gitops.py).
Bật nhận ticket tự động: TICKET_AUTOPILOT=true (mặc định tắt vì mỗi ticket tốn lượt model và gửi dữ liệu log/mã nguồn tới nhà cung cấp)."""
import json, os, sys, threading
from pathlib import Path
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from . import activity, config, models as m
from .db import SessionLocal

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from agents import gitops  # noqa: E402
from orchestrator import fixflow  # noqa: E402

router = APIRouter()
AUTOPILOT = lambda: os.getenv("TICKET_AUTOPILOT", "false").lower() == "true"
FIX_DIR = lambda: config.LOG_DIR / "fixes"
_lock = threading.Lock(); _slot = threading.Semaphore(1)
_cfg: dict = {}   # test/hạ tầng có thể đặt repo/wt_root/test_cmd/triage


def _repo() -> Path: return Path(_cfg.get("repo") or os.getenv("FIX_REPO_DIR") or gitops.toplevel(ROOT))
def _wt_root() -> Path: return Path(_cfg.get("wt_root") or os.getenv("FIX_WORKTREE_DIR") or ROOT / ".agent-worktrees")
def _base() -> str | None: return _cfg.get("base") or os.getenv("FIX_BASE_BRANCH") or None


def _path(fid: str) -> Path:
    if not fid.replace("-", "").replace("_", "").isalnum(): raise HTTPException(404, "không có")
    return FIX_DIR() / f"{fid}.json"


def _save(st: dict):
    FIX_DIR().mkdir(parents=True, exist_ok=True)
    with _lock:   # ghi nguyên tử: người đọc (UI poll) không bao giờ thấy file dở
        p = _path(st["id"]); tmp = p.with_suffix(".tmp"); tmp.write_text(json.dumps(st, ensure_ascii=False, indent=1, default=str), encoding="utf-8"); os.replace(tmp, p)


def _load(fid: str) -> dict:
    p = _path(fid)
    if not p.is_file(): raise HTTPException(404, "Không có ticket này.")
    with _lock: return json.loads(p.read_text(encoding="utf-8"))


def _note(issue_id, body):
    from .issuehook import _note as n
    try: n(issue_id, body)
    except Exception: pass


def _pub(st):
    return lambda stage, status, text: activity.publish("agent", f"Ticket #{st['ticket']['issue_id']} · {stage}: {text[:140]}", {"error": "error", "wait": "warn"}.get(status, "info"), detail=text, stage=stage)


def start(issue_id: int) -> str:
    """Bắt đầu xử lý một issue (thread nền). Trả id ticket-fix. 409 nếu đã có/đang chạy."""
    with SessionLocal() as db:
        i = db.get(m.Issue, issue_id)
        if not i: raise HTTPException(404, "Không có issue này.")
        ticket = dict(issue_id=i.id, title=i.title, description=i.description or "", page=i.page, reporter=i.reporter)
    fid = f"fix-{issue_id}"
    if _path(fid).is_file() and _load(fid).get("status") in ("running", "awaiting_approval", "merged"):
        raise HTTPException(409, "Issue này đã có đề xuất sửa đang chạy / chờ duyệt / đã hợp nhất.")
    if not _slot.acquire(blocking=False): raise HTTPException(409, "Đang xử lý một ticket khác.")
    ticket["id"] = fid

    def job():
        sp = activity.begin("job", f"Orchestrator xử lý ticket #{issue_id}", detail=ticket["title"][:160])
        try:
            pl = fixflow.Pipeline(ticket, _repo(), _wt_root(), base=_base(), store=_save, emit=_pub({"ticket": ticket}), sink=config.LOG_DIR / "agent-traces" / "fixflow.jsonl",
                                  triage=_cfg.get("triage"), test_cmd=_cfg.get("test_cmd"))
            _save(pl.state); st = pl.run()
            msg = {"awaiting_approval": f"Orchestrator đã tạo đề xuất sửa ở nhánh {st['branch']}, đang CHỜ admin duyệt hợp nhất vào {st['base']}.",
                   "needs_human": "Orchestrator không tự sửa được hoàn chỉnh; cần người xử lý (xem báo cáo ticket tự động)."}.get(st["status"], f"Tự xử lý kết thúc: {st['status']}")
            _note(issue_id, msg); activity.end(sp, "ok" if st["status"] == "awaiting_approval" else "warn", detail=msg, tokens=st.get("tokens"))
        except Exception as e:  # noqa
            activity.end(sp, "error", detail=f"{type(e).__name__}: {e}")
        finally: _slot.release()
    threading.Thread(target=job, name=f"fixflow-{issue_id}", daemon=True).start()
    return fid


def on_issue_created(issue_id: int, kind: str):
    """Gọi sau khi user tạo issue. Chỉ khi autopilot bật và là lỗi (không phải yêu cầu hỗ trợ)."""
    if kind != "issue" or not AUTOPILOT(): return
    try: start(issue_id)
    except HTTPException: pass


class StartIn(BaseModel):
    issue_id: int


@router.post("/api/admin/fixes", status_code=202)
def start_fix(b: StartIn): return {"accepted": True, "id": start(b.issue_id)}


@router.get("/api/admin/fixes/config")
def fix_config():
    try: repo, cur = str(_repo()), gitops.current_branch(_repo())
    except Exception as e: return {"ok": False, "error": str(e)[:200]}
    return {"ok": True, "repo": repo, "base": _base() or cur, "current_branch": cur, "autopilot": AUTOPILOT()}


@router.get("/api/admin/fixes")
def list_fixes():
    out = []
    for p in sorted(FIX_DIR().glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True) if FIX_DIR().exists() else []:
        with _lock: s = json.loads(p.read_text(encoding="utf-8"))
        out.append({k: s.get(k) for k in ("id", "status", "stage", "branch", "base", "created", "tokens", "wall_s", "merged_by")} | {"title": s["ticket"].get("title"), "issue_id": s["ticket"].get("issue_id")})
    return out


@router.get("/api/admin/fixes/{fid}")
def get_fix(fid: str): return _load(fid)


class DecisionIn(BaseModel):
    confirm: bool = False
    reason: str = Field("", max_length=500)


@router.post("/api/admin/fixes/{fid}/approve")
def approve_fix(fid: str, b: DecisionIn, request: Request):
    if not b.confirm: raise HTTPException(400, "Cần xác nhận rõ ràng (confirm=true) để hợp nhất vào nhánh chính.")
    st = _load(fid)
    try: st = fixflow.approve(st, _repo(), request.state.user)
    except gitops.GitError as e: raise HTTPException(409, str(e))
    st.setdefault("steps", []).append({"stage": "merged", "status": "ok", "text": f"{request.state.user} phê duyệt: đã hợp nhất {st['branch']} → {st['base']}", "at": st["merged_at"]})
    _save(st); activity.publish("job", f"Admin phê duyệt: hợp nhất {st['branch']} → {st['base']}", "ok", detail=st.get("merge_commit"))
    _note(st["ticket"]["issue_id"], f"Admin đã phê duyệt và hợp nhất {st['branch']} vào {st['base']} (commit {st['merge_commit'][:10]}). Cần khởi động lại backend để nạp mã mới.")
    return st


@router.post("/api/admin/fixes/{fid}/reject")
def reject_fix(fid: str, b: DecisionIn, request: Request):
    st = _load(fid)
    try: st = fixflow.reject(st, request.state.user, b.reason)
    except gitops.GitError as e: raise HTTPException(409, str(e))
    st.setdefault("steps", []).append({"stage": "rejected", "status": "error", "text": f"{request.state.user} từ chối: {b.reason or '(không nêu lý do)'}. Nhánh {st['branch']} được giữ lại.", "at": st["rejected_at"]})
    _save(st); activity.publish("job", f"Admin từ chối đề xuất sửa {st['branch']}", "warn", detail=b.reason)
    _note(st["ticket"]["issue_id"], f"Admin từ chối đề xuất tự sửa ({b.reason or 'không nêu lý do'}). Nhánh {st['branch']} vẫn còn để tham khảo.")
    return st
