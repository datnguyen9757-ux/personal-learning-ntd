import json
import pytest
from app import knowledge_server as ks
from app.rag import Index, chunk_markdown, tokenize


def test_tokenize_ignores_vietnamese_accents():
    assert tokenize("Quốc gia Đà Nẵng") == tokenize("quoc gia da nang")


def test_chunking_by_heading_and_size():
    md = "# A\nxin chao\n\n## B\n" + "\n\n".join(["đoạn " * 100] * 5)
    cs = chunk_markdown("f.md", md)
    assert cs[0].heading == "A" and any(c.heading == "B" for c in cs)
    assert all(len(c.text) <= 1300 for c in cs)


def test_search_finds_relevant_chunk_and_handles_no_match():
    idx = Index.build()
    assert idx.chunks, "kho tri thức không được rỗng"
    top = idx.search("robots.txt bị chặn", 3)
    assert top and "robots" in (top[0]["heading"] + top[0]["text"]).lower()
    assert idx.search("zzzxqv", 3) == []
    assert len(idx.search("chuyến bay", 99)) <= 8


def test_mcp_tools_return_sources():
    r = json.loads(ks.search_knowledge("mùa vụ thị trường Nga", 2))
    assert r["results"] and {"source", "heading", "text"} <= set(r["results"][0])
    assert "mua-vu-thi-truong.md" in json.loads(ks.list_knowledge_sources())
