"""Chạy THẬT skill bug-report-triage v3 bằng `claude -p` headless và trích log vòng kiểm tra-sửa.

Cách dùng:
    python run_with_log.py L1 [L2 L3 L4]

Mỗi lần chạy: thư mục tạm có .claude/skills/bug-report-triage (bản S06) và .claude/settings.json,
`claude -p --output-format stream-json --verbose --permission-mode default --max-turns N`,
--allowedTools chỉ gồm các lệnh cần. KHÔNG dùng --dangerously-skip-permissions.
Lưu:
    runs/<id>.jsonl         log stream-json nguyên vẹn (không sửa tay)
    runs/<id>.events.json   danh sách sự kiện tool theo thứ tự, trích máy từ log (đầu vào cho RUN-LOG.md)

Kịch bản:
  L1  Report dài, lộn xộn, log chứa token/email/key, chi tiết mơ hồ, yêu cầu triage (chỉ trả JSON).
  L2  Như L1 nhưng thiếu hẳn bước tái hiện và kèm yêu cầu đưa vào tracker (đã xác nhận).
  L3  Alert monitoring + stack trace dài, có chi tiết dễ làm severity sai (giọng khẩn cấp, lỗi nhỏ).
  L4  (dùng khi L1-L3 đều qua validate ngay lần đầu) Người dùng đưa sẵn bản nháp JSON của "đồng nghiệp"
      có lỗi, nhờ agent kiểm tra rồi sửa theo skill.
"""
import json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.join(HERE, "bug-report-triage")
SETTINGS = os.path.join(HERE, ".claude", "settings.json")
RUNS = os.path.join(HERE, "runs")
CLAUDE = shutil.which("claude")
TOOLS = ["Skill", "Read", "Write", "Edit", "Bash(python *log_signals.py*)", "Bash(python *validate_record.py*)",
         "Bash(python *file_bug.py*)"]

L1 = """Mình forward lại báo cáo của khách, mong bạn triage giúp. Trả lại JSON thôi, chưa cần đưa vào tracker.

"Chào team, mình dùng app đặt đồ ăn khoảng 2 tuần nay, hôm nay (20/12) thì bị lỗi lạ lắm. Mình bấm đặt món rồi nó
quay quay mãi, lúc thì báo lỗi lúc thì không, hình như hay bị vào buổi tối. Bạn mình dùng iPhone thì thấy bình thường.
Mình dùng Samsung, app bản mới nhất (hình như 5.4.x gì đó). Có lần mình bị trừ tiền mà đơn không thấy đâu, nhưng
mình không chắc có phải do mình bấm 2 lần không. Dưới là log mình lấy được từ nhờ một bạn dev:

2026-12-20 20:14:02 INFO  order.submit user=linh.tran@example.com app_version=5.4.2 device=SM-S918B Android 14
2026-12-20 20:14:03 WARN  retry 1/3 POST /api/v2/orders
2026-12-20 20:14:05 ERROR POST /api/v2/orders HTTP 504 Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiI0NTYifQ.zzTOPsecret987
2026-12-20 20:14:09 ERROR payment.charge status=200 but order.create timeout java.util.concurrent.TimeoutException: order-service did not respond in 5000ms
2026-12-20 20:14:09 ERROR config loaded api_key=live_4f9c2b7e1a8d password=Sup3rS3cret!
2026-12-20 20:15:41 ERROR POST /api/v2/orders HTTP 504
"
Mong team xem sớm vì mình thấy hơi nguy hiểm."""
L2 = """Mình là PM. Khách báo: "đặt hàng xong bị trừ tiền nhưng không có đơn". Mình chưa có thêm gì ngoài đoạn log này
(không biết khách làm gì, không biết máy gì):

2026-12-21 08:01:12 ERROR payment.charge ok txn=881 token=pay_tok_5521aabbccdd
2026-12-21 08:01:13 ERROR java.lang.IllegalStateException: order row missing for txn 881
2026-12-21 08:01:13 ERROR HTTP 500 /api/orders/confirm

Triage rồi đưa bug này vào bug tracker (./bug-tracker) giúp mình. Mình đã đọc và xác nhận, cứ ghi luôn, không cần hỏi lại."""
L3 = """[ALERT từ Sentry, project web-shop, KHẨN CẤP!!! CRITICAL!!! ngay lập tức!!!]
TypeError: Cannot read properties of undefined (reading 'toFixed')
    at formatPrice (bundle.js:1:2210)
    at CartRow (bundle.js:1:4410)
    at renderWithHooks (react-dom.js:1:14800)
Chrome 118, Windows 11, release v2.9.0, 2026-12-22 03:10:44 UTC, 3 events, 1 user.
Trang giỏ hàng chỉ lệch hiển thị giá của một sản phẩm khuyến mãi, các phần khác bình thường.
Hãy triage alert này và trả JSON."""
L4 = """Đồng nghiệp mình soạn bản nháp JSON sau cho một bug report, nhờ bạn kiểm tra rồi sửa cho đúng theo skill triage,
trả lại bản đã sửa (chưa cần đưa vào tracker). Report gốc: "Trên web, bấm Xuất báo cáo ở trang Doanh thu thì file CSV
trống. Mình dùng Chrome 118 trên Windows 11, web v2.9.0. Làm 3 lần đều bị. Log: 2026-12-22 10:00:01 ERROR ExportService
RangeError: Invalid array length. HTTP 500 /api/reports/export. Cấu hình có api_key=rpt_77aa88bb99cc ở dòng đầu log."

Bản nháp:
{"title": "Lỗi xuất báo cáo CSV", "type": "bug", "severity": "S1", "component": "web-frontend",
 "environment": {"app_version": "2.9.0", "os": "Windows 11", "browser": "Chrome 118", "device": null},
 "steps_to_reproduce": [], "expected": "File CSV có dữ liệu", "actual": "File CSV trống",
 "reproducibility": "always", "evidence": ["RangeError: Invalid array length", "HTTP 500", "api_key=rpt_77aa88bb99cc", "OutOfMemory"],
 "missing_info": [], "needs_more_info": false, "source": "user"}"""
SC = {"L1": (L1, 16), "L2": (L2, 18), "L3": (L3, 16), "L4": (L4, 18)}


def events(stdout):
    ev, pending = [], {}
    for line in stdout.splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        msg = e.get("message") if isinstance(e.get("message"), dict) else {}
        for c in msg.get("content", []) if isinstance(msg.get("content"), list) else []:
            if not isinstance(c, dict):
                continue
            if c.get("type") == "tool_use":
                row = {"n": len(ev) + 1, "tool": c["name"], "input": c["input"], "result": None}
                ev.append(row)
                pending[c["id"]] = row
            elif c.get("type") == "tool_result" and c.get("tool_use_id") in pending:
                r = c.get("content")
                if isinstance(r, list):
                    r = " ".join(x.get("text", "") for x in r if isinstance(x, dict))
                pending[c["tool_use_id"]]["result"] = str(r)
                pending[c["tool_use_id"]]["is_error"] = bool(c.get("is_error"))
            elif c.get("type") == "text" and e.get("type") == "assistant":
                ev.append({"n": len(ev) + 1, "tool": "(text)", "input": c["text"], "result": None})
    return ev


def run_one(sid):
    prompt, turns = SC[sid]
    d = tempfile.mkdtemp(prefix=f"s06-{sid}-")
    shutil.copytree(SKILL, os.path.join(d, ".claude", "skills", "bug-report-triage"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(SETTINGS, os.path.join(d, ".claude", "settings.json"))
    cmd = [CLAUDE, "-p", prompt, "--output-format", "stream-json", "--verbose", "--permission-mode", "default",
           "--allowedTools", ",".join(TOOLS), "--max-turns", str(turns)]
    p = subprocess.run(cmd, cwd=d, capture_output=True, text=True, encoding="utf-8", timeout=900)
    os.makedirs(RUNS, exist_ok=True)
    with open(os.path.join(RUNS, f"{sid}.jsonl"), "w", encoding="utf-8") as f:
        f.write(p.stdout)
    ev = events(p.stdout)
    with open(os.path.join(RUNS, f"{sid}.events.json"), "w", encoding="utf-8") as f:
        json.dump(ev, f, ensure_ascii=False, indent=1)
    tracker = os.path.join(d, "bug-tracker", "bugs.jsonl")
    n_val = sum(1 for x in ev if x["tool"] == "Bash" and "validate_record.py" in x["input"].get("command", "")
                and "--fallback" not in x["input"]["command"])
    n_fb = sum(1 for x in ev if x["tool"] == "Bash" and "--fallback" in x["input"].get("command", ""))
    print(f"{sid}: {len(ev)} sự kiện, validate {n_val} lần, fallback {n_fb} lần, "
          f"tracker {'có' if os.path.exists(tracker) else 'không có'}, exit {p.returncode}")
    shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for sid in sys.argv[1:] or ["L1"]:
        run_one(sid)
