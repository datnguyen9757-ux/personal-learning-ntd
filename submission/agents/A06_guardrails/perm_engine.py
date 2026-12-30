import json
from pathlib import Path

CFG = json.loads((Path(__file__).parent / "permissions.json").read_text(encoding="utf-8"))


def decide(tool, cfg=CFG):
    """deny > ask > allow > default(deny)."""
    for kind in ("deny", "ask", "allow"):
        if tool in cfg.get(kind, []):
            return kind
    return cfg.get("default", "deny")
