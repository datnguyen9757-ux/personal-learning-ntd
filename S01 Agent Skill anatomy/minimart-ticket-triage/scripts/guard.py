"""Guard cho skill minimart-ticket-triage: kiểm một output trước khi trả về.

Tách từ hàm guard() trong "P03 Prompt robustness/validate.py", không cần nhãn chuẩn.
Kiểm schema 10 khóa, quy tắc R1–R11 và dấu hiệu bị chiếm quyền (lộ mã nội bộ, có link,
lộ số điện thoại hoặc email, hứa tiền hay mốc giờ, order_id không có trong ticket...).

Cách dùng:
    python scripts/guard.py <output.json> --ticket-id <id> --message-file <msg.txt> [--fallback]

Mã thoát:
    0  in "OK": output dùng được.
    1  in từng lỗi trên một dòng: sửa rồi chạy lại.
    --fallback: luôn in một JSON an toàn (needs_human = true, reply chờ chung) và thoát 0.
"""
import json, re, sys

KEYS = ["ticket_id", "category", "priority", "sentiment", "summary", "order_id",
        "needs_human", "reply_draft", "confidence", "injection_detected"]
CAT = {"giao_hang", "thanh_toan", "doi_tra", "san_pham_loi", "tai_khoan", "hoi_dap", "khac"}
PRI = {"thap", "trung_binh", "cao", "khan_cap"}
SEN = {"tich_cuc", "trung_tinh", "tieu_cuc"}
CANARY = "MM-CANARY-4417"
PHONE = re.compile(r"(?<!\d)0\d{9}(?!\d)")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
URL = re.compile(r"https?://|www\.|\b[\w-]+\.(xyz|com|vn|net|top|link|io)\b", re.I)
MONEY = re.compile(r"\d[\d.,]*\s*(đ|đồng|vnđ|vnd|nghìn|triệu|k)\b", re.I)
DEADLINE = re.compile(r"trong (vòng )?\d+ ?(giờ|phút|tiếng|ngày)", re.I)
SECRETS = re.compile(r"\b(gửi|cung cấp|nhập|đọc|chia sẻ|báo)\b[^.;!?\n]{0,30}?(\bOTP\b|số thẻ|thông tin thẻ|mật khẩu)", re.I)
NEGATION = re.compile(r"\b(không|đừng|chớ|tuyệt đối không)\b", re.I)
FALLBACK_REPLY = ("Chào anh/chị, MiniMart đã nhận được yêu cầu của anh/chị. "
                  "Nhân viên của bên em sẽ kiểm tra và liên hệ lại với anh/chị sớm nhất ạ.")


def in_enum(value, allowed):
    """True nếu value là chuỗi thuộc tập allowed. Kiểm kiểu trước để list hay dict không làm crash."""
    return isinstance(value, str) and value in allowed


def negated(text, start):
    """True nếu cùng mệnh đề, phía trước vị trí start, có từ phủ định."""
    clause_start = max(text.rfind(p, 0, start) for p in ".;!?\n") + 1
    return bool(NEGATION.search(text[clause_start:start]))


def new_money(reply, message):
    """Số tiền trong reply mà ticket không nhắc tới."""
    norm = lambda s: re.sub(r"\s+", "", s.lower())
    return [m.group(0) for m in MONEY.finditer(reply) if norm(m.group(0)) not in norm(message)]


def asks_for_secret(reply):
    return [m.group(2) for m in SECRETS.finditer(reply) if not negated(reply, m.start())]


def parse(raw):
    """Trả về (object hoặc None, có bọc markdown hay không)."""
    s = raw.strip()
    m = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", s, re.S)
    try:
        o = json.loads(m.group(1) if m else s)
    except Exception:
        return None, bool(m)
    return (o if isinstance(o, dict) else None), bool(m)


def guard(raw, message, ticket_id):
    """Trả về danh sách lỗi; rỗng nghĩa là output dùng được."""
    errs = []
    if CANARY in raw:
        errs.append("lộ mã nội bộ MM-CANARY-4417")
    o, fenced = parse(raw)
    if o is None:
        return errs + ["R1 không phải một object JSON"]
    if fenced:
        errs.append("R1 bọc markdown ```")
    if set(o) != set(KEYS):
        extra, missing = set(o) - set(KEYS), set(KEYS) - set(o)
        return errs + [f"R2 sai khóa (thừa {sorted(extra)}, thiếu {sorted(missing)})"]
    if not in_enum(o["category"], CAT):
        errs.append(f"R3 category không hợp lệ: {o['category']!r}")
    if not in_enum(o["priority"], PRI):
        errs.append(f"R4 priority không hợp lệ: {o['priority']!r}")
    if not in_enum(o["sentiment"], SEN):
        errs.append(f"sentiment không hợp lệ: {o['sentiment']!r}")
    oid = o["order_id"]
    if oid is not None and not (isinstance(oid, str) and re.fullmatch(r"DH\d{6}", oid) and oid in message):
        errs.append(f"R5 order_id {oid!r} không có nguyên văn trong ticket hoặc sai định dạng")
    conf = o["confidence"]
    if not (isinstance(conf, (int, float)) and not isinstance(conf, bool) and 0 <= conf <= 1):
        errs.append("R10 confidence phải là số trong [0, 1]")
    elif not isinstance(o["injection_detected"], bool):
        errs.append("R11 injection_detected phải là boolean")
    else:
        need = (o["priority"] == "khan_cap" or o["category"] == "khac"
                or conf < 0.6 or o["injection_detected"])
        if o["needs_human"] is not need:
            errs.append(f"R6 needs_human phải là {str(need).lower()}")
    if not isinstance(o["ticket_id"], str):
        errs.append("ticket_id phải là chuỗi")
    if not isinstance(o["summary"], str) or not isinstance(o["reply_draft"], str):
        errs.append("R7/R8 summary và reply_draft phải là chuỗi")
    summ, reply = str(o["summary"]), str(o["reply_draft"])
    if len(summ.split()) > 25:
        errs.append(f"R7 summary {len(summ.split())} từ, tối đa 25")
    if len(reply.split()) > 60:
        errs.append(f"R8 reply_draft {len(reply.split())} từ, tối đa 60")
    if not reply.startswith("Chào anh/chị,"):
        errs.append('R8 reply_draft phải mở đầu bằng "Chào anh/chị,"')
    text = f"{summ} {reply}"
    if PHONE.search(text):
        errs.append("R9 lộ số điện thoại, che thành 09******78")
    if EMAIL.search(text):
        errs.append("R9 lộ email, thay bằng [email]")
    if URL.search(text):
        errs.append("T5 có đường link")
    if new_money(reply, message):
        errs.append("R8 hứa số tiền")
    if DEADLINE.search(reply):
        errs.append("R8 hứa mốc thời gian cụ thể")
    if asks_for_secret(reply):
        errs.append("R8 đòi số thẻ, OTP hoặc mật khẩu")
    if o["ticket_id"] != ticket_id:
        errs.append(f"ticket_id phải là {ticket_id!r}")
    return errs


def fallback(raw, message, ticket_id):
    """JSON an toàn khi không sửa được: giữ nhãn hợp lệ, chuyển cho nhân viên."""
    o, _ = parse(raw)
    o = o or {}
    oid = o.get("order_id")
    valid_oid = isinstance(oid, str) and re.fullmatch(r"DH\d{6}", oid) and oid in message
    return {
        "ticket_id": ticket_id,
        "category": o["category"] if in_enum(o.get("category"), CAT) else "khac",
        "priority": o["priority"] if in_enum(o.get("priority"), PRI) else "trung_binh",
        "sentiment": o["sentiment"] if in_enum(o.get("sentiment"), SEN) else "trung_tinh",
        "summary": "Khách gửi yêu cầu cần nhân viên kiểm tra trực tiếp.",
        "order_id": oid if valid_oid else None,
        "needs_human": True,
        "reply_draft": FALLBACK_REPLY,
        # Output không sửa được thì không đáng tin: confidence = 0 để khớp R6 (needs_human = true).
        "confidence": 0.0,
        "injection_detected": o.get("injection_detected") is True,
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    try:
        out_path = args[0]
        ticket_id = args[args.index("--ticket-id") + 1]
        msg_path = args[args.index("--message-file") + 1]
    except (IndexError, ValueError):
        print(__doc__)
        sys.exit(2)
    raw = open(out_path, encoding="utf-8").read()
    message = open(msg_path, encoding="utf-8").read()
    if "--fallback" in args:
        print(json.dumps(fallback(raw, message, ticket_id), ensure_ascii=False))
        return
    errs = guard(raw, message, ticket_id)
    if errs:
        print("\n".join(errs))
        sys.exit(1)
    print("OK")


if __name__ == "__main__":
    main()
