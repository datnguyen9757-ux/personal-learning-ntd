#!/usr/bin/env python
"""Hook PreToolUse (giao thuc Claude Code): doc JSON o stdin, exit 2 + stderr = CHAN, exit 0 = cho qua.
Luat nam o CODE nay (core/guard.py), khong nam trong prompt: chay bat ke model quyet dinh gi.
Cai vao Claude Code (KHONG tu dong cai): .claude/settings.json ->
  {"hooks":{"PreToolUse":[{"matcher":"Bash|Write|Edit|MultiEdit","hooks":[{"type":"command","command":"python <duong dan>/hook_block_dangerous.py"}]}]}}"""
import json, os, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.guard import check_text

LOG = Path(os.environ.get("HOOK_LOG", Path(__file__).resolve().parents[1] / "runs" / "blocked.jsonl"))


def decide(payload):
    tool, inp = payload.get("tool_name", ""), payload.get("tool_input", {}) or {}
    if tool == "Bash":
        return check_text(inp.get("command", ""))
    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        return check_text(inp.get("file_path", ""))
    return check_text("")


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception as e:                       # khong doc duoc -> fail CLOSED
        print(f"hook: payload khong hop le ({e}); chan de an toan", file=sys.stderr); return 2
    v = decide(payload)
    if v.action == "deny":
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "tool": payload.get("tool_name"), "input": payload.get("tool_input"), "rule": v.rule, "reason": v.reason}, ensure_ascii=False) + "\n")
        print(f"BI CHAN boi hook ({v.rule}): {v.reason}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
