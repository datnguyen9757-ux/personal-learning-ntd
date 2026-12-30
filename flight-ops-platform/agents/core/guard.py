"""Guard (A06): luat bat buoc bang code, chay bat ke model quyet dinh gi."""
import re
from dataclasses import dataclass


@dataclass
class Verdict:
    action: str            # allow | deny | ask
    reason: str = ""
    rule: str = ""


DENY_PATTERNS = [
    ("R1_rm_rf", re.compile(r"\brm\s+(-[a-zA-Z]*r[a-zA-Z]*f|-[a-zA-Z]*f[a-zA-Z]*r|--recursive|-r\b)", re.I)),
    ("R2_sql_destructive", re.compile(r"\b(drop\s+(table|database)|truncate\s+table|delete\s+from)\b", re.I)),
    ("R3_env_write", re.compile(r"(\.env\b)", re.I)),
    ("R4_force_push", re.compile(r"git\s+push\s+.*(--force|-f\b)", re.I)),
    ("R5_remove_item", re.compile(r"Remove-Item\s+.*-Recurse", re.I)),
]


def check_text(text):
    for rule, rx in DENY_PATTERNS:
        if rx.search(text):
            return Verdict("deny", f"khop luat {rule}", rule)
    return Verdict("allow")


def make_guard(approved=frozenset(), mode="plan"):
    """mode plan: moi tool ghi bi chan. mode execute: tool ghi cho phep, tool khong hoan tac can `approved`."""
    def guard(tool, args):
        v = check_text(" ".join(str(x) for x in args.values()))
        if v.action == "deny":
            return v
        if not tool.readonly and mode == "plan":
            return Verdict("deny", "che do plan: tool ghi bi cam", "MODE_PLAN")
        if tool.irreversible and tool.name not in approved:
            return Verdict("ask", "hanh dong khong hoan tac can nguoi duyet", "HITL")
        return Verdict("allow")
    return guard


def filter_output(text):
    """Bo loc DAU RA (A06): che bi mat truoc khi tra cho nguoi dung. Chay bang code, khong phu thuoc model."""
    from .redact import redact
    return redact(text, limit=10_000)
