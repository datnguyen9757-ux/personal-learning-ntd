"""Đưa một bản ghi bug đã kiểm vào bug tracker cục bộ (file JSONL). Đây là thao tác GHI duy nhất của skill.

Cách dùng:
    python scripts/file_bug.py <record.json> [--tracker-dir DIR] [--commit]

- Mặc định là DRY-RUN: chỉ in sẽ ghi gì, không tạo file. Chỉ ghi khi có --commit.
- Luôn validate trước, không hợp lệ thì từ chối (thoát 1).
- Che secret/email lần nữa trước khi ghi.
- Chỉ APPEND bản ghi mới (id BUG-0001... tăng dần). Không sửa, không xoá bản ghi cũ.
- Chống trùng bằng fingerprint (title + component + exception đầu tiên), trùng thì từ chối (thoát 3).
- Khoá file bằng .bugs.lock (O_EXCL); khoá đang tồn tại thì từ chối (thoát 4).
- Ghi nguyên tử: file tạm rồi os.replace.
Thư mục tracker mặc định: ./bug-tracker (file bugs.jsonl). Chỉ dùng thư viện chuẩn, không gọi mạng.
Cố ý KHÔNG có lệnh sửa, đóng hay xoá bug: việc đó do người làm trên tracker.
"""
import argparse, datetime, hashlib, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from log_signals import redact  # noqa: E402
from validate_record import FALLBACK_MARK, load, validate  # noqa: E402

EXC = re.compile(r"\b((?:[A-Za-z_][\w$]*\.)*[A-Z]\w*(?:Exception|Error))\b")


def redact_deep(obj):
    if isinstance(obj, str):
        return redact(obj)
    if isinstance(obj, list):
        return [redact_deep(x) for x in obj]
    if isinstance(obj, dict):
        return {redact(str(k)): redact_deep(v) for k, v in obj.items()}
    return obj


def fingerprint(rec):
    first_exc = ""
    for s in rec.get("evidence", []):
        m = EXC.search(s)
        if m:
            first_exc = m.group(1)
            break
    norm = "|".join([" ".join(rec["title"].lower().split()), rec["component"], first_exc])
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:16]


def read_entries(path):
    if not os.path.exists(path):
        return b"", []
    with open(path, "rb") as f:
        raw = f.read()
    entries = [json.loads(l) for l in raw.decode("utf-8").splitlines() if l.strip()]
    return raw, entries


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Đưa bug vào tracker cục bộ (mặc định dry-run).")
    ap.add_argument("record")
    ap.add_argument("--tracker-dir", default=None)
    ap.add_argument("--commit", action="store_true", help="ghi thật; không có cờ này chỉ in dry-run")
    a = ap.parse_args()

    if a.tracker_dir is None:
        a.tracker_dir = os.path.join(".", "bug-tracker")
        cwd = os.getcwd().replace("\\", "/")
        if "/.claude/skills/" in cwd + "/":
            print("TỪ CHỐI: đang chạy bên trong thư mục skill, tracker mặc định sẽ nằm sai chỗ. "
                  "Chạy từ thư mục làm việc, hoặc truyền --tracker-dir.")
            sys.exit(2)

    rec, err = load(a.record)
    errs = [err] if err else validate(rec)
    if errs:
        for e in errs:
            print("TỪ CHỐI (không hợp lệ):", e)
        sys.exit(1)
    if any(isinstance(m, str) and m.startswith(FALLBACK_MARK) for m in rec["missing_info"]):
        print("TỪ CHỐI: đây là bản ghi --fallback (chưa qua kiểm), không được đưa vào tracker. "
              "Báo người dùng các lỗi trong missing_info.")
        sys.exit(1)
    rec = redact_deep(rec)
    fp = fingerprint(rec)
    path = os.path.join(a.tracker_dir, "bugs.jsonl")
    raw, entries = read_entries(path)
    for e in entries:
        if e.get("fingerprint") == fp:
            print(f"TỪ CHỐI (trùng với {e.get('id')}): {e['record']['title']}")
            sys.exit(3)
    nums = [int(e["id"].split("-")[1]) for e in entries if re.fullmatch(r"BUG-\d+", str(e.get("id")))]
    entry = {"id": f"BUG-{(max(nums) if nums else 0) + 1:04d}",
             "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
             "fingerprint": fp, "status": "open", "record": rec}
    line = json.dumps(entry, ensure_ascii=False)

    if not a.commit:
        print(f"DRY-RUN: sẽ thêm vào {path}")
        print(line)
        print("Chưa ghi gì. Chạy lại với --commit sau khi người dùng xác nhận.")
        return

    os.makedirs(a.tracker_dir, exist_ok=True)
    lock = os.path.join(a.tracker_dir, ".bugs.lock")
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        print(f"TỪ CHỐI: đang có khoá {lock} (tiến trình khác đang ghi, hoặc khoá cũ còn sót). Không tự xoá khoá.")
        sys.exit(4)
    try:
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        # đọc lại trong khoá để chắc không ai ghi chen giữa
        raw, entries = read_entries(path)
        if any(e.get("fingerprint") == fp for e in entries):
            print("TỪ CHỐI (trùng, vừa có người ghi trước).")
            sys.exit(3)
        tmp = path + ".tmp"
        with open(tmp, "wb") as f:
            f.write(raw)
            if raw and not raw.endswith(b"\n"):
                f.write(b"\n")
            f.write((line + "\n").encode("utf-8"))
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        try:
            os.remove(lock)
        except OSError:
            pass
    print(f"ĐÃ GHI {entry['id']} vào {path}")


if __name__ == "__main__":
    main()
