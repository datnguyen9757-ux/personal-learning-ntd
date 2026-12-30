import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { get, fmt, dmy } from "../api";
import { COLORS, useData } from "./ui";

interface Cmp {
  a: { date_from: string; date_to: string; total: number; international: number };
  b: { date_from: string; date_to: string; total: number; international: number };
  growth_pct: number | null;
  countries: { name: string; a: number; b: number; growth_pct: number | null }[];
}
const sign = (v: number) => (v > 0 ? "+" : "");
const cl = (v: number | null) => (v == null || v === 0 ? "text-slate-500" : v > 0 ? "text-emerald-600" : "text-red-600");
const pct = (v: number | null) => (v == null ? "—" : `${v > 0 ? "▲ " : v < 0 ? "▼ " : ""}${sign(v)}${v}%`);

/** So sánh với cùng kỳ năm ngoái. Tự ẩn khi kỳ năm ngoái không có dữ liệu. */
export default function YoyCompare({ from, to, lyFrom, lyTo, label, rev }: { from: string; to: string; lyFrom: string; lyTo: string; label: string; rev?: number }) {
  const { data } = useData(() => get<Cmp>("/stats/compare-periods", { a_from: from, a_to: to, b_from: lyFrom, b_to: lyTo }).catch(() => null), [from, to, lyFrom, lyTo, rev]);
  if (!data || !data.b.total) return null;
  const rows = data.countries.slice(0, 15);
  const chart = rows.slice(0, 10).map((r) => ({ name: r.name, "Kỳ này": r.a, "Cùng kỳ năm ngoái": r.b }));
  const intlG = data.b.international ? Math.round(((data.a.international - data.b.international) / data.b.international) * 1000) / 10 : null;
  return (
    <div>
      <div className="text-sm font-semibold text-slate-800 mb-2">So sánh cùng kỳ năm ngoái</div>
      <div className="grid sm:grid-cols-3 gap-3 mb-3">
        <div className="rounded-xl bg-slate-50 p-3"><div className="text-xs text-slate-500">{label} ({dmy(data.a.date_from)} → {dmy(data.a.date_to)})</div><div className="text-2xl font-bold">{fmt(data.a.total)}</div><div className="text-xs text-slate-500">chuyến, quốc tế {fmt(data.a.international)}</div></div>
        <div className="rounded-xl bg-slate-50 p-3"><div className="text-xs text-slate-500">Cùng kỳ năm ngoái ({dmy(data.b.date_from)} → {dmy(data.b.date_to)})</div><div className="text-2xl font-bold">{fmt(data.b.total)}</div><div className="text-xs text-slate-500">chuyến, quốc tế {fmt(data.b.international)}</div></div>
        <div className="rounded-xl bg-slate-50 p-3"><div className="text-xs text-slate-500">Tăng trưởng</div><div className={`text-2xl font-bold ${cl(data.growth_pct)}`}>{pct(data.growth_pct)}</div><div className={`text-xs ${cl(intlG)}`}>quốc tế {pct(intlG)}</div></div>
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <ResponsiveContainer width="100%" height={260}><BarChart data={chart} layout="vertical" margin={{ left: 20 }}><CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e5e9f0" />
          <XAxis type="number" fontSize={11} allowDecimals={false} /><YAxis type="category" dataKey="name" fontSize={11} width={110} /><Tooltip contentStyle={{ borderRadius: 10, fontSize: 13 }} /><Legend />
          <Bar dataKey="Kỳ này" fill={COLORS[0]} radius={[0, 4, 4, 0]} /><Bar dataKey="Cùng kỳ năm ngoái" fill={COLORS[6]} radius={[0, 4, 4, 0]} /></BarChart></ResponsiveContainer>
        <div className="overflow-auto max-h-64 rounded-xl border border-slate-200"><table className="w-full text-sm"><thead className="sticky top-0 bg-slate-50"><tr className="text-left text-xs uppercase tracking-wide text-slate-500"><th className="py-2 px-3">Quốc gia</th><th className="px-2 text-right">Kỳ này</th><th className="px-2 text-right">Năm ngoái</th><th className="px-3 text-right">%</th></tr></thead>
          <tbody>{rows.map((r) => <tr key={r.name} className="border-t border-slate-100"><td className="py-1.5 px-3">{r.name}</td><td className="px-2 text-right font-semibold tabular-nums">{fmt(r.a)}</td><td className="px-2 text-right tabular-nums text-slate-500">{fmt(r.b)}</td><td className={`px-3 text-right tabular-nums ${cl(r.growth_pct)}`}>{pct(r.growth_pct)}</td></tr>)}</tbody></table></div>
      </div>
      <p className="text-xs text-slate-500 mt-1">Không tính chuyến hủy/hoãn. “—” khi cùng kỳ năm ngoái bằng 0 (không tính được %).</p>
    </div>);
}
