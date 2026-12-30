import { useEffect, useRef, useState } from "react";
import { Filters, qs, authFetch } from "../api";
import { Icon, ICON } from "./ui";

const REPORTS: [string, string][] = [["all", "Tất cả (báo cáo đầy đủ)"], ["flights", "Chi tiết chuyến bay"], ["country", "Theo quốc gia / thành phố"], ["airline", "Theo hãng bay"], ["time", "Theo thời gian"]];

export default function ExportBar({ f }: { f: Filters }) {
  const [open, setOpen] = useState(false); const [report, setReport] = useState("all");
  const [busy, setBusy] = useState(""); const [toast, setToast] = useState<{ ok: boolean; msg: string } | null>(null);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => { const h = (e: MouseEvent) => { if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false); }; document.addEventListener("mousedown", h); return () => document.removeEventListener("mousedown", h); }, []);
  async function go(fmt: "xlsx" | "pdf") {
    setBusy(fmt); setToast(null);
    try {
      const r = await authFetch(`/api/export/${fmt}?${qs({ ...f, report })}`);
      if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText);
      const blob = await r.blob();
      const name = /filename="([^"]+)"/.exec(r.headers.get("Content-Disposition") || "")?.[1] || `report.${fmt}`;
      const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; a.click();
      setToast({ ok: true, msg: `Đã xuất xong: ${name}` }); setOpen(false);
    } catch (e: any) { setToast({ ok: false, msg: `Xuất thất bại: ${e.message}` }); }
    setBusy(""); setTimeout(() => setToast(null), 6000);
  }
  return (
    <div className="relative" ref={ref}>
      <button className="btn btn-primary" onClick={() => setOpen(!open)}><Icon d={ICON.download} className="w-4 h-4" />Xuất báo cáo</button>
      {open && <div className="absolute right-0 mt-2 w-80 card p-4 z-30 shadow-xl">
        <label className="text-xs font-medium text-slate-600">Loại báo cáo
          <select className="field mt-1" value={report} onChange={(e) => setReport(e.target.value)}>{REPORTS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
        <p className="text-xs text-slate-500 my-3">Báo cáo dùng đúng bộ lọc và khoảng ngày đang chọn.</p>
        <div className="grid grid-cols-2 gap-2">
          <button disabled={!!busy} className="btn btn-ghost justify-center" onClick={() => go("xlsx")}>{busy === "xlsx" ? "Đang xuất…" : "📗 Excel"}</button>
          <button disabled={!!busy} className="btn btn-ghost justify-center" onClick={() => go("pdf")}>{busy === "pdf" ? "Đang xuất…" : "📕 PDF"}</button></div>
      </div>}
      {toast && <div role="status" className={`fixed bottom-5 right-5 z-50 px-4 py-3 rounded-xl shadow-lg text-white text-sm ${toast.ok ? "bg-emerald-600" : "bg-red-600"}`}>{toast.ok ? "✓ " : "✕ "}{toast.msg}</div>}
    </div>);
}
