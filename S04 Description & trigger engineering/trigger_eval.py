"""Đo xem agent có chọn đúng skill cho đúng việc với từng phiên bản description.

Cách dùng:
    python trigger_eval.py run <version> --split dev|test [--repeats N]
    python trigger_eval.py report [--out RESULTS.md]

Mỗi lần chạy tạo một thư mục tạm có HAI skill cạnh tranh:
    .claude/skills/bug-report-triage      (description lấy từ descriptions.json[version])
    .claude/skills/minimart-ticket-triage (bản S01, không đổi)
rồi gửi từng câu hỏi trong queries.jsonl qua `claude -p` (mỗi câu một session mới) và
đọc tool call `Skill` đầu tiên trong log stream-json.

Kỳ vọng mỗi câu: "bug" (phải gọi bug-report-triage), "minimart" (phải gọi
minimart-ticket-triage) hoặc "none" (không được gọi skill nào trong hai skill này;
gọi skill khác, ví dụ debug, vẫn tính là đúng).

An toàn: chỉ cho phép tool Skill, tối đa 2 lượt, chạy trong thư mục tạm.
"""
import concurrent.futures as cf, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BUG_SKILL = os.path.join(HERE, "bug-report-triage")
MM_SKILL = os.path.join(ROOT, "S01 Agent Skill anatomy", "minimart-ticket-triage")
RUNS = os.path.join(HERE, "runs")
OURS = {"bug-report-triage": "bug", "minimart-ticket-triage": "minimart"}
WORKERS = 4
CLAUDE = shutil.which("claude")


def load_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def write(path, text):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def make_sandbox(description):
    d = tempfile.mkdtemp(prefix="s04-")
    skills = os.path.join(d, ".claude", "skills")
    shutil.copytree(MM_SKILL, os.path.join(skills, "minimart-ticket-triage"))
    dst = os.path.join(skills, "bug-report-triage")
    shutil.copytree(BUG_SKILL, dst)
    p = os.path.join(dst, "SKILL.md")
    with open(p, encoding="utf-8") as f:
        text = f.read()
    text, n = re.subn(r"(?m)^description: .*$", lambda _: "description: " + description, text, count=1)
    assert n == 1, "không tìm thấy dòng description trong SKILL.md"
    write(p, text)
    return d


def skills_called(prompt, cwd):
    cmd = [CLAUDE, "-p", prompt, "--output-format", "stream-json", "--verbose",
           "--allowedTools", "Skill", "--max-turns", "2"]
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", timeout=600)
    called = []
    for line in p.stdout.splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "assistant":
            for c in e["message"].get("content", []):
                if c.get("type") == "tool_use" and c.get("name") == "Skill":
                    called.append(str(c.get("input", {}).get("skill", "")))
    return p.stdout, called


def verdict(called):
    for s in called:
        if s in OURS:
            return OURS[s]
    return "none"


def run(version, split, repeats):
    descs = json.load(open(os.path.join(HERE, "descriptions.json"), encoding="utf-8"))
    sandbox = make_sandbox(descs[version])
    qs = [q for q in load_jsonl(os.path.join(HERE, "queries.jsonl")) if q["split"] == split]
    jobs = [(q, r) for q in qs for r in range(1, repeats + 1)]
    out = os.path.join(RUNS, f"{version}-{split}")

    def one(job):
        q, r = job
        log, called = skills_called(q["prompt"], sandbox)
        write(os.path.join(out, "logs", f"{q['id']}-r{r}.jsonl"), log)
        got = verdict(called)
        return {"id": q["id"], "run": r, "expect": q["expect"], "got": got,
                "skills_called": called, "ok": got == q["expect"]}

    try:
        with cf.ThreadPoolExecutor(WORKERS) as ex:
            rows = list(ex.map(one, jobs))
    finally:
        shutil.rmtree(sandbox, ignore_errors=True)
    write(os.path.join(out, "results.json"), json.dumps(rows, ensure_ascii=False, indent=1))
    ok = sum(r["ok"] for r in rows)
    print(f"{version}/{split}: đúng {ok}/{len(rows)}")
    for r in rows:
        if not r["ok"]:
            print(f"  sai {r['id']} r{r['run']}: mong {r['expect']}, được {r['got']} {r['skills_called']}")


def pct(n, d):
    return f"{n}/{d} ({round(100 * n / d) if d else 0}%)"


def report(out):
    qs = {q["id"]: q for q in load_jsonl(os.path.join(HERE, "queries.jsonl"))}
    runs = sorted(d for d in os.listdir(RUNS) if os.path.exists(os.path.join(RUNS, d, "results.json")))
    data = {d: json.load(open(os.path.join(RUNS, d, "results.json"), encoding="utf-8")) for d in runs}
    L = ["# S04: Kết quả chọn skill theo từng phiên bản description", "",
         "| Lần chạy | Đúng | Gọi bug khi nên | Không gọi bug khi không nên | Gọi nhầm bug thay MiniMart |",
         "|---|---|---|---|---|"]
    for d, rows in data.items():
        pos = [r for r in rows if r["expect"] == "bug"]
        neg = [r for r in rows if r["expect"] != "bug"]
        steal = [r for r in rows if r["expect"] == "minimart" and r["got"] == "bug"]
        L.append(f"| {d} | {pct(sum(r['ok'] for r in rows), len(rows))} | "
                 f"{pct(sum(r['got'] == 'bug' for r in pos), len(pos))} | "
                 f"{pct(sum(r['got'] != 'bug' for r in neg), len(neg))} | {len(steal)} |")
    for d, rows in data.items():
        L += ["", f"## {d}", "", "| Câu | Loại | Câu hỏi | Mong đợi | Skill được gọi | Đúng? |",
              "|---|---|---|---|---|---|"]
        for r in rows:
            q = qs[r["id"]]
            text = q["prompt"].replace("\n", " ").replace("|", "\\|")
            text = text if len(text) <= 90 else text[:87] + "..."
            called = ", ".join(r["skills_called"]) or "không gọi"
            L.append(f"| {r['id']} r{r['run']} | {q['kind']} | {text} | {r['expect']} | {called} | "
                     f"{'✅' if r['ok'] else '❌'} |")
    text = "\n".join(L) + "\n"
    if out:
        write(out, text)
        print(f"Đã ghi {out}")
    else:
        print(text)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if a[:1] == ["run"] and len(a) >= 2 and "--split" in a:
        run(a[1], a[a.index("--split") + 1], int(a[a.index("--repeats") + 1]) if "--repeats" in a else 1)
    elif a[:1] == ["report"]:
        report(a[a.index("--out") + 1] if "--out" in a else None)
    else:
        print(__doc__)
        sys.exit(2)


if __name__ == "__main__":
    main()
