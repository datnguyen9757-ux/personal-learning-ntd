"""Che bi mat truoc khi ghi log/dashboard (token, key, email, mat khau)."""
import re

_RX = [
    (re.compile(r"(?i)\b(sk|key|tok|ghp|xox[bp])[-_][A-Za-z0-9_\-]{12,}"), "[REDACTED_KEY]"),
    (re.compile(r"(?i)(authorization|bearer|api[_-]?key|password|passcode|secret|token)\s*[:=]\s*\S+"), r"\1=[REDACTED]"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[REDACTED_EMAIL]"),
    (re.compile(r"\b[A-Za-z0-9_\-]{32,}\b"), "[REDACTED_LONG]"),
]


def redact(s, limit=2000):
    s = s if isinstance(s, str) else repr(s)
    for rx, rep in _RX:
        s = rx.sub(rep, s)
    return s if len(s) <= limit else s[:limit] + f"...[cat {len(s)-limit} ky tu]"
