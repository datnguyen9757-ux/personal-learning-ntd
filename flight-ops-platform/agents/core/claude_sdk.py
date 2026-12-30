"""Chạy một worker bằng Claude Agent SDK (vòng lặp agent do Claude Code đảm nhiệm) (mặc định của worker; DeepSeek khi có khóa).

Dùng đăng nhập Claude Code có sẵn trên máy (không cần API key). Model mặc định: Haiku (CLAUDE_AGENT_MODEL, mặc định claude-haiku-5-5).
Phân quyền như backend/app/chat.py: tools=[] + disallowed_tools (tắt mọi công cụ có sẵn), chỉ MCP in-process `wk` với đúng tool CHỈ ĐỌC của worker,
can_use_tool từ chối mọi thứ khác, setting_sources=[] (không nạp settings/hooks/skills/plugins), cwd = thư mục rỗng, max_turns/ngân sách/timeout.
Sự kiện (llm_turn, tool_call, stop) được ghi vào Trace như vòng lặp tự viết nên khung hoạt động và dashboard dùng chung.
"""
import asyncio, os, tempfile, time, warnings
from contextlib import asynccontextmanager

from . import llm_mode
from .loop import RunResult, Stop

# allowed_tools tự duyệt tool đọc trước callback (đúng ý); can_use_tool chỉ là lớp từ chối mặc định.
warnings.filterwarnings("ignore", message="can_use_tool will not be invoked")
DEFAULT_MODEL = "claude-haiku-5-5"
SERVER = "wk"
BUILTIN = ["Bash", "BashOutput", "KillShell", "Read", "Write", "Edit", "MultiEdit", "NotebookEdit", "Glob", "Grep", "WebFetch", "WebSearch",
           "TodoWrite", "SlashCommand", "Skill", "ExitPlanMode", "PowerShell", "Monitor", "Agent", "Task"]


def configured() -> bool:
    return llm_mode.mode() == "claude"


def model() -> str:
    return os.getenv("CLAUDE_AGENT_MODEL") or DEFAULT_MODEL


def build_handlers(tools: dict, trace) -> dict:
    """tools: {tên: (hàm, schema JSON)} -> {tên: coroutine handler} có ghi trace tool_call. Lỗi tool trả is_error, không ném."""
    out = {}
    for name, (fn, _schema) in tools.items():
        async def h(args, _n=name, _f=fn):
            s = time.perf_counter()
            try: res, ok = await asyncio.to_thread(lambda: _f(**(args or {}))), True
            except Exception as e: res, ok = f"lỗi tool: {type(e).__name__}: {e}", False
            trace.emit("tool_call", tool=_n, input=args, output=res, ok=ok, latency_ms=int((time.perf_counter() - s) * 1000), error=None if ok else "exception")
            return {"content": [{"type": "text", "text": str(res)}], "is_error": not ok}
        out[name] = h
    return out


def build_options(tools: dict, handlers: dict, system: str, max_turns: int, max_budget_usd: float):
    from claude_agent_sdk import ClaudeAgentOptions, PermissionResultAllow, PermissionResultDeny, create_sdk_mcp_server, tool
    sdk_tools = [tool(n, spec.get("description", n), spec.get("parameters", {"type": "object", "properties": {}}))(handlers[n]) for n, (_, spec) in tools.items()]
    allowed = {f"mcp__{SERVER}__{n}" for n in tools}

    async def can_use_tool(name, tool_input, ctx):
        return PermissionResultAllow() if name in allowed else PermissionResultDeny(message="tool không nằm trong allowlist của worker")
    return ClaudeAgentOptions(tools=[], disallowed_tools=BUILTIN, allowed_tools=sorted(allowed), can_use_tool=can_use_tool, permission_mode="default",
                              setting_sources=[], mcp_servers={SERVER: create_sdk_mcp_server(SERVER, tools=sdk_tools)}, system_prompt=system,
                              max_turns=max_turns, max_budget_usd=max_budget_usd, model=model(), cwd=tempfile.mkdtemp(prefix="worker-cwd-"))


@asynccontextmanager
async def _default_client(options, handlers):
    from claude_agent_sdk import ClaudeSDKClient
    async with ClaudeSDKClient(options) as c: yield c


async def _run(task, system, tools, limits, trace, client_factory=None, budget_usd=0.25) -> RunResult:
    from claude_agent_sdk import AssistantMessage, ResultMessage, TextBlock, ToolUseBlock
    handlers = build_handlers(tools, trace); opts = build_options(tools, handlers, system, limits.max_turns, budget_usd)
    texts, turns, tokens, stop, detail = [], 0, 0, Stop.END_TURN, ""
    async with (client_factory or _default_client)(opts, handlers) as client:
        await client.query(task)
        async for msg in client.receive_response():
            if isinstance(msg, AssistantMessage):
                turns += 1; u = msg.usage or {}; t = int(u.get("input_tokens", 0) or 0) + int(u.get("output_tokens", 0) or 0)
                txt = " ".join(b.text for b in msg.content if isinstance(b, TextBlock)); calls = [(b.name.split("__")[-1], b.input) for b in msg.content if isinstance(b, ToolUseBlock)]
                if txt: texts.append(txt)
                trace.emit("llm_turn", input=task if turns == 1 else "(kết quả tool)", output=txt or calls, turn=turns, tokens=t, ctx_tokens=int(u.get("cache_read_input_tokens", 0) or 0), latency_ms=0, stop="tool_use" if calls else "end_turn", model=msg.model)
            elif isinstance(msg, ResultMessage):
                tokens = sum(int((msg.usage or {}).get(k, 0) or 0) for k in ("input_tokens", "output_tokens")) or tokens
                if msg.is_error or msg.subtype != "success":
                    stop = {"error_max_turns": Stop.MAX_TURNS, "error_max_budget_usd": Stop.MAX_TOKENS}.get(msg.subtype, Stop.LLM_ERROR)
                    detail = (msg.result or "; ".join(msg.errors or []) or msg.subtype)[:300]
                elif msg.result: texts.append(msg.result)
                trace.emit("sdk_result", subtype=msg.subtype, cost_usd=msg.total_cost_usd, turns=msg.num_turns, duration_ms=msg.duration_ms)
    return stop, (texts[-1] if texts else ""), turns, tokens, detail


def run_sdk_agent(task: str, system: str, tools: dict, limits, trace, client_factory=None, timeout=None, budget_usd: float = 0.25) -> RunResult:
    """Chạy đồng bộ (gọi được từ thread của orchestrator). timeout mặc định = limits.max_seconds."""
    try:
        stop, final, turns, tokens, detail = asyncio.run(asyncio.wait_for(_run(task, system, tools, limits, trace, client_factory, budget_usd), timeout or limits.max_seconds))
    except asyncio.TimeoutError: stop, final, turns, tokens, detail = Stop.TIMEOUT, "", 0, 0, f">{timeout or limits.max_seconds}s"
    except Exception as e: stop, final, turns, tokens, detail = Stop.LLM_ERROR, "", 0, 0, f"{type(e).__name__}: {str(e)[:200]}"
    trace.emit("stop", reason=stop.value, detail=detail, tokens_total=tokens)
    return RunResult(stop, final, turns, tokens, [], detail, trace.trace_id)
