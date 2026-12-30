import { useEffect, useState } from "react";
import { get, postJson } from "../api";
import { Card, Empty, Err } from "../components/ui";

const ST: Record<string, [string, string]> = {
  running: ["Đang xử lý", "bg-blue-50 text-blue-700 ring-blue-200"], awaiting_approval: ["Chờ admin duyệt", "bg-amber-50 text-amber-800 ring-amber-300"],
  merged: ["Đã hợp nhất", "bg-emerald-50 text-emerald-700 ring-emerald-200"], rejected: ["Đã từ chối", "bg-slate-100 text-slate-700 ring-slate-300"],
  needs_human: ["Cần người xử lý", "bg-red-50 text-red-700 ring-red-200"], failed: ["Lỗi", "bg-red-50 text-red-700 ring-red-200"], error: ["Lỗi", "bg-red-50 text-red-700 ring-red-200"],
  rejected_by_policy: ["Vi phạm chính sách", "bg-red-50 text-red-700 ring-red-200"],
};
const STAGES: [string, string][] = [["intake", "Nhận ticket"], ["triage", "Phân tích"], ["root_cause", "Nguyên nhân gốc"], ["fix", "Sửa ở nhánh riêng"], ["verify", "Kiểm chứng"], ["review", "Review code & bảo mật"], ["report", "Báo cáo"], ["awaiting_approval", "Chờ duyệt"]];
const chip = (s: string) => { const [l, c] = ST[s] ?? [s, ""]; return <span className={`px-2 py-0.5 rounded-full text-xs font-medium ring-1 whitespace-nowrap ${c}`}>{l}</span>; };

/** Tab "Ticket tự động": user báo lỗi -> orchestrator xử lý ở nhánh agent/* -> admin xem báo cáo + diff rồi duyệt/từ chối hợp nhất vào nhánh chính. */
export default function AutoFix() {
  const [n, setN] = useState(0); const [sel, setSel] = useState<string>(""); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  const [list, setList] = useState<any[]>([]); const [cfg, setCfg] = useState<any>(null); const [det, setDet] = useState<any>(null); const [issueId, setIssueId] = useState(""); const [reason, setReason] = useState("");
  useEffect(() => { get<any>("/admin/fixes/config").then(setCfg).catch(() => {}); }, []);
  useEffect(() => { const load = () => get<any[]>("/admin/fixes").then((l) => { setList(l); if (!sel && l[0]) setSel(l[0].id); }).catch((e) => setErr(e.message)); load(); const t = setInterval(load, 2500); return () => clearInterval(t); }, [n, sel]);
  useEffect(() => { if (!sel) { setDet(null); return; } const load = () => get<any>(`/admin/fixes/${sel}`).then(setDet).catch(() => {}); load(); const t = setInterval(load, 2000); return () => clearInterval(t); }, [sel, n]);
  const act = async (path: string, body: any, confirmText?: string) => {
    if (confirmText && !confirm(confirmText)) return; setBusy(true); setErr("");
    try { await postJson(path, body); setN((x) => x + 1); } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  };
  const done = new Set((det?.steps ?? []).filter((s: any) => s.status !== "start").map((s: any) => s.stage));
  return (
    <div className="grid gap-4 lg:grid-cols-[300px_1fr]">
      <Card title="Ticket" hint={cfg?.ok ? `Nhánh chính: ${cfg.base} • autopilot ${cfg.autopilot ? "BẬT" : "tắt"}` : "Chưa kết nối git"}>
        <div className="flex gap-2 mb-3"><input className="field" placeholder="Issue # để xử lý" value={issueId} onChange={(e) => setIssueId(e.target.value.replace(/\D/g, ""))} />
          <button className="btn btn-primary whitespace-nowrap" disabled={!issueId || busy} onClick={() => act("/admin/fixes", { issue_id: +issueId })}>Xử lý</button></div>
        {!list.length ? <Empty text="Chưa có ticket tự động." sub="Người dùng báo lỗi (nút “Báo lỗi”) khi autopilot bật, hoặc nhập số issue ở trên." /> :
          <div className="space-y-1.5">{list.map((f) => (
            <button key={f.id} onClick={() => setSel(f.id)} className={`w-full text-left p-2 rounded-xl border text-sm ${sel === f.id ? "border-brand-600 bg-brand-50" : "border-slate-200 hover:bg-slate-50"}`}>
              <div className="flex items-center justify-between gap-2"><b>#{f.issue_id}</b>{chip(f.status)}</div><div className="text-slate-600 truncate">{f.title}</div></button>))}</div>}
      </Card>
      <div className="space-y-4 min-w-0">
        <Err e={err} />
        {!det ? <Card title="Chi tiết"><Empty text="Chọn một ticket." sub="" /></Card> : <>
          <Card title={`Ticket #${det.ticket.issue_id}: ${det.ticket.title}`} right={chip(det.status)}>
            <div className="flex flex-wrap items-center gap-1.5 text-xs mb-3">{STAGES.map(([k, l], i) => (
              <span key={k} className={`px-2 py-1 rounded-lg ring-1 ${det.stage === k && det.status === "running" ? "bg-blue-50 text-blue-700 ring-blue-300 animate-pulse" : done.has(k) ? "bg-emerald-50 text-emerald-700 ring-emerald-200" : "bg-slate-50 text-slate-400 ring-slate-200"}`}>{i + 1}. {l}</span>))}</div>
            <ol className="text-sm space-y-1">{det.steps.map((s: any, i: number) => (
              <li key={i} className="flex gap-2"><span className="text-slate-400 whitespace-nowrap">{(s.at || "").slice(11, 19)}</span><span className={s.status === "error" ? "text-red-700" : s.status === "wait" ? "text-amber-700" : ""}>{s.text}</span></li>))}</ol>
            <p className="text-xs text-slate-500 mt-2">Nhánh làm việc của agent: <code>{det.branch}</code> • nhánh chính: <code>{det.base}</code> • model: {det.llm?.model} • ≈{det.tokens} token{det.wall_s ? ` • ${det.wall_s}s` : ""}</p>
          </Card>
          {det.report_md && <Card title="Báo cáo"><pre className="whitespace-pre-wrap text-sm font-sans">{det.report_md}</pre></Card>}
          {det.diff && <Card title="Diff (nhánh agent so với nhánh chính)"><pre className="text-xs overflow-auto max-h-96 bg-slate-900 text-slate-100 p-3 rounded-xl">{det.diff.split("\n").map((l: string, i: number) =>
            <div key={i} className={l.startsWith("+") && !l.startsWith("+++") ? "text-emerald-300" : l.startsWith("-") && !l.startsWith("---") ? "text-red-300" : l.startsWith("@@") ? "text-sky-300" : ""}>{l || " "}</div>)}</pre></Card>}
          {det.status === "awaiting_approval" && (
            <Card title="Quyết định của admin" hint={`Mọi thay đổi vào ${det.base} cần bạn phê duyệt`}>
              <div className="flex flex-wrap items-end gap-3">
                <button className="btn btn-primary" disabled={busy} onClick={() => act(`/admin/fixes/${det.id}/approve`, { confirm: true }, `Hợp nhất ${det.branch} vào ${det.base}?\nĐây là thay đổi thật trên nhánh chính (tạo merge commit). Backend cần khởi động lại để nạp mã mới.`)}>✓ Phê duyệt & hợp nhất vào {det.base}</button>
                <input className="field !w-72" placeholder="Lý do từ chối (tùy chọn)" value={reason} onChange={(e) => setReason(e.target.value)} />
                <button className="btn border border-red-300 text-red-700 hover:bg-red-50" disabled={busy} onClick={() => act(`/admin/fixes/${det.id}/reject`, { reason }, "Từ chối đề xuất? Nhánh agent vẫn được giữ lại.")}>✕ Từ chối</button>
              </div></Card>)}
          {det.status === "merged" && <Card title="Đã hợp nhất"><p className="text-sm">{det.merged_by} đã phê duyệt lúc {det.merged_at}; merge commit <code>{(det.merge_commit || "").slice(0, 10)}</code>. Khởi động lại backend để nạp mã mới.</p></Card>}
        </>}
      </div>
    </div>);
}
