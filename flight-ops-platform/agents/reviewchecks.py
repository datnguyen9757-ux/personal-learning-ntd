"""Kiểm tra TẤT ĐỊNH (không LLM) cho bước review: bảo mật trên dòng thêm vào, phạm vi file, biên dịch, test hồi quy có THẬT SỰ bắt lỗi (fail trên mã gốc), và các yếu tố triển khai.
Kết quả là bằng chứng độc lập cho agent reviewer và cho admin; reviewer không thể "bỏ qua" một check fail."""
import py_compile, re, shutil
from pathlib import Path

from . import codetools, gitops

SEC = [(r"\beval\(|\bexec\(", "fail", "eval/exec trên dữ liệu động"), (r"pickle\.loads?\(|yaml\.load\(", "fail", "giải tuần tự không an toàn"),
       (r"verify\s*=\s*False", "fail", "tắt kiểm tra TLS"), (r"sk-[A-Za-z0-9_-]{16,}|AKIA[0-9A-Z]{12,}", "fail", "giống khóa API/AWS"),
       (r"(?i)(api[_-]?key|secret|password|passwd|token)\s*[:=]\s*['\"][^'\"\s]{8,}['\"]", "fail", "hằng số giống bí mật"),
       (r"os\.system\(|shell\s*=\s*True", "warn", "chạy lệnh shell"), (r"subprocess\.", "warn", "gọi tiến trình con"), (r"0\.0\.0\.0", "warn", "bind mọi giao diện mạng"),
       (r"allow_origins\s*=\s*\[\s*['\"]\*", "warn", "CORS mở toàn bộ"), (r"(?i)\bDROP\s+TABLE\b|\bDELETE\s+FROM\b", "warn", "câu lệnh phá hủy dữ liệu"),
       (r"https?://(?!127\.0\.0\.1|localhost)", "warn", "URL ngoài được thêm vào mã")]


def added_lines(diff: str) -> list[tuple[str, int, str]]:
    out, f, ln = [], None, 0
    for l in diff.splitlines():
        if l.startswith("+++ b/"): f = l[6:]
        elif l.startswith("@@"):
            m = re.search(r"\+(\d+)", l); ln = int(m.group(1)) - 1 if m else 0
        elif l.startswith("+") and not l.startswith("+++"): ln += 1; out.append((f or "?", ln, l[1:]))
        elif not l.startswith("-") and not l.startswith("\\"): ln += 1
    return out


def run_checks(repo: Path, wt: Path, wt_root: Path, base: str, branch: str, app_subdir: str, test_cmd=None) -> dict:
    files = gitops.changed_files(repo, base, branch); diff = gitops.diff(repo, base, branch); ns = dict((f, s) for s, f in gitops.name_status(repo, base, branch))
    checks = []
    add = lambda area, name, status, detail: checks.append({"area": area, "name": name, "status": status, "detail": detail})
    # --- security
    hits = []
    for f, ln, text in added_lines(diff):
        is_test = "/tests/" in f
        for rx, sev, why in SEC:
            if re.search(rx, text) and not (is_test and sev == "warn"): hits.append((sev, f, ln, why, text.strip()[:100]))
    worst = "fail" if any(h[0] == "fail" for h in hits) else "warn" if hits else "pass"
    add("security", "quét dòng thêm vào", worst, "; ".join(f"{h[1]}:{h[2]} {h[3]} (`{h[4]}`)" for h in hits[:8]) or f"không thấy mẫu rủi ro trong {len(added_lines(diff))} dòng thêm")
    out = [f for f in files if not f.startswith(codetools.WRITE_ALLOW) or any(f.endswith(d) for d in codetools.WRITE_DENY)]
    add("security", "phạm vi file", "fail" if out else "pass", ("ngoài phạm vi: " + ", ".join(out)) if out else f"{len(files)} file đều trong phạm vi cho phép")
    deps = [f for f in files if re.search(r"requirements.*\.txt$|package(-lock)?\.json$|pyproject\.toml$|Dockerfile|docker-compose", f)]
    add("security", "phụ thuộc / hạ tầng", "fail" if deps else "pass", ("thay đổi phụ thuộc/hạ tầng: " + ", ".join(deps)) if deps else "không đổi phụ thuộc hay Docker")
    # --- code
    bad = []
    for f in files:
        if f.endswith(".py") and (wt / f).is_file():
            try: py_compile.compile(str(wt / f), doraise=True, cfile=str(wt_root / "tmp.pyc"))
            except py_compile.PyCompileError as e: bad.append(f"{f}: {str(e)[:120]}")
    add("code", "biên dịch file .py thay đổi", "fail" if bad else "pass", "; ".join(bad) or "tất cả biên dịch được")
    nlines = sum(1 for l in diff.splitlines() if l[:1] in "+-" and l[:3] not in ("+++", "---"))
    add("code", "kích thước thay đổi", "warn" if nlines > 120 else "pass", f"{len(files)} file, {nlines} dòng thêm/xóa" + (" (lớn so với một bản sửa lỗi)" if nlines > 120 else ""))
    # --- tests
    new_tests = [f for f, s in ns.items() if s == "A" and "/tests/" in f and f.endswith(".py")]
    if not new_tests: add("tests", "test hồi quy mới", "fail", "không có file test mới")
    else:
        co = None
        try:
            co = gitops.detached_checkout(repo, wt_root, base, "base-check")
            for f in new_tests: (co / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy(wt / f, co / f)
            r = codetools.run_pytest(co, app_subdir, targets=[Path(f).relative_to(app_subdir).as_posix() for f in new_tests])
            add("tests", "test mới FAIL trên mã gốc (bắt đúng lỗi)", "pass" if not r["passed"] else "fail",
                "test mới fail trên mã gốc ⇒ thực sự tái hiện lỗi" if not r["passed"] else "test mới PASS cả khi chưa sửa ⇒ không chứng minh được gì")
        except Exception as e:  # noqa
            add("tests", "test mới FAIL trên mã gốc (bắt đúng lỗi)", "warn", f"không kiểm tra được: {type(e).__name__}: {str(e)[:120]}")
        finally:
            if co: gitops.remove_worktree(repo, co)
    removed = [f for f, s in ns.items() if s == "D" and "/tests/" in f]
    add("tests", "không xóa test cũ", "fail" if removed else "pass", ("xóa test: " + ", ".join(removed)) if removed else "không xóa test nào")
    # --- deploy
    app_changed = [f for f in files if "/backend/app/" in f]; front = [f for f in files if "/frontend/" in f]
    add("deploy", "cần khởi động lại backend", "warn" if app_changed else "pass", ("có: " + ", ".join(app_changed)) if app_changed else "không đổi mã backend")
    add("deploy", "cần build lại frontend", "warn" if front else "pass", "có thay đổi frontend" if front else "không đổi frontend")
    sch = [f for f in files if re.search(r"models\.py|db\.py|config\.py|\.env", f)]
    add("deploy", "đổi schema / cấu hình", "warn" if sch else "pass", ("đổi: " + ", ".join(sch)) if sch else "không đổi schema, DB hay cấu hình")
    reimp = [f for f in files if re.search(r"normalize\.py|service\.py|collector\.py", f)]
    add("deploy", "cần nạp lại dữ liệu", "warn" if reimp else "pass", "logic chuẩn hóa/nạp thay đổi: dữ liệu đã nạp trước đó cần nạp lại" if reimp else "không ảnh hưởng dữ liệu đã nạp")
    overall = "fail" if any(c["status"] == "fail" for c in checks) else "warn" if any(c["status"] == "warn" for c in checks) else "pass"
    return {"checks": checks, "overall": overall, "files": files, "stats": {"added_lines": len(added_lines(diff)), "diff_lines": nlines}}
