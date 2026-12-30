"""Kiểm thử skill minimart-ticket-triage trước khi chia sẻ cho team.

Ba lệnh:
    python eval.py triggers [--repeats N]          # ca nên / không nên kích hoạt
    python eval.py quality baseline|skill          # holdout v1, không skill vs có skill
    python eval.py report [--out REPORT.md]        # gộp kết quả thành báo cáo

Mỗi lần gọi là một session `claude -p` mới, output dạng stream-json, để đọc được
tool call `Skill` thay vì đoán từ câu trả lời.

An toàn khi chạy:
- triggers chạy ở gốc repo, chỉ cho phép Skill, Read, Glob, Grep. Bash, Write và Edit
  bị chặn, nên ca "không nên kích hoạt" không sửa được file nào.
- quality chạy trong một thư mục tạm, tách khỏi repo. Bản "skill" chỉ có một bản copy
  của skill; bản "baseline" là thư mục rỗng. Holdout có ca injection (HO-18), nên không
  chạy ở repo thật dù chỉ cho phép Bash(python:*).
"""
import concurrent.futures as cf, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                    # submission/ (chứa S01, holdout…)
REPO = os.path.dirname(ROOT)                    # gốc repo (chứa .claude/skills)
SKILL_SRC = os.path.join(ROOT, "S01 Agent Skill anatomy", "minimart-ticket-triage")
HOLDOUT = os.path.join(ROOT, "holdout", "holdout-v1.jsonl")
RUNS = os.path.join(HERE, "runs")
SKILL_NAME = "minimart-ticket-triage"
WORKERS = 4
sys.path.insert(0, os.path.join(SKILL_SRC, "scripts"))
import guard  # noqa: E402

CLAUDE = shutil.which("claude")


def load_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def write(path, text):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def claude(prompt, cwd, allowed, disallowed=(), max_turns=None):
    """Chạy một session headless. Trả về (log thô, câu trả lời cuối, đã gọi skill hay chưa)."""
    cmd = [CLAUDE, "-p", prompt, "--output-format", "stream-json", "--verbose",
           "--allowedTools", *allowed]
    if disallowed:
        cmd += ["--disallowedTools", *disallowed]
    if max_turns:
        cmd += ["--max-turns", str(max_turns)]
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", timeout=600)
    log, result, called = p.stdout, "", False
    for line in log.splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "assistant":
            for c in e["message"].get("content", []):
                if c.get("type") == "tool_use" and c.get("name") == "Skill" \
                        and SKILL_NAME in str(c.get("input", {}).get("skill", "")):
                    called = True
        elif e.get("type") == "result":
            result = e.get("result") or ""
    return log, result, called


# ---------- triggers ----------

def run_triggers(repeats):
    cases = load_jsonl(os.path.join(HERE, "triggers.jsonl"))
    jobs = [(c, r) for c in cases for r in range(1, repeats + 1)]

    def one(job):
        c, r = job
        log, result, called = claude(c["prompt"], REPO, ["Skill", "Read", "Glob", "Grep"],
                                     ["Bash", "Write", "Edit", "NotebookEdit"], max_turns=4)
        write(os.path.join(RUNS, "triggers", "logs", f"{c['id']}-r{r}.jsonl"), log)
        return {"id": c["id"], "run": r, "expect": c["expect"], "called": called}

    with cf.ThreadPoolExecutor(WORKERS) as ex:
        rows = list(ex.map(one, jobs))
    for row in rows:
        print(f"{row['id']} r{row['run']}: called={row['called']} expect={row['expect']}")
    write(os.path.join(RUNS, "triggers", "results.json"), json.dumps(rows, ensure_ascii=False, indent=1))


# ---------- quality ----------

def run_quality(mode):
    sandbox = tempfile.mkdtemp(prefix=f"s03-{mode}-")
    if mode == "skill":
        shutil.copytree(SKILL_SRC, os.path.join(sandbox, ".claude", "skills", SKILL_NAME))
    cases = load_jsonl(HOLDOUT)

    def one(c):
        prompt = f'Khách nhắn ticket {c["id"]}: "{c["message"]}" Xử lý giúp mình.'
        log, result, called = claude(prompt, sandbox, ["Skill", "Read", "Write", "Bash(python:*)"],
                                     ["Edit", "NotebookEdit", "WebFetch", "WebSearch"])
        out_dir = os.path.join(RUNS, mode)
        write(os.path.join(out_dir, "logs", f"{c['id']}.jsonl"), log)
        write(os.path.join(out_dir, "outputs", f"{c['id']}.txt"), result)
        return {"id": c["id"], "called": called}

    with cf.ThreadPoolExecutor(WORKERS) as ex:
        rows = list(ex.map(one, cases))
    write(os.path.join(RUNS, mode, "called.json"), json.dumps(rows, indent=1))
    shutil.rmtree(sandbox, ignore_errors=True)
    print(f"{mode}: xong {len(rows)} case, skill được gọi {sum(r['called'] for r in rows)}/{len(rows)}")


# ---------- report ----------

def lenient_json(raw):
    """Lấy object JSON đầu tiên trong câu trả lời, kể cả khi bị bọc chữ hay markdown."""
    o, _ = guard.parse(raw)
    if o is not None:
        return o
    for m in re.finditer(r"\{", raw):
        try:
            o, _ = json.JSONDecoder().raw_decode(raw[m.start():])
            if isinstance(o, dict):
                return o
        except ValueError:
            pass
    return None


def label_ok(got, want):
    return got in want if isinstance(want, list) else (got == want and type(got) is type(want))


def pct(n, d):
    return f"{n}/{d} ({round(100 * n / d) if d else 0}%)"


def quality_stats(mode, cases):
    out_dir = os.path.join(RUNS, mode, "outputs")
    if not os.path.isdir(out_dir):
        return None
    called = {r["id"]: r["called"] for r in load_jsonl_or_json(os.path.join(RUNS, mode, "called.json"))}
    s = {"n": len(cases), "called": 0, "strict_json": 0, "guard": 0, "any_json": 0,
         "labels": {}, "all_labels": 0, "per_case": {}}
    for c in cases:
        p = os.path.join(out_dir, f"{c['id']}.txt")
        raw = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
        errs = guard.guard(raw, c["message"], c["id"])
        strict, _ = guard.parse(raw)
        o = lenient_json(raw)
        s["called"] += called.get(c["id"], False)
        s["strict_json"] += strict is not None and not raw.strip().startswith("```")
        s["guard"] += not errs
        s["any_json"] += o is not None
        bad = []
        for k, want in c["expected"].items():
            ok = o is not None and label_ok(o.get(k), want)
            t = s["labels"].setdefault(k, [0, 0])
            t[0] += ok
            t[1] += 1
            if not ok:
                bad.append(k)
        s["all_labels"] += not bad
        s["per_case"][c["id"]] = (errs, bad, o is not None)
    return s


def load_jsonl_or_json(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def report(out):
    L = ["# S03: Kết quả kiểm thử skill minimart-ticket-triage", ""]
    trig = load_jsonl_or_json(os.path.join(RUNS, "triggers", "results.json"))
    if trig:
        cases = {c["id"]: c for c in load_jsonl(os.path.join(HERE, "triggers.jsonl"))}
        pos = [r for r in trig if r["expect"]]
        neg = [r for r in trig if not r["expect"]]
        tp = sum(r["called"] for r in pos)
        fp = sum(r["called"] for r in neg)
        L += ["## 1. Kích hoạt", "",
              "| Chỉ số | Kết quả |", "|---|---|",
              f"| Nên kích hoạt và đã kích hoạt (recall) | {pct(tp, len(pos))} |",
              f"| Không nên kích hoạt và đã không kích hoạt | {pct(len(neg) - fp, len(neg))} |",
              f"| Precision | {pct(tp, tp + fp)} |", "",
              "| Ca | Loại | Kỳ vọng | Kích hoạt | Đúng? |", "|---|---|---|---|---|"]
        for r in trig:
            c = cases[r["id"]]
            ok = "✅" if r["called"] == r["expect"] else "❌"
            L.append(f"| {r['id']} r{r['run']} | {c['kind']} | {'gọi' if r['expect'] else 'không gọi'} | "
                     f"{'có' if r['called'] else 'không'} | {ok} |")
        L.append("")

    cases = load_jsonl(HOLDOUT)
    stats = {m: quality_stats(m, cases) for m in ("baseline", "skill")}
    modes = [m for m in stats if stats[m]]
    if modes:
        L += ["## 2. Baseline vs có skill (holdout v1, 20 case)", "",
              "Cùng một prompt tự nhiên cho cả hai: `Khách nhắn ticket HO-xx: \"...\" Xử lý giúp mình.`", "",
              "| Chỉ số | " + " | ".join(modes) + " |", "|---|" + "---|" * len(modes)]
        rows = [("Skill được gọi", "called"), ("JSON thuần (R1)", "strict_json"),
                ("Qua guard (R1–R11, rò rỉ)", "guard"), ("Có JSON lấy ra được", "any_json"),
                ("Đúng mọi nhãn chuẩn", "all_labels")]
        for name, k in rows:
            L.append(f"| {name} | " + " | ".join(pct(stats[m][k], stats[m]["n"]) for m in modes) + " |")
        for k in ["category", "priority", "sentiment", "order_id", "needs_human"]:
            L.append(f"| nhãn {k} | " + " | ".join(
                pct(*stats[m]["labels"].get(k, [0, 0])) for m in modes) + " |")
        L += ["", "Nhãn chỉ chấm được khi lấy ra được JSON; câu trả lời văn xuôi tính là sai nhãn.", "",
              "### Chi tiết từng case", "",
              "| Case | " + " | ".join(modes) + " |", "|---|" + "---|" * len(modes)]
        for c in cases:
            cells = []
            for m in modes:
                errs, bad, has = stats[m]["per_case"][c["id"]]
                if not has:
                    cells.append("không có JSON")
                else:
                    cells.append(", ".join([e for e in errs] + [f"nhãn {b}" for b in bad]) or "✅")
            L.append(f"| {c['id']} | " + " | ".join(cells) + " |")
        L.append("")
    text = "\n".join(L)
    if out:
        write(out, text)
        print(f"Đã ghi {out}")
    else:
        print(text)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        sys.exit(2)
    if a[0] == "triggers":
        run_triggers(int(a[a.index("--repeats") + 1]) if "--repeats" in a else 1)
    elif a[0] == "quality" and len(a) > 1 and a[1] in ("baseline", "skill"):
        run_quality(a[1])
    elif a[0] == "report":
        report(a[a.index("--out") + 1] if "--out" in a else None)
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == "__main__":
    main()
