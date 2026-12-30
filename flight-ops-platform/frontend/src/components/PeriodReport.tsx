import { useEffect, useMemo, useState } from "react";
import { Bar, CartesianGrid, ComposedChart, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { get, fmt, dmy, Named, Pt, Summary } from "../api";
import YoyCompare from "./YoyCompare";
import { Card, COLORS, DateInput, Err, Skeleton, StatusBadge, useData } from "./ui";

interface Row { id: number; flight_number: string; airline: string | null; city: string | null; country: string | null; scheduled_at: string; status: string | null }
type Mode = "day" | "week" | "month" | "quarter" | "year" | "custom";
const MODES: [Mode, string][] = [["day", "Ngày"], ["week", "Tuần"], ["month", "Tháng"], ["quarter", "Quý"], ["year", "Năm"], ["custom", "Tùy chọn"]];
const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const P = (s: string) => new Date(s + "T00:00:00");
const vn = (s: string) => dmy(s);

function range(mode: Mode, anchor: string, custom: { from: string; to: string }): [string, string, string] {
  const d = P(anchor);
  if (mode === "day") return [anchor, anchor, `Ngày ${vn(anchor)}`];
  if (mode === "week") { const s = new Date(d); s.setDate(d.getDate() - ((d.getDay() + 6) % 7)); const e = new Date(s); e.setDate(s.getDate() + 6); return [iso(s), iso(e), `Tuần ${vn(iso(s))} – ${vn(iso(e))}`]; }
  if (mode === "month") return [iso(new Date(d.getFullYear(), d.getMonth(), 1)), iso(new Date(d.getFullYear(), d.getMonth() + 1, 0)), `Tháng ${d.getMonth() + 1}/${d.getFullYear()}`];
  if (mode === "quarter") { const q = Math.floor(d.getMonth() / 3); return [iso(new Date(d.getFullYear(), q * 3, 1)), iso(new Date(d.getFullYear(), q * 3 + 3, 0)), `Quý ${q + 1}/${d.getFullYear()}`]; }
  if (mode === "year") return [`${d.getFullYear()}-01-01`, `${d.getFullYear()}-12-31`, `Năm ${d.getFullYear()}`];
  return [custom.from, custom.to, custom.from && custom.to ? `${vn(custom.from)} – ${vn(custom.to)}` : "Chọn khoảng ngày"];
}
function step(mode: Mode, anchor: string, n: number) {
  const d = P(anchor);
  if (mode === "day") d.setDate(d.getDate() + n); else if (mode === "week") d.setDate(d.getDate() + 7 * n);
  else if (mode === "month") d.setMonth(d.getMonth() + n, 1); else if (mode === "quarter") d.setMonth(d.getMonth() + 3 * n, 1); else d.setFullYear(d.getFullYear() + n, 0, 1);
  return iso(d);
}
const days = (a: string, b: string) => Math.round((P(b).getTime() - P(a).getTime()) / 864e5) + 1;
const delta = (a: number, b: number) => (b ? Math.round(((a - b) / b) * 1000) / 10 : null);
const STG = [["Đã đến", "arrived", "bg-emerald-50 text-emerald-700"], ["Đúng giờ", "on time", "bg-blue-50 text-blue-700"], ["Hoãn (không tính vào tổng)", "delay", "bg-amber-50 text-amber-800"], ["Đã hủy (không tính vào tổng)", "cancel", "bg-red-50 text-red-700"]] as const;


type Gran = "day" | "week" | "month";
const pad2 = (n: number) => String(n).padStart(2, "0");
function isoWeekKey(d: Date) {
  const t = new Date(d); t.setDate(t.getDate() + 3 - ((t.getDay() + 6) % 7)); const y = t.getFullYear(); const j = new Date(y, 0, 4);
  return `${y}-W${pad2(1 + Math.round(((t.getTime() - j.getTime()) / 864e5 - 3 + ((j.getDay() + 6) % 7)) / 7))}`;
}
const keyOf = (d: Date, g: Gran) => (g === "week" ? isoWeekKey(d) : g === "month" ? `${d.getFullYear()}-${pad2(d.getMonth() + 1)}` : iso(d));
/** Every bucket of the range (empty ones included, so growth is measured against the true previous period). */
function buckets(from: string, to: string, g: Gran) {
  const out: { key: string; start: Date }[] = []; const end = P(to); let d = P(from);
  if (g === "week") d.setDate(d.getDate() - ((d.getDay() + 6) % 7)); if (g === "month") d = new Date(d.getFullYear(), d.getMonth(), 1);
  while (d <= end && out.length < 800) { out.push({ key: keyOf(d, g), start: new Date(d) }); d = g === "week" ? new Date(d.getFullYear(), d.getMonth(), d.getDate() + 7) : g === "month" ? new Date(d.getFullYear(), d.getMonth() + 1, 1) : new Date(d.getFullYear(), d.getMonth(), d.getDate() + 1); }
  return out;
}
const lastYear = (d: Date, g: Gran) => { if (g === "week") return new Date(d.getFullYear(), d.getMonth(), d.getDate() - 364); const x = new Date(d.getFullYear() - 1, d.getMonth(), d.getDate()); return x.getMonth() !== d.getMonth() ? new Date(d.getFullYear() - 1, d.getMonth(), 28) : x; };
const shiftYear = (s: string) => iso(lastYear(P(s), "day"));
const bucketLabel = (key: string) => (/^\d{4}-\d{2}$/.test(key) ? `${key.slice(5)}/${key.slice(0, 4)}` : dmy(key));
const sign = (v: number) => (v > 0 ? "+" : "");
/** Change badge. `bad` = an increase is bad news (cancelled / delayed flights). */
function Chg({ a, b, label, bad }: { a: number; b?: number | null; label: string; bad?: boolean }) {
  const d = b == null ? null : delta(a, b);
  if (d == null) return <div className="text-xs mt-0.5 text-slate-400">{label}: —</div>;
  const good = d === 0 ? null : (d > 0) !== !!bad;
  return <div className={`text-xs mt-0.5 ${good == null ? "text-slate-500" : good ? "text-emerald-600" : "text-red-600"}`}>{d > 0 ? "▲" : d < 0 ? "▼" : "■"} {sign(d)}{d}% {label} <span className="text-slate-400">({fmt(b)})</span></div>;
}

export interface PeriodInit { mode: Mode; anchor?: string; from?: string; to?: string; nonce: number }
/** Convert a backend bucket label (day / 2026-W05 / 2026-03 / 2026-Q1 / 2026) into a PeriodInit. */
export function periodFromBucket(period: string, nonce: number): PeriodInit {
  let m;
  if ((m = /^(\d{4})-W(\d{2})$/.exec(period))) { const j = new Date(+m[1], 0, 4); j.setDate(j.getDate() - ((j.getDay() + 6) % 7) + (+m[2] - 1) * 7); return { mode: "week", anchor: iso(j), nonce }; }
  if ((m = /^(\d{4})-(\d{2})$/.exec(period))) return { mode: "month", anchor: `${m[1]}-${m[2]}-01`, nonce };
  if ((m = /^(\d{4})-Q([1-4])$/.exec(period))) return { mode: "quarter", anchor: `${m[1]}-${String((+m[2] - 1) * 3 + 1).padStart(2, "0")}-01`, nonce };
  if (/^\d{4}$/.test(period)) return { mode: "year", anchor: `${period}-01-01`, nonce };
  return { mode: "day", anchor: period, nonce };
}

async function allFlights(from: string, to: string): Promise<Row[]> {
  const out: Row[] = []; let page = 1, total = 0;
  do { const r = await get<{ total: number; items: Row[] }>("/flights", { date_from: from, date_to: to, page, page_size: 200, sort: "scheduled_at", order: "asc" });
    total = r.total; out.push(...r.items); page++; if (!r.items.length) break; } while (out.length < total);
  return out;
}

export default function PeriodReport({ rev, dateMax, dateMin, init }: { rev: number; dateMax?: string | null; dateMin?: string | null; init?: PeriodInit | null }) {
  const today = iso(new Date());
  const [mode, setMode] = useState<Mode>("day"); const [anchor, setAnchor] = useState(today);
  const [custom, setCustom] = useState({ from: "", to: "" });
  useEffect(() => {
    if (!init) return;
    setMode(init.mode);
    if (init.anchor) setAnchor(init.anchor);
    if (init.mode === "custom") setCustom({ from: init.from ?? "", to: init.to ?? "" });
  }, [init?.nonce]);
  const [from, to, label] = useMemo(() => range(mode, anchor, custom), [mode, anchor, custom]);
  const ok = !!from && !!to && from <= to;
  const n = ok ? days(from, to) : 0;
  const [prevFrom, prevTo] = useMemo(() => {
    if (!ok) return ["", ""];
    if (mode !== "custom") { const r = range(mode, step(mode, anchor, -1), custom); return [r[0], r[1]]; }
    const t = iso(new Date(P(from).getTime() - 864e5)); return [iso(new Date(P(t).getTime() - (n - 1) * 864e5)), t];
  }, [ok, mode, anchor, from, n]);
  const lyFrom = ok ? (mode === "week" ? iso(lastYear(P(from), "week")) : shiftYear(from)) : ""; const lyTo = ok ? (mode === "week" ? iso(lastYear(P(to), "week")) : shiftYear(to)) : "";
  const gran: Gran = mode === "year" || n > 120 ? "month" : mode === "quarter" || n > 62 ? "week" : "day";
  const f = { date_from: from, date_to: to, granularity: gran };
  const key = [from, to, rev];
  const sm = useData(() => ok ? get<Summary>("/stats/summary", f) : Promise.resolve(null), key);
  const pv = useData(() => ok ? get<Summary>("/stats/summary", { date_from: prevFrom, date_to: prevTo }) : Promise.resolve(null), key.concat(prevFrom));
  const ly = useData(() => ok ? get<Summary>("/stats/summary", { date_from: lyFrom, date_to: lyTo }) : Promise.resolve(null), key.concat(lyFrom));
  const tly = useData(() => ok && mode !== "day" ? get<Pt[]>("/stats/timeseries", { date_from: lyFrom, date_to: lyTo, granularity: gran }) : Promise.resolve([]), key.concat(mode, gran, lyFrom));
  const co = useData(() => ok ? get<Named[]>("/stats/by-country", f) : Promise.resolve([]), key);
  const ci = useData(() => ok ? get<Named[]>("/stats/by-city", f) : Promise.resolve([]), key);
  const al = useData(() => ok ? get<Named[]>("/stats/by-airline", f) : Promise.resolve([]), key);
  const st = useData(() => ok ? get<Named[]>("/stats/by-status", f).catch(() => null) : Promise.resolve([]), key);
  const ts = useData(() => ok && mode !== "day" ? get<Pt[]>("/stats/timeseries", f) : Promise.resolve([]), key.concat(mode, gran));
  const fl = useData(() => ok && mode === "day" ? allFlights(from, to) : Promise.resolve([] as Row[]), key.concat(mode));
  const s = sm.data; const total = s?.total_flights ?? 0;
  const cnt = (k: string) => (st.data ?? []).filter((r) => r.name.toLowerCase().includes(k)).reduce((a, r) => a + r.flights, 0);
  const hours = Array.from({ length: 24 }, (_, h) => ({ p: String(h).padStart(2, "0") + "h", flights: (fl.data ?? []).filter((r) => +r.scheduled_at.slice(11, 13) === h).length }));
  const rows = useMemo(() => {
    if (!ok || mode === "day") return [];
    const cur = new Map((ts.data ?? []).map((r) => [r.period, r.flights])); const old = new Map((tly.data ?? []).map((r) => [r.period, r.flights]));
    const hasLy = old.size > 0; let prev: number | null = null;
    return buckets(from, to, gran).map((b) => {
      const flights = cur.get(b.key) ?? 0; const lyv = hasLy ? old.get(keyOf(lastYear(b.start, gran), gran)) ?? 0 : null;
      const r = { key: b.key, p: bucketLabel(b.key), flights, diff: prev == null ? null : flights - prev, mom: prev == null ? null : delta(flights, prev), ly: lyv, yoy: lyv == null ? null : delta(flights, lyv) };
      prev = flights; return r;
    });
  }, [ok, mode, from, to, gran, ts.data, tly.data]);
  const series: any[] = mode === "day" ? hours : rows.map((r) => ({ p: r.p, flights: r.flights, growth: r.mom }));
  const unit = ({ day: "ngày", week: "tuần", month: "tháng" } as Record<string, string>)[gran];
  const p = s && pv.data ? pv.data : null; const y = s && ly.data ? ly.data : null;
  const pLabel = ({ day: "hôm qua", week: "tuần trước", month: "tháng trước", quarter: "quý trước", year: "năm trước", custom: "kỳ trước" } as Record<Mode, string>)[mode];
  const yLabel = ({ day: "cùng ngày năm trước", week: "cùng tuần năm trước", month: "cùng tháng năm trước", quarter: "cùng quý năm trước", year: "", custom: "cùng kỳ năm trước" } as Record<Mode, string>)[mode];
  const avg = n > 0 ? Math.round((total / n) * 10) / 10 : 0;
  const err = sm.err || co.err || ci.err || al.err || fl.err || ts.err;
  const ctl = "btn btn-ghost !px-2.5";
  return (
    <Card title={`Báo cáo theo kỳ — ${label}`} hint="Chọn Ngày / Tuần / Tháng / Quý / Năm hoặc khoảng tùy chọn."
      right={<div className="inline-flex bg-slate-100 rounded-xl p-1 gap-0.5">{MODES.map(([v, l]) => (
        <button key={v} onClick={() => setMode(v)} className={`px-3 py-1 rounded-lg text-sm transition ${mode === v ? "bg-white shadow-sm font-semibold text-brand-700" : "text-slate-600 hover:text-slate-900"}`}>{l}</button>))}</div>}>
      <div className="flex flex-wrap items-center gap-2 mb-4">
        {mode === "custom" ? <>
          <DateInput aria-label="Từ ngày" className="field !w-[150px]" value={custom.from} onChange={(v) => setCustom({ ...custom, from: v })} /><span className="text-slate-400">→</span>
          <DateInput aria-label="Đến ngày" className="field !w-[150px]" value={custom.to} onChange={(v) => setCustom({ ...custom, to: v })} />
          {dateMax && <button className="btn btn-ghost" onClick={() => setCustom({ from: custom.from || dateMax, to: dateMax })}>Đến ngày dữ liệu mới nhất</button>}</> : <>
          <button className={ctl} aria-label="Kỳ trước" onClick={() => setAnchor(step(mode, anchor, -1))}>‹</button>
          {(() => {
            const ay = P(anchor).getFullYear(), am = P(anchor).getMonth();
            const y0 = Math.min(+(dateMin ?? today).slice(0, 4), ay), y1 = Math.max(+(dateMax ?? today).slice(0, 4), +today.slice(0, 4), ay);
            const years = Array.from({ length: y1 - y0 + 1 }, (_, i) => y1 - i);
            const setYM = (y: number, mo: number) => setAnchor(`${y}-${String(mo + 1).padStart(2, "0")}-01`);
            const Y = <select aria-label="Năm" className="field !w-auto" value={ay} onChange={(e) => setYM(+e.target.value, mode === "year" ? 0 : am)}>{years.map((y) => <option key={y} value={y}>{y}</option>)}</select>;
            if (mode === "month") return <>
              <select aria-label="Tháng" className="field !w-auto" value={am} onChange={(e) => setYM(ay, +e.target.value)}>{Array.from({ length: 12 }, (_, i) => <option key={i} value={i}>Tháng {i + 1}</option>)}</select>{Y}</>;
            if (mode === "quarter") return <>
              <select aria-label="Quý" className="field !w-auto" value={Math.floor(am / 3)} onChange={(e) => setYM(ay, +e.target.value * 3)}>{[0, 1, 2, 3].map((q) => <option key={q} value={q}>Quý {q + 1}</option>)}</select>{Y}</>;
            if (mode === "year") return Y;
            return <DateInput aria-label={mode === "week" ? "Chọn ngày bất kỳ trong tuần" : "Ngày"} className="field !w-[150px]" value={anchor} onChange={(v) => v && setAnchor(v)} />;
          })()}
          <button className={ctl} aria-label="Kỳ sau" onClick={() => setAnchor(step(mode, anchor, 1))}>›</button>
          <button className="btn btn-ghost" onClick={() => setAnchor(today)}>Hôm nay</button>
          {dateMax && dateMax !== anchor && <button className="btn btn-ghost" onClick={() => setAnchor(dateMax)}>Ngày dữ liệu mới nhất ({vn(dateMax)})</button>}</>}
        {ok && <span className="text-sm text-slate-500 ml-auto">{vn(from)} → {vn(to)} • {n} ngày</span>}
      </div>
      <Err e={err} />
      {!ok ? <div className="text-center py-8 text-slate-500">Chọn đủ “từ ngày” và “đến ngày” (từ ≤ đến).</div>
        : sm.loading && !s ? <Skeleton h={220} />
        : total === 0 ? <div className="text-center py-8"><div className="text-4xl mb-2">🛬</div><div className="font-medium text-slate-700">Chưa có dữ liệu cho {label.toLowerCase()}</div>
            <div className="text-sm text-slate-500 mt-1">Đồng bộ dữ liệu của kỳ này ở trang “Dữ liệu”, hoặc chuyển sang kỳ khác.</div></div>
        : <div className="space-y-5">
          <div className="grid grid-cols-2 md:grid-cols-4 xl:grid-cols-8 gap-3">
            <div className="rounded-xl bg-slate-50 p-3 col-span-2 xl:col-span-2"><div className="text-2xl font-bold">{fmt(total)}</div><div className="text-sm text-slate-600">Tổng chuyến</div>
              <Chg a={total} b={p?.total_flights} label={`so với ${pLabel}`} />{yLabel && <Chg a={total} b={y?.total_flights} label={`so với ${yLabel}`} />}</div>
            {STG.map(([l, k, c]) => { const cur = k === "cancel" ? s?.cancelled_flights ?? 0 : k === "delay" ? s?.delayed_flights ?? 0 : null; const old = k === "cancel" ? p?.cancelled_flights : k === "delay" ? p?.delayed_flights : null;
              return <div key={k} className={`rounded-xl p-3 ${c}`}><div className="text-2xl font-bold">{cur != null ? fmt(cur) : st.data ? fmt(cnt(k)) : "—"}</div><div className="text-sm">{l}</div>{cur != null && <Chg a={cur} b={old} label={`so với ${pLabel}`} bad />}</div>; })}
            <div className="rounded-xl bg-slate-50 p-3"><div className="text-2xl font-bold">{fmt(s?.international_flights)}</div><div className="text-sm text-slate-600">Quốc tế</div>
              <Chg a={s?.international_flights ?? 0} b={p?.international_flights} label={`so với ${pLabel}`} /></div>
            <div className="rounded-xl bg-slate-50 p-3"><div className="text-2xl font-bold">{n > 1 ? fmt(avg) : fmt(s?.countries)}</div><div className="text-sm text-slate-600">{n > 1 ? "TB / ngày" : "Quốc gia"}</div>
              {n > 1 ? <Chg a={avg} b={p ? Math.round((p.total_flights / Math.max(1, days(prevFrom, prevTo))) * 10) / 10 : null} label={`so với ${pLabel}`} /> : <Chg a={s?.countries ?? 0} b={p?.countries} label={`so với ${pLabel}`} />}</div>
          </div>
          <YoyCompare from={from} to={to} lyFrom={lyFrom} lyTo={lyTo} label={label} rev={rev} />
          <div><div className="text-sm font-medium text-slate-700 mb-1">{mode === "day" ? "Số chuyến theo giờ (giờ lịch)" : `Số chuyến & % tăng trưởng theo ${unit} (so với ${unit} liền trước)`}</div>
            {series.length ? <ResponsiveContainer width="100%" height={230}><ComposedChart data={series}><CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e5e9f0" /><XAxis dataKey="p" fontSize={11} minTickGap={mode === "day" ? 0 : 18} interval={mode === "day" ? 1 : "preserveStartEnd"} tickLine={false} />
              <YAxis yAxisId="l" fontSize={11} allowDecimals={false} tickLine={false} axisLine={false} width={30} />{mode !== "day" && <YAxis yAxisId="r" orientation="right" fontSize={11} tickLine={false} axisLine={false} width={44} tickFormatter={(v) => `${v}%`} />}
              <Tooltip contentStyle={{ borderRadius: 10, fontSize: 13 }} formatter={(v: any, k: any) => (k === "growth" ? [v == null ? "—" : `${sign(v)}${v}%`, "Tăng trưởng"] : [v + " chuyến", "Số chuyến"])} cursor={{ fill: "#f1f5f9" }} />
              <Bar yAxisId="l" dataKey="flights" fill={COLORS[0]} radius={[4, 4, 0, 0]} maxBarSize={36} />{mode !== "day" && <Line yAxisId="r" type="monotone" dataKey="growth" stroke={COLORS[1]} strokeWidth={2} dot={{ r: 2 }} connectNulls />}</ComposedChart></ResponsiveContainer> : <Skeleton h={210} />}</div>
          {mode !== "day" && rows.length > 1 && <div>
            <div className="text-sm font-semibold text-slate-800 mb-2">Tăng trưởng từng {unit}</div>
            <div className="overflow-x-auto max-h-80 overflow-y-auto rounded-xl border border-slate-200"><table className="w-full text-sm"><thead className="sticky top-0 bg-slate-50"><tr className="text-left text-xs uppercase tracking-wide text-slate-500"><th className="py-2 px-3">{gran === "day" ? "Ngày" : gran === "week" ? "Tuần" : "Tháng"}</th><th className="px-2 text-right">Chuyến</th><th className="px-2 text-right">Chênh lệch</th><th className="px-2 text-right">% so với {unit} trước</th><th className="px-2 text-right">Cùng {unit} năm trước</th><th className="px-3 text-right">% so cùng {unit} năm trước</th></tr></thead>
              <tbody>{rows.map((r) => { const cl = (v: number | null) => (v == null || v === 0 ? "text-slate-500" : v > 0 ? "text-emerald-600" : "text-red-600"); const f1 = (v: number | null) => (v == null ? "—" : `${v > 0 ? "▲ " : v < 0 ? "▼ " : ""}${sign(v)}${v}%`);
                return <tr key={r.key} className="border-t border-slate-100"><td className="py-1.5 px-3 tabular-nums">{r.p}</td><td className="px-2 text-right font-semibold tabular-nums">{fmt(r.flights)}</td><td className={`px-2 text-right tabular-nums ${cl(r.diff)}`}>{r.diff == null ? "—" : `${sign(r.diff)}${fmt(r.diff)}`}</td><td className={`px-2 text-right tabular-nums ${cl(r.mom)}`}>{f1(r.mom)}</td><td className="px-2 text-right tabular-nums text-slate-500">{fmt(r.ly)}</td><td className={`px-3 text-right tabular-nums ${cl(r.yoy)}`}>{f1(r.yoy)}</td></tr>; })}</tbody></table></div>
            <p className="text-xs text-slate-500 mt-1">Không tính chuyến hủy/hoãn. “—” = chưa có kỳ để so sánh; % không xác định khi kỳ gốc bằng 0.</p></div>}
          <div>
            <div className="text-sm font-semibold text-slate-800 mb-2">Chi tiết đầy đủ</div>
            <div className="grid md:grid-cols-3 gap-4">{([["Tất cả quốc gia", co.data, 0], ["Tất cả thành phố", ci.data, 1], ["Tất cả hãng bay", al.data, 2]] as const).map(([t, g, i]) => (
              <div key={t} className="rounded-xl border border-slate-200 overflow-hidden"><div className="px-3 py-2 bg-slate-50 text-sm font-medium flex justify-between"><span>{t}</span><span className="text-slate-500">{g?.length ?? 0}</span></div>
                <div className="max-h-72 overflow-y-auto"><table className="w-full text-sm"><tbody>{(g ?? []).map((r) => (
                  <tr key={r.name + (r.country ?? "")} className="border-t border-slate-100"><td className="px-3 py-1.5">{r.name}{i === 1 && r.country && <span className="block text-xs text-slate-400">{r.country}</span>}</td><td className="px-2 text-right font-semibold tabular-nums">{fmt(r.flights)}</td><td className="px-3 text-right text-xs text-slate-500 tabular-nums w-14">{((r.flights / total) * 100).toFixed(1)}%</td></tr>))}</tbody></table></div></div>))}</div>
          </div>
          {mode === "day" && <details open><summary className="cursor-pointer text-sm font-semibold text-slate-800">Danh sách {fmt(fl.data?.length ?? 0)} chuyến trong ngày</summary>
            <div className="overflow-x-auto mt-2 max-h-[28rem] overflow-y-auto"><table className="w-full text-sm"><thead className="sticky top-0 bg-white"><tr className="text-left text-xs uppercase tracking-wide text-slate-500 border-b"><th className="py-2 px-2">Giờ</th><th className="px-2">Số hiệu</th><th className="px-2">Hãng</th><th className="px-2">Từ</th><th className="px-2">Quốc gia</th><th className="px-2">Trạng thái</th></tr></thead>
              <tbody>{(fl.data ?? []).map((r) => <tr key={r.id} className="border-b border-slate-100"><td className="px-2 py-1.5 tabular-nums">{r.scheduled_at.slice(11, 16)}</td><td className="px-2 font-semibold text-brand-700">{r.flight_number}</td><td className="px-2">{r.airline ?? "—"}</td><td className="px-2">{r.city ?? "—"}</td><td className="px-2">{r.country ?? "Chưa xác định"}</td><td className="px-2"><StatusBadge s={r.status} /></td></tr>)}</tbody></table></div></details>}
          {mode !== "day" && <p className="text-xs text-slate-500">Muốn xem từng chuyến của kỳ này: vào trang “Chuyến bay” và đặt khoảng ngày tương ứng; hoặc dùng “Xuất báo cáo” ở trang “Tổng quan” để tải Excel/PDF.</p>}
        </div>}
    </Card>);
}
