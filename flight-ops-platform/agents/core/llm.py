"""Kieu dung chung cua vong lap: ToolCall, Response (giao dien `.complete(messages, tools) -> Response` cua adapter model, vd DeepSeek) + uoc tinh token."""
from dataclasses import dataclass, field


@dataclass
class ToolCall:
    name: str
    args: dict = field(default_factory=dict)


@dataclass
class Response:
    text: str = ""
    tool_calls: list = field(default_factory=list)
    stop: str = "end_turn"          # end_turn | tool_use | max_tokens | refusal | <la>
    tokens: int = 0                 # token tieu thu (uoc tinh neu khong biet)


def est_tokens(obj):
    """Uoc tinh ~4 ky tu / token. LA UOC TINH, khong phai tokenizer that."""
    return max(1, len(str(obj)) // 4)


def ctx_tokens(msgs):
    """Uoc tinh token cua TOAN BO ngu canh gui di o mot luot (chi phi input that khi goi API)."""
    return sum(est_tokens(m.get('content', '')) + est_tokens(m.get('tool_calls', '')) for m in msgs)
