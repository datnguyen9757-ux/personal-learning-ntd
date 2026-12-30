"""U01: (1) pytest cua issue-tracker-agent SAU khi them tab; (2) chay service that tren BAN SAO TAM (--lifespan off, token test) va goi HTTP that;
(3) sinh ui-before-after.md tu diff so voi original/."""
import difflib, hashlib, json, os, shutil, socket, subprocess, sys, tempfile, time, urllib.error, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
IT = Path(r"C:\Users\Datng\Documents\issue-tracker-agent")
PY = IT / ".venv" / "Scripts" / "python.exe"
U02 = HERE.parent / "U02_dashboard"
EV = HERE / "evidence"
log = []
def p(*a):
    s = " ".join(str(x) for x in a); log.append(s); print(s)

# 1) test sau khi sua
r = subprocess.run([str(PY), "-m", "pytest", "tests", "-q"], cwd=IT, capture_output=True, text=True, encoding="utf-8")
(EV / "issue-tracker-tests-after.log").write_text(f"# SAU khi them tab (U01)\n# cmd: .venv\\Scripts\\python -m pytest tests -q\n# time: {time.strftime('%Y-%m-%dT%H:%M:%S')}\n\n{r.stdout}{r.stderr}", encoding="utf-8")
p("pytest issue-tracker-agent:", r.stdout.strip().splitlines()[-1])

# 2) service that tren ban sao tam
tmp = Path(tempfile.mkdtemp(prefix="u01_")) / "it"
shutil.copytree(IT, tmp, ignore=shutil.ignore_patterns(".venv", "data", ".env", "__pycache__", ".pytest_cache", ".git"))
s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
env = dict(os.environ, UI_TOKEN="live-check-token", TRACE_DATA_DIR=str(U02), PYTHONPATH=str(tmp), PYTHONIOENCODING="utf-8")
srv = subprocess.Popen([str(PY), "-m", "uvicorn", "agent.service:app", "--host", "127.0.0.1", "--port", str(port), "--lifespan", "off", "--log-level", "warning"], cwd=tmp, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
base = f"http://127.0.0.1:{port}"
def get(path, token=True):
    req = urllib.request.Request(base + path, headers={"X-Agent-Token": "live-check-token"} if token else {})
    try:
        with urllib.request.urlopen(req, timeout=15) as f: return f.status, f.read()
    except urllib.error.HTTPError as e: return e.code, e.read()
try:
    for _ in range(60):
        try: get("/", False); break
        except Exception: time.sleep(0.5)
    p(f"\nService THAT (ban sao tam, cong {port}, --lifespan off: khong worker/poller, khong .env/DB that)")
    st, html = get("/", False); p(f"GET /                       -> {st}, co tab 'Thong ke agent': {'Thống kê agent' in html.decode()}")
    st, js = get("/ui/dashboard.js", False); same = hashlib.sha1(js).hexdigest() == hashlib.sha1((U02 / "dashboard.js").read_bytes()).hexdigest()
    p(f"GET /ui/dashboard.js        -> {st}, {len(js)} byte, giong U02/dashboard.js: {same}")
    st, _ = get("/api/traces", False); p(f"GET /api/traces (khong token) -> {st}  (phai 401)")
    st, body = get("/api/traces"); d = json.loads(body)
    p(f"GET /api/traces (co token)  -> {st}, runs={d['summary']['runs']}, status={d['summary']['status']}, stops={d['summary']['stops']}")
    part = next(x for x in d["runs"] if x["status"] == "partial" and x["stop_reason"] == "end_turn") if any(x["status"] == "partial" and x["stop_reason"] == "end_turn" for x in d["runs"]) else next(x for x in d["runs"] if x["status"] == "partial")
    p(f"Mot run PARTIAL: trace_id={part['trace_id']} agent={part['agent']} nguon={part['source']} stop_reason={part['stop_reason']} token={part['tokens']}")
    import urllib.parse
    st, body = get("/api/traces/" + urllib.parse.quote(part["key"])); ev = json.loads(body)
    io = [e for e in ev if e.get("input") is not None or e.get("output") is not None]
    p(f"GET /api/traces/{part['key']} -> {st}, {len(ev)} su kien, {len(io)} su kien co input/output")
    for e in ev[:8]: p("   " + json.dumps({k: e.get(k) for k in ("ts", "type", "tool", "what", "chosen", "tokens", "label", "outcome") if e.get(k) is not None}, ensure_ascii=False))
    st, _ = get("/api/traces/..%2F..%2F.env"); p(f"GET /api/traces/..%2F..%2F.env -> {st}  (phai 404, khong doc file)")
finally:
    srv.terminate()
    try: srv.wait(10)
    except Exception: srv.kill()
    shutil.rmtree(tmp.parent, ignore_errors=True)
(EV / "live-check.log").write_text("\n".join(log) + "\n", encoding="utf-8")

# 3) diff truoc/sau
L = ["# UI/UX truoc va sau (U01)", "", "Thay doi **chi them**, nam o `issue-tracker-agent`: `agent/traces.py` (moi), `agent/service.py` (+3 route, +1 import), `ui/index.html` (+1 khoi script, tab moi), `tests/test_traces.py` (moi, 6 test).", ""]
for name, cur in (("index.html", IT / "ui" / "index.html"), ("service.py", IT / "agent" / "service.py")):
    a = (HERE / "original" / name).read_text(encoding="utf-8").splitlines(); b = cur.read_text(encoding="utf-8").splitlines()
    d = list(difflib.unified_diff(a, b, "truoc/" + name, "sau/" + name, lineterm="", n=0))
    add = sum(1 for x in d if x.startswith("+") and not x.startswith("+++")); rem = sum(1 for x in d if x.startswith("-") and not x.startswith("---"))
    L += [f"## {name}: +{add} dong, -{rem} dong", "", "```diff"] + [x[:200] for x in d[:60]] + ["```", ""]
L += ["## Cach dung", "1. `python agents/U02_dashboard/build.py` de sinh data.json/events.json moi nhat.", "2. Khoi dong lai `issue-tracker-agent` (`start.ps1`) de co endpoint moi, mo tab **Thong ke agent**.", "3. Dat `TRACE_DATA_DIR` neu data nam o cho khac."]
(EV / "ui-before-after.md").write_text("\n".join(L) + "\n", encoding="utf-8")
