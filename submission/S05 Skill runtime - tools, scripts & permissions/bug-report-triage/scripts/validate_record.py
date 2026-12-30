"""Kiểm một bản ghi bug (JSON) trước khi đưa vào tracker. CHỈ ĐỌC.

Cách dùng:
    python scripts/validate_record.py <record.json>

In "OK" và thoát 0 nếu hợp lệ; nếu không in từng lỗi (mỗi lỗi một dòng) và thoát 1.
Kiểm: đủ khóa, enum, kiểu dữ liệu, quy tắc needs_more_info, và quét mọi trường chuỗi
để chắc không còn secret/email chưa che (dùng lại pattern của log_signals.py).
Chỉ dùng thư viện chuẩn, không gọi mạng, không ghi file.
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from log_signals import SECRET_PATTERNS, redact  # noqa: E402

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


def secret_errors(rec):
    errs = []
    for path, s in strings(rec):
        if redact(s) != s:
            errs.append(f"{path}: còn secret hoặc email chưa che, hãy thay bằng [REDACTED] hoặc [email]")
    return errs


def is_str_list(v):
    return isinstance(v, list) and all(isinstance(x, str) and x.strip() for x in v)


def validate(rec):
    if not isinstance(rec, dict):
        return ["bản ghi phải là một object JSON"]
    errs = []
    for k in KEYS:
        if k not in rec:
            errs.append(f"thiếu khóa '{k}'")
    for k in rec:
        if k not in KEYS:
            errs.append(f"khóa lạ '{k}'")
    if errs:
        return errs
    if not isinstance(rec["title"], str) or not rec["title"].strip():
        errs.append("title phải là chuỗi không rỗng")
    for k, allowed in ENUMS.items():
        if rec[k] not in allowed:
            errs.append(f"{k}={rec[k]!r} không hợp lệ, phải là một trong {sorted(allowed)}")
    env = rec["environment"]
    if not isinstance(env, dict) or sorted(env) != sorted(ENV_KEYS):
        errs.append(f"environment phải có đúng các khóa {ENV_KEYS}")
    else:
        for k in ENV_KEYS:
            if env[k] is not None and not isinstance(env[k], str):
                errs.append(f"environment.{k} phải là chuỗi hoặc null")
    for k in ("steps_to_reproduce", "evidence", "missing_info"):
        if not is_str_list(rec[k]):
            errs.append(f"{k} phải là danh sách chuỗi không rỗng")
    if rec["expected"] is not None and not isinstance(rec["expected"], str):
        errs.append("expected phải là chuỗi hoặc null")
    if not isinstance(rec["actual"], str) or not rec["actual"].strip():
        errs.append("actual phải là chuỗi không rỗng")
    if not isinstance(rec["needs_more_info"], bool):
        errs.append("needs_more_info phải là true hoặc false")
    elif is_str_list(rec["steps_to_reproduce"]) and is_str_list(rec["evidence"]) and is_str_list(rec["missing_info"]):
        if not rec["steps_to_reproduce"] and not rec["evidence"] and not rec["needs_more_info"]:
            errs.append("không có steps_to_reproduce và không có evidence thì needs_more_info phải là true")
        if rec["needs_more_info"] and not rec["missing_info"]:
            errs.append("needs_more_info=true thì missing_info phải nêu rõ còn thiếu gì")
    errs += secret_errors(rec)
    return errs


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f), None
    except (OSError, ValueError) as e:
        return None, f"không đọc được JSON từ {path}: {e}"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    rec, err = load(sys.argv[1])
    errs = [err] if err else validate(rec)
    if errs:
        for e in errs:
            print("LỖI:", e)
        sys.exit(1)
    print("OK")


if __name__ == "__main__":
    main()
