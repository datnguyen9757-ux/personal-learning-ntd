"""Fire a command and/or webhook the moment an issue is created (event-driven agent trigger)."""
import hashlib, hmac, json, logging, shlex, subprocess, threading, urllib.request
from datetime import datetime, timedelta
from . import config, models as m
from .db import SessionLocal

log = logging.getLogger("issuehook")
_slots = threading.BoundedSemaphore(2)  # at most 2 agent runs at once (cost + load cap)


def enabled() -> bool:
    return bool(config.ISSUE_HOOK_COMMAND or config.ISSUE_WEBHOOK_URL)


def build_payload(issue_id: int) -> dict:
    """The issue plus what the user did just before (same session) and recent server errors, so the agent needs no extra lookups."""
    from .adminlog import _issue, _row_dict
    with SessionLocal() as db:
        i = db.get(m.Issue, issue_id); d = _issue(i); A = m.ActivityLog
        sid = (d.get("context") or {}).get("sid")
        q = db.query(A).filter(A.ts >= i.created_at - timedelta(minutes=15), A.ts <= i.created_at)
        mine = q.filter(A.sid == sid).order_by(A.id.desc()).limit(40).all() if sid else []
        errs = db.query(A).filter(A.ts >= i.created_at - timedelta(hours=1), A.status >= 500).order_by(A.id.desc()).limit(20).all()
        return dict(event="issue.created", issue=d, activity_before=[_row_dict(r) for r in reversed(mine)], recent_server_errors=[_row_dict(r) for r in errs])


def _note(issue_id: int, body: str):
    with SessionLocal() as db:
        i = db.get(m.Issue, issue_id)
        if i: i.notes.append(m.IssueNote(author="system", body=body[:4000])); i.updated_at = datetime.now(); db.commit()


def _run(issue_id: int):
    with _slots:
        try:
            body = json.dumps(build_payload(issue_id), ensure_ascii=False).encode("utf8")
            if config.ISSUE_WEBHOOK_URL:
                req = urllib.request.Request(config.ISSUE_WEBHOOK_URL, body, {"Content-Type": "application/json"})
                if config.ISSUE_WEBHOOK_SECRET:
                    req.add_header("X-Signature", "sha256=" + hmac.new(config.ISSUE_WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest())
                with urllib.request.urlopen(req, timeout=15) as r: log.info("issue #%s webhook -> HTTP %s", issue_id, r.status)
            if config.ISSUE_HOOK_COMMAND:
                p = subprocess.run(shlex.split(config.ISSUE_HOOK_COMMAND), input=body, capture_output=True, timeout=config.ISSUE_HOOK_TIMEOUT_S,
                                   cwd=config.BASE, env={**__import__("os").environ, "ISSUE_ID": str(issue_id)})
                log.info("issue #%s hook exit=%s stdout=%s stderr=%s", issue_id, p.returncode, p.stdout.decode("utf8", "replace")[-500:], p.stderr.decode("utf8", "replace")[-500:])
                if p.returncode != 0: _note(issue_id, f"Hook tự động lỗi (exit {p.returncode}). Xem log server (logger issuehook).")
        except Exception as e:  # noqa
            log.exception("issue #%s hook failed", issue_id); _note(issue_id, f"Hook tự động lỗi: {type(e).__name__}: {e}"[:500])


def dispatch(issue_id: int):
    if enabled(): threading.Thread(target=_run, args=(issue_id,), name=f"issue-hook-{issue_id}", daemon=True).start()
