"""Context engineering (A05): giu it thong tin nhat nhung du cho moi buoc.
- compact(): giu system + nhiem vu + ban ghi quyet dinh + N ket qua tool gan nhat; ket qua cu thay bang stub.
- Tool nap theo nhu cau: outline_file / read_range thay vi doc het.
- Quyet dinh quan trong ghi vao decisions.md (khong chi nam trong hoi thoai)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.llm import est_tokens


class DecisionLog:
    def __init__(self, path):
        self.path = Path(path)

    def record(self, text):
        n = len(self.read_all()) + 1
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(f"- D{n}: {text}\n")
        return f"D{n}"

    def read_all(self):
        return [l for l in self.path.read_text(encoding="utf-8").splitlines() if l.startswith("- D")] if self.path.exists() else []

    def render(self):
        return "QUYET DINH DA CHOT (nguon su that, tu decisions.md):\n" + "\n".join(self.read_all()) if self.read_all() else ""


def ctx_tokens(msgs): return sum(est_tokens(m.get("content", "")) + est_tokens(m.get("tool_calls", "")) for m in msgs)


class ContextManager:
    def __init__(self, keep=2, decisions=None):
        self.keep, self.decisions = keep, decisions

    def compact(self, msgs):
        before = ctx_tokens(msgs)
        idx = [i for i, m in enumerate(msgs) if m["role"] == "tool"]
        stale = set(idx[:-self.keep]) if self.keep < len(idx) else set()
        out, dropped = [], 0
        for i, m in enumerate(msgs):
            if i in stale and not m["content"].startswith("[da bo"):
                out.append({**m, "content": f"[da bo ket qua cu cua {m['name']}: {len(m['content'])} ky tu; goi lai tool neu can]"})
                dropped += 1
            else:
                out.append(m)
        if self.decisions and out and out[0]["role"] == "system":
            base = out[0]["content"].split("\n\nQUYET DINH DA CHOT")[0]
            out[0] = {**out[0], "content": (base + "\n\n" + self.decisions.render()).strip()}
        return out, {"tokens_before": before, "tokens_after": ctx_tokens(out), "dropped_results": dropped}


def make_doc(sections=60):
    return "\n".join(f"## Muc {i}\n" + (f"gia_tri_muc_{i} = {i*7}. " + "mo ta dai dong dai " * 20) for i in range(1, sections + 1))


def doc_tools(doc: str):
    lines = doc.splitlines()
    def outline_file(): return "\n".join(l for l in lines if l.startswith("## "))
    def read_range(section): 
        i = lines.index(f"## Muc {section}"); return "\n".join(lines[i:i + 2])[:300]
    def read_all(): return doc
    return outline_file, read_range, read_all
