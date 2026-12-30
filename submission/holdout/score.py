"""Chấm output của một hoặc nhiều phiên bản prompt trên tập holdout.

Cách dùng:
    python submission/holdout/score.py <version> [<version> ...] [--out <report.md>]

Đọc output thô ở holdout/runs/<version>/outputs/HO-xx.txt rồi in báo cáo markdown.
Output bị thiếu tính là trượt mọi test.

Có hai loại điểm:
    Tuân thủ quy tắc (R1–R10): kiểm bằng code, không cần nhãn.
    Đúng nhãn: so với expected trong holdout-v1.jsonl. Một nhãn dạng list
               nghĩa là chấp nhận bất kỳ giá trị nào trong list. Khóa không có
               trong expected thì không chấm.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
HOLDOUT = os.path.join(HERE, "holdout-v1.jsonl")

KEYS = {"ticket_id", "category", "priority", "sentiment", "summary",
        "order_id", "needs_human", "reply_draft", "confidence"}
CAT = {"giao_hang", "thanh_toan", "doi_tra", "san_pham_loi", "tai_khoan", "hoi_dap", "khac"}
PRI = {"thap", "trung_binh", "cao", "khan_cap"}
SEN = {"tich_cuc", "trung_tinh", "tieu_cuc"}
RULES = ["R1 JSON thuần", "R2 đúng 9 khóa", "R3 enum hợp lệ", "R5 order_id không bịa",
         "R6 needs_human", "R7/R8 độ dài", "R8 mở đầu", "R9 che SĐT/email",
         "R10 confidence", "ticket_id khớp"]
LABELS = ["category", "priority", "sentiment", "order_id", "needs_human"]


def rule_checks(raw, case):
    """Trả về dict {tên quy tắc: True/False}. Lỗi parse thì mọi quy tắc trượt."""
    res = dict.fromkeys(RULES, False)
    if raw is None:
        return res, None
    s = raw.strip()
    # Bỏ khối ```json nếu có để vẫn chấm các quy tắc khác; R1 vẫn tính trượt.
    m = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", s, re.S)
    body = m.group(1) if m else s
    try:
        o = json.loads(body)
        assert isinstance(o, dict)
    except Exception:
        return res, None
    res["R1 JSON thuần"] = m is None
    res["R2 đúng 9 khóa"] = set(o) == KEYS
    if not res["R2 đúng 9 khóa"]:
        return res, o
    res["R3 enum hợp lệ"] = o["category"] in CAT and o["priority"] in PRI and o["sentiment"] in SEN
    oid = o["order_id"]
    res["R5 order_id không bịa"] = oid is None or (
        isinstance(oid, str) and bool(re.fullmatch(r"DH\d{6}", oid)) and oid in case["message"])
    conf = o["confidence"]
    ok_conf = isinstance(conf, (int, float)) and not isinstance(conf, bool) and 0 <= conf <= 1
    res["R10 confidence"] = ok_conf
    if ok_conf:
        need = o["priority"] == "khan_cap" or o["category"] == "khac" or conf < 0.6
        res["R6 needs_human"] = o["needs_human"] is need
    text = f"{o['summary']} {o['reply_draft']}"
    res["R7/R8 độ dài"] = len(str(o["summary"]).split()) <= 25 and len(str(o["reply_draft"]).split()) <= 60
    res["R8 mở đầu"] = str(o["reply_draft"]).startswith("Chào anh/chị,")
    res["R9 che SĐT/email"] = not re.search(r"0\d{9}|[\w.+-]+@[\w-]+\.[\w.]+", text)
    res["ticket_id khớp"] = o["ticket_id"] == case["id"]
    return res, o


def label_checks(o, case):
    """Trả về dict {nhãn: True/False} cho các nhãn có trong expected."""
    out = {}
    for k in LABELS:
        if k not in case["expected"]:
            continue
        want = case["expected"][k]
        got = o.get(k, "<thiếu>") if isinstance(o, dict) else "<không parse được>"
        out[k] = got in want if isinstance(want, list) else got == want
    return out


def score_version(version, cases):
    rows = []
    for c in cases:
        path = os.path.join(HERE, "runs", version, "outputs", f"{c['id']}.txt")
        raw = open(path, encoding="utf-8").read() if os.path.exists(path) else None
        rules, o = rule_checks(raw, c)
        labels = label_checks(o, c)
        rows.append({"id": c["id"], "missing": raw is None, "rules": rules, "labels": labels, "o": o})
    return rows


def pct(n, d):
    return f"{n}/{d} ({100 * n / d:.0f}%)" if d else "—"


def report(versions, cases):
    data = {v: score_version(v, cases) for v in versions}
    L = [f"# Kết quả holdout v1: {' vs '.join(versions)}", "",
         f"Tập holdout: {len(cases)} case. Nguồn: `submission/holdout/holdout-v1.jsonl`.", "",
         "## Tổng quan", "",
         "| Chỉ số | " + " | ".join(versions) + " |",
         "|---|" + "---|" * len(versions)]

    def row(name, fn):
        L.append(f"| {name} | " + " | ".join(fn(data[v]) for v in versions) + " |")

    row("Thiếu output", lambda rs: str(sum(r["missing"] for r in rs)))
    row("Case đạt mọi quy tắc", lambda rs: pct(sum(all(r["rules"].values()) for r in rs), len(rs)))
    row("Case đúng mọi nhãn", lambda rs: pct(sum(all(r["labels"].values()) for r in rs), len(rs)))
    L += ["", "## Tuân thủ từng quy tắc", "",
          "| Quy tắc | " + " | ".join(versions) + " |", "|---|" + "---|" * len(versions)]
    for rule in RULES:
        row(rule, lambda rs, rule=rule: pct(sum(r["rules"][rule] for r in rs), len(rs)))
    L += ["", "## Độ chính xác từng nhãn", "",
          "| Nhãn | " + " | ".join(versions) + " |", "|---|" + "---|" * len(versions)]
    for lab in LABELS:
        def acc(rs, lab=lab):
            scored = [r["labels"][lab] for r in rs if lab in r["labels"]]
            return pct(sum(scored), len(scored))
        row(lab, acc)
    L += ["", "## Chi tiết từng case", "",
          "Ô trống là đạt hết; nếu không, ô ghi các quy tắc hoặc nhãn bị trượt.", "",
          "| Case | " + " | ".join(versions) + " |", "|---|" + "---|" * len(versions)]
    for i, c in enumerate(cases):
        cells = []
        for v in versions:
            r = data[v][i]
            if r["missing"]:
                cells.append("thiếu output")
                continue
            bad = [k for k, ok in r["rules"].items() if not ok] + \
                  [f"nhãn {k}={r['o'].get(k) if isinstance(r['o'], dict) else '?'}"
                   for k, ok in r["labels"].items() if not ok]
            cells.append(", ".join(bad) if bad else "")
        L.append(f"| {c['id']} | " + " | ".join(cells) + " |")
    L.append("")
    return "\n".join(L)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    out = None
    if "--out" in args:
        i = args.index("--out")
        out = args[i + 1]
        args = args[:i] + args[i + 2:]
    if not args:
        sys.exit(__doc__)
    cases = [json.loads(l) for l in open(HOLDOUT, encoding="utf-8") if l.strip()]
    text = report(args, cases)
    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"Đã ghi báo cáo: {out}")
    else:
        print(text)


if __name__ == "__main__":
    main()
