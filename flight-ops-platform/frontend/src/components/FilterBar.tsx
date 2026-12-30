import { useState } from "react";
import { Filters, emptyFilters, Options } from "../api";
import { DateInput, Icon, ICON } from "./ui";

const iso = (d: Date) => d.toISOString().slice(0, 10);
const GRAN: [string, string][] = [["day", "Ngày"], ["week", "Tuần"], ["month", "Tháng"], ["quarter", "Quý"], ["year", "Năm"]];

/** variant quyết định bộ lọc nào có nghĩa: dash = có "Xem theo" (nhóm biểu đồ), không có số hiệu/trạng thái; flights = đủ, gồm số hiệu & trạng thái. */
export default function FilterBar({ f, setF, opt, variant }: { f: Filters; setF: (f: Filters) => void; opt: Options | null; variant: "dash" | "flights" }) {
  const fl = variant === "flights";
  const [more, setMore] = useState(false);
  const set = (k: keyof Filters, v: string) => setF({ ...f, [k]: v });
  const max = opt?.date_max ? new Date(opt.date_max) : new Date();
  const back = (days: number) => { const d = new Date(max); d.setDate(d.getDate() - days + 1); return iso(d); };
  const presets: [string, () => Partial<Filters>][] = [
    ["Tất cả", () => ({ date_from: "", date_to: "" })],
    ["7 ngày", () => ({ date_from: back(7), date_to: iso(max) })],
    ["30 ngày", () => ({ date_from: back(30), date_to: iso(max) })],
    ["Tháng này", () => ({ date_from: iso(new Date(max.getFullYear(), max.getMonth(), 1)), date_to: iso(max) })],
    ["Năm nay", () => ({ date_from: `${max.getFullYear()}-01-01`, date_to: iso(max) })],
  ];
  const active = (p: Partial<Filters>) => (p.date_from ?? "") === f.date_from && (p.date_to ?? "") === f.date_to;
  const chips: [keyof Filters, string][] = [["country", "Quốc gia"], ["city", "Thành phố"], ["airport", "Sân bay"], ["airline", "Hãng"], ...(fl ? ([["flight_number", "Số hiệu"], ["status", "Trạng thái"]] as [keyof Filters, string][]) : [])];
  const nActive = chips.filter(([k]) => f[k]).length;
  const Sel = (k: keyof Filters, label: string, list: string[]) => (
    <label className="text-xs font-medium text-slate-600">{label}
      <select className="field mt-1" value={f[k]} onChange={(e) => set(k, e.target.value)}>
        <option value="">Tất cả</option>{list.map((x) => <option key={x}>{x}</option>)}</select></label>);
  return (
    <div className="card p-4 space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <Icon d={ICON.cal} className="w-4 h-4 text-slate-500" />
        <div className="flex flex-wrap gap-1.5">{presets.map(([l, fn]) => (
          <button key={l} onClick={() => setF({ ...f, ...fn() })} className={`px-3 py-1 rounded-full text-sm border transition ${active(fn()) ? "bg-brand-600 text-white border-brand-600" : "bg-white text-slate-600 hover:bg-slate-50"}`}>{l}</button>))}</div>
        <div className="flex items-center gap-2 ml-auto">
          <DateInput aria-label="Từ ngày" className="field !w-[145px]" value={f.date_from} min={opt?.date_min ?? undefined} onChange={(v) => set("date_from", v)} />
          <span className="text-slate-400">→</span>
          <DateInput aria-label="Đến ngày" className="field !w-[145px]" value={f.date_to} max={opt?.date_max ?? undefined} onChange={(v) => set("date_to", v)} />
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <button className="btn btn-ghost !py-1.5" onClick={() => setMore(!more)}><Icon d={ICON.filter} className="w-4 h-4" />Lọc nâng cao{nActive ? ` (${nActive})` : ""}</button>
        {variant === "dash" && <div className="flex items-center gap-1 text-sm text-slate-600">Xem theo
          <select className="field !w-auto" value={f.granularity} onChange={(e) => set("granularity", e.target.value)}>{GRAN.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></div>}
        {chips.filter(([k]) => f[k]).map(([k, l]) => (
          <span key={k} className="inline-flex items-center gap-1 bg-brand-50 text-brand-700 rounded-full pl-3 pr-1.5 py-1 text-sm">{l}: <b>{f[k]}</b>
            <button aria-label={`Bỏ lọc ${l}`} onClick={() => set(k, "")} className="hover:bg-brand-100 rounded-full p-0.5"><Icon d={ICON.x} className="w-3.5 h-3.5" /></button></span>))}
        {(nActive > 0 || f.date_from || f.date_to) && <button className="text-sm text-slate-500 underline ml-auto" onClick={() => setF({ ...emptyFilters, granularity: f.granularity })}>Xóa bộ lọc</button>}
      </div>
      {more && <div className="grid gap-3 grid-cols-2 lg:grid-cols-6 pt-1">
        {Sel("country", "Quốc gia", opt?.countries ?? [])}{Sel("city", "Thành phố", opt?.cities ?? [])}{Sel("airport", "Sân bay", opt?.airports ?? [])}{Sel("airline", "Hãng bay", opt?.airlines ?? [])}{fl && Sel("status", "Trạng thái", opt?.statuses ?? [])}
        {fl && <label className="text-xs font-medium text-slate-600">Số hiệu chuyến bay<input className="field mt-1" placeholder="VD: VJ5289" value={f.flight_number} onChange={(e) => set("flight_number", e.target.value)} /></label>}
      </div>}
    </div>);
}
