"""Giao dien model. ScriptedLLM = model gia lap XAC DINH de test co che (vong lap, gioi han, guard).
Khong chung minh chat luong model that; xem README. Co the thay bang adapter that cung giao dien."""
import random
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


class ScriptedLLM:
    def __init__(self, script):
        """script: list Response | callable(messages)->Response. Het script thi lap lai phan tu cuoi neu repeat_last."""
        self.script, self.i, self.calls = list(script), 0, 0

    def complete(self, messages, tools=None):
        self.calls += 1
        if self.i >= len(self.script):
            raise RuntimeError("ScriptedLLM het kich ban")
        item = self.script[self.i]
        self.i += 1
        r = item(messages) if callable(item) else item
        if not r.tokens:
            r.tokens = est_tokens(messages[-1]) + est_tokens(r.text or r.tool_calls)
        return r


class RepeatLLM:
    """Luon goi lai cung mot tool (mo phong agent bi ket vong)."""
    def __init__(self, call): self.call = call
    def complete(self, messages, tools=None):
        r = Response(tool_calls=[self.call], stop="tool_use")
        r.tokens = est_tokens(messages[-1]) + 20
        return r


class FlakyLLM:
    """Model gia lap khong on dinh: moi lan co xac suat p_fail tra loi sai. Seed co dinh -> tai lap duoc (A03)."""
    def __init__(self, good, bad, p_fail, seed):
        self.good, self.bad, self.p, self.rng = good, bad, p_fail, random.Random(seed)
        self.inner = None

    def complete(self, messages, tools=None):
        if self.inner is None:
            self.inner = (self.bad if self.rng.random() < self.p else self.good)()
        return self.inner.complete(messages, tools)
