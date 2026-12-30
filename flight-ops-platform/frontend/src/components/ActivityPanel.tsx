import { useEffect, useMemo, useRef, useState } from "react";
import { get } from "../api";

type Ev = { seq: number; ts: string; kind: string; status: string; title: string; detail?: string; user?: string; http?: number; ms?: number; tokens?: number; span?: number; agent?: string; trace_id?: string; minor?: boolean; path?: string };
type Act = { span: number; kind: string; title: string; ts: string; running_s: number; detail?: string };

const KIND: Record<string, [string, string]> = {
  request: ["API", "bg-blue-50 text-blue-700 ring-blue-200"], ui: ["UI", "bg-slate-100 text-slate-700 ring-slate-300"], job: ["Job", "bg-violet-50 text-violet-700 ring-violet-200"],
  log: ["Log", "bg-slate-50 text-slate-500 ring-slate-200"], agent: ["Agent", "bg-emerald-50 text-emerald-700 ring-emerald-200"], tool: ["Tool", "bg-amber-50 text-amber-800 ring-amber-200"],
  decision: ["Quyết định", "bg-pink-50 text-pink-700 ring-pink-200"], skill: ["Skill", "bg-cyan-50 text-cyan-700 ring-cyan-200"], system: ["Hệ thống", "bg-slate-50 text-slate-500 ring-slate-200"],
};
const dot = (s: string) => (s === "error" ? "bg-red-500" : s === "warn" ? "bg-amber-500" : s === "ok" ? "bg-emerald-500" : s === "start" ? "bg-blue-500 animate-pulse" : "bg-slate-300");
const hms = (ts: string) => ts.slice(11, 19);
const MAX = 250;

/** Khung bên phải: app đang làm gì (thao tác admin, job nền, log server, agent/tool/quyết định). Poll /api/admin/live mỗi giây; không gia hạn phiên. */
export default function ActivityPanel({ onHide }: { onHide: () => void }) {
  const [evs, setEvs] = useState<Ev[]>([]); const [act, setAct] = useState<Act[]>([]); const [err, setErr] = useState("");
  const [minor, setMinor] = useState(false); const [paused, setPaused] = useState(false); const [open, setOpen] = useState<number | null>(null); const [now, setNow] = useState(Date.now());
  const seq = useRef(0); const t0 = useRef(Date.now()); const lastOk = useRef(Date.now());
  useEffect(() => {
    if (paused) return; let dead = false;
    const tick = async () => {
      if (document.hidden) return;
      try {
        const r = await get<{ seq: number; events: Ev[]; active: Act[] }>("/admin/live", { since: seq.current });
        if (dead) return; setErr(""); lastOk.current = Date.now();
        if (r.seq < seq.current) { seq.current = 0; setEvs([]); }                               // server khởi động lại: bus bắt đầu từ đầu
        if (r.events.length) { seq.current = r.seq; setEvs((o) => [...o, ...r.events].slice(-MAX)); }
        setAct(r.active); t0.current = Date.now();
      } catch (e: any) { if (!dead) setErr(e.message || "Mất kết nối"); }
    };
    tick(); const a = setInterval(tick, 1000), b = setInterval(() => setNow(Date.now()), 500);
    return () => { dead = true; clearInterval(a); clearInterval(b); };
  }, [paused]);
  const ended = useMemo(() => new Set(evs.filter((e) => e.span && e.status !== "start").map((e) => e.span)), [evs]);
  const rows = useMemo(() => evs.filter((e) => !(e.status === "start" && ended.has(e.span))).filter((e) => minor || !e.minor).reverse(), [evs, ended, minor]);
  const el = (a: Act) => (a.running_s + (now - t0.current) / 1000).toFixed(0);
  return (
    <aside aria-label="Hoạt động trực tiếp" className="hidden xl:flex flex-col w-[340px] shrink-0 sticky top-0 h-screen border-l border-slate-200 bg-white/90 backdrop-blur">
      <div className="px-4 py-3 border-b border-slate-200 flex items-center gap-2">
        <span className={`w-2.5 h-2.5 rounded-full ${err ? "bg-red-500" : paused ? "bg-slate-400" : "bg-emerald-500 animate-pulse"}`} />
        <div className="font-semibold text-sm flex-1">Hoạt động trực tiếp<div className="text-[11px] font-normal text-slate-500">{err ? `Mất kết nối: ${err}` : paused ? "Đã tạm dừng" : "App đang làm gì, chạy gì"}</div></div>
        <button className="text-xs text-slate-500 hover:text-slate-800" onClick={() => setPaused(!paused)} aria-pressed={paused}>{paused ? "Tiếp tục" : "Tạm dừng"}</button>
        <button className="text-xs text-slate-500 hover:text-slate-800" onClick={() => { setEvs([]); }} title="Xóa danh sách đang hiển thị (không xóa log)">Xóa</button>
        <button className="text-xs text-slate-500 hover:text-slate-800" onClick={onHide} aria-label="Ẩn khung hoạt động">✕</button>
      </div>
      <div className="px-4 py-2 border-b border-slate-100">
        <div className="text-xs font-semibold text-slate-600 mb-1">Đang chạy ({act.length})</div>
        {act.length === 0 ? <div className="text-xs text-slate-400">Không có việc nào đang chạy.</div> : (
          <ul className="space-y-1.5">{act.map((a) => (
            <li key={a.span} className="rounded-lg bg-blue-50/70 ring-1 ring-blue-100 px-2.5 py-1.5">
              <div className="flex items-center gap-2 text-[13px]"><span className="w-3 h-3 border-2 border-blue-500 border-t-transparent rounded-full animate-spin shrink-0" /><span className="flex-1 min-w-0 truncate" title={a.title}>{a.title}</span><span className="tabular-nums text-xs text-slate-500">{el(a)}s</span></div>
              {a.detail && <div className="text-[11px] text-slate-500 truncate pl-5" title={a.detail}>{a.detail}</div>}
            </li>))}</ul>)}
      </div>
      <div className="px-4 py-1.5 flex items-center gap-3 text-xs text-slate-500 border-b border-slate-100">
        <label className="flex items-center gap-1"><input type="checkbox" checked={minor} onChange={(e) => setMinor(e.target.checked)} />Hiện cả thao tác xem</label><span className="ml-auto tabular-nums">{rows.length} sự kiện</span>
      </div>
      <ol className="flex-1 overflow-y-auto px-3 py-2 space-y-1" aria-live="polite">
        {rows.length === 0 && <li className="text-xs text-slate-400 px-1 py-4 text-center">Chưa có hoạt động. Hãy thao tác trên giao diện (đồng bộ, xem issue, chạy orchestrator…).</li>}
        {rows.map((e) => { const [kl, kc] = KIND[e.kind] ?? KIND.system; const isOpen = open === e.seq;
          return (
            <li key={e.seq} className="rounded-lg px-2 py-1.5 hover:bg-slate-50 cursor-pointer" onClick={() => setOpen(isOpen ? null : e.seq)}>
              <div className="flex items-start gap-2"><span className={`mt-1.5 w-2 h-2 rounded-full shrink-0 ${dot(e.status)}`} />
                <div className="min-w-0 flex-1"><div className="flex items-center gap-1.5 text-[11px] text-slate-400"><span className="tabular-nums">{hms(e.ts)}</span><span className={`px-1.5 rounded-full ring-1 text-[10px] ${kc}`}>{kl}</span>
                  {e.user && <span>{e.user}</span>}{e.http != null && <span className={e.http >= 400 ? "text-red-600" : ""}>{e.http}</span>}{e.ms != null && <span>{e.ms}ms</span>}{e.tokens ? <span>{e.tokens} tok</span> : null}</div>
                  <div className={`text-[13px] leading-snug ${isOpen ? "" : "truncate"} ${e.status === "error" ? "text-red-700" : "text-slate-800"}`} title={e.title}>{e.title}</div>
                  {e.detail && <div className={`text-[11px] text-slate-500 ${isOpen ? "whitespace-pre-wrap break-words" : "truncate"}`}>{e.detail}</div>}
                  {isOpen && (e.trace_id || e.path) && <div className="text-[11px] text-slate-400 font-mono mt-0.5">{e.trace_id ? `trace ${e.trace_id}` : ""}{e.path ? ` ${e.path}` : ""}</div>}
                </div></div></li>); })}
      </ol>
    </aside>);
}
