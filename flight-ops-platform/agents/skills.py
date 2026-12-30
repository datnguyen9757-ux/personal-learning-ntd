"""Nạp skill từ skills/<tên>/SKILL.md (định dạng Claude Code: frontmatter name/description + nội dung)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "skills"


def parse(text: str) -> tuple[dict, str]:
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not m: return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, _, v = line.partition(":"); meta[k.strip()] = v.strip()
    return meta, m.group(2).strip()


def load_skill(name: str) -> dict:
    p = ROOT / name / "SKILL.md"
    if not p.is_file(): raise FileNotFoundError(f"không có skill '{name}'")
    meta, body = parse(p.read_text(encoding="utf-8"))
    return {"name": meta.get("name", name), "description": meta.get("description", ""), "body": body, "path": str(p)}


def list_skills() -> list[dict]:
    out = []
    for d in sorted(ROOT.glob("*/SKILL.md")):
        meta, _ = parse(d.read_text(encoding="utf-8")); out.append({"name": meta.get("name", d.parent.name), "description": meta.get("description", "")})
    return out


def load_spec(name: str) -> dict:
    """agents/specs/<name>.md: frontmatter (name, description, tools, skills) + system prompt."""
    p = Path(__file__).resolve().parent / "specs" / f"{name}.md"
    meta, body = parse(p.read_text(encoding="utf-8"))
    for k in ("tools", "skills"): meta[k] = [x.strip() for x in meta.get(k, "").strip("[]").split(",") if x.strip()]
    return {**meta, "system": body}
