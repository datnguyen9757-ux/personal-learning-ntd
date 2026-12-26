"""Rút tín hiệu từ log hoặc stack trace cho skill bug-report-triage.

Cách dùng:
    python scripts/log_signals.py <log.txt>

In ra một object JSON. Chỉ dùng thư viện chuẩn, không gọi mạng, không ghi file.
Secret (Bearer token, API key, password, JWT) và email bị che trước khi in.
"""
import json, re, sys
from collections import Counter

SECRET_PATTERNS = [
    (re.compile(r"(?i)\b(bearer)\s+[A-Za-z0-9._~+/=-]{8,}"), r"\1 [REDACTED]"),
    (re.compile(r"(?i)\b(api[_-]?key|token|secret|password|passwd|pwd)\b(\s*[=:]\s*)\S+"), r"\1\2[REDACTED]"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{5,}\b"), "[REDACTED_JWT]"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "[email]"),
]
EXCEPTION = re.compile(
    r"\b((?:[A-Za-z_][\w$]*\.)*[A-Z]\w*(?:Exception|Error))\b(?::\s*(.{0,160}))?")
HTTP = re.compile(r"\b(?:HTTP(?:/\d(?:\.\d)?)?\s*|status(?:[ _]?code)?\s*[=:]?\s*)([45]\d\d)\b", re.I)
LEVEL = re.compile(r"\b(FATAL|CRITICAL|ERROR|WARN(?:ING)?)\b")
VERSION = re.compile(r"\b(?:v|version\s*|ver\.?\s*|app[_ ]?version\s*[=:]?\s*)(\d+\.\d+(?:\.\d+)?(?:[-+.\w]*)?)", re.I)
OS = re.compile(r"\b(Android\s*\d+(?:\.\d+)?|iOS\s*\d+(?:\.\d+)*|iPadOS\s*\d+(?:\.\d+)*|Windows\s*(?:10|11)|macOS\s*\d+(?:\.\d+)*|Ubuntu\s*\d+\.\d+)\b", re.I)
BROWSER = re.compile(r"\b(Chrome|Firefox|Safari|Edge|Opera)[/ ](\d+)", re.I)
TIMESTAMP = re.compile(r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?")
FRAME = re.compile(r'^\s*(?:at\s+[\w$.<>]+\(.*\)|File "[^"]+", line \d+)', re.M)
MAX_ITEMS = 10


def redact(text):
    for pat, repl in SECRET_PATTERNS:
        text = pat.sub(repl, text)
    return text


def uniq(items, limit=MAX_ITEMS):
    seen, out = set(), []
    for x in items:
        if x not in seen:
            seen.add(x)
            out.append(x)
        if len(out) == limit:
            break
    return out


def signals(raw):
    secrets_found = sum(len(p.findall(raw)) for p, _ in SECRET_PATTERNS[:3])
    text = redact(raw)
    lines = [l.rstrip() for l in text.splitlines() if l.strip()]
    levels = Counter(m.group(1).upper().replace("WARNING", "WARN") for m in LEVEL.finditer(text))
    error_lines = [l.strip()[:200] for l in lines if re.search(r"\b(FATAL|CRITICAL|ERROR)\b", l)]
    repeated = [(l, n) for l, n in Counter(error_lines).most_common() if n > 1]
    times = TIMESTAMP.findall(text)
    return {
        "exceptions": uniq(f"{m.group(1)}: {m.group(2).strip()}" if m.group(2) else m.group(1)
                           for m in EXCEPTION.finditer(text)),
        "http_errors": dict(Counter(HTTP.findall(text))),
        "levels": dict(levels),
        "error_lines": uniq(error_lines),
        "repeated_errors": [{"line": l, "count": n} for l, n in repeated[:MAX_ITEMS]],
        "stack_frames": len(FRAME.findall(text)),
        "versions": uniq(VERSION.findall(text)),
        "os": uniq(m.group(1) for m in OS.finditer(text)),
        "browsers": uniq(f"{m.group(1)} {m.group(2)}" for m in BROWSER.finditer(text)),
        "first_timestamp": times[0] if times else None,
        "last_timestamp": times[-1] if times else None,
        "secrets_redacted": secrets_found,
        "line_count": len(lines),
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    with open(sys.argv[1], encoding="utf-8", errors="replace") as f:
        raw = f.read()
    print(json.dumps(signals(raw), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
