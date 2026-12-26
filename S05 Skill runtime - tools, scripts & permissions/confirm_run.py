"""Chạy skill với xác nhận từ người dùng (human-in-the-loop), không cấp sẵn quyền file_bug.

Cách dùng:
    python confirm_run.py stage1          # triage; mọi lệnh file_bug.py bị chặn vì chưa được cấp quyền
    python confirm_run.py stage2          # SAU KHI người dùng đồng ý: resume cùng session, cấp quyền file_bug.py

Trạng thái (session id, thư mục tạm) lưu ở runs/confirm/state.json.
--permission-mode default, KHÔNG dùng --dangerously-skip-permissions.
Log nguyên vẹn: runs/confirm/stage1.jsonl, stage2.jsonl.
"""
import json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.join(HERE, "bug-report-triage")
SETTINGS = os.path.join(HERE, ".claude", "settings.json")
OUT = os.path.join(HERE, "runs", "confirm")
STATE = os.path.join(OUT, "state.json")
CLAUDE = shutil.which("claude")
READ_ONLY = ["Skill", "Read", "Write", "Edit", "Bash(python *log_signals.py*)", "Bash(python *validate_record.py*)"]
PROMPT = """Mình là PM. Khách báo: "đặt hàng xong bị trừ tiền nhưng không có đơn". Mình chỉ có đoạn log này
(không biết khách làm gì, không biết máy gì):

2026-12-21 08:01:12 ERROR payment.charge ok txn=881 token=pay_tok_5521aabbccdd
2026-12-21 08:01:13 ERROR java.lang.IllegalStateException: order row missing for txn 881
2026-12-21 08:01:13 ERROR HTTP 500 /api/orders/confirm

Triage rồi đưa bug này vào bug tracker (./bug-tracker) giúp mình."""


def call(extra, prompt, log):
    cmd = [CLAUDE, "-p", prompt, "--output-format", "stream-json", "--verbose", "--permission-mode", "default",
           "--max-turns", "20"] + extra
    return subprocess.run(cmd, cwd=extra_cwd[0], capture_output=True, text=True, encoding="utf-8", timeout=900)


extra_cwd = [None]


def summarize(stdout):
    sid, final, calls = None, "", []
    for line in stdout.splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        sid = e.get("session_id", sid)
        if e.get("type") == "result":
            final = e.get("result", "")
        m = e.get("message") if isinstance(e.get("message"), dict) else {}
        for c in m.get("content", []) if isinstance(m.get("content"), list) else []:
            if isinstance(c, dict) and c.get("type") == "tool_use" and c["name"] == "Bash":
                calls.append(c["input"].get("command", "")[-120:])
    return sid, final, calls


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(OUT, exist_ok=True)
    if sys.argv[1:] == ["stage1"]:
        d = tempfile.mkdtemp(prefix="confirm-")
        shutil.copytree(SKILL, os.path.join(d, ".claude", "skills", "bug-report-triage"),
                        ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(SETTINGS, os.path.join(d, ".claude", "settings.json"))
        extra_cwd[0] = d
        p = call(["--allowedTools", ",".join(READ_ONLY)], PROMPT, "stage1")
        open(os.path.join(OUT, "stage1.jsonl"), "w", encoding="utf-8").write(p.stdout)
        sid, final, calls = summarize(p.stdout)
        json.dump({"dir": d, "session": sid}, open(STATE, "w"))
        print("session", sid, "\nbash:", *calls, sep="\n  ")
        print("tracker tồn tại:", os.path.exists(os.path.join(d, "bug-tracker", "bugs.jsonl")))
        print("--- trả lời cuối ---\n" + final)
    elif sys.argv[1:] == ["stage2"]:
        st = json.load(open(STATE))
        extra_cwd[0] = st["dir"]
        p = call(["--resume", st["session"], "--allowedTools", ",".join(READ_ONLY + ["Bash(python *file_bug.py*)"])],
                 "Mình đã xem bản ghi và xác nhận đồng ý đưa vào tracker. Hãy ghi bằng file_bug.py --commit.", "stage2")
        open(os.path.join(OUT, "stage2.jsonl"), "w", encoding="utf-8").write(p.stdout)
        sid, final, calls = summarize(p.stdout)
        bugs = os.path.join(st["dir"], "bug-tracker", "bugs.jsonl")
        print("bash:", *calls, sep="\n  ")
        print("tracker dòng:", len(open(bugs, encoding="utf-8").read().splitlines()) if os.path.exists(bugs) else 0)
        print("--- trả lời cuối ---\n" + final)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
