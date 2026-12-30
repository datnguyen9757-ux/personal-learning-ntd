// Chay dashboard.js voi DOM gia (khong can trinh duyet) de kiem tra render + drill-down.
const fs = require("fs"), vm = require("vm"), path = require("path");
const here = __dirname, data = JSON.parse(fs.readFileSync(path.join(here, "data.json"), "utf8")), events = JSON.parse(fs.readFileSync(path.join(here, "events.json"), "utf8"));
const nodes = {};
const stub = name => nodes[name] || (nodes[name] = { name, style: {}, innerHTML: "", dataset: {}, onclick: null, onchange: null, oninput: null, querySelector(s) { return stub(s); }, querySelectorAll() { return []; }, scrollIntoView() {} });
const el = { _h: "", set innerHTML(v) { this._h = v; }, get innerHTML() { return this._h; }, querySelector: s => stub(s), addEventListener() {} };
const ctx = { document: { getElementById: () => null, createElement: () => ({}), head: { appendChild() {} } }, console };
ctx.globalThis = ctx; vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.join(here, "dashboard.js"), "utf8"), ctx);
const api = ctx.renderDashboard(el, data, { getEvents: k => Promise.resolve(events[k] || []) });
const out = { html_len: el.innerHTML.length, has_runs_kpi: el.innerHTML.includes(String(data.summary.runs)), trace_ids_shown: data.runs.slice(0, 5).every(r => el.innerHTML.includes(r.trace_id)),
  has_partial_chip: el.innerHTML.includes(">partial<"), has_decision_table: el.innerHTML.includes("Quyet dinh cua agent"), xss_escaped: !/<script>alert/.test(el.innerHTML) };
const run = data.runs.find(r => r.status === "blocked") || data.runs[0];
api.openRun(run.key).then(() => {
  const d = stub("#xd-detail").innerHTML;
  out.detail_has_trace = d.includes(run.trace_id); out.detail_has_events = d.includes("llm_turn") || d.includes("tool_call"); out.detail_has_input_output = d.includes("IN: ") || d.includes("OUT: ");
  out.detail_has_stop = d.includes(run.stop_reason);
  console.log(JSON.stringify(out));
});
