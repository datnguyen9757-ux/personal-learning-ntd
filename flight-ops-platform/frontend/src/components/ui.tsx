import { ReactNode, useEffect, useRef, useState } from "react";
import { dmy } from "../api";

export const COLORS = ["#2563eb", "#f59e0b", "#10b981", "#ef4444", "#8b5cf6", "#06b6d4", "#94a3b8"];

export const Card = ({ title, hint, right, children, className = "" }: { title?: string; hint?: string; right?: ReactNode; children: ReactNode; className?: string }) => (
  <section className={`card p-5 ${className}`}>
    {(title || right) && <div className="flex items-start justify-between gap-3 mb-3">
      <div><h3 className="font-semibold text-slate-800">{title}</h3>{hint && <p className="text-xs text-slate-500 mt-0.5">{hint}</p>}</div>{right}</div>}
    {children}
  </section>);

export const Empty = ({ text = "Không có dữ liệu cho bộ lọc hiện tại.", sub = "Thử nới rộng khoảng ngày hoặc bấm “Xóa bộ lọc”." }: { text?: string; sub?: string }) => (
  <div className="text-center py-10"><div className="text-4xl mb-2">🛬</div><div className="text-slate-700 font-medium">{text}</div>{sub && <div className="text-slate-500 text-sm mt-1">{sub}</div>}</div>);

export const Skeleton = ({ h = 200 }: { h?: number }) => <div className="skeleton w-full" style={{ height: h }} />;

export const Err = ({ e }: { e: string }) => (e ? <div role="alert" className="text-red-800 text-sm bg-red-50 border border-red-200 rounded-xl p-3">⚠ Có lỗi: {e}</div> : null);

const ST: Record<string, [string, string]> = {
  arrived: ["Đã đến", "bg-emerald-50 text-emerald-700 ring-emerald-200"],
  "on time": ["Đúng giờ", "bg-blue-50 text-blue-700 ring-blue-200"],
  scheduled: ["Theo lịch", "bg-slate-50 text-slate-700 ring-slate-200"],
  cancelled: ["Đã hủy", "bg-red-50 text-red-700 ring-red-200"],
  "delay until": ["Hoãn", "bg-amber-50 text-amber-800 ring-amber-200"],
  delayed: ["Hoãn", "bg-amber-50 text-amber-800 ring-amber-200"],
};
export const statusLabel = (s?: string | null) => (s ? ST[s.toLowerCase()]?.[0] ?? s : "—");
export const StatusBadge = ({ s }: { s?: string | null }) => {
  const [l, c] = (s && ST[s.toLowerCase()]) || [s ?? "—", "bg-slate-50 text-slate-600 ring-slate-200"];
  return <span className={`px-2 py-0.5 rounded-full text-xs font-medium ring-1 whitespace-nowrap ${c}`}>{l}</span>;
};

export function useData<T>(loader: () => Promise<T>, deps: any[]) {
  const [data, setData] = useState<T | null>(null); const [err, setErr] = useState(""); const [loading, setL] = useState(true);
  useEffect(() => { let ok = true; setL(true); loader().then((d) => ok && (setData(d), setErr(""))).catch((e) => ok && setErr(String(e.message))).finally(() => ok && setL(false)); return () => { ok = false; }; }, deps); // eslint-disable-line
  return { data, err, loading };
}

export const Icon = ({ d, className = "w-5 h-5" }: { d: string; className?: string }) => (
  <svg viewBox="0 0 24 24" className={className} fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d={d} /></svg>);
export const ICON = {
  home: "M3 11l9-8 9 8M5 10v10h5v-6h4v6h5V10",
  plane: "M2 16l20-6-3-2-6 1-5-5-2 1 3 6-6 2-3-2-1 1 4 4zM13 21l-1-5",
  chart: "M4 20V10M10 20V4M16 20v-8M22 20H2",
  sync: "M21 12a9 9 0 0 1-15.5 6.3M3 12A9 9 0 0 1 18.5 5.7M18 2v4h-4M6 22v-4h4",
  globe: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18",
  pin: "M12 21s7-6.2 7-11a7 7 0 1 0-14 0c0 4.8 7 11 7 11zM12 12a2 2 0 1 0 0-4 2 2 0 0 0 0 4z",
  tag: "M3 12V3h9l9 9-9 9-9-9zM7.5 7.5h.01",
  cal: "M4 6h16v14H4zM4 10h16M8 3v4M16 3v4",
  download: "M12 3v12m0 0l-4-4m4 4l4-4M4 21h16",
  x: "M6 6l12 12M18 6L6 18",
  chat: "M21 12a8 8 0 0 1-11.6 7.1L3 21l1.9-6.2A8 8 0 1 1 21 12zM8 11h8M8 14h5",
  filter: "M3 5h18l-7 8v6l-4 2v-8L3 5z",
};

const isoOf = (t: string) => { const m = /^(\d{2})-(\d{2})-(\d{4})$/.exec(t); if (!m) return null; const d = new Date(+m[3], +m[2] - 1, +m[1]); return d.getFullYear() === +m[3] && d.getMonth() === +m[2] - 1 && d.getDate() === +m[1] ? `${m[3]}-${m[2]}-${m[1]}` : null; };
/** Date field that always shows/edits dd-mm-yyyy; value and onChange use ISO yyyy-mm-dd ("" when empty). */
export function DateInput({ value, onChange, min, max, className = "", ...rest }: { value: string; onChange: (iso: string) => void; min?: string; max?: string; className?: string; "aria-label"?: string }) {
  const [t, setT] = useState(dmy(value)); const [bad, setBad] = useState(false);
  useEffect(() => { setT(dmy(value)); setBad(false); }, [value]);
  function edit(raw: string) {
    const dg = raw.replace(/\D/g, "").slice(0, 8);
    const v = dg.length > 4 ? `${dg.slice(0, 2)}-${dg.slice(2, 4)}-${dg.slice(4)}` : dg.length > 2 ? `${dg.slice(0, 2)}-${dg.slice(2)}` : dg;
    setT(v);
    if (!v) { setBad(false); onChange(""); return; }
    const iso = isoOf(v);
    if (!iso || (min && iso < min) || (max && iso > max)) { setBad(v.length === 10); return; }
    setBad(false); if (iso !== value) onChange(iso);
  }
  const pick = useRef<HTMLInputElement>(null);
  const open = () => { const el = pick.current; if (!el) return; try { el.showPicker(); } catch { el.focus(); el.click(); } };
  return (
    <span className="relative inline-block">
      <input type="text" inputMode="numeric" placeholder="dd-mm-yyyy" maxLength={10} {...rest} value={t} onClick={open} onChange={(e) => edit(e.target.value)} onBlur={() => { setT(dmy(value)); setBad(false); }}
        className={`${className} !pr-8 ${bad ? "!border-red-400" : ""}`} title={bad ? "Ngày không hợp lệ hoặc ngoài phạm vi" : undefined} />
      <button type="button" tabIndex={-1} aria-label="Chọn ngày từ lịch" onClick={open} className="absolute right-1.5 top-1/2 -translate-y-1/2 p-1 text-slate-500 hover:text-brand-700">
        <Icon d={ICON.cal} className="w-4 h-4" /></button>
      <input ref={pick} type="date" tabIndex={-1} aria-hidden value={value} min={min} max={max} onChange={(e) => e.target.value && onChange(e.target.value)}
        className="absolute inset-0 w-full h-full opacity-0 pointer-events-none" />
    </span>);
}
