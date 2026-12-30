import { useEffect, useState } from "react";
import { get, patchJson, del, download, fmt } from "../api";
import { Card, DateInput, Empty, Err, useData } from "../components/ui";
import { AgentStats, Orchestrate } from "./AgentsAdmin";
import AutoFix from "./AutoFix";

const T = (s?: string | null) => (s ? s.slice(8, 10) + "-" + s.slice(5, 7) + "-" + s.slice(0, 4) + " " + s.slice(11, 19) : "");
const chip = (c: string, t: string) => <span className={`px-2 py-0.5 rounded-full text-xs font-medium ring-1 whitespace-nowrap ${c}`}>{t}</span>;
const stCls = (n: number | null) => (n == null ? "" : n >= 500 ? "bg-red-50 text-red-700 ring-red-200" : n >= 400 ? "bg-amber-50 text-amber-800 ring-amber-200" : "bg-emerald-50 text-emerald-700 ring-emerald-200");

export default function Admin() {
  const [sub, setSub] = useState<"activity" | "server" | "issues" | "orch" | "fix" | "stats">("issues");
  return (
    <div className="space-y-4">
      <div className="flex gap-2">{([["issues", "Issue / Hỗ trợ"], ["activity", "Hoạt động người dùng"], ["server", "Log server"], ["orch", "Điều phối agent"], ["fix", "Ticket tự động"], ["stats", "Thống kê agent"]] as const).map(([k, l]) => (
        <button key={k} onClick={() => setSub(k)} aria-pressed={sub === k} className={`btn ${sub === k ? "btn-primary" : "btn-ghost"}`}>{l}</button>))}</div>
      {sub === "issues" && <Issues />}{sub === "activity" && <Activity />}{sub === "server" && <ServerLog />}{sub === "orch" && <Orchestrate />}{sub === "fix" && <AutoFix />}{sub === "stats" && <AgentStats />}
    </div>);
}

/* ---------------- Activity ---------------- */
function Activity() {
  const [f, setF] = useState({ kind: "", user: "", q: "", action: "", date_from: "", date_to: "", errors: false }); const [page, setPage] = useState(1); const [n, setN] = useState(0);
  const [live, setLive] = useState(false); const [er, setEr] = useState("");
  const params = { kind: f.kind, user: f.user, q: f.q, action: f.action, date_from: f.date_from, date_to: f.date_to, ...(f.errors ? { status_min: 400 } : {}), page, page_size: 50 };
  const { data, err } = useData(() => get<{ total: number; items: any[] }>("/admin/activity", params), [JSON.stringify(params), n]);
  const st = useData(() => get<any>("/admin/activity/stats", { days: 7 }), [n]).data;
  useEffect(() => { if (!live) return; const t = setInterval(() => setN((x) => x + 1), 5000); return () => clearInterval(t); }, [live]);
  const set = (p: Partial<typeof f>) => { setF({ ...f, ...p }); setPage(1); };
  const exp = (fmt: string) => download(`/admin/activity/export?${new URLSearchParams({ ...Object.fromEntries(Object.entries(params).filter(([k, v]) => v !== "" && k !== "page" && k !== "page_size").map(([k, v]) => [k, String(v)])), fmt })}`, `activity.${fmt}`).catch((e) => setEr(e.message));
  const pages = data ? Math.max(1, Math.ceil(data.total / 50)) : 1;
  return (
    <div className="space-y-4">
      {st && <div className="grid grid-cols-2 md:grid-cols-6 gap-3">{[["Sự kiện 7 ngày", st.total], ["Lỗi 5xx", st.errors], ["Lỗi 4xx", st.client_errors], ["Đăng nhập OK", st.logins], ["Đăng nhập sai", st.failed_logins], ["TB ms / API", st.avg_ms == null ? "—" : Math.round(st.avg_ms)]].map(([l, v]) => (
        <div key={l as string} className="card p-3"><div className="text-xs text-slate-500">{l}</div><div className="text-xl font-semibold tabular-nums">{typeof v === "number" ? fmt(v) : v}</div></div>))}</div>}
      {st?.top_actions?.length > 0 && <Card title="Hành động phổ biến (7 ngày)"><div className="flex flex-wrap gap-2">{st.top_actions.map((a: any) => <button key={a.action} onClick={() => set({ action: a.action })} className="btn btn-ghost !py-1 text-xs">{a.action} <b>{a.n}</b></button>)}</div></Card>}
      <Card title="Nhật ký hoạt động" hint="Mọi request API + thao tác giao diện. Xem log không bị ghi lại."
        right={<div className="flex gap-2"><label className="text-xs flex items-center gap-1"><input type="checkbox" checked={live} onChange={(e) => setLive(e.target.checked)} />Tự làm mới</label>
          <button className="btn btn-ghost !py-1" onClick={() => exp("csv")}>CSV</button><button className="btn btn-ghost !py-1" onClick={() => exp("jsonl")}>JSONL</button></div>}>
        <div className="flex flex-wrap items-end gap-2 mb-3">
          <select className="field !w-auto" aria-label="Loại" value={f.kind} onChange={(e) => set({ kind: e.target.value })}><option value="">Mọi loại</option><option value="api">API</option><option value="ui">Giao diện</option><option value="auth">Đăng nhập</option></select>
          <input className="field !w-40" placeholder="Người dùng" value={f.user} onChange={(e) => set({ user: e.target.value })} />
          <input className="field !w-56" placeholder="Tìm path / chi tiết / IP" value={f.q} onChange={(e) => set({ q: e.target.value })} />
          <input className="field !w-44" placeholder="Hành động (tiền tố)" value={f.action} onChange={(e) => set({ action: e.target.value })} />
          <DateInput className="field !w-[140px]" aria-label="Từ ngày" value={f.date_from} onChange={(v) => set({ date_from: v })} /><DateInput className="field !w-[140px]" aria-label="Đến ngày" value={f.date_to} onChange={(v) => set({ date_to: v })} />
          <label className="text-sm flex items-center gap-1"><input type="checkbox" checked={f.errors} onChange={(e) => set({ errors: e.target.checked })} />Chỉ lỗi (≥400)</label>
          <button className="btn btn-ghost" onClick={() => { setF({ kind: "", user: "", q: "", action: "", date_from: "", date_to: "", errors: false }); setPage(1); }}>Xóa lọc</button></div>
        <Err e={err || er} />
        {data && !data.items.length ? <Empty text="Chưa có hoạt động nào khớp." sub="" /> : (
          <div className="overflow-x-auto -mx-2"><table className="w-full text-sm"><thead><tr className="text-left text-xs uppercase tracking-wide text-slate-500 border-b"><th className="px-2 py-2">Thời gian</th><th className="px-2">Người dùng</th><th className="px-2">Loại</th><th className="px-2">Hành động</th><th className="px-2">Request</th><th className="px-2">KQ</th><th className="px-2">ms</th><th className="px-2">IP</th><th className="px-2">Chi tiết</th></tr></thead>
            <tbody>{data?.items.map((r) => (
              <tr key={r.id} className="border-b border-slate-100 align-top hover:bg-slate-50"><td className="px-2 py-1.5 whitespace-nowrap tabular-nums">{T(r.ts)}</td><td className="px-2">{r.user ?? "—"}</td><td className="px-2">{r.kind}</td><td className="px-2 font-mono text-xs">{r.action}</td>
                <td className="px-2 font-mono text-xs max-w-xs truncate" title={`${r.method} ${r.path}${r.query ? "?" + r.query : ""}`}>{r.method} {r.path}{r.query ? "?" + r.query : ""}</td><td className="px-2">{r.status != null && chip(stCls(r.status), String(r.status))}</td><td className="px-2 tabular-nums">{r.duration_ms ?? ""}</td><td className="px-2 text-xs">{r.ip}</td><td className="px-2 text-xs text-slate-500 max-w-xs break-words">{r.detail}</td></tr>))}</tbody></table></div>)}
        <Pager page={page} pages={pages} total={data?.total} setPage={setPage} />
      </Card>
    </div>);
}
const Pager = ({ page, pages, total, setPage }: { page: number; pages: number; total?: number; setPage: (n: number) => void }) => (
  <div className="flex items-center gap-3 mt-3 text-sm"><button className="btn btn-ghost !py-1" disabled={page <= 1} onClick={() => setPage(page - 1)}>‹</button><span>Trang {page}/{pages}{total != null ? ` • ${fmt(total)} dòng` : ""}</span><button className="btn btn-ghost !py-1" disabled={page >= pages} onClick={() => setPage(page + 1)}>›</button></div>);

/* ---------------- Server log ---------------- */
function ServerLog() {
  const [file, setFile] = useState<"app" | "server" | "access">("app"); const [level, setLevel] = useState(""); const [q, setQ] = useState(""); const [lines, setLines] = useState(200); const [n, setN] = useState(0); const [live, setLive] = useState(false); const [er, setEr] = useState("");
  const { data, err } = useData(() => get<{ file: string; size: number; lines: string[] }>("/admin/server-log", { file, level: file === "access" ? "" : level, q, lines }), [file, level, q, lines, n]);
  useEffect(() => { if (!live) return; const t = setInterval(() => setN((x) => x + 1), 3000); return () => clearInterval(t); }, [live]);
  const col = (l: string) => (/\b(ERROR|CRITICAL)\b/.test(l) ? "text-red-700" : /\bWARNING\b/.test(l) ? "text-amber-700" : "text-slate-700");
  return (
    <Card title="Log server" hint="app.log (đọc được), server.jsonl và access.jsonl (JSON từng dòng — gắn Loki/Promtail, ELK/Filebeat, GoAccess, jq…). Thư mục: backend/logs"
      right={<div className="flex gap-2"><label className="text-xs flex items-center gap-1"><input type="checkbox" checked={live} onChange={(e) => setLive(e.target.checked)} />Tự làm mới</label><button className="btn btn-ghost !py-1" onClick={() => download(`/admin/server-log/download?file=${file}`, data?.file || "log.txt").catch((e) => setEr(e.message))}>Tải file</button></div>}>
      <div className="flex flex-wrap gap-2 mb-3">
        <select className="field !w-auto" aria-label="File log" value={file} onChange={(e) => setFile(e.target.value as any)}><option value="app">app.log</option><option value="server">server.jsonl</option><option value="access">access.jsonl</option></select>
        <select className="field !w-auto" aria-label="Mức" disabled={file === "access"} value={level} onChange={(e) => setLevel(e.target.value)}><option value="">Mọi mức</option><option>INFO</option><option>WARNING</option><option>ERROR</option></select>
        <input className="field !w-64" placeholder="Tìm trong log" value={q} onChange={(e) => setQ(e.target.value)} />
        <select className="field !w-auto" aria-label="Số dòng" value={lines} onChange={(e) => setLines(+e.target.value)}>{[100, 200, 500, 1000, 2000].map((x) => <option key={x} value={x}>{x} dòng cuối</option>)}</select>
        <button className="btn btn-ghost" onClick={() => setN(n + 1)}>⟳ Làm mới</button></div>
      <Err e={err || er} />
      {data && <p className="text-xs text-slate-500 mb-1">{data.file} • {(data.size / 1024).toFixed(1)} KB • {data.lines.length} dòng khớp</p>}
      <pre className="bg-slate-50 border rounded-xl p-3 text-xs overflow-auto max-h-[60vh] whitespace-pre-wrap break-all">{data?.lines.length ? data.lines.map((l, i) => <div key={i} className={col(l)}>{l}</div>) : "(trống)"}</pre>
    </Card>);
}

/* ---------------- Issues ---------------- */
const STS: Record<string, [string, string]> = { open: ["Mới", "bg-red-50 text-red-700 ring-red-200"], in_progress: ["Đang xử lý", "bg-blue-50 text-blue-700 ring-blue-200"], resolved: ["Đã xử lý", "bg-emerald-50 text-emerald-700 ring-emerald-200"], closed: ["Đóng", "bg-slate-50 text-slate-600 ring-slate-200"] };
const PRI: Record<string, string> = { low: "Thấp", normal: "Thường", high: "Cao", urgent: "Khẩn" };
const PCLS: Record<string, string> = { low: "bg-slate-50 text-slate-600 ring-slate-200", normal: "bg-slate-50 text-slate-700 ring-slate-200", high: "bg-amber-50 text-amber-800 ring-amber-200", urgent: "bg-red-50 text-red-700 ring-red-200" };

function Issues() {
  const [status, setStatus] = useState("active"); const [kind, setKind] = useState(""); const [priority, setPriority] = useState(""); const [q, setQ] = useState(""); const [n, setN] = useState(0); const [sel, setSel] = useState<number | null>(null); const [page, setPage] = useState(1);
  const { data, err } = useData(() => get<{ total: number; counts: Record<string, number>; items: any[] }>("/admin/issues", { status, kind, priority, q, page, page_size: 50 }), [status, kind, priority, q, page, n]);
  const c = data?.counts ?? {};
  return (
    <div className="grid lg:grid-cols-[1fr_420px] gap-4 items-start">
      <Card title="Danh sách issue" hint={`Mới ${c.open ?? 0} • Đang xử lý ${c.in_progress ?? 0} • Đã xử lý ${c.resolved ?? 0} • Đóng ${c.closed ?? 0}`}>
        <div className="flex flex-wrap gap-2 mb-3">
          <select className="field !w-auto" aria-label="Trạng thái" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}><option value="active">Đang mở (mới + đang xử lý)</option><option value="">Tất cả</option>{Object.entries(STS).map(([k, [l]]) => <option key={k} value={k}>{l}</option>)}</select>
          <select className="field !w-auto" aria-label="Loại" value={kind} onChange={(e) => { setKind(e.target.value); setPage(1); }}><option value="">Báo lỗi + hỗ trợ</option><option value="issue">Báo lỗi</option><option value="help">Cần hỗ trợ</option></select>
          <select className="field !w-auto" aria-label="Ưu tiên" value={priority} onChange={(e) => { setPriority(e.target.value); setPage(1); }}><option value="">Mọi mức ưu tiên</option>{Object.entries(PRI).map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select>
          <input className="field !w-48" placeholder="Tìm tiêu đề / mô tả" value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} /></div>
        <Err e={err} />
        {data && !data.items.length ? <Empty text="Không có issue nào." sub="" /> : (
          <div className="overflow-x-auto -mx-2"><table className="w-full text-sm"><thead><tr className="text-left text-xs uppercase tracking-wide text-slate-500 border-b"><th className="px-2 py-2">#</th><th className="px-2">Loại</th><th className="px-2">Tiêu đề</th><th className="px-2">Người báo</th><th className="px-2">Ưu tiên</th><th className="px-2">Trạng thái</th><th className="px-2">Tạo lúc</th></tr></thead>
            <tbody>{data?.items.map((i) => (
              <tr key={i.id} onClick={() => setSel(i.id)} className={`border-b border-slate-100 cursor-pointer hover:bg-slate-50 ${sel === i.id ? "bg-blue-50" : ""}`}><td className="px-2 py-2 text-slate-400">{i.id}</td><td className="px-2">{i.kind === "help" ? "🙋" : "🐞"}</td>
                <td className="px-2 max-w-xs truncate">{i.title}{i.notes_count > 0 && <span className="text-xs text-slate-400"> 💬{i.notes_count}</span>}</td><td className="px-2">{i.reporter}</td><td className="px-2">{chip(PCLS[i.priority], PRI[i.priority])}</td><td className="px-2">{chip(STS[i.status]?.[1] ?? "", STS[i.status]?.[0] ?? i.status)}</td><td className="px-2 whitespace-nowrap tabular-nums">{T(i.created_at)}</td></tr>))}</tbody></table></div>)}
        <Pager page={page} pages={data ? Math.max(1, Math.ceil(data.total / 50)) : 1} total={data?.total} setPage={setPage} />
      </Card>
      {sel != null ? <IssueDetail id={sel} onChange={() => setN((x) => x + 1)} onClose={() => setSel(null)} /> : <Card><p className="text-sm text-slate-500">Chọn một issue để xem chi tiết, đổi trạng thái và ghi chú.</p></Card>}
    </div>);
}

function IssueDetail({ id, onChange, onClose }: { id: number; onChange: () => void; onClose: () => void }) {
  const [k, setK] = useState(0); const [note, setNote] = useState(""); const [er, setEr] = useState(""); const [busy, setBusy] = useState(false);
  const { data: i, err } = useData(() => get<any>(`/admin/issues/${id}`), [id, k]);
  async function patch(b: object) { setBusy(true); setEr(""); try { await patchJson(`/admin/issues/${id}`, b); setNote(""); setK(k + 1); onChange(); } catch (e: any) { setEr(e.message); } setBusy(false); }
  async function remove() { if (!confirm(`Xóa vĩnh viễn issue #${id}? Không thể hoàn tác.`)) return; try { await del(`/admin/issues/${id}`); onChange(); onClose(); } catch (e: any) { setEr(e.message); } }
  if (!i) return <Card><Err e={err} /></Card>;
  const ctx = i.context ?? {};
  return (
    <Card title={`#${i.id} ${i.kind === "help" ? "Cần hỗ trợ" : "Báo lỗi"}`} right={<button className="btn btn-ghost !py-1" onClick={onClose} aria-label="Đóng">✕</button>}>
      <div className="space-y-3 text-sm">
        <div className="font-semibold text-slate-900">{i.title}</div>
        {i.description && <p className="whitespace-pre-wrap text-slate-700">{i.description}</p>}
        <p className="text-xs text-slate-500">{i.reporter} • {T(i.created_at)} • trang: {i.page ?? "—"}{i.resolved_at ? ` • xử lý: ${T(i.resolved_at)}` : ""}</p>
        {Object.keys(ctx).length > 0 && <details className="text-xs"><summary className="cursor-pointer text-slate-600">Ngữ cảnh đính kèm</summary><pre className="bg-slate-50 border rounded-lg p-2 mt-1 overflow-auto whitespace-pre-wrap break-all">{JSON.stringify(ctx, null, 2)}</pre></details>}
        <div className="flex gap-2">
          <label className="text-xs font-medium text-slate-600 flex-1">Trạng thái<select className="field mt-1" disabled={busy} value={i.status} onChange={(e) => patch({ status: e.target.value })}>{Object.entries(STS).map(([s, [l]]) => <option key={s} value={s}>{l}</option>)}</select></label>
          <label className="text-xs font-medium text-slate-600 flex-1">Ưu tiên<select className="field mt-1" disabled={busy} value={i.priority} onChange={(e) => patch({ priority: e.target.value })}>{Object.entries(PRI).map(([s, l]) => <option key={s} value={s}>{l}</option>)}</select></label></div>
        <div><div className="text-xs font-medium text-slate-600 mb-1">Ghi chú xử lý ({i.notes.length})</div>
          <div className="space-y-2 max-h-48 overflow-auto">{i.notes.map((nt: any) => <div key={nt.id} className="bg-slate-50 border rounded-lg p-2"><div className="text-xs text-slate-500">{nt.author} • {T(nt.created_at)}</div><div className="whitespace-pre-wrap">{nt.body}</div></div>)}</div>
          <textarea className="field mt-2 h-20" placeholder="Thêm ghi chú…" value={note} onChange={(e) => setNote(e.target.value)} />
          <div className="flex justify-between mt-2"><button className="btn btn-ghost text-red-700" onClick={remove}>Xóa issue</button><div className="flex gap-2"><button className="btn btn-ghost" disabled={busy || !note.trim()} onClick={() => patch({ note })}>Thêm ghi chú</button><button className="btn btn-primary" disabled={busy || i.status === "resolved"} onClick={() => patch({ status: "resolved", ...(note.trim() ? { note } : {}) })}>✓ Đã xử lý</button></div></div></div>
        <Err e={er || err} />
      </div>
    </Card>);
}
