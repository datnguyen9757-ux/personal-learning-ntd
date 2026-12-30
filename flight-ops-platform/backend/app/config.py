import os
from pathlib import Path
from dotenv import load_dotenv

BASE = Path(__file__).resolve().parent.parent
load_dotenv(BASE / ".env")
load_dotenv(BASE.parent / ".env")


def _p(v: str) -> Path:
    p = Path(v)
    return p if p.is_absolute() else BASE / p


# KHÔNG có đăng nhập (xem app/auth.py): chỉ chạy trên 127.0.0.1.

DATABASE_URL = os.getenv("DATABASE_URL") or f"sqlite:///{(_p(os.getenv('SQLITE_PATH', 'data/flights.db'))).as_posix()}"
BACKUP_DIR = _p(os.getenv("BACKUP_DIR", "backups"))
BACKUP_KEEP = int(os.getenv("BACKUP_KEEP", "7"))
LOG_DIR = _p(os.getenv("LOG_DIR", "logs"))
SCHEDULER_ENABLED = os.getenv("SCHEDULER_ENABLED", "true").lower() == "true"
BACKUP_CRON = os.getenv("BACKUP_CRON", "30 2 * * *")
CORS_ORIGINS =os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")


# Activity / server logs for the admin page. access.jsonl + server.jsonl are JSON-lines, ready for Loki/ELK/GoAccess/jq.
LOG_RETENTION_DAYS = int(os.getenv("LOG_RETENTION_DAYS", "90"))  # activity rows older than this are purged at startup

# Instant action when an issue is reported (all optional; empty = off). Runs in the background, never blocks/fails the report.
ISSUE_HOOK_COMMAND = os.getenv("ISSUE_HOOK_COMMAND", "")  # e.g. .venv/Scripts/python agent/triage_issue.py  (payload JSON on stdin, cwd=backend)
ISSUE_WEBHOOK_URL = os.getenv("ISSUE_WEBHOOK_URL", "")  # POST payload JSON; header X-Signature: sha256=<HMAC of body>
ISSUE_WEBHOOK_SECRET = os.getenv("ISSUE_WEBHOOK_SECRET", "")
ISSUE_HOOK_TIMEOUT_S = int(os.getenv("ISSUE_HOOK_TIMEOUT_S", "300"))

# Key for the external issue-tracker agent (separate project). Scope-limited: read issues/logs, add notes, set priority. Empty = disabled.
AGENT_API_KEY = os.getenv("AGENT_API_KEY", "")

# Probed by the admin agent's get_server_status (GET, short timeout). Empty = skipped.
STATUS_BACKEND_URL = os.getenv("STATUS_BACKEND_URL", "http://127.0.0.1:8000/api/health")
STATUS_FRONTEND_URL = os.getenv("STATUS_FRONTEND_URL", "http://localhost:5173")  # Vite trên Windows thường chỉ nghe localhost/[::1], không nghe 127.0.0.1
