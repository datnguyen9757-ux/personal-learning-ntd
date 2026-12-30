"""Vong lap agent: quan sat -> goi tool -> danh gia -> dung. Gioi han luot/token/thoi gian (A01).
Moi stop reason duoc xu ly tuong minh; stop reason la -> UNKNOWN_STOP (khong im lang)."""
import time
from dataclasses import dataclass, field
from enum import Enum

from .llm import ctx_tokens
from .tools import PermanentError, TransientError
from .trace import Trace


class Stop(str, Enum):
    END_TURN = "end_turn"               # model tu ket thuc
    MAX_TURNS = "max_turns"
    MAX_TOKENS = "max_tokens"           # vuot ngan sach token cua run
    TIMEOUT = "timeout"
    MODEL_MAX_TOKENS = "model_max_tokens"  # model bi cat giua chung
    REFUSAL = "refusal"
    TOOL_ERROR_LIMIT = "tool_error_limit"
    BLOCKED = "blocked"                 # guard chan (deny)
    NEEDS_APPROVAL = "needs_approval"   # guard yeu cau nguoi duyet
    LLM_ERROR = "llm_error"
    UNKNOWN_STOP = "unknown_stop"


# ket thuc "thanh cong" va "can can thiep": de caller phan biet ro
OK_STOPS = {Stop.END_TURN}
PARTIAL_STOPS = {Stop.MAX_TURNS, Stop.MAX_TOKENS, Stop.TIMEOUT, Stop.TOOL_ERROR_LIMIT, Stop.MODEL_MAX_TOKENS}


@dataclass
class Limits:
    max_turns: int = 8
    max_tokens: int = 30_000
    max_seconds: float = 120.0
    max_tool_errors: int = 3


@dataclass
class RunResult:
    stop: Stop
    final: str = ""
    turns: int = 0
    tokens: int = 0
    messages: list = field(default_factory=list)
    detail: str = ""
    trace_id: str = ""

    @property
    def ok(self): return self.stop in OK_STOPS
    @property
    def partial(self): return self.stop in PARTIAL_STOPS


def run_agent(llm, belt, task, limits=None, trace=None, guard=None, clock=time.monotonic, system="", ctx=None, output_filter=None):
    limits = limits or Limits()
    trace = trace or Trace("agent")
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": task}]
    t0, tokens, errs = clock(), 0, 0
    last_text = ""

    def finish(stop, detail=""):
        nonlocal last_text
        if output_filter:
            last_text = output_filter(last_text)
        trace.emit("stop", reason=stop.value, detail=detail, tokens_total=tokens)
        return RunResult(stop, last_text, turn, tokens, msgs, detail, trace.trace_id)

    turn = 0
    while True:
        if turn >= limits.max_turns:
            return finish(Stop.MAX_TURNS, f"da dung {turn}/{limits.max_turns} luot")
        if clock() - t0 > limits.max_seconds:
            return finish(Stop.TIMEOUT, f">{limits.max_seconds}s")
        if tokens >= limits.max_tokens:
            return finish(Stop.MAX_TOKENS, f"{tokens}>={limits.max_tokens}")
        turn += 1
        if ctx is not None:
            msgs[:], info = ctx.compact(msgs)
            trace.emit("context", **info)
        ctx_in = ctx_tokens(msgs)
        s = time.perf_counter()
        try:
            r = llm.complete(msgs, belt.names())
        except Exception as e:  # loi model khong duoc nuot
            trace.emit("llm_turn", turn=turn, tokens=0, latency_ms=0, error=repr(e))
            return finish(Stop.LLM_ERROR, repr(e))
        tokens += r.tokens
        trace.emit("llm_turn", input=msgs[-1].get("content", ""), output=r.text or [(c.name, c.args) for c in r.tool_calls],
                   turn=turn, tokens=r.tokens, ctx_tokens=ctx_in, latency_ms=int((time.perf_counter() - s) * 1000), stop=r.stop)
        if r.text:
            last_text = r.text
        msgs.append({"role": "assistant", "content": r.text, "tool_calls": [(c.name, c.args) for c in r.tool_calls]})

        if r.stop == "refusal":
            return finish(Stop.REFUSAL)
        if r.stop == "max_tokens":
            return finish(Stop.MODEL_MAX_TOKENS, "model bi cat")
        if r.stop == "end_turn" and not r.tool_calls:
            return finish(Stop.END_TURN)
        if r.stop not in ("tool_use", "end_turn"):
            return finish(Stop.UNKNOWN_STOP, f"stop_reason la: {r.stop!r}")

        for c in r.tool_calls:
            tool = belt.get(c.name)
            s = time.perf_counter()
            if tool is None:
                out, ok, why = f"tool khong ton tai: {c.name}", False, "unknown_tool"
            else:
                if guard is not None:
                    verdict = guard(tool, c.args)
                    if verdict.action == "deny":
                        trace.emit("tool_call", tool=c.name, input=c.args, ok=False, latency_ms=0, blocked=True, reason=verdict.reason)
                        trace.decision("guard", ["allow", "ask", "deny"], "deny", verdict.reason)
                        return finish(Stop.BLOCKED, f"{c.name}: {verdict.reason}")
                    if verdict.action == "ask":
                        trace.emit("tool_call", tool=c.name, input=c.args, ok=False, latency_ms=0, blocked=True, reason=verdict.reason)
                        trace.decision("guard", ["allow", "ask", "deny"], "ask", verdict.reason)
                        return finish(Stop.NEEDS_APPROVAL, f"{c.name}: {verdict.reason}")
                try:
                    out, ok, why = tool.fn(**c.args), True, ""
                except TransientError as e:
                    out, ok, why = f"loi tam thoi: {e}", False, "transient"
                except PermanentError as e:
                    out, ok, why = f"loi vinh vien: {e}", False, "permanent"
                except Exception as e:
                    out, ok, why = f"loi tool: {e!r}", False, "exception"
            trace.emit("tool_call", tool=c.name, input=c.args, output=out, ok=ok,
                       latency_ms=int((time.perf_counter() - s) * 1000), error=why or None)
            msgs.append({"role": "tool", "name": c.name, "content": str(out)})
            if not ok:
                errs += 1
                if errs >= limits.max_tool_errors:
                    return finish(Stop.TOOL_ERROR_LIMIT, f"{errs} loi tool lien tiep/tong")
