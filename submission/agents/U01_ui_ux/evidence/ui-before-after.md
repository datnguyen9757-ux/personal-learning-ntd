# UI/UX truoc va sau (U01)

Thay doi **chi them**, nam o `issue-tracker-agent`: `agent/traces.py` (moi), `agent/service.py` (+3 route, +1 import), `ui/index.html` (+1 khoi script, tab moi), `tests/test_traces.py` (moi, 6 test).

## index.html: +10 dong, -0 dong

```diff
--- truoc/index.html
+++ sau/index.html
@@ -133,0 +134,10 @@
+// --- Tab "Thống kê agent": trace_id, lý do dừng, trạng thái partial, token theo giai đoạn, quyết định, xem input/output từng bước (dữ liệu chỉ đọc từ /api/traces)
+TABS.traces="Thống kê agent";
+VIEWS.traces=async function(){
+ $("#app").innerHTML='<div class="card"><span class="m">Đang tải thống kê…</span></div>';
+ try{
+  if(!window.renderDashboard){await new Promise((ok,no)=>{const s=document.createElement("script");s.src="/ui/dashboard.js";s.onload=ok;s.onerror=()=>no(new Error("Không tải được /ui/dashboard.js"));
+  const d=await api("/traces");
+  $("#app").innerHTML='<div id="trc"></div>';
+  window.renderDashboard($("#trc"),d,{getEvents:k=>api("/traces/"+encodeURIComponent(k))});
+ }catch(e){$("#app").innerHTML=`<div class="card"><h2>Thống kê agent</h2><p class="err">${esc(e.message)}</p><p class="m">Chạy <code>python agents/U02_dashboard/build.py</code> (hoặc đặt biến môi trư
```

## service.py: +22 dong, -1 dong

```diff
--- truoc/service.py
+++ sau/service.py
@@ -9 +9 @@
-from . import mcpclient, paths, policy, runner, store
+from . import mcpclient, paths, policy, runner, store, traces
@@ -409,0 +410,21 @@
+@app.get("/ui/dashboard.js")                      # ma giao dien tinh, khong chua bi mat
+def dashboard_js():
+    p = traces.script()
+    if not p: raise HTTPException(404, "Chua co dashboard.js (chay build.py trong U02_dashboard, hoac dat TRACE_DATA_DIR).")
+    return FileResponse(p, media_type="application/javascript")
+
+
+@app.get("/api/traces", dependencies=A)
+def api_traces():
+    d = traces.summary()
+    if d is None: raise HTTPException(404, "Chua co data.json (chay build.py trong U02_dashboard, hoac dat TRACE_DATA_DIR).")
+    return d
+
+
+@app.get("/api/traces/{key}", dependencies=A)
+def api_trace_events(key: str):
+    ev = traces.events(key)
+    if ev is None: raise HTTPException(404, "Khong co trace nay.")
+    return ev
+
+
```

## Cach dung
1. `python agents/U02_dashboard/build.py` de sinh data.json/events.json moi nhat.
2. Khoi dong lai `issue-tracker-agent` (`start.ps1`) de co endpoint moi, mo tab **Thong ke agent**.
3. Dat `TRACE_DATA_DIR` neu data nam o cho khac.
