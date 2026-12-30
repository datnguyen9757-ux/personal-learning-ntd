/* Dashboard thong ke agent. Dung chung cho dashboard.html (doc lap) va tab trong issue-tracker-agent.
   renderDashboard(el, data, {getEvents(key)->Promise<events[]>}) ; chi dung innerHTML da escape, khong thu vien ngoai. */
(function (g) {
  const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const fmt = n => (n == null ? "" : Number(n).toLocaleString("vi-VN"));
  const COL = { ok: "#059669", partial: "#d97706", blocked: "#dc2626", failed: "#7f1d1d", unfinished: "#64748b" };
  const CSS = `.xd{font:14px system-ui,sans-serif;color:#1e293b;max-width:1280px;margin:0 auto;padding:12px}.xd h2{font-size:15px;margin:0 0 8px}.xd .c{background:#fff;border:1px solid #e5e9f0;border-radius:12px;padding:14px;margin-bottom:12px}
.xd .g{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}.xd .k{border:1px solid #e5e9f0;border-radius:10px;padding:10px;background:#fff}.xd .k b{display:block;font-size:20px}.xd .m{color:#64748b;font-size:12px}
.xd table{width:100%;border-collapse:collapse}.xd th{text-align:left;font-size:11px;text-transform:uppercase;color:#64748b;padding:6px;border-bottom:1px solid #e5e9f0;position:sticky;top:0;background:#fff}.xd td{padding:5px 6px;border-bottom:1px solid #f1f5f9;vertical-align:top;font-size:13px}
.xd tr.cl{cursor:pointer}.xd tr.cl:hover{background:#f8fafc}.xd .chip{padding:1px 8px;border-radius:99px;font-size:12px;color:#fff;white-space:nowrap}.xd code{background:#f1f5f9;padding:0 4px;border-radius:4px;font-size:12px}
.xd .bar{display:flex;align-items:center;gap:6px;margin:3px 0;font-size:12px}.xd .bar i{display:block;height:12px;border-radius:3px;background:#2563eb;min-width:2px}.xd .bar span.l{min-width:150px;max-width:150px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.xd .row{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:8px}.xd input,.xd select{font:inherit;border:1px solid #d5dbe5;border-radius:8px;padding:5px 9px;background:#fff}.xd button{font:inherit;border:1px solid #d5dbe5;border-radius:8px;padding:5px 10px;background:#fff;cursor:pointer}
.xd pre{background:#f8fafc;border:1px solid #e5e9f0;border-radius:8px;padding:8px;margin:4px 0;white-space:pre-wrap;word-break:break-all;font-size:12px;max-height:240px;overflow:auto}.xd .sc{max-height:360px;overflow:auto}.xd details{margin:2px 0}.xd summary{cursor:pointer;color:#2563eb;font-size:12px}
.xd .tl td.t{white-space:nowrap}.xd .ind{display:inline-block;width:0}`;
  const chip = s => `<span class="chip" style="background:${COL[s] || "#64748b"}">${esc(s)}</span>`;
  function bars(rows, lab, val, sub) {
    const mx = Math.max(1, ...rows.map(r => r[val] || 0));
    return rows.map(r => `<div class="bar"><span class="l" title="${esc(r[lab])}">${esc(r[lab])}</span><i style="width:${Math.max(2, (r[val] || 0) / mx * 55)}%"></i><b>${fmt(r[val])}</b>${sub ? `<span class="m">${esc(sub(r))}</span>` : ""}</div>`).join("") || '<span class="m">(trong)</span>';
  }
  function renderDashboard(el, data, opts) {
    opts = opts || {};
    if (!document.getElementById("xd-css")) { const s = document.createElement("style"); s.id = "xd-css"; s.textContent = CSS; document.head.appendChild(s); }
    const S = data.summary, st = S.status || {};
    const state = { src: "", status: "", q: "", dq: "" };
    const kpi = (t, v, sub) => `<div class="k"><span class="m">${t}</span><b>${v}</b>${sub ? `<span class="m">${sub}</span>` : ""}</div>`;
    function runsTable() {
      const q = state.q.toLowerCase();
      const rows = data.runs.filter(r => (!state.src || r.source === state.src) && (!state.status || r.status === state.status) && (!q || (r.trace_id + r.agent + r.stop_reason + r.tools.join(",")).toLowerCase().includes(q)));
      return `<div class="sc"><table><tr><th>trace_id</th><th>Agent</th><th>Nguon</th><th>Trang thai</th><th>Ly do dung</th><th>Luot</th><th>Token</th><th>Chi phi uoc tinh</th><th>Do tre ms</th><th>Tool</th><th>QD</th></tr>` +
        rows.slice(0, 400).map(r => `<tr class="cl" data-run="${esc(r.key)}"><td><code>${esc(r.trace_id)}</code>${r.parent_id ? ` <span class="m">&larr; ${esc(r.parent_id)}</span>` : ""}</td><td>${esc(r.agent)}</td><td class="m">${esc(r.source)}</td><td>${chip(r.status)}</td><td>${esc(r.stop_reason || "")}</td><td>${r.turns}</td><td>${fmt(r.tokens)}</td><td>${fmt(r.billed)}</td><td>${fmt(r.latency_ms)}</td><td class="m">${esc(r.tools.slice(0, 4).join(", "))}${r.tools.length > 4 ? "&hellip;" : ""}</td><td>${r.n_decisions}</td></tr>`).join("") +
        `</table></div><div class="m">${rows.length} run${rows.length > 400 ? " (hien 400 dau)" : ""}</div>`;
    }
    function decTable() {
      const q = state.dq.toLowerCase();
      const rows = data.decisions.filter(d => !q || (d.what + d.chosen + d.reason + d.agent).toLowerCase().includes(q));
      return `<div class="sc"><table><tr><th>Run</th><th>Agent</th><th>Giai doan</th><th>Quyet dinh</th><th>Da chon</th><th>Ly do</th><th>Token (cua so)</th></tr>` +
        rows.slice(0, 300).map(d => `<tr class="cl" data-run="${esc(d.run)}"><td><code>${esc(d.trace_id)}</code></td><td>${esc(d.agent)}</td><td>${esc(d.phase)}</td><td>${esc(d.what)}<details><summary>lua chon / bang chung</summary><pre>${esc(JSON.stringify({ options: d.options, evidence: d.evidence }, null, 1))}</pre></details></td><td><b>${esc(typeof d.chosen === "object" ? JSON.stringify(d.chosen) : d.chosen)}</b></td><td>${esc(d.reason)}</td><td>${fmt(d.tokens_window)}</td></tr>`).join("") +
        `</table></div><div class="m">${rows.length} quyet dinh. "Token (cua so)" = token model da dung tu quyet dinh truoc den quyet dinh nay trong cung run.</div>`;
    }
    el.innerHTML = `<div class="xd"><div class="c"><h2>Thong ke agent / subagent / orchestrator</h2><div class="m">Sinh luc ${esc(data.generated)} tu ${data.sources.length} nguon log: ${data.sources.map(esc).join(", ")}. Token la UOC TINH (~4 ky tu/token). Input/output da che bi mat.</div></div>
 <div class="g" style="margin-bottom:12px">${kpi("Run", fmt(S.runs), fmt(S.root_runs) + " goc")}${kpi("Token (dau ra+moi)", fmt(S.tokens))}${kpi("Chi phi uoc tinh", fmt(S.billed), "gom ngu canh gui di")}${kpi("Quyet dinh", fmt(S.decisions))}${kpi("Goi tool", fmt(S.tool_calls), fmt(S.blocked) + " bi chan")}${kpi("Retry", fmt(S.retries))}${kpi("Partial", fmt(st.partial || 0), "blocked " + (st.blocked || 0) + " / failed " + (st.failed || 0))}</div>
 <div class="g" style="grid-template-columns:1fr 1fr"><div class="c"><h2>Trang thai &amp; ly do dung</h2>${Object.entries(st).map(([k, v]) => `<div class="bar"><span class="l">${chip(k)}</span><i style="width:${Math.max(2, v / S.runs * 55)}%;background:${COL[k] || "#64748b"}"></i><b>${v}</b></div>`).join("")}<hr style="border:0;border-top:1px solid #e5e9f0">${bars(Object.entries(S.stops).map(([k, v]) => ({ k, v })), "k", "v")}</div>
 <div class="c"><h2>Token theo giai doan (chi phi uoc tinh)</h2>${bars(data.by_phase.slice(0, 14), "phase", "billed", r => `${fmt(r.tokens)} tok moi, ${r.turns} luot, ${r.runs} run`)}</div></div>
 <div class="g" style="grid-template-columns:1fr 1fr"><div class="c"><h2>Token theo agent</h2>${bars(data.by_agent.slice(0, 14), "agent", "billed", r => `${r.runs} run, ${fmt(r.tokens)} tok moi`)}</div>
 <div class="c"><h2>Tool</h2><table><tr><th>Tool</th><th>Goi</th><th>Loi</th><th>Chan</th><th>TB ms</th></tr>${data.tools.slice(0, 14).map(t => `<tr><td><code>${esc(t.tool)}</code></td><td>${t.calls}</td><td>${t.errors}</td><td>${t.blocked}</td><td>${t.avg_ms}</td></tr>`).join("")}</table></div></div>
 <div class="c"><h2>Quyet dinh cua agent / orchestrator</h2><div class="row"><input id="xd-dq" placeholder="Loc quyet dinh (vd guard, chia viec)" style="width:280px"></div><div id="xd-dec">${decTable()}</div></div>
 <div class="c"><h2>Cac lan chay</h2><div class="row"><select id="xd-src"><option value="">Moi nguon</option>${data.sources.map(s => `<option>${esc(s)}</option>`).join("")}</select><select id="xd-st"><option value="">Moi trang thai</option>${Object.keys(st).map(s => `<option>${esc(s)}</option>`).join("")}</select><input id="xd-q" placeholder="Tim trace_id / agent / tool" style="width:240px"></div><div id="xd-runs">${runsTable()}</div></div>
 <div class="c" id="xd-detail" style="display:none"></div></div>`;
    const $ = s => el.querySelector(s);
    const redo = () => { $("#xd-runs").innerHTML = runsTable(); $("#xd-dec").innerHTML = decTable(); };
    $("#xd-src").onchange = e => { state.src = e.target.value; redo(); };
    $("#xd-st").onchange = e => { state.status = e.target.value; redo(); };
    $("#xd-q").oninput = e => { state.q = e.target.value; $("#xd-runs").innerHTML = runsTable(); };
    $("#xd-dq").oninput = e => { state.dq = e.target.value; $("#xd-dec").innerHTML = decTable(); };
    el.addEventListener("click", e => { const tr = e.target.closest && e.target.closest("tr[data-run]"); if (tr && !e.target.closest("details")) openRun(tr.dataset.run); });
    async function openRun(key) {
      const r = data.runs.find(x => x.key === key); if (!r) return;
      const box = $("#xd-detail"); box.style.display = "block"; box.innerHTML = '<span class="m">Dang tai trace...</span>';
      const evs = opts.getEvents ? await opts.getEvents(key) : [];
      const kids = data.runs.filter(x => x.parent_id === r.trace_id && x.source === r.source);
      box.innerHTML = `<div class="row"><h2 style="margin:0">Trace <code>${esc(r.trace_id)}</code> ${chip(r.status)} ${esc(r.agent)}</h2><button id="xd-x">Dong</button></div>
 <div class="m">nguon ${esc(r.source)} &bull; ly do dung <b>${esc(r.stop_reason)}</b> &bull; ${r.turns} luot &bull; ${fmt(r.tokens)} token moi &bull; chi phi uoc tinh ${fmt(r.billed)} &bull; ${fmt(r.latency_ms)} ms${r.parent_id ? ` &bull; cha <code>${esc(r.parent_id)}</code>` : ""}</div>
 ${kids.length ? `<div class="m">Subagent/worker con: ${kids.map(k => `<a href="#" data-k="${esc(k.key)}"><code>${esc(k.trace_id)}</code> ${esc(k.agent)}</a>`).join(", ")}</div>` : ""}
 <div class="sc" style="max-height:480px"><table class="tl"><tr><th>ts</th><th>Su kien</th><th>Giai doan</th><th>Tool / quyet dinh</th><th>Token</th><th>ms</th><th>Input / Output</th></tr>${evs.map(e => {
        const what = e.type === "decision" ? `<b>${esc(e.what)}</b> &rarr; ${esc(typeof e.chosen === "object" ? JSON.stringify(e.chosen) : e.chosen)}<div class="m">${esc(e.reason)}</div>` : esc(e.tool || e.name || e.reason || e.label || "");
        const io = (e.input != null || e.output != null) ? `<details><summary>xem</summary>${e.input != null ? "<pre>IN: " + esc(e.input) + "</pre>" : ""}${e.output != null ? "<pre>OUT: " + esc(e.output) + "</pre>" : ""}</details>` : "";
        return `<tr><td class="t m">${e.ts}</td><td>${esc(e.type)}${e.blocked ? ' <span class="chip" style="background:#dc2626">chan</span>' : ""}${e.error ? ` <span class="m">${esc(e.error)}</span>` : ""}</td><td class="m">${esc(e.phase)}</td><td>${what}</td><td>${e.tokens != null ? fmt(e.tokens) + (e.ctx_tokens ? ` <span class="m">(ctx ${fmt(e.ctx_tokens)})</span>` : "") : ""}</td><td>${e.latency_ms != null ? e.latency_ms : ""}</td><td>${io}</td></tr>`;
      }).join("")}</table></div>`;
      box.querySelector("#xd-x").onclick = () => { box.style.display = "none"; };
      box.querySelectorAll("a[data-k]").forEach(a => a.onclick = ev => { ev.preventDefault(); openRun(a.dataset.k); });
      box.scrollIntoView && box.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
    return { openRun };
  }
  g.renderDashboard = renderDashboard;
})(typeof window !== "undefined" ? window : globalThis);
