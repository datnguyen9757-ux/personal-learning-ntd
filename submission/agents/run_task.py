"""Chay mot bai: demo -> test -> kiem tieu chi -> ghi log + progress.json.
Dung:  python submission/agents/run_task.py A01 [A02 ...]   |  --all (theo thu tu phu thuoc, dung o bai that bai)
Trang thai do script tu tinh, khong ghi tay."""
import json, os, re, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SPEC = json.loads((ROOT / "tasks.json").read_text(encoding="utf-8"))
TASKS = {t["id"]: t for t in SPEC["tasks"]}
PROG = ROOT / "progress.json"


def load_progress():
    return json.loads(PROG.read_text(encoding="utf-8")) if PROG.exists() else {}


def save_progress(p):
    PROG.write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")
    write_progress_md(p)


def write_progress_md(p):
    lines = ["# PROGRESS (tu sinh boi run_task.py, dung sua tay)", "",
             "| ID | Bai | Trang thai | Lan chay cuoi | Tieu chi | Ghi chu |", "|---|---|---|---|---|---|"]
    nxt = None
    for t in SPEC["tasks"]:
        s = p.get(t["id"], {})
        st = s.get("status", "todo")
        if st != "done" and nxt is None:
            nxt = t["id"]
        crit = " ".join(f"{cid}:{'OK' if ok else 'FAIL'}" for cid, ok in s.get("criteria", {}).items()) or "-"
        lines.append(f"| {t['id']} | {t['title']} | **{st}** | {s.get('last_run','-')} | {crit} | {'; '.join(s.get('problems', [])) or ''} |")
    lines += ["", f"Bai tiep theo can lam: **{nxt or 'het'}**",
              "", "Tiep tuc sau khi bi gian doan: `python submission/agents/run_task.py --all` (bo qua bai da done, chay lai tu bai dau tien chua done)."]
    (ROOT / "PROGRESS.md").write_text("\n".join(lines), encoding="utf-8")


def sh(cmd, cwd, env_extra=None):
    env = dict(os.environ, PYTHONPATH=str(ROOT), PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    env.update(env_extra or {})
    t0 = time.time()
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    return r.returncode, (r.stdout or "") + (r.stderr or ""), time.time() - t0


def write_report(t, d, now, results, crit_status, problems_so_far):
    ev = d / "evidence"
    def head(path, n=14):
        p = d / path
        return "\n".join(p.read_text(encoding="utf-8", errors="replace").splitlines()[:n]) if p.exists() else "(thiếu)"
    tl = (ev / "test.log").read_text(encoding="utf-8", errors="replace") if (ev / "test.log").exists() else ""
    m = re.search(r"Ran (\d+) tests? in ([\d.]+)s", tl)
    ran = f"{m.group(1)} test, {m.group(2)}s" if m else "?"
    verdict = "OK" if "\nOK" in tl else "CÓ LỖI"
    L = [f"# REPORT {t['id']} - {t['title']}", "",
         f"- Sinh tự động: {now} bởi `run_task.py` (không sửa tay)",
         f"- Kết quả test: **{verdict}** ({ran})  |  Vấn đề: {problems_so_far or 'không'}", "",
         "## 1. Đầu ra chính (output)", ""]
    for a in t.get("artifacts", []):
        p = d / a
        size = f"{p.stat().st_size} byte" if p.exists() and p.is_file() else ("thư mục" if p.exists() else "THIẾU")
        L.append(f"- [`{a}`]({a}) - {size}")
    code = sorted(x.name for x in d.glob("*.py") if not x.name.startswith("test_") and x.name != "demo.py")
    L.append(f"- Mã nguồn: {', '.join(f'[`{c}`]({c})' for c in code) or '-'}")
    L += ["", "## 2. Đối chiếu tiêu chí với bằng chứng", "", "| Tiêu chí | Nội dung | Test chứng minh | Kết quả |", "|---|---|---|---|"]
    for cid, text in t["criteria"]:
        tests = [n for n in results if f"_{cid}_" in n or n.startswith(f"test_{cid}_")]
        L.append(f"| {cid} | {text} | {'<br>'.join(tests) or '(không có)'} | {'PASS' if crit_status.get(cid) else 'FAIL'} |")
    L += ["", "## 3. Bằng chứng (log)", "",
          "| Loại | File |", "|---|---|",
          "| Log hoàn thành | [evidence/completion.log](evidence/completion.log) |",
          "| Log chạy thử | [evidence/trial-run.log](evidence/trial-run.log) |",
          "| Log test | [evidence/test.log](evidence/test.log) |",
          "| Báo cáo tiêu chí | [evidence/criteria-report.md](evidence/criteria-report.md) |"]
    for a in t.get("artifacts", []):
        if a.startswith("evidence/"):
            L.append(f"| Sản phẩm/bằng chứng riêng | [{a}]({a}) |")
    L += ["", "### Trích log chạy thử (đầu file)", "", "```", head("evidence/trial-run.log", 16), "```", "",
          "## 4. Giới hạn đã biết", ""]
    for x in t.get("limits", []) or ["Model trong demo/test là ScriptedLLM (xác định): chứng minh cơ chế, KHÔNG chứng minh chất lượng model thật."]:
        L.append(f"- {x}")
    (d / "REPORT.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def run_one(tid):
    t = TASKS[tid]
    d = ROOT / t["dir"]
    ev = d / "evidence"
    ev.mkdir(parents=True, exist_ok=True)
    now = time.strftime("%Y-%m-%dT%H:%M:%S")
    problems = []
    py = sys.executable

    demo = d / "demo.py"
    if demo.exists():
        code, out, dt = sh([py, "demo.py"], d)
        (ev / "trial-run.log").write_text(
            f"# trial run {tid}\n# cmd: python demo.py\n# time: {now}\n# exit: {code}  ({dt:.1f}s)\n"
            f"# LUU Y: model trong demo la ScriptedLLM (xac dinh) tru khi ghi khac.\n\n{out}", encoding="utf-8")
        if code != 0:
            problems.append(f"demo exit {code}")
    else:
        problems.append("thieu demo.py")

    code, out, dt = sh([py, "-m", "unittest", "discover", "-s", str(d), "-p", "test_*.py", "-v"], d)
    (ev / "test.log").write_text(f"# test {tid}\n# cmd: python -m unittest discover -s {t['dir']} -p test_*.py -v\n# time: {now}\n# exit: {code}\n\n{out}", encoding="utf-8")
    if code != 0:
        problems.append("test that bai")

    results = {}
    for line in out.splitlines():
        m = re.match(r"(test_\w+) \(.*\) \.\.\. (ok|FAIL|ERROR|skipped.*)", line)
        if m:
            results[m.group(1)] = (m.group(2) == "ok")
    crit_status, rows = {}, ["| Tieu chi | Mo ta | Test chung minh | Ket qua |", "|---|---|---|---|"]
    for cid, text in t["criteria"]:
        tests = {n: ok for n, ok in results.items() if f"_{cid}_" in n or n.startswith(f"test_{cid}_")}
        ok = bool(tests) and all(tests.values())
        crit_status[cid] = ok
        rows.append(f"| {cid} | {text} | {', '.join(tests) or '(khong co test)'} | {'PASS' if ok else 'FAIL'} |")
        if not ok:
            problems.append(f"tieu chi {cid} chua dat")
    (ev / "criteria-report.md").write_text(f"# Bao cao tieu chi {tid} - {t['title']}\n\nSinh tu dong tu test.log ({now}).\n\n" + "\n".join(rows) + "\n", encoding="utf-8")

    write_report(t, d, now, results, crit_status, problems_so_far=list(problems))
    for a in t.get("artifacts", []) + [a for a in SPEC["artifacts_common"] if a != "evidence/completion.log"] + ["REPORT.md"]:
        p = d / a
        if not p.exists() or (p.is_file() and p.stat().st_size == 0):
            problems.append(f"thieu san pham {a}")

    status = "done" if not problems else "failed"
    with open(ev / "completion.log", "a", encoding="utf-8") as f:
        f.write(f"{now} {tid} status={status} criteria={json.dumps(crit_status)} problems={problems}\n")
    p = load_progress()
    p[tid] = {"status": status, "last_run": now, "criteria": crit_status, "problems": problems}
    save_progress(p)
    print(f"[{tid}] {status}  {crit_status}  {problems or ''}")
    return status == "done"


def main(argv):
    p = load_progress()
    write_progress_md(p)
    if not argv:
        print(open(ROOT / "PROGRESS.md", encoding="utf-8").read()); return 0
    ids = [t["id"] for t in SPEC["tasks"]] if argv == ["--all"] else argv
    for tid in ids:
        if argv == ["--all"] and load_progress().get(tid, {}).get("status") == "done":
            continue
        if not (ROOT / TASKS[tid]["dir"]).exists():
            print(f"[{tid}] chua co thu muc, dung."); return 2
        unmet = [x for x in TASKS[tid]["depends"] if load_progress().get(x, {}).get("status") != "done"]
        if unmet:
            print(f"[{tid}] bi chan boi {unmet}"); return 2
        if not run_one(tid):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
