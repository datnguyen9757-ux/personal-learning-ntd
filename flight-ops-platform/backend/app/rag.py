"""RAG gọn nhẹ, chạy local, không cần tải mô hình: chia đoạn theo tiêu đề + xếp hạng BM25 (không phân biệt dấu tiếng Việt).

Nguồn tri thức: backend/knowledge/*.md, README.md và docs/*.md của dự án. Chỉ ĐỌC file, không ghi.
Muốn nâng cấp lên vector search: thay hàm `Index.search` bằng embedding (vd. bge-m3 + sqlite-vec), giữ nguyên giao diện.
"""
import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = BACKEND_DIR.parent
MAX_CHUNK_CHARS = 1200
K1, B = 1.5, 0.75


def default_sources() -> list[Path]:
    files = sorted((BACKEND_DIR / "knowledge").glob("*.md"))
    files += [PROJECT_DIR / "README.md"] + sorted((PROJECT_DIR / "docs").glob("*.md"))
    return [f for f in files if f.is_file()]


def tokenize(s: str) -> list[str]:
    s = unicodedata.normalize("NFD", s.lower().replace("đ", "d"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.findall(r"[a-z0-9]+", s)


@dataclass
class Chunk:
    source: str
    heading: str
    text: str


def chunk_markdown(source: str, md: str) -> list[Chunk]:
    """Cắt theo tiêu đề; đoạn dài hơn MAX_CHUNK_CHARS cắt tiếp theo dòng trống."""
    out, heading, buf = [], "", []

    def flush():
        body = "\n".join(buf).strip()
        buf.clear()
        if not body:
            return
        piece = ""
        for para in re.split(r"\n\s*\n", body):
            if piece and len(piece) + len(para) > MAX_CHUNK_CHARS:
                out.append(Chunk(source, heading, piece.strip()))
                piece = ""
            piece += para + "\n\n"
        if piece.strip():
            out.append(Chunk(source, heading, piece.strip()))

    for line in md.splitlines():
        m = re.match(r"^#{1,4}\s+(.*)", line)
        if m:
            flush()
            heading = m.group(1).strip()
        else:
            buf.append(line)
    flush()
    return out


class Index:
    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        self.tf = [Counter(tokenize(c.heading + " " + c.text)) for c in chunks]
        self.len = [sum(t.values()) for t in self.tf]
        self.avg = (sum(self.len) / len(self.len)) if self.len else 0.0
        df = Counter()
        for t in self.tf:
            df.update(t.keys())
        n = len(chunks)
        self.idf = {w: math.log(1 + (n - d + 0.5) / (d + 0.5)) for w, d in df.items()}

    @classmethod
    def build(cls, files: list[Path] | None = None) -> "Index":
        chunks = []
        for f in files if files is not None else default_sources():
            try:
                chunks += chunk_markdown(f.name, f.read_text(encoding="utf-8"))
            except OSError:
                continue
        return cls(chunks)

    def search(self, query: str, k: int = 4) -> list[dict]:
        q = tokenize(query)
        scored = []
        for i, tf in enumerate(self.tf):
            s = 0.0
            for w in q:
                f = tf.get(w, 0)
                if f:
                    s += self.idf.get(w, 0) * f * (K1 + 1) / (f + K1 * (1 - B + B * self.len[i] / (self.avg or 1)))
            if s > 0:
                scored.append((s, i))
        scored.sort(reverse=True)
        return [dict(source=self.chunks[i].source, heading=self.chunks[i].heading,
                     score=round(s, 3), text=self.chunks[i].text) for s, i in scored[:max(1, min(k, 8))]]
