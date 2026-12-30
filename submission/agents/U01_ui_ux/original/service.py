"""Agent service: webhook receiver + poller + worker + management API + UI. Binds to loopback; management API needs UI_TOKEN."""
import hashlib, hmac, json, os, re, secrets, shutil, threading, time
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv, set_key
from fastapi import Body, Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from . import mcpclient, paths, policy, runner, store
from . import logs
from .logs import log

load_dotenv(paths.ENV)
if not os.getenv("UI_TOKEN"):  # first start: generate and keep in .env (never printed to logs)
    tok = secrets.token_urlsafe(24); paths.ENV.touch(); set_key(str(paths.ENV), "UI_TOKEN", tok); os.environ["UI_TOKEN"] = tok
_wake = threading.Event(); _stop = threading.Event()


def settings() -> dict: return runner.settings()


def enqueue(issue_id: int, source: str) -> int | None:
    if store.q("SELECT 1 FROM runs WHERE issue_id=? AND status IN ('queued','running','paused')", issue_id): return None
    rid = store.x("INSERT INTO runs(issue_id,source,status,created) VALUES(?,?,?,?)", issue_id, source, "queued", store.now()); log("queue", "INFO", f"xếp hàng run #{rid} cho issue #{issue_id} ({source})", rid); _wake.set(); return rid


def worker():
    running: set[int] = set(); lock = threading.Lock()
    def go(rid):
        try: runner.run_issue(rid)
        finally:
            with lock: running.discard(rid)
            _wake.set()
    while not _stop.is_set():
        st = settings()
        if st["enabled"] and not st["paused"]:
            with lock: free = st["max_concurrency"] - len(running)
            for r in (store.q("SELECT id FROM runs WHERE status='queued' ORDER BY id LIMIT ?", free) if free > 0 else []):
                with lock: running.add(r["id"])
                threading.Thread(target=go, args=(r["id"],), daemon=True, name=f"run-{r['id']}").start()
        _wake.wait(2); _wake.clear()


def poller():
    """Safety net for missed webhooks: asks the web app (through the MCP server) for open issues that have no run yet."""
    while not _stop.is_set():
        st = settings()
        try:
            if st["enabled"] and not st["paused"]:
                d = mcpclient.call_tool("webapp-ops", "list_issues", {"status": "open", "limit": 50})
                items = d.get("items", [])
                cur = store.kv_get("cursor")
                if cur is None:  # first start: don't triage history unless asked
                    cur = 0 if st.get("triage_existing_on_first_start") else max([i["id"] for i in items] + [d.get("max_id", 0)] or [0]); store.kv_set("cursor", cur)
                for i in sorted(items, key=lambda i: i["id"]):
                    if i["id"] > cur and not store.q("SELECT 1 FROM runs WHERE issue_id=?", i["id"]) and i.get("notes_count", 0) == 0: enqueue(i["id"], "poll")
                    cur = max(cur, i["id"])
                store.kv_set("cursor", cur); store.kv_set("webapp_ok", {"ok": True, "ts": time.time()})
        except Exception as e:  # noqa
            store.kv_set("webapp_ok", {"ok": False, "ts": time.time(), "error": str(e)[:300]}); log("poller", "ERROR", f"không đọc được web app qua MCP: {str(e)[:300]}")
        _stop.wait(max(10, settings().get("poll_interval_s", 60)))


@asynccontextmanager
async def lifespan(_):
    for s in ("RUN_LOGS",): getattr(paths, s).mkdir(parents=True, exist_ok=True)
    logs.setup_service(); logs.purge(); log("service", "INFO", "service khởi động")
    store.x("UPDATE runs SET status='failed', error='Service khởi động lại khi đang chạy', finished=? WHERE status IN ('running','paused')", store.now())
    store.x("UPDATE approvals SET status='expired' WHERE status='pending'")
    for f in (worker, poller): threading.Thread(target=f, daemon=True, name=f.__name__).start()
    yield; log("service", "INFO", "service dừng"); _stop.set()

app = FastAPI(title="Issue Tracker Agent", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


def auth(x_agent_token: str = Header("")):
    if not hmac.compare_digest(x_agent_token.encode(), os.environ["UI_TOKEN"].encode()): raise HTTPException(401, "Sai token.")


@app.middleware("http")
async def host_guard(request: Request, call_next):  # DNS-rebinding guard: only loopback host names
    if request.headers.get("host", "").split(":")[0] not in ("127.0.0.1", "localhost", "[::1]"): return JSONResponse({"detail": "bad host"}, 403)
    return await call_next(request)


QUIET = ("/api/logs", "/api/status", "/api/runs", "/api/approvals", "/api/decisions", "/api/agents", "/api/stream")


@app.middleware("http")
async def audit(request: Request, call_next):
    """Log every UI/API call (who changed settings, prompts, skills, MCP, permissions, approvals). Polled GETs are skipped."""
    t0 = time.perf_counter(); status = 500
    try:
        resp = await call_next(request); status = resp.status_code; return resp
    finally:
        p = request.url.path
        if (request.method != "GET" or not p.startswith(QUIET)) and (p.startswith("/api") or p.startswith("/hooks")) and not (request.method == "GET" and p == "/"):
            log("ui-api", "INFO" if status < 400 else "WARNING", f"{request.method} {p} -> {status} ({int((time.perf_counter() - t0) * 1000)}ms)", data={"ip": request.client.host if request.client else None})


@app.post("/hooks/issue", status_code=202)
async def hook(request: Request):
    body = await request.body(); sec = os.getenv("HOOK_SECRET", "")
    if not sec: raise HTTPException(503, "HOOK_SECRET chưa cấu hình.")
    if not hmac.compare_digest(request.headers.get("x-signature", ""), "sha256=" + hmac.new(sec.encode(), body, hashlib.sha256).hexdigest()):
        log("webhook", "WARNING", "webhook bị từ chối: chữ ký sai", data={"ip": request.client.host if request.client else None}); raise HTTPException(401, "Chữ ký sai.")
    try: iid = int(json.loads(body)["issue"]["id"])  # only the id is used; the agent re-reads everything through MCP
    except Exception: raise HTTPException(422, "payload không hợp lệ")  # noqa
    log("webhook", "INFO", f"nhận webhook issue #{iid}"); return {"queued": enqueue(iid, "webhook")}


A = [Depends(auth)]
NAME = re.compile(r"^[a-z0-9][a-z0-9\-]{0,60}$")


@app.get("/api/status", dependencies=A)
def status():
    return dict(settings=settings(), webapp=store.kv_get("webapp_ok"), cursor=store.kv_get("cursor"), pending_approvals=len(store.q("SELECT 1 FROM approvals WHERE status='pending'")),
                counts={r["status"]: r["n"] for r in store.q("SELECT status, COUNT(*) n FROM runs GROUP BY status")}, cost_total=(store.q("SELECT SUM(cost_usd) c FROM runs")[0]["c"] or 0))


@app.get("/api/settings", dependencies=A)
def get_settings(): return settings()


@app.put("/api/settings", dependencies=A)
def put_settings(b: dict = Body(...)):
    cur = settings(); t = {"enabled": bool, "paused": bool, "model": str, "max_concurrency": int, "timeout_s": int, "poll_interval_s": int, "triage_existing_on_first_start": bool,
                           "repo_path": str, "prompt_file": str, "approval_timeout_s": int}
    for k, v in b.items():
        if k not in t or not isinstance(v, t[k]): raise HTTPException(422, f"Trường không hợp lệ: {k}")
        cur[k] = v
    if not 1 <= cur["max_concurrency"] <= 5 or not 30 <= cur["timeout_s"] <= 1800 or not 10 <= cur["poll_interval_s"] <= 3600: raise HTTPException(422, "Giá trị ngoài phạm vi.")
    if not Path(cur["repo_path"]).is_dir(): raise HTTPException(422, "repo_path không tồn tại.")
    if not (paths.PROMPTS / cur["prompt_file"]).is_file(): raise HTTPException(422, "prompt_file không tồn tại.")
    paths.SETTINGS.write_text(json.dumps(cur, indent=2, ensure_ascii=False), encoding="utf8"); _wake.set(); return cur


@app.get("/api/runs", dependencies=A)
def runs(limit: int = 100): return store.q("SELECT * FROM runs ORDER BY id DESC LIMIT ?", min(limit, 500))


@app.get("/api/runs/{rid}", dependencies=A)
def run_detail(rid: int):
    r = store.q("SELECT * FROM runs WHERE id=?", rid)
    if not r: raise HTTPException(404)
    rd = lambda n: (paths.RUN_LOGS / f"{rid}.{n}").read_text(encoding="utf8", errors="replace")[-8000:] if (paths.RUN_LOGS / f"{rid}.{n}").exists() else ""  # noqa: E731
    return dict(run=r[0], decisions=store.q("SELECT * FROM decisions WHERE run_id=? ORDER BY id", rid), approvals=store.q("SELECT * FROM approvals WHERE run_id=? ORDER BY id", rid), stdout=rd("out.json"), stderr=rd("err.txt"))


# ---- agents: live view + Stop / Pause / Resume (an "agent" is one running `claude` process = one run)
ACTIVE = ("queued", "running", "paused")


@app.get("/api/agents", dependencies=A)
def agents():
    rows = store.q("SELECT id, issue_id, source, status, created, started, pid, last_event, heartbeat FROM runs WHERE status IN ('queued','running','paused') ORDER BY id")
    return dict(items=[dict(r, kind="triage", elapsed=(time.time() - r["started"]) if r["started"] else 0, live=runner.is_live(r["id"])) for r in rows], paused_all=bool(settings()["paused"]))


def _control(rid: int, action: str) -> dict:
    r = store.q("SELECT status FROM runs WHERE id=?", rid)
    if not r: raise HTTPException(404, "Không có lượt chạy này.")
    if r[0]["status"] == "queued" and action == "stop":  # not started yet: just cancel it
        store.x("UPDATE runs SET status='stopped', finished=?, error='Admin đã hủy khi đang chờ.' WHERE id=? AND status='queued'", store.now(), rid); log("runner", "WARNING", f"run #{rid}: admin hủy khi đang xếp hàng", rid); return {"status": "stopped"}
    if not runner.control(rid, action): raise HTTPException(409, f"Không thể {action}: lượt chạy không ở trạng thái phù hợp ({r[0]['status']}).")
    return {"status": store.q("SELECT status FROM runs WHERE id=?", rid)[0]["status"]}


@app.post("/api/runs/{rid}/{action}", dependencies=A)
def run_control(rid: int, action: str):
    if action not in ("stop", "pause", "resume"): raise HTTPException(404)
    return _control(rid, action)


@app.post("/api/agents/all/{action}", dependencies=A)
def agents_all(action: str):
    """Kill-switch style bulk control. pause/resume also flip the global flag so no new agent starts while paused."""
    if action not in ("stop", "pause", "resume"): raise HTTPException(404)
    if action in ("pause", "resume"):
        cur = settings(); cur["paused"] = action == "pause"; paths.SETTINGS.write_text(json.dumps(cur, indent=2, ensure_ascii=False), encoding="utf8")
    if action == "stop":  # stop everything and take the global pause so the queue does not refill straight away
        cur = settings(); cur["paused"] = True; paths.SETTINGS.write_text(json.dumps(cur, indent=2, ensure_ascii=False), encoding="utf8")
    done = []
    for r in store.q("SELECT id, status FROM runs WHERE status IN ('queued','running','paused') ORDER BY id"):
        try: _control(r["id"], action); done.append(r["id"])
        except HTTPException: pass
    log("service", "WARNING", f"admin: {action} tất cả agent -> {done}"); _wake.set(); return {"affected": done}


@app.get("/api/stream", dependencies=A)
def stream(after_id: int = 0, run_id: int = 0, level: str = ""):
    """Server-sent events: new log rows as they are written. The UI reads it with fetch() so it can send the X-Agent-Token header."""
    mn = logs.LEVELS.index(level) if level in logs.LEVELS else 0

    def gen():
        last, idle = after_id, 0
        while not _stop.is_set():
            w, a = ["id>?"], [last]
            if run_id: w.append("run_id=?"); a.append(run_id)
            rows = store.q(f"SELECT * FROM logs WHERE {' AND '.join(w)} ORDER BY id LIMIT 200", *a)
            for x in rows:
                last = x["id"]
                if logs.LEVELS.index(x["level"]) >= mn if x["level"] in logs.LEVELS else True: yield f"data: {json.dumps(x, ensure_ascii=False)}\n\n"
            idle = 0 if rows else idle + 1
            if idle and idle % 15 == 0: yield ": keepalive\n\n"  # also makes a closed connection fail fast
            if not rows: time.sleep(1)
    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.post("/api/chat", dependencies=A)
def chat_api(b: dict = Body(...)):
    from . import chat
    try: return chat.ask(str(b.get("question", "")), b.get("history"))
    except ValueError as e: raise HTTPException(422, str(e))
    except TimeoutError as e: raise HTTPException(504, str(e))
    except Exception as e: raise HTTPException(502, f"Không chạy được chat: {str(e)[:300]}")  # noqa


@app.get("/api/chats", dependencies=A)
def chats(limit: int = 50): return store.q("SELECT id, ts, question, tools, cost_usd, error FROM chats ORDER BY id DESC LIMIT ?", min(limit, 200))


@app.post("/api/trigger/{issue_id}", dependencies=A)
def trigger(issue_id: int):
    rid = enqueue(issue_id, "manual")
    if rid is None: raise HTTPException(409, "Issue này đang có lượt chạy.")
    return {"run_id": rid}


# ---- permissions + approvals
@app.get("/api/permissions", dependencies=A)
def get_perm(): return policy.load()


@app.put("/api/permissions", dependencies=A)
def put_perm(b: dict = Body(...)):
    try: policy.save(b)
    except ValueError as e: raise HTTPException(422, str(e))
    return policy.load()


@app.post("/api/permissions/check", dependencies=A)
def check_perm(b: dict = Body(...)):
    d, r = policy.decide(str(b.get("tool", "")), b.get("input") or {}); return {"decision": d, "rule": r}


@app.get("/api/approvals", dependencies=A)
def approvals(status: str = ""): return store.q("SELECT * FROM approvals " + ("WHERE status=? " if status else "") + "ORDER BY id DESC LIMIT 100", *([status] if status else []))


@app.post("/api/approvals/{aid}/{verdict}", dependencies=A)
def decide(aid: int, verdict: str):
    if verdict not in ("approve", "deny"): raise HTTPException(404)
    store.x("UPDATE approvals SET status=?, decided=?, decided_by='ui' WHERE id=? AND status='pending'", "approved" if verdict == "approve" else "denied", store.now(), aid)
    return store.q("SELECT * FROM approvals WHERE id=?", aid)[0]


@app.get("/api/decisions", dependencies=A)
def decisions(limit: int = 200): return store.q("SELECT * FROM decisions ORDER BY id DESC LIMIT ?", min(limit, 1000))


# ---- prompts
@app.get("/api/prompts", dependencies=A)
def prompts(): return sorted(p.name for p in paths.PROMPTS.glob("*.md"))


def _pname(n):
    if not re.fullmatch(r"[\w\-]{1,60}\.md", n): raise HTTPException(422, "Tên file prompt phải dạng ten.md")
    return paths.PROMPTS / n


@app.get("/api/prompts/{name}", dependencies=A)
def get_prompt(name: str):
    p = _pname(name)
    if not p.exists(): raise HTTPException(404)
    return dict(name=name, text=p.read_text(encoding="utf8"), history=sorted(h.name for h in paths.PROMPT_HISTORY.glob(f"{name}.*"))[-20:] if paths.PROMPT_HISTORY.exists() else [])


@app.put("/api/prompts/{name}", dependencies=A)
def put_prompt(name: str, b: dict = Body(...)):
    p = _pname(name); text = b.get("text", "")
    if not isinstance(text, str) or not text.strip() or len(text) > 20000: raise HTTPException(422, "Prompt rỗng hoặc quá dài.")
    if p.exists(): paths.PROMPT_HISTORY.mkdir(parents=True, exist_ok=True); shutil.copy(p, paths.PROMPT_HISTORY / f"{name}.{datetime.now():%Y%m%d-%H%M%S}")
    p.write_text(text, encoding="utf8"); return {"ok": True}


@app.get("/api/prompts/{name}/history/{h}", dependencies=A)
def prompt_hist(name: str, h: str):
    f = paths.PROMPT_HISTORY / h
    if not h.startswith(name + ".") or not f.is_file() or "/" in h or "\\" in h: raise HTTPException(404)
    return {"text": f.read_text(encoding="utf8")}


# ---- skills
def _skill_dirs():
    out = []
    for base, on in ((paths.SKILLS, True), (paths.SKILLS_OFF, False)):
        if base.exists(): out += [(d, on) for d in sorted(base.iterdir()) if (d / "SKILL.md").is_file()]
    return out


@app.get("/api/skills", dependencies=A)
def skills():
    res = []
    for d, on in _skill_dirs():
        t = (d / "SKILL.md").read_text(encoding="utf8"); m = re.search(r"^description:\s*(.+)$", t, re.M)
        res.append(dict(name=d.name, enabled=on, description=(m.group(1) if m else "")[:300]))
    return res


def _skill(name):
    if not NAME.match(name): raise HTTPException(422, "Tên skill: chữ thường, số, gạch ngang.")
    for d, on in _skill_dirs():
        if d.name == name: return d, on
    return None, None


@app.get("/api/skills/{name}", dependencies=A)
def get_skill(name: str):
    d, on = _skill(name)
    if not d: raise HTTPException(404)
    return dict(name=name, enabled=on, text=(d / "SKILL.md").read_text(encoding="utf8"))


@app.put("/api/skills/{name}", dependencies=A)
def put_skill(name: str, b: dict = Body(...)):
    text = b.get("text", "")
    if not isinstance(text, str) or not re.match(r"^---\s*\nname:\s*" + re.escape(name) + r"\s*\ndescription:\s*\S", text) or len(text) > 20000:
        raise HTTPException(422, f"SKILL.md phải bắt đầu bằng front-matter có 'name: {name}' và 'description: ...'.")
    d, on = _skill(name); d = d or paths.SKILLS_OFF / name  # new skills start DISABLED (least privilege) until explicitly enabled
    d.mkdir(parents=True, exist_ok=True); (d / "SKILL.md").write_text(text, encoding="utf8"); return {"ok": True}


@app.post("/api/skills/{name}/{action}", dependencies=A)
def toggle_skill(name: str, action: str):
    d, on = _skill(name)
    if not d: raise HTTPException(404)
    if action == "enable" and not on: paths.SKILLS.mkdir(parents=True, exist_ok=True); shutil.move(str(d), str(paths.SKILLS / name))
    elif action == "disable" and on: paths.SKILLS_OFF.mkdir(parents=True, exist_ok=True); shutil.move(str(d), str(paths.SKILLS_OFF / name))
    elif action == "delete": shutil.rmtree(d)
    elif action not in ("enable", "disable"): raise HTTPException(404)
    return {"ok": True}


# ---- MCP
@app.get("/api/mcp", dependencies=A)
def get_mcp(): return dict(text=paths.MCP_JSON.read_text(encoding="utf8"), reserved=["agent-guard"], required=["webapp-ops"])


@app.put("/api/mcp", dependencies=A)
def put_mcp(b: dict = Body(...)):
    try:
        d = json.loads(b.get("text", "")); sv = d["mcpServers"]; assert isinstance(sv, dict)
    except Exception: raise HTTPException(422, "JSON không hợp lệ: cần {\"mcpServers\": {...}}")  # noqa
    if "agent-guard" in sv: raise HTTPException(422, "'agent-guard' là tên dành riêng (cổng duyệt quyền), không được khai báo.")
    if "webapp-ops" not in sv: raise HTTPException(422, "Thiếu 'webapp-ops': đây là cổng duy nhất tới web app.")
    for n, s in sv.items():
        if not re.fullmatch(r"[\w\-]{1,40}", n) or not (s.get("command") or s.get("url")): raise HTTPException(422, f"Server '{n}' cần tên hợp lệ và 'command' hoặc 'url'.")
    paths.MCP_JSON.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf8"); return {"ok": True, "note": "Tool của server mới bị deny cho tới khi bạn thêm luật trong tab Quyền."}


@app.post("/api/mcp/{name}/tools", dependencies=A)
def mcp_tools(name: str):
    try: tools = mcpclient.list_tools(name)
    except KeyError: raise HTTPException(404, "Không có server này.")  # noqa
    except Exception as e: raise HTTPException(502, f"{type(e).__name__}: {e}"[:400])  # noqa
    return [dict(t, full=f"mcp__{name}__{t['name']}", decision=policy.decide(f"mcp__{name}__{t['name']}")[0]) for t in tools]


@app.post("/api/jobs/stop", dependencies=A)
def stop_sync_job():
    """Admin bấm 'Dừng job' trên UI: gọi tool stop_sync_job của MCP cam-ranh-ops (chỉ dừng, không xoá lịch sử đồng bộ)."""
    try: d = mcpclient.call_tool("cam-ranh-ops", "stop_sync_job", {}, timeout=20)
    except KeyError: raise HTTPException(404, "Chưa khai báo MCP 'cam-ranh-ops' trong tab MCP.")  # noqa
    except Exception as e: raise HTTPException(502, f"{type(e).__name__}: {e}"[:400])  # noqa
    log("service", "WARNING", f"admin yêu cầu dừng job đồng bộ -> {json.dumps(d, ensure_ascii=False)[:200]}")
    return d


@app.post("/api/webapp/test", dependencies=A)
def webapp_test():
    try: d = mcpclient.call_tool("webapp-ops", "list_issues", {"status": "", "limit": 1}); return {"ok": True, "total_issues": d.get("total")}
    except Exception as e: return {"ok": False, "error": f"{type(e).__name__}: {e}"[:400]}


@app.get("/api/logs", dependencies=A)
def get_logs(source: str = "", level: str = "", q: str = "", run_id: int = 0, before_id: int = 0, limit: int = 200):
    w, a = ["1=1"], []
    if source: w.append("source LIKE ?"); a.append(source + "%")
    if level:
        if level not in logs.LEVELS: raise HTTPException(422, "level không hợp lệ")
        w.append("level IN (" + ",".join("?" * len(logs.LEVELS[logs.LEVELS.index(level):])) + ")"); a += logs.LEVELS[logs.LEVELS.index(level):]  # this level and above
    if q: w.append("(msg LIKE ? OR data LIKE ?)"); a += [f"%{q}%"] * 2
    if run_id: w.append("run_id=?"); a.append(run_id)
    if before_id: w.append("id<?"); a.append(before_id)
    rows = store.q(f"SELECT * FROM logs WHERE {' AND '.join(w)} ORDER BY id DESC LIMIT ?", *a, min(max(limit, 1), 1000))
    return dict(items=rows, sources=[r["source"] for r in store.q("SELECT DISTINCT source FROM logs ORDER BY source")], file=str(logs.JSONL))


@app.get("/api/logs/download", dependencies=A)
def dl_logs():
    if not logs.JSONL.exists(): raise HTTPException(404, "Chưa có log.")
    return FileResponse(logs.JSONL, filename="agent.jsonl", media_type="application/x-ndjson")


ui = paths.ROOT / "ui"


@app.get("/")
def index(): return FileResponse(ui / "index.html")
