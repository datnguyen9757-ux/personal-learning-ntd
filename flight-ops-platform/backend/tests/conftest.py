import os, json, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))   # gốc sản phẩm: agents/, orchestrator/
_t = tempfile.mkdtemp()
os.environ["SQLITE_PATH"] = str(Path(_t) / "t.db")
os.environ["SCHEDULER_ENABLED"] = "false"
os.environ["LOG_DIR"] = _t
os.environ["BACKUP_DIR"] = _t
os.environ["AGENT_LLM"] = "claude"
os.environ.pop("DEEPSEEK_API_KEY", None)
for _k in ("ISSUE_WEBHOOK_URL", "ISSUE_WEBHOOK_SECRET", "ISSUE_HOOK_COMMAND", "AGENT_API_KEY"): os.environ[_k] = ""  # tests must never call the real agent
import pytest
from app.db import SessionLocal, init_db, engine, Base

FIX = Path(__file__).parent / "fixtures"


@pytest.fixture()
def db():
    Base.metadata.drop_all(engine); init_db()
    with SessionLocal() as s:
        yield s


@pytest.fixture()
def items():
    return json.loads((FIX / "arrivals_2026-01-10.json").read_text(encoding="utf8"))


@pytest.fixture(autouse=True)
def no_real_network(monkeypatch):
    """Test không bao giờ được gửi request thật (MockTransport vẫn dùng được)."""
    import httpx
    def blocked(self, request):
        raise RuntimeError(f"Test cố gọi mạng thật: {request.url}")
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", blocked)


@pytest.fixture(autouse=True)
def fake_claude(monkeypatch):
    """Mọi test dùng client Claude GIẢ (evals/fake_claude.py): không gọi model thật, không tốn lượt, không gửi dữ liệu ra ngoài."""
    from agents import workers as W
    from evals.fake_claude import fake_client
    monkeypatch.setenv("AGENT_LLM", "claude"); monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.setattr(W, "CLIENT_FACTORY", fake_client)
