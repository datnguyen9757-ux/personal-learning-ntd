"""MCP server cam-ranh-agent-traces (CHỈ ĐỌC): cho agent khác xem các lần chạy orchestrator/agent đã ghi trong logs/agent-traces/.
Tool: list_agent_runs, get_agent_run, agent_stats_summary. Input/output trong trace đã qua redact khi ghi."""
import _boot  # noqa: F401
import json
from mcp.server.fastmcp import FastMCP
from app import config
from orchestrator import trace_stats

mcp = FastMCP("cam-ranh-agent-traces")
D = lambda: config.LOG_DIR / "agent-traces"


def _build():
    if not D().exists() or not list(D().glob("*.jsonl")): return None, None
    return trace_stats.build(D())


@mcp.tool()
def agent_stats_summary() -> str:
    """Tổng quan: số run, token, quyết định, trạng thái (ok/partial/blocked/failed), lý do dừng."""
    data, _ = _build()
    return json.dumps({"empty": True} if data is None else {"summary": data["summary"], "by_agent": data["by_agent"][:10]}, ensure_ascii=False)


@mcp.tool()
def list_agent_runs(status: str = "", limit: int = 20) -> str:
    """Các lần chạy gần nhất (trace_id, agent, trạng thái, stop_reason, token). status: ok|partial|blocked|failed|''."""
    data, _ = _build()
    if data is None: return json.dumps({"items": []})
    runs = [r for r in data["runs"] if not status or r["status"] == status][-max(1, min(limit, 100)):]
    return json.dumps({"items": [{k: r[k] for k in ("key", "trace_id", "agent", "status", "stop_reason", "tokens", "turns", "n_decisions")} for r in runs]}, ensure_ascii=False)


@mcp.tool()
def get_agent_run(key: str) -> str:
    """Toàn bộ sự kiện của một run (input/output đã che bí mật). key lấy từ list_agent_runs."""
    _, ev = _build()
    if ev is None or key not in ev: return json.dumps({"error": "không có run này"})
    return json.dumps({"key": key, "events": ev[key][:400]}, ensure_ascii=False, default=str)


if __name__ == "__main__":
    mcp.run()
