"""Kiểm một bản ghi bug (JSON) trước khi đưa vào tracker. CHỈ ĐỌC (in ra stdout, không ghi file).

Cách dùng:
    python scripts/validate_record.py <record.json> [--signals <signals.json>]
    python scripts/validate_record.py <record.json> [--signals <signals.json>] --fallback

Kiểm: đủ khóa, enum, kiểu dữ liệu, quy tắc needs_more_info, title đúng dạng
'<component>: <triệu chứng> khi <điều kiện>', steps_to_reproduce không rỗng khi needs_more_info=false,
severity S1 phải có lý do S1 (theo taxonomy), và quét mọi trường chuỗi để chắc không còn secret/email.
--signals: file JSON là output của log_signals.py; mỗi mục evidence phải dựa trên một tín hiệu trong đó
(chống bịa bằng chứng).

Không có --fallback: in "OK" và thoát 0, hoặc in từng lỗi và thoát 1.
--fallback: dùng sau khi đã sửa tối đa 2 lần mà vẫn lỗi. In ra một bản ghi AN TOÀN (JSON): giữ các
trường hợp lệ, thay trường lỗi bằng giá trị mặc định, needs_more_info=true, ghi lỗi chưa sửa được vào
missing_info với tiền tố "[FALLBACK]". Bản này file_bug.py sẽ từ chối, không được đưa vào tracker.
Chỉ dùng thư viện chuẩn, không gọi mạng.
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from log_signals import SECRET_PATTERNS, redact  # noqa: E402

FALLBACK_MARK = "[FALLBACK]"
ENUMS = {
    "type": {"crash", "functional", "ui", "performance", "security", "data", "other"},
    "severity": {"S1", "S2", "S3", "S4"},
    "component": {"mobile-app", "web-frontend", "backend-api", "payment", "auth", "database", "infra", "unknown"},
    "reproducibility": {"always", "sometimes", "once", "unknown"},
    "source": {"user", "tester", "monitoring"},
}
KEYS = ["title", "type", "severity", "component", "environment", "steps_to_reproduce", "expected",
        "actual", "reproducibility", "evidence", "missing_info", "needs_more_info", "source"]
ENV_KEYS = ["app_version", "os", "browser", "device"]
DEFAULTS = {"title": None, "type": "other", "severity": "S3", "component": "unknown",
            "environment": {k: None for k in ENV_KEYS}, "steps_to_reproduce": [], "expected": None,
            "actual": "Chưa rõ (bản ghi fallback)", "reproducibility": "unknown", "evidence": [],
            "missing_info": [], "needs_more_info": True, "source": "user"}
# Lý do S1 trong taxonomy: mất/hỏng dữ liệu, lỗ hổng bảo mật, lộ dữ liệu, trừ tiền sai, chết với mọi người dùng
S1_TYPES = {"security", "data"}
S1_REASON = re.compile(
    r"(?i)(mất dữ liệu|hỏng dữ liệu|lộ |rò rỉ|lỗ hổng|vượt quyền|tài khoản người khác|trừ tiền|thanh toán (?:bị )?(?:sai|trừ|2 lần|hai lần)|"
    r"2 lần|hai lần|mọi người dùng|tất cả người dùng|toàn bộ người dùng|ngay khi mở|không có cách vòng|"
    r"data loss|leak|breach|exposed|charged twice|double charge|all users|on launch|injection|unauthori[sz]ed|token)")
TITLE_SHAPE = re.compile(r"^(?P<comp>[a-z-]+): (?P<sym>.+?) khi (?P<cond>.+)$")


def strings(obj, path="$"):
    """Duyệt đệ quy, trả (đường dẫn, chuỗi) cho mọi chuỗi trong obj, kể cả khóa dict."""
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from strings(str(k), path + ".<key>")
            yield from strings(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from strings(v, f"{path}[{i}]")


def is_str_list(v):
    return isinstance(v, list) and all(isinstance(x, str) and x.strip() for x in v)


def facts_from_signals(sig):
    """Các chuỗi 'sự thật' rút từ output của log_signals.py, dùng để đối chiếu evidence."""
    facts = set()
    for e in sig.get("exceptions", []):
        facts.add(e.lower())
        name = e.split(":")[0].strip().lower()
        facts.add(name)
        facts.add(name.rsplit(".", 1)[-1])
    facts.update(str(c) for c in sig.get("http_errors", {}))
    for l in sig.get("error_lines", []):
        facts.add(l.lower())
    for r in sig.get("repeated_errors", []):
        facts.add(r["line"].lower())
    for k in ("versions", "os", "browsers"):
        facts.update(str(x).lower() for x in sig.get(k, []))
    for k in ("first_timestamp", "last_timestamp"):
        if sig.get(k):
            facts.add(str(sig[k]).lower())
    if sig.get("secrets_redacted"):
        facts.update(["token", "secret", "api_key", "api key", "bearer", "password"])
    if sig.get("stack_frames"):
        facts.add("stack")
    return {f for f in facts if f}


def validate_fields(rec, signals=None):
    """Trả danh sách (tên_trường, thông_báo)."""
    if not isinstance(rec, dict):
        return [("$", "bản ghi phải là một object JSON")]
    errs = []
    for k in KEYS:
        if k not in rec:
            errs.append((k, f"thiếu khóa '{k}'"))
    for k in rec:
        if k not in KEYS:
            errs.append((k, f"khóa lạ '{k}'"))
    if errs:
        return errs
    title = rec["title"]
    if not isinstance(title, str) or not title.strip():
        errs.append(("title", "title phải là chuỗi không rỗng"))
    else:
        m = TITLE_SHAPE.match(title.strip())
        if not m:
            errs.append(("title", "title phải đúng dạng '<component>: <triệu chứng> khi <điều kiện>'"))
        elif rec["component"] in ENUMS["component"] and m.group("comp") != rec["component"]:
            errs.append(("title", f"title phải bắt đầu bằng component '{rec['component']}: '"))
    for k, allowed in ENUMS.items():
        if rec[k] not in allowed:
            errs.append((k, f"{k}={rec[k]!r} không hợp lệ, phải là một trong {sorted(allowed)}"))
    env = rec["environment"]
    if not isinstance(env, dict) or sorted(env) != sorted(ENV_KEYS):
        errs.append(("environment", f"environment phải có đúng các khóa {ENV_KEYS}"))
    else:
        for k in ENV_KEYS:
            if env[k] is not None and not isinstance(env[k], str):
                errs.append(("environment", f"environment.{k} phải là chuỗi hoặc null"))
    for k in ("steps_to_reproduce", "evidence", "missing_info"):
        if not is_str_list(rec[k]):
            errs.append((k, f"{k} phải là danh sách chuỗi không rỗng"))
    if rec["expected"] is not None and not isinstance(rec["expected"], str):
        errs.append(("expected", "expected phải là chuỗi hoặc null"))
    if not isinstance(rec["actual"], str) or not rec["actual"].strip():
        errs.append(("actual", "actual phải là chuỗi không rỗng"))
    if not isinstance(rec["needs_more_info"], bool):
        errs.append(("needs_more_info", "needs_more_info phải là true hoặc false"))
    elif all(is_str_list(rec[k]) for k in ("steps_to_reproduce", "evidence", "missing_info")):
        if not rec["steps_to_reproduce"] and not rec["evidence"] and not rec["needs_more_info"]:
            errs.append(("needs_more_info", "không có steps_to_reproduce và không có evidence thì needs_more_info phải là true"))
        if not rec["steps_to_reproduce"] and not rec["needs_more_info"]:
            errs.append(("steps_to_reproduce", "needs_more_info=false thì steps_to_reproduce không được rỗng"))
        if rec["needs_more_info"] and not rec["missing_info"]:
            errs.append(("missing_info", "needs_more_info=true thì missing_info phải nêu rõ còn thiếu gì"))
    # S1 phải có lý do S1
    if rec["severity"] == "S1" and is_str_list(rec["evidence"]) and isinstance(rec["actual"], str):
        blob = " ".join(rec["evidence"] + [rec["actual"], str(rec["title"])])
        if rec["type"] not in S1_TYPES and not S1_REASON.search(blob):
            errs.append(("severity", "severity S1 cần type security/data hoặc evidence/actual nêu lý do S1 "
                         "(mất dữ liệu, lộ dữ liệu, trừ tiền sai, chết với mọi người dùng); nếu không thì hạ mức"))
    # evidence phải có trong output của log_signals
    if signals is not None and is_str_list(rec["evidence"]):
        facts = facts_from_signals(signals)
        for i, ev in enumerate(rec["evidence"]):
            low = ev.lower()
            if not any(f in low for f in facts):
                errs.append(("evidence", f"evidence[{i}] không khớp tín hiệu nào của log_signals "
                             f"(chỉ ghi evidence rút từ log): {ev[:80]!r}"))
    for path, s in strings(rec):
        if redact(s) != s:
            errs.append((path.split(".")[1].split("[")[0] if "." in path else "$",
                         f"{path}: còn secret hoặc email chưa che, hãy thay bằng [REDACTED] hoặc [email]"))
    return errs


def validate(rec, signals=None):
    return [m for _, m in validate_fields(rec, signals)]


def fallback_record(rec, signals=None):
    """Bản ghi an toàn: giữ trường hợp lệ, thay trường lỗi bằng mặc định, đánh dấu [FALLBACK]."""
    if not isinstance(rec, dict):
        rec = {}
    bad = {}
    # Thiếu khóa thì validate_fields dừng sớm; điền mặc định cho khóa thiếu rồi kiểm lại để bắt cả lỗi giá trị.
    missing = [k for k in KEYS if k not in rec]
    for k in missing:
        bad.setdefault(k, []).append(f"thiếu khóa '{k}'")
    probe = {k: (rec[k] if k in rec else json.loads(json.dumps(DEFAULTS[k]))) for k in KEYS}
    if probe["title"] is None:
        probe["title"] = f"{probe['component']}: x khi y" if probe["component"] in ENUMS["component"] else "x"
    for f, m in validate_fields(probe, signals):
        if f not in missing:
            bad.setdefault(f, []).append(m)
    out = {}
    for k in KEYS:
        if k in rec and k not in bad:
            out[k] = json.loads(json.dumps(rec[k]))
        else:
            out[k] = json.loads(json.dumps(DEFAULTS[k]))
    # evidence: giữ từng mục hợp lệ nếu chỉ một vài mục lỗi
    if "evidence" in bad and is_str_list(rec.get("evidence")) and signals is not None:
        facts = facts_from_signals(signals)
        out["evidence"] = [e for e in rec["evidence"] if any(f in e.lower() for f in facts) and redact(e) == e]
    if not isinstance(out["title"], str) or not out["title"]:
        out["title"] = f"{out['component']}: chưa rõ triệu chứng khi chưa rõ điều kiện"
    if "title" in bad and isinstance(rec.get("title"), str) and rec["title"].strip():
        out["title"] = f"{out['component']}: {redact(rec['title']).strip()[:80]} khi chưa rõ điều kiện"
    out["needs_more_info"] = True
    miss = [m for m in (rec.get("missing_info") if is_str_list(rec.get("missing_info")) else [])]
    for f, ms in bad.items():
        for m in ms:
            miss.append(f"{FALLBACK_MARK} chưa sửa được: {m}")
    if not any(m.startswith(FALLBACK_MARK) for m in miss):
        miss.append(f"{FALLBACK_MARK} bản ghi tạo bằng --fallback, cần người xem lại")
    out["missing_info"] = [redact(m) for m in miss]
    # quét lần cuối mọi chuỗi
    return json.loads(redact(json.dumps(out, ensure_ascii=False)))


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f), None
    except (OSError, ValueError) as e:
        return None, f"không đọc được JSON từ {path}: {e}"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    fb = "--fallback" in a
    a = [x for x in a if x != "--fallback"]
    sig_path = None
    if "--signals" in a:
        i = a.index("--signals")
        if i + 1 >= len(a):
            print(__doc__)
            sys.exit(2)
        sig_path = a[i + 1]
        del a[i:i + 2]
    if len(a) != 1:
        print(__doc__)
        sys.exit(2)
    signals = None
    if sig_path:
        signals, err = load(sig_path)
        if err:
            print("LỖI:", err)
            sys.exit(2)
    rec, err = load(a[0])
    if fb:
        print(json.dumps(fallback_record(rec if not err else {}, signals), ensure_ascii=False, indent=1))
        return
    errs = [err] if err else validate(rec, signals)
    if errs:
        for e in errs:
            print("LỖI:", e)
        sys.exit(1)
    print("OK")


if __name__ == "__main__":
    main()
