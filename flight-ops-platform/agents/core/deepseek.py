"""Adapter DeepSeek (API tương thích OpenAI: POST {base}/chat/completions) với giao diện `.complete(messages, tools) -> Response` của loop.

- Khóa lấy từ biến môi trường DEEPSEEK_API_KEY (file .env). KHÔNG bao giờ ghi khóa vào log/trace/lỗi.
- Gọi tool theo chuẩn function-calling; usage.total_tokens của API được dùng làm số token THẬT (thay cho ước tính).
- Lỗi 429/5xx/timeout: thử lại tối đa `retries` lần với backoff; lỗi khác (401, 400…) ném ngay. Loop sẽ ghi llm_error và dừng an toàn.
"""
import json, os, re, time
import httpx

from . import llm_mode
from .llm import Response, ToolCall

DEFAULT_BASE = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-chat"


class DeepSeekError(RuntimeError):
    pass


def configured() -> bool:
    return llm_mode.mode() == "deepseek"


def to_openai(messages: list[dict]) -> list[dict]:
    """Định dạng nội bộ của loop -> định dạng OpenAI: tool_calls cần id, tool message cần tool_call_id (ghép theo thứ tự)."""
    out, pending, n = [], [], 0
    for m in messages:
        if m["role"] == "assistant":
            calls = m.get("tool_calls") or []
            msg = {"role": "assistant", "content": m.get("content") or None}
            if calls:
                ids = [f"call_{n + i}" for i in range(len(calls))]; n += len(calls); pending = list(zip(ids, [c[0] for c in calls]))
                msg["tool_calls"] = [{"id": i, "type": "function", "function": {"name": c[0], "arguments": json.dumps(c[1], ensure_ascii=False)}} for i, c in zip(ids, calls)]
            out.append(msg)
        elif m["role"] == "tool":
            idx = next((k for k, (_, nm) in enumerate(pending) if nm == m.get("name")), 0) if pending else None
            tid = pending.pop(idx)[0] if idx is not None and pending else f"call_{n}"
            out.append({"role": "tool", "tool_call_id": tid, "content": str(m.get("content", ""))})
        else:
            out.append({"role": m["role"], "content": m.get("content", "")})
    return out


class DeepSeekLLM:
    def __init__(self, tool_specs: dict | None = None, api_key: str | None = None, base_url: str | None = None, model: str | None = None,
                 timeout: float = 60.0, retries: int = 2, temperature: float = 0.0, transport: httpx.BaseTransport | None = None, sleep=time.sleep):
        self._key = api_key or os.getenv("DEEPSEEK_API_KEY", "")
        if not self._key: raise DeepSeekError("Thiếu DEEPSEEK_API_KEY (đặt trong .env).")
        self.base = (base_url or os.getenv("DEEPSEEK_BASE_URL") or DEFAULT_BASE).rstrip("/")
        self.model = model or os.getenv("DEEPSEEK_MODEL") or DEFAULT_MODEL
        self.specs, self.timeout, self.retries, self.temperature, self.sleep = tool_specs or {}, timeout, retries, temperature, sleep
        self._client = httpx.Client(timeout=timeout, transport=transport)
        self.calls, self.usage = 0, {"prompt": 0, "completion": 0, "total": 0}

    def _tools(self, names):
        return [{"type": "function", "function": {"name": n, "description": self.specs.get(n, {}).get("description", n),
                                                   "parameters": self.specs.get(n, {}).get("parameters", {"type": "object", "properties": {}})}} for n in names or []]

    def _post(self, body: dict) -> dict:
        last = None
        for attempt in range(self.retries + 1):
            try:
                r = self._client.post(f"{self.base}/chat/completions", json=body, headers={"Authorization": f"Bearer {self._key}", "Content-Type": "application/json"})
            except httpx.TransportError as e:
                last = f"{type(e).__name__}"
            else:
                if r.status_code == 200: return r.json()
                last = f"HTTP {r.status_code}: {self._scrub(r.text)[:200]}"
                if r.status_code not in (429, 500, 502, 503, 504): raise DeepSeekError(last)
            if attempt < self.retries: self.sleep(min(8.0, 1.0 * 2 ** attempt))
        raise DeepSeekError(f"DeepSeek không phản hồi sau {self.retries + 1} lần: {last}")

    def _scrub(self, s: str) -> str:
        return s.replace(self._key, "[KEY]")

    def complete(self, messages, tools=None) -> Response:
        body = {"model": self.model, "messages": to_openai(messages), "temperature": self.temperature}
        specs = self._tools(tools)
        if specs: body["tools"] = specs
        data = self._post(body); self.calls += 1
        try:
            ch = data["choices"][0]; msg = ch["message"]
        except (KeyError, IndexError, TypeError): raise DeepSeekError("Phản hồi DeepSeek sai định dạng (thiếu choices[0].message).")
        calls = []
        for tc in msg.get("tool_calls") or []:
            try: args = json.loads(tc["function"].get("arguments") or "{}")
            except ValueError: raise DeepSeekError(f"Tham số tool '{tc['function'].get('name')}' không phải JSON hợp lệ.")
            calls.append(ToolCall(tc["function"]["name"], args if isinstance(args, dict) else {}))
        u = data.get("usage") or {}
        for k, a in (("prompt", "prompt_tokens"), ("completion", "completion_tokens"), ("total", "total_tokens")): self.usage[k] += int(u.get(a, 0) or 0)
        fr = ch.get("finish_reason")
        stop = "tool_use" if calls else {"stop": "end_turn", "length": "max_tokens", "content_filter": "refusal", None: "end_turn"}.get(fr, fr or "end_turn")
        return Response(text=msg.get("content") or "", tool_calls=calls, stop=stop, tokens=int(u.get("total_tokens", 0) or 0))


def parse_json(text: str):
    """Model hay bọc JSON trong ```json … ```; lấy khối JSON đầu tiên."""
    t = text.strip(); m = re.search(r"```(?:json)?\s*(.*?)```", t, re.S)
    if m: t = m.group(1).strip()
    try: return json.loads(t)
    except ValueError:
        s, e = t.find("{"), t.rfind("}")
        if s >= 0 and e > s: return json.loads(t[s:e + 1])
        raise
