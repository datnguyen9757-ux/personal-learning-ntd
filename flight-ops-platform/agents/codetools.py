"""Công cụ mã nguồn cho agent tìm nguyên nhân / sửa lỗi. Đọc: từ một thư mục (worktree hoặc checkout). Ghi: CHỈ trong worktree của nhánh agent/*,
CHỈ vào đường dẫn cho phép, và không đụng .git, .env, dữ liệu, dependency. Mọi đường dẫn là tương đối so với gốc repo và bị chặn thoát khỏi gốc (.., symlink)."""
import re, subprocess, sys, os
from pathlib import Path

READ_PREFIX = "flight-ops-platform/"
READ_DENY = (".env", ".demo/", "node_modules/", "backend/data/", "/logs/", "backups/", ".agent-worktrees/", ".git/", "__pycache__/", ".venv/")
WRITE_ALLOW = ("flight-ops-platform/backend/app/", "flight-ops-platform/backend/tests/", "flight-ops-platform/agents/", "flight-ops-platform/orchestrator/", "flight-ops-platform/frontend/src/")
WRITE_DENY = ("conftest.py", "app/auth.py", "app/adminlog.py", "app/ticketapi.py", "agents/gitops.py", "agents/codetools.py", "orchestrator/fixflow.py")
MAX_READ = 24000; MAX_HITS = 40; MAX_FILE = 400_000; TEST_TIMEOUT = 240


class ToolError(Exception):
    pass


def _rel(root: Path, p: str, write=False) -> Path:
    p = (p or "").replace("\\", "/").lstrip("/")
    if not p or ".." in p.split("/") or ":" in p: raise ToolError("đường dẫn không hợp lệ")
    if not p.startswith(READ_PREFIX): raise ToolError(f"chỉ được truy cập dưới {READ_PREFIX}")
    if any(d in "/" + p or p.startswith(d) for d in READ_DENY): raise ToolError("đường dẫn bị chặn (dữ liệu/bí mật/dependency)")
    full = (root / p).resolve()
    if root.resolve() not in full.parents: raise ToolError("đường dẫn thoát khỏi repo")
    if write:
        if not p.startswith(WRITE_ALLOW): raise ToolError("không được phép ghi vào đường dẫn này")
        if any(p.endswith(d) for d in WRITE_DENY): raise ToolError("file này không được agent sửa (bảo mật/hạ tầng của chính luồng này)")
        if not p.endswith((".py", ".ts", ".tsx", ".md")): raise ToolError("chỉ sửa file mã nguồn (.py/.ts/.tsx/.md)")
    return full


def _files(root: Path, sub: str = READ_PREFIX):
    base = root / sub
    for f in sorted(base.rglob("*")):
        if f.is_file() and f.suffix in (".py", ".ts", ".tsx", ".md", ".json", ".txt") and f.stat().st_size <= MAX_FILE:
            rel = f.relative_to(root).as_posix()
            if not any(d in "/" + rel for d in READ_DENY): yield f, rel


def make_tools(root: Path, writable: bool, app_subdir: str = "flight-ops-platform/backend", test_cmd: list[str] | None = None) -> dict:
    """{tên: (hàm, spec)} dùng chung cho vòng lặp SDK/DeepSeek. Chỉ thêm tool ghi + chạy test khi writable (worktree nhánh agent)."""
    root = Path(root)

    def _target(path: str):
        p = (path or READ_PREFIX).replace("\\", "/").lstrip("/")
        if not p.endswith("/") and (root / p).is_dir(): p += "/"
        return p, _rel(root, p)

    def search_code(pattern: str, path: str = READ_PREFIX) -> str:
        try: rx = re.compile(pattern, re.I)
        except re.error as e: raise ToolError(f"regex sai: {e}")
        p, full = _target(path)
        hits = []
        for f, rel in (_files(root, p.rstrip("/")) if full.is_dir() else [(full, p)]):
            try: lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError: continue
            for i, l in enumerate(lines, 1):
                if rx.search(l): hits.append({"file": rel, "line": i, "text": l.strip()[:200]})
                if len(hits) >= MAX_HITS: return _j({"hits": hits, "truncated": True})
        return _j({"hits": hits, "truncated": False})

    def read_file(path: str, start: int = 1, end: int = 400) -> str:
        f = _rel(root, path)
        if not f.is_file(): raise ToolError("không có file này")
        lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
        s, e = max(1, int(start)), min(len(lines), int(end), int(start) + 400)
        txt = "\n".join(f"{i}: {lines[i - 1]}" for i in range(s, e + 1))
        return _j({"path": path, "start": s, "end": e, "total_lines": len(lines), "text": txt[:MAX_READ]})

    def list_files(path: str = READ_PREFIX) -> str:
        p, d = _target(path)
        if not d.is_dir(): raise ToolError("không có thư mục này")
        return _j({"path": p, "items": sorted((c.name + ("/" if c.is_dir() else "")) for c in d.iterdir() if c.name not in (".git", "node_modules", "__pycache__", ".venv", "data", ".demo"))[:200]})

    spec = lambda d, props, req=(): {"description": d, "parameters": {"type": "object", "properties": props, "required": list(req)}}
    S, I = {"type": "string"}, {"type": "integer"}
    tools = {
        "search_code": (search_code, spec("Tìm regex (không phân biệt hoa thường) trong mã nguồn; trả file, số dòng, nội dung dòng.", {"pattern": S, "path": S}, ["pattern"])),
        "read_file": (read_file, spec("Đọc file (có số dòng). Đường dẫn tương đối từ gốc repo, bắt đầu bằng flight-ops-platform/.", {"path": S, "start": I, "end": I}, ["path"])),
        "list_files": (list_files, spec("Liệt kê một thư mục.", {"path": S}, [])),
    }
    if not writable: return tools

    def replace_in_file(path: str, old: str, new: str) -> str:
        f = _rel(root, path, write=True)
        if not f.is_file(): raise ToolError("không có file này (tạo file mới: dùng create_file)")
        s = f.read_text(encoding="utf-8")
        n = s.count(old)
        if not old or n != 1: raise ToolError(f"'old' phải xuất hiện đúng 1 lần (đang {n}); thêm ngữ cảnh xung quanh")
        f.write_text(s.replace(old, new, 1), encoding="utf-8")
        return _j({"ok": True, "path": path})

    def create_file(path: str, content: str) -> str:
        f = _rel(root, path, write=True)
        if f.exists(): raise ToolError("file đã tồn tại; dùng replace_in_file")
        if len(content) > 60_000: raise ToolError("nội dung quá lớn")
        f.parent.mkdir(parents=True, exist_ok=True); f.write_text(content, encoding="utf-8")
        return _j({"ok": True, "path": path})

    def run_tests(k: str = "") -> str:
        extra = []
        if k:
            if not re.fullmatch(r"[A-Za-z0-9_ .\[\]-]{1,80}", k): raise ToolError("biểu thức -k không hợp lệ")
            extra = ["-k", k]
        r = run_pytest(root, app_subdir, extra, test_cmd)
        return _j({"passed": r["passed"], "exit": r["exit"], "output": r["output"]})

    tools |= {
        "replace_in_file": (replace_in_file, spec("Thay MỘT đoạn văn bản (phải khớp đúng 1 lần) trong file mã nguồn của worktree nhánh agent.", {"path": S, "old": S, "new": S}, ["path", "old", "new"])),
        "create_file": (create_file, spec("Tạo file mới (vd test hồi quy) trong backend/tests/.", {"path": S, "content": S}, ["path", "content"])),
        "run_tests": (run_tests, spec("Chạy bộ test backend trong worktree. k = biểu thức -k tùy chọn để chạy một phần.", {"k": S}, [])),
    }
    return tools


def run_pytest(root: Path, app_subdir: str, extra: list[str] | None = None, test_cmd: list[str] | None = None, targets: list[str] | None = None) -> dict:
    """Chạy pytest trong <root>/<app_subdir> với môi trường tối giản. targets = các file test cụ thể (tương đối app_subdir)."""
    cmd = list(test_cmd or [sys.executable, "-m", "pytest", "tests", "-q", "-x", "--no-header", "-p", "no:cacheprovider"])
    if targets: cmd = [sys.executable, "-m", "pytest", *targets, "-q", "--no-header", "-p", "no:cacheprovider"]
    cmd += extra or []
    env = {kk: v for kk, v in os.environ.items() if kk in ("SYSTEMROOT", "PATH", "PATHEXT", "TEMP", "TMP", "USERPROFILE", "HOME")} | {"PYTHONIOENCODING": "utf-8", "PYTHONPATH": str(Path(root) / app_subdir)}
    try: p = subprocess.run(cmd, cwd=Path(root) / app_subdir, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=TEST_TIMEOUT, env=env)
    except subprocess.TimeoutExpired: raise ToolError(f"test chạy quá {TEST_TIMEOUT}s")
    return {"passed": p.returncode == 0, "exit": p.returncode, "output": (p.stdout + p.stderr)[-2500:]}


def _j(o) -> str:
    import json
    return json.dumps(o, ensure_ascii=False)
