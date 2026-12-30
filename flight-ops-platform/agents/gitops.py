"""Thao tác git cho luồng tự sửa lỗi. NGUYÊN TẮC: nhánh chính (BASE, mặc định = nhánh đang checkout, vd mock-project) chỉ bị thay đổi
bởi `merge_into_base`, và hàm đó BẮT BUỘC có `Approval` do admin tạo (endpoint phê duyệt). Agent chỉ làm việc trong worktree riêng, trên nhánh `agent/...`.

Mọi lệnh git chạy bằng danh sách đối số (không qua shell). Không có thao tác push/force/reset/delete nhánh BASE."""
import os, re, shutil, subprocess
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


class GitError(RuntimeError):
    pass


class NotApproved(GitError):
    pass


@dataclass(frozen=True)
class Approval:
    """Chữ ký phê duyệt của admin. Chỉ endpoint phê duyệt tạo ra; agent/orchestrator không có đường nào tạo."""
    ticket: str
    by: str
    at: str
    branch: str


def git(repo, *args, check=True, input_=None) -> str:
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C"}
    p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", errors="replace", input=input_, env=env, timeout=120)
    if check and p.returncode != 0: raise GitError(f"git {' '.join(args[:3])}: {(p.stderr or p.stdout).strip()[:400]}")
    return p.stdout


def toplevel(start) -> Path:
    return Path(git(start, "rev-parse", "--show-toplevel").strip())


def current_branch(repo) -> str: return git(repo, "rev-parse", "--abbrev-ref", "HEAD").strip()
def head(repo, ref="HEAD") -> str: return git(repo, "rev-parse", ref).strip()
def branch_exists(repo, name) -> bool: return git(repo, "rev-parse", "--verify", "--quiet", f"refs/heads/{name}", check=False).strip() != ""


def slug(s: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFD", s.lower().replace("đ", "d")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:32].strip("-") or "fix"


def create_worktree(repo, wt_root, branch: str, base_ref: str) -> Path:
    """Nhánh mới `branch` từ base_ref trong thư mục worktree riêng. Từ chối tên không nằm dưới agent/ và nhánh đã tồn tại."""
    if not branch.startswith("agent/"): raise GitError("Nhánh của agent phải bắt đầu bằng 'agent/'")
    if branch_exists(repo, branch): raise GitError(f"Nhánh {branch} đã tồn tại")
    path = Path(wt_root) / branch.replace("/", "__"); path.parent.mkdir(parents=True, exist_ok=True)
    git(repo, "worktree", "add", "-b", branch, str(path), base_ref)
    return path


def detached_checkout(repo, wt_root, ref: str, name: str) -> Path:
    """Checkout tạm (detached, chỉ để chạy kiểm tra trên mã gốc). Không tạo nhánh, không thay đổi nhánh nào."""
    path = Path(wt_root) / ("tmp__" + name); path.parent.mkdir(parents=True, exist_ok=True)
    git(repo, "worktree", "add", "--detach", str(path), ref); return path


def name_status(repo, base: str, branch: str) -> list[tuple[str, str]]:
    return [tuple(l.split("\t", 1)) for l in git(repo, "diff", "--name-status", f"{base}...{branch}").splitlines() if l]


def remove_worktree(repo, path):
    git(repo, "worktree", "remove", "--force", str(path), check=False)
    shutil.rmtree(path, ignore_errors=True); git(repo, "worktree", "prune", check=False)


def commit_all(worktree, message: str) -> str | None:
    """Commit mọi thay đổi trong worktree (chỉ trên nhánh agent/*). Trả sha hoặc None nếu không có gì."""
    br = current_branch(worktree)
    if not br.startswith("agent/"): raise GitError(f"Từ chối commit: worktree đang ở '{br}', không phải nhánh agent/*")
    git(worktree, "add", "-A")
    if not git(worktree, "status", "--porcelain").strip(): return None
    git(worktree, "-c", "user.name=autofix-agent", "-c", "user.email=autofix-agent@local", "commit", "-q", "-m", message)
    return head(worktree)


def changed_files(repo, base: str, branch: str) -> list[str]:
    return [l for l in git(repo, "diff", "--name-only", f"{base}...{branch}").splitlines() if l]


def diff(repo, base: str, branch: str, max_chars=40000) -> str:
    return git(repo, "diff", f"{base}...{branch}")[:max_chars]


def dirty_overlap(repo, files: list[str]) -> list[str]:
    """File mà merge sẽ đụng tới nhưng đang có thay đổi chưa commit trong thư mục làm việc chính."""
    dirty = {l[3:].split(" -> ")[-1].strip('"') for l in git(repo, "status", "--porcelain").splitlines()}
    return sorted(set(files) & dirty)


def merge_into_base(repo, base: str, branch: str, approval: Approval) -> str:
    """Hợp nhất `branch` vào BASE (--no-ff). Chỉ chạy khi có Approval khớp ticket/nhánh; BASE phải đang được checkout và không có file chồng chéo chưa commit."""
    if not isinstance(approval, Approval) or approval.branch != branch or not approval.by: raise NotApproved("Thiếu phê duyệt của admin cho nhánh này")
    if current_branch(repo) != base: raise GitError(f"Thư mục chính đang ở '{current_branch(repo)}', không phải '{base}'; checkout {base} rồi thử lại")
    if not branch.startswith("agent/") or not branch_exists(repo, branch): raise GitError("Nhánh nguồn không hợp lệ")
    over = dirty_overlap(repo, changed_files(repo, base, branch))
    if over: raise GitError("Có thay đổi chưa commit chồng lên file sẽ hợp nhất: " + ", ".join(over))
    try:
        git(repo, "-c", "user.name=" + approval.by, "-c", "user.email=admin@local", "merge", "--no-ff", "-m",
            f"Merge {branch} (đã được {approval.by} phê duyệt lúc {approval.at}, ticket {approval.ticket})", branch)
    except GitError:
        git(repo, "merge", "--abort", check=False); raise
    return head(repo)


def now_iso() -> str: return datetime.now().isoformat(timespec="seconds")
