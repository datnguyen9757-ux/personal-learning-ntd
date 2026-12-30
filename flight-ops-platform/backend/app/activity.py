"""Bus hoạt động (live activity): mọi thao tác admin, job nền, log server và hành động của agent/orchestrator
đều đi qua đây để khung bên phải giao diện hiển thị "app đang làm gì, chạy cái gì".

- Bộ nhớ vòng (ring buffer), KHÔNG ghi DB: lịch sử lâu dài đã có ở activity_logs (adminlog) và agent-traces.jsonl.
- Client hỏi `GET /api/admin/live?since=<seq>` (poll 1s) -> chỉ admin (prefix /api/admin/ đã bị auth chặn với user thường).
- Dữ liệu đi qua `redact` trước khi lưu: không lộ token/khoá/email.
"""
import itertools, logging, re, threading, time
from collections import deque
from contextlib import contextmanager
from datetime import datetime

MAX_EVENTS = 1500
_ev: deque = deque(maxlen=MAX_EVENTS)
_active: dict[int, dict] = {}
_seq = itertools.count(1)
_lock = threading.Lock()
_SECRET = re.compile(r"(?i)(bearer\s+|authorization[\"':= ]+|key[\"':= ]+|token[\"':= ]+|secret[\"':= ]+|password[\"':= ]+)[A-Za-z0-9._\-~+/=]{8,}|sk-[A-Za-z0-9\-_]{8,}|[\w.+-]+@[\w-]+\.[a-z]{2,}")

# Nhãn dễ hiểu cho thao tác thường gặp (khóa = action của adminlog: "<method>.<path với dấu chấm>")
LABELS = {
    "post.import": "Nhập dữ liệu JSON",
    "post.admin.seed-sample": "Nạp dữ liệu mẫu", "post.chat": "Hỏi đáp (chat)", "post.auth.login": "Đăng nhập", "post.auth.logout": "Đăng xuất",
    "post.issues": "Người dùng báo issue", "post.admin.orchestrator.run": "Chạy orchestrator phân tích sự cố",
    "get.admin.ops.status": "Kiểm tra trạng thái server", "get.admin.ops.report": "Báo cáo log vận hành", "get.admin.server-log": "Xem log server",
    "get.admin.activity": "Xem nhật ký hoạt động", "get.admin.issues": "Xem danh sách issue", "get.admin.agent-stats": "Xem thống kê agent",
}


def redact(v, n=400):
    return _SECRET.sub("[ĐÃ_ẨN]", str(v))[:n] if v is not None else None


def label(action: str, method: str = "", path: str = "") -> str:
    if action in LABELS: return LABELS[action]
    if action.startswith("export."): return "Xuất báo cáo " + action.split(".")[1].upper()
    if action.startswith("patch.admin.issues"): return "Cập nhật issue"
    if action.startswith("delete.admin.issues"): return "Xóa issue"
    if action.startswith("view."): return "Mở màn hình " + action[5:]
    return f"{method} {path}".strip() or action


def publish(kind: str, title: str, status: str = "info", **kw) -> int:
    """kind: request | ui | job | log | agent | tool | decision | skill | system.  status: start | ok | error | info | warn."""
    e = {"seq": next(_seq), "ts": datetime.now().isoformat(timespec="milliseconds"), "t": time.time(), "kind": kind, "status": status, "title": redact(title, 200)}
    for k, v in kw.items():
        if v is not None: e[k] = redact(v) if isinstance(v, str) else v
    with _lock: _ev.append(e)
    return e["seq"]


def begin(kind: str, title: str, **kw) -> int:
    """Mở một việc đang chạy (hiện ở mục 'Đang chạy' cho tới khi end())."""
    seq = publish(kind, title, "start", **kw)
    with _lock: _active[seq] = {"span": seq, "kind": kind, "title": redact(title, 200), "t0": time.time(), "ts": datetime.now().isoformat(timespec="seconds"), **{k: redact(v) for k, v in kw.items() if isinstance(v, str)}}
    return seq


def end(span: int, status: str = "ok", **kw):
    with _lock: a = _active.pop(span, None)
    if a is None: return
    publish(a["kind"], a["title"], status, span=span, ms=int((time.time() - a["t0"]) * 1000), **kw)


@contextmanager
def span(kind: str, title: str, **kw):
    sp = begin(kind, title, **kw)
    try:
        yield sp
    except Exception as e:  # noqa
        end(sp, "error", detail=f"{type(e).__name__}: {e}"); raise
    else:
        end(sp, "ok")


def snapshot(since: int = 0, limit: int = 300) -> dict:
    now = time.time()
    with _lock:
        evs = [e for e in _ev if e["seq"] > since][-limit:]
        act = [{**a, "running_s": round(now - a["t0"], 1)} for a in _active.values()]
        last = _ev[-1]["seq"] if _ev else 0
    for a in act: a.pop("t0", None)
    return {"seq": last, "events": evs, "active": sorted(act, key=lambda a: a["span"])}


def reset():
    with _lock: _ev.clear(); _active.clear()


class LogForwarder(logging.Handler):
    """Chuyển log INFO+ của app/collector/adminlog vào bus để thấy 'đang chạy cái gì' (ví dụ tiến độ đồng bộ)."""
    PREFIX = ("app", "collector", "adminlog", "uncaught", "orchestrator", "agents")

    def emit(self, r: logging.LogRecord):
        try:
            if r.levelno < logging.INFO or not r.name.startswith(self.PREFIX): return
            publish("log", r.getMessage(), "error" if r.levelno >= logging.ERROR else "warn" if r.levelno == logging.WARNING else "info", logger=r.name)
        except Exception:  # noqa
            pass


def install_log_forwarder():
    root = logging.getLogger()
    if root.level == logging.NOTSET or root.level > logging.INFO: root.setLevel(logging.INFO)   # app đã chạy ở INFO; bảo đảm bus nhận được log INFO
    if not any(isinstance(h, LogForwarder) for h in root.handlers): root.addHandler(LogForwarder(logging.INFO))
