import { useMemo, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Options, get, fmt, dmy } from "../api";
import { Card, COLORS, DateInput, Empty, Err, Skeleton, useData } from "../components/ui";

// ───────────── types (mirror backend/app/stats.py) ─────────────
type Tier = "hot" | "stable" | "down" | "new" | "lost";
interface MRow { name: string; country: string | null; flights: number; share: number; per_day: number; prev: number; prev_diff: number; prev_pct: number | null; yoy: number; yoy_diff: number; yoy_pct: number | null; status: Tier }
interface MSum { total: number; prev: number; prev_pct: number | null; yoy: number; yoy_pct: number | null; yoy_available: boolean; n: number; n_new: number; n_lost: number; top1_share: number; top3_share: number; top1_name: string | null; intl?: number; intl_prev?: number; intl_yoy?: number; intl_share?: number }
interface Markets { by: string; date_from: string; date_to: string; days: number; prev_from: string; prev_to: string; yoy_from: string; yoy_to: string; summary: MSum; rows: MRow[] }
interface Season { years: number[]; cells: { year: number; month: number; flights: number; days: number; per_day: number; partial: boolean }[]; months: { month: number; avg_per_day: number | null; years: number; index: number | null }[]; min_days: number; peak: number[]; low: number[] }
interface WH { days: number; weekday: { weekday: number; flights: number; days: number; avg: number | null }[]; hours: { hour: number; flights: number; avg: number | null }[]; heatmap: number[][] }

// ───────────── helpers ─────────────
const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const P = (s: string) => new Date(s + "T00:00:00");
const addDays = (s: string, n: number) => { const d = P(s); d.setDate(d.getDate() + n); return iso(d); };
const sign = (v: number) => (v > 0 ? "+" : "");
const pctTxt = (v?: number | null) => (v == null ? "—" : `${v > 0 ? "▲ " : v < 0 ? "▼ " : ""}${sign(v)}${v}%`);
const tone = (v?: number | null, bad = false) => (v == null || v === 0 ? "text-slate-500" : (v > 0) !== bad ? "text-emerald-600" : "text-red-600");
const WD = ["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "CN"];
const TIER: Record<Tier, [string, string]> = {
  hot: ["Tăng nhanh", "bg-emerald-50 text-emerald-700 ring-emerald-200"], stable: ["Ổn định", "bg-slate-50 text-slate-600 ring-slate-200"],
  down: ["Suy giảm", "bg-red-50 text-red-700 ring-red-200"], new: ["Mới", "bg-blue-50 text-blue-700 ring-blue-200"], lost: ["Đã mất", "bg-amber-50 text-amber-800 ring-amber-200"] };
const Badge = ({ t }: { t: Tier }) => <span className={`px-2 py-0.5 rounded-full text-xs font-medium ring-1 whitespace-nowrap ${TIER[t][1]}`}>{TIER[t][0]}</span>;
const Kpi = ({ v, l, children, cls = "bg-slate-50" }: { v: string; l: string; children?: React.ReactNode; cls?: string }) => (
  <div className={`rounded-xl p-3 ${cls}`}><div className="text-2xl font-bold">{v}</div><div className="text-sm text-slate-600">{l}</div>{children}</div>);
const Delta = ({ v, label, base }: { v?: number | null; label: string; base?: number }) => (
  <div className={`text-xs mt-0.5 ${tone(v)}`}>{pctTxt(v)} {label}{base != null && <span className="text-slate-400"> ({fmt(base)})</span>}</div>);

function csv(name: string, head: string[], rows: (string | number | null)[][]) {
  const q = (c: string | number | null) => `"${String(c ?? "").replace(/"/g, '""')}"`;
  const blob = new Blob(["\ufeff" + [head, ...rows].map((r) => r.map(q).join(",")).join("\r\n")], { type: "text/csv;charset=utf-8" });
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

// ───────────── nhãn "kỳ" theo kỳ phân tích đã chọn ─────────────
interface Lbl { cur: string; prev: string; yoy: string | null }
const LBL: Record<string, Lbl> = {
  "30": { cur: "30 ngày gần nhất", prev: "30 ngày trước đó", yoy: "30 ngày cùng kỳ năm trước" },
  "90": { cur: "90 ngày gần nhất", prev: "90 ngày trước đó", yoy: "90 ngày cùng kỳ năm trước" },
  mtd: { cur: "Tháng này", prev: "tháng trước", yoy: "cùng tháng năm trước" },
  qtd: { cur: "Quý này", prev: "quý trước", yoy: "cùng quý năm trước" },
  ytd: { cur: "Năm nay", prev: "năm trước", yoy: null },  // so với năm trước chính là so cùng kỳ năm trước → không lặp
  custom: { cur: "Khoảng đã chọn", prev: "kỳ trước", yoy: "cùng kỳ năm trước" },
};
const cap = (t: string) => t.charAt(0).toUpperCase() + t.slice(1);
/** Tháng/quý/năm đến nay so với đúng tháng/quý/năm lịch trước đó (cùng số ngày đã trôi qua); các kỳ khác để backend lấy kỳ liền trước cùng độ dài. */
function prevCalendar(k: string, from: string, to: string): [string, string] | null {
  const f = P(from), n = Math.round((P(to).getTime() - f.getTime()) / 864e5);
  let ps: Date, pend: Date;
  if (k === "mtd") { ps = new Date(f.getFullYear(), f.getMonth() - 1, 1); pend = new Date(f.getFullYear(), f.getMonth(), 0); }
  else if (k === "qtd") { ps = new Date(f.getFullYear(), f.getMonth() - 3, 1); pend = new Date(f.getFullYear(), f.getMonth(), 0); }
  else if (k === "ytd") { ps = new Date(f.getFullYear() - 1, 0, 1); pend = new Date(f.getFullYear() - 1, 11, 31); }
  else return null;
  const e = new Date(ps.getFullYear(), ps.getMonth(), ps.getDate() + n);
  return [iso(ps), iso(e > pend ? pend : e)];
}

// ───────────── period picker ─────────────
const PRESETS: [string, string][] = [["30", "30 ngày gần nhất"], ["90", "90 ngày gần nhất"], ["mtd", "Tháng này (đến nay)"], ["qtd", "Quý này (đến nay)"], ["ytd", "Năm nay (đến nay)"], ["custom", "Tùy chọn"]];
function presetRange(k: string, end: string): [string, string] {
  const d = P(end);
  if (k === "30") return [addDays(end, -29), end];
  if (k === "90") return [addDays(end, -89), end];
  if (k === "mtd") return [iso(new Date(d.getFullYear(), d.getMonth(), 1)), end];
  if (k === "qtd") return [iso(new Date(d.getFullYear(), Math.floor(d.getMonth() / 3) * 3, 1)), end];
  return [`${d.getFullYear()}-01-01`, end];
}

// ───────────── market table ─────────────
function MarketTable({ d, by, title, lb }: { d: Markets; by: "country" | "city" | "airline"; title: string; lb: Lbl }) {
  const [q, setQ] = useState(""); const [tier, setTier] = useState<Tier | "all">("all"); const [sort, setSort] = useState<"flights" | "yoy_pct" | "yoy_diff" | "prev_pct" | "prev_diff">("flights");
  const hasYoy = d.summary.yoy_available && !!lb.yoy; const yl = lb.yoy ?? "";
  const rows = useMemo(() => d.rows.filter((r) => (tier === "all" || r.status === tier) && r.name.toLowerCase().includes(q.toLowerCase()))
    .sort((a, b) => sort === "flights" ? b.flights - a.flights : ((b[sort] ?? -Infinity) as number) - ((a[sort] ?? -Infinity) as number)), [d, q, tier, sort]);
  const cnt = (t: Tier) => d.rows.filter((r) => r.status === t).length;
  const head = [by === "country" ? "Quốc gia" : by === "city" ? "Thành phố" : "Hãng bay", ...(by === "city" ? ["Quốc gia"] : []), "Chuyến", "Tỷ trọng %", "TB/ngày", cap(lb.prev), `% so với ${lb.prev}`, ...(hasYoy ? [cap(yl), `% so với ${yl}`] : []), "Phân loại"];
  return (
    <Card title={title} hint={`${lb.cur}: ${dmy(d.date_from)} → ${dmy(d.date_to)} (${d.days} ngày) • ${cap(lb.prev)}: ${dmy(d.prev_from)} → ${dmy(d.prev_to)}${lb.yoy ? ` • ${cap(yl)}: ${dmy(d.yoy_from)} → ${dmy(d.yoy_to)}${hasYoy ? "" : " (chưa có dữ liệu)"}` : ""}`}
      right={<button className="btn btn-ghost" onClick={() => csv(`${by}_${d.date_from}_${d.date_to}.csv`, head, rows.map((r) => [r.name, ...(by === "city" ? [r.country] : []), r.flights, r.share, r.per_day, r.prev, r.prev_pct, ...(hasYoy ? [r.yoy, r.yoy_pct] : []), TIER[r.status][0]]))}>⬇ CSV</button>}>
      <div className="flex flex-wrap items-center gap-2 mb-3 text-sm">
        <input className="field !w-48" placeholder="Tìm tên…" value={q} onChange={(e) => setQ(e.target.value)} />
        {(["all", "hot", "stable", "down", "new", "lost"] as const).map((t) => (
          <button key={t} onClick={() => setTier(t)} className={`px-3 py-1 rounded-lg ${tier === t ? "bg-brand-600 text-white" : "bg-slate-100 text-slate-600 hover:bg-slate-200"}`}>{t === "all" ? `Tất cả (${d.rows.length})` : `${TIER[t][0]} (${cnt(t)})`}</button>))}
        <label className="ml-auto text-slate-500">Sắp xếp <select className="field !w-auto" value={sort} onChange={(e) => setSort(e.target.value as any)}>
          <option value="flights">Số chuyến</option>{hasYoy && <><option value="yoy_pct">% so với {yl}</option><option value="yoy_diff">Chênh lệch so với {yl}</option></>}<option value="prev_pct">% so với {lb.prev}</option><option value="prev_diff">Chênh lệch so với {lb.prev}</option></select></label>
      </div>
      {rows.length ? <div className="overflow-auto max-h-[560px] -mx-2"><table className="w-full text-sm"><thead className="sticky top-0 bg-white"><tr className="text-left text-xs uppercase tracking-wide text-slate-500 border-b">
        {head.map((h, i) => <th key={h} className={`py-2 px-2 ${i >= (by === "city" ? 2 : 1) && i < head.length - 1 ? "text-right" : ""}`}>{h}</th>)}</tr></thead>
        <tbody>{rows.map((r) => <tr key={r.name + (r.country ?? "")} className="border-b border-slate-100 last:border-0 hover:bg-slate-50">
          <td className="px-2 py-2 font-medium">{r.name}</td>{by === "city" && <td className="px-2 text-slate-500">{r.country}</td>}
          <td className="px-2 text-right font-semibold tabular-nums">{fmt(r.flights)}</td>
          <td className="px-2"><div className="flex items-center justify-end gap-2"><div className="h-2 rounded-full bg-brand-500/80" style={{ width: Math.max(2, r.share) * 0.9 }} /><span className="tabular-nums w-12 text-right">{r.share}%</span></div></td>
          <td className="px-2 text-right tabular-nums">{fmt(r.per_day)}</td><td className="px-2 text-right tabular-nums text-slate-500">{fmt(r.prev)}</td>
          <td className={`px-2 text-right tabular-nums ${tone(r.prev_pct)}`}>{pctTxt(r.prev_pct)}</td>
          {hasYoy && <><td className="px-2 text-right tabular-nums text-slate-500">{fmt(r.yoy)}</td><td className={`px-2 text-right tabular-nums ${tone(r.yoy_pct)}`}>{pctTxt(r.yoy_pct)}</td></>}
          <td className="px-2"><Badge t={r.status} /></td></tr>)}</tbody></table></div> : <Empty />}
      <p className="text-xs text-slate-500 mt-2">{`Phân loại theo % so với ${hasYoy ? yl : lb.prev}${hasYoy ? ` (nếu chưa có dữ liệu thì theo ${lb.prev})` : ""}: tăng nhanh ≥ +20%, suy giảm ≤ −20%. “Mới” = chưa có chuyến ở ${lb.prev}${hasYoy ? ` và ${yl}` : ""}; “Đã mất” = có trước đó nhưng ${lb.cur.toLowerCase()} không còn chuyến.`} Không tính chuyến hủy/hoãn.</p>
    </Card>);
}

// ───────────── overview + auto insights ─────────────
function Overview({ co, ci, al, lb }: { co: Markets; ci: Markets | null; al: Markets | null; lb: Lbl }) {
  const s = co.summary; const useYoy = s.yoy_available && !!lb.yoy; const basis = useYoy ? "yoy" : "prev"; const bl = `so với ${useYoy ? lb.yoy : lb.prev}`;
  const g = (r: MRow) => (basis === "yoy" ? r.yoy_pct : r.prev_pct); const dif = (r: MRow) => (basis === "yoy" ? r.yoy_diff : r.prev_diff);
  const minF = Math.max(3, Math.round(s.total * 0.01));
  const hot = co.rows.filter((r) => r.status === "hot" && r.flights >= minF).sort((a, b) => dif(b) - dif(a)).slice(0, 5);
  const down = co.rows.filter((r) => r.status === "down" && Math.max(r.prev, r.yoy) >= minF).sort((a, b) => dif(a) - dif(b)).slice(0, 5);
  const fresh = co.rows.filter((r) => r.status === "new").slice(0, 5); const lost = co.rows.filter((r) => r.status === "lost").sort((a, b) => Math.max(b.prev, b.yoy) - Math.max(a.prev, a.yoy)).slice(0, 5);
  const routeNew = (ci?.rows ?? []).filter((r) => r.status === "new").slice(0, 6); const routeLost = (ci?.rows ?? []).filter((r) => r.status === "lost").sort((a, b) => Math.max(b.prev, b.yoy) - Math.max(a.prev, a.yoy)).slice(0, 6);
  const airNew = (al?.rows ?? []).filter((r) => r.status === "new").slice(0, 5);
  const tips: [string, string][] = [];
  hot.slice(0, 3).forEach((r) => tips.push(["🚀", `${r.name}: ${pctTxt(g(r))} ${bl} (${sign(dif(r))}${fmt(dif(r))} chuyến). Ưu tiên đẩy quảng bá, ưu đãi sớm và làm việc với đối tác/OTA của thị trường này.`]));
  down.slice(0, 3).forEach((r) => tips.push(["⚠️", `${r.name}: ${pctTxt(g(r))} ${bl}. Rà soát giá, kênh phân phối và lịch bay; cân nhắc chiến dịch kích cầu hoặc dịch chuyển ngân sách.`]));
  fresh.slice(0, 2).forEach((r) => tips.push(["🆕", `${r.name} xuất hiện mới (${fmt(r.flights)} chuyến): chuẩn bị nội dung đa ngôn ngữ, thanh toán/CSKH phù hợp và liên hệ đại lý tại thị trường này.`]));
  lost.slice(0, 2).forEach((r) => tips.push(["📉", `${r.name} không còn chuyến bay trong ${lb.cur.toLowerCase()} (trước đó ${fmt(Math.max(r.prev, r.yoy))}): kiểm tra chuyến thuê/chuyến theo mùa và điều chỉnh dự báo phòng.`]));
  if (s.top1_share >= 40) tips.push(["🎯", `Phụ thuộc cao vào ${s.top1_name} (${s.top1_share}% số chuyến). Nên đa dạng hóa thị trường để giảm rủi ro khi thị trường này biến động.`]);
  const List = ({ t, rows }: { t: string; rows: MRow[] }) => (
    <div className="rounded-xl border border-slate-200 overflow-hidden"><div className="px-3 py-2 bg-slate-50 text-sm font-medium">{t}</div>
      {rows.length ? <table className="w-full text-sm"><tbody>{rows.map((r) => <tr key={r.name} className="border-t border-slate-100"><td className="px-3 py-1.5">{r.name}</td><td className="px-2 text-right tabular-nums font-semibold">{fmt(r.flights)}</td>
        <td className={`px-3 text-right tabular-nums text-xs ${tone(g(r))}`}>{r.status === "new" || r.status === "lost" ? "" : pctTxt(g(r))}</td></tr>)}</tbody></table> : <div className="px-3 py-3 text-sm text-slate-400">Không có</div>}</div>);
  return (
    <div className="space-y-4">
      <Card title="Tổng quan thị trường" hint={`${lb.cur}: ${dmy(co.date_from)} → ${dmy(co.date_to)} (${co.days} ngày) • số chuyến bay đến là chỉ báo nhu cầu, không phải số khách hay số ghế`}>
        <div className="grid grid-cols-2 md:grid-cols-4 xl:grid-cols-6 gap-3">
          <Kpi v={fmt(s.total)} l="Tổng chuyến" cls="bg-blue-50"><Delta v={s.prev_pct} label={`so với ${lb.prev}`} base={s.prev} />{useYoy && <Delta v={s.yoy_pct} label={`so với ${lb.yoy}`} base={s.yoy} />}</Kpi>
          <Kpi v={fmt(s.intl)} l="Chuyến quốc tế"><Delta v={s.intl_prev ? Math.round(((s.intl! - s.intl_prev) / s.intl_prev) * 1000) / 10 : null} label={`so với ${lb.prev}`} base={s.intl_prev} /></Kpi>
          <Kpi v={`${s.intl_share ?? 0}%`} l="Tỷ trọng quốc tế" />
          <Kpi v={fmt(s.n)} l="Thị trường (quốc gia)"><div className="text-xs mt-0.5 text-slate-500">+{s.n_new} mới • −{s.n_lost} mất</div></Kpi>
          <Kpi v={`${s.top1_share}%`} l={`Lớn nhất: ${s.top1_name ?? "—"}`} cls={s.top1_share >= 40 ? "bg-amber-50" : "bg-slate-50"}><div className="text-xs mt-0.5 text-slate-500">Top 3 chiếm {s.top3_share}%</div></Kpi>
          <Kpi v={fmt(Math.round((s.total / co.days) * 10) / 10)} l="Chuyến / ngày" />
        </div>
      </Card>
      <div className="grid md:grid-cols-2 xl:grid-cols-4 gap-4">
        <List t={`🚀 Tăng nhanh (${bl})`} rows={hot} /><List t={`📉 Suy giảm (${bl})`} rows={down} /><List t="🆕 Thị trường mới" rows={fresh} /><List t="⛔ Không còn chuyến" rows={lost} />
      </div>
      <div className="grid md:grid-cols-2 gap-4">
        <Card title="Điểm đi (thành phố) mới" hint={`Chưa có chuyến ở ${lb.prev}${useYoy ? ` và ${lb.yoy}` : ""}`}>{routeNew.length ? <ul className="text-sm space-y-1">{routeNew.map((r) => <li key={r.name + r.country}><b>{r.name}</b> <span className="text-slate-500">{r.country}</span> — {fmt(r.flights)} chuyến</li>)}</ul> : <div className="text-sm text-slate-400">Không có</div>}</Card>
        <Card title="Điểm đi không còn chuyến">{routeLost.length ? <ul className="text-sm space-y-1">{routeLost.map((r) => <li key={r.name + r.country}><b>{r.name}</b> <span className="text-slate-500">{r.country}</span> — trước đó {fmt(Math.max(r.prev, r.yoy))} chuyến</li>)}</ul> : <div className="text-sm text-slate-400">Không có</div>}</Card>
      </div>
      {airNew.length > 0 && <Card title="Hãng bay mới"><div className="flex flex-wrap gap-2">{airNew.map((r) => <span key={r.name} className="px-3 py-1 rounded-lg bg-blue-50 text-blue-700 text-sm">{r.name} · {fmt(r.flights)} chuyến</span>)}</div></Card>}
      <Card title="Gợi ý hành động" hint={`Tự động từ số liệu (${bl}); chỉ mang tính tham khảo cho kế hoạch sales & marketing`}>
        {tips.length ? <ul className="space-y-2 text-sm">{tips.map(([i, t], k) => <li key={k} className="flex gap-2"><span>{i}</span><span>{t}</span></li>)}</ul> : <div className="text-sm text-slate-500">Chưa có tín hiệu nổi bật trong kỳ này.</div>}
      </Card>
    </div>);
}

// ───────────── seasonality ─────────────
function Seasonality({ f }: { f: Record<string, any> }) {
  const { data: d, err, loading } = useData(() => get<Season>("/stats/seasonality", f), [JSON.stringify(f)]);
  const MN = (n: number) => `T${n}`;
  if (err) return <Err e={err} />; if (loading && !d) return <Skeleton h={300} />; if (!d || !d.cells.length) return <Card><Empty /></Card>;
  const max = Math.max(...d.cells.map((c) => c.per_day), 1); const idx = d.months.map((m) => ({ ...m, name: MN(m.month) }));
  const cell = (y: number, mo: number) => d.cells.find((c) => c.year === y && c.month === mo);
  return (
    <div className="space-y-4">
      <Card title="Chỉ số mùa vụ theo tháng" hint="100 = tháng trung bình. Tính trên số chuyến/ngày có dữ liệu, bỏ qua tháng chưa đủ dữ liệu."
        right={<button className="btn btn-ghost" onClick={() => csv("mua_vu.csv", ["Tháng", "TB chuyến/ngày", "Chỉ số mùa vụ", "Số năm"], d.months.map((m) => [m.month, m.avg_per_day, m.index, m.years]))}>⬇ CSV</button>}>
        <ResponsiveContainer width="100%" height={240}><BarChart data={idx}><CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e5e9f0" /><XAxis dataKey="name" fontSize={12} tickLine={false} /><YAxis fontSize={12} tickLine={false} axisLine={false} width={34} />
          <Tooltip contentStyle={{ borderRadius: 10, fontSize: 13 }} formatter={(v: any, _n: any, p: any) => [`${v ?? "—"} (${p.payload.avg_per_day ?? "—"} chuyến/ngày, ${p.payload.years} năm)`, "Chỉ số"]} />
          <ReferenceLine y={100} stroke="#94a3b8" strokeDasharray="4 4" /><Bar dataKey="index" radius={[4, 4, 0, 0]} maxBarSize={40}>{idx.map((m) => <Cell key={m.month} fill={d.peak.includes(m.month) ? COLORS[2] : d.low.includes(m.month) ? COLORS[3] : COLORS[0]} />)}</Bar></BarChart></ResponsiveContainer>
        <div className="text-sm text-slate-600 mt-2 flex flex-wrap gap-x-6 gap-y-1">
          <span>🟢 Cao điểm: <b>{d.peak.length ? d.peak.map((m) => `Tháng ${m}`).join(", ") : "—"}</b></span><span>🔴 Thấp điểm: <b>{d.low.length ? d.low.map((m) => `Tháng ${m}`).join(", ") : "cần ≥ 4 tháng dữ liệu"}</b></span>
          <span className="text-slate-400">Độ tin cậy tăng theo số năm dữ liệu (xem cột “Số năm” trong CSV).</span></div>
      </Card>
      <Card title="Bản đồ nhiệt: chuyến/ngày theo tháng & năm" hint={`Ô nghiêng/viền đứt = tháng có dưới ${d.min_days} ngày dữ liệu (chưa đủ, không tính vào chỉ số)`}>
        <div className="overflow-x-auto"><table className="text-sm w-full"><thead><tr className="text-xs text-slate-500"><th className="text-left py-1 pr-2">Năm</th>{Array.from({ length: 12 }, (_, i) => <th key={i} className="px-1 font-medium">{MN(i + 1)}</th>)}</tr></thead>
          <tbody>{d.years.map((y) => <tr key={y}><td className="py-1 pr-2 font-semibold">{y}</td>{Array.from({ length: 12 }, (_, i) => { const c = cell(y, i + 1);
            return <td key={i} className="p-0.5"><div title={c ? `${fmt(c.flights)} chuyến / ${c.days} ngày` : "Chưa có dữ liệu"} className={`h-9 rounded grid place-items-center tabular-nums text-xs ${c?.partial ? "italic border border-dashed border-slate-300" : ""}`}
              style={{ background: c ? `rgba(37,99,235,${0.08 + (c.per_day / max) * 0.8})` : "#f8fafc", color: c && c.per_day / max > 0.55 ? "#fff" : "#334155" }}>{c ? c.per_day : ""}</div></td>; })}</tr>)}</tbody></table></div>
      </Card>
    </div>);
}

// ───────────── weekday / hour ─────────────
function WeekdayHour({ f }: { f: Record<string, any> }) {
  const { data: d, err, loading } = useData(() => get<WH>("/stats/weekday-hour", f), [JSON.stringify(f)]);
  if (err) return <Err e={err} />; if (loading && !d) return <Skeleton h={300} />; if (!d || !d.days) return <Card><Empty /></Card>;
  const wd = d.weekday.map((w) => ({ name: WD[w.weekday], avg: w.avg ?? 0, flights: w.flights, days: w.days })); const best = [...wd].sort((a, b) => b.avg - a.avg)[0];
  const hrs = d.hours.map((h) => ({ name: String(h.hour).padStart(2, "0") + "h", avg: h.avg ?? 0, flights: h.flights })); const peak = [...hrs].sort((a, b) => b.avg - a.avg).slice(0, 3);
  const max = Math.max(...d.heatmap.flat(), 0.01);
  return (
    <div className="space-y-4">
      <div className="grid lg:grid-cols-2 gap-4">
        <Card title="Chuyến đến trung bình theo thứ" hint={`${d.days} ngày dữ liệu • cao nhất: ${best.name} (${best.avg} chuyến/ngày)`}>
          <ResponsiveContainer width="100%" height={220}><BarChart data={wd}><CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e5e9f0" /><XAxis dataKey="name" fontSize={12} tickLine={false} /><YAxis fontSize={12} tickLine={false} axisLine={false} width={34} />
            <Tooltip contentStyle={{ borderRadius: 10, fontSize: 13 }} formatter={(v: any, _n: any, p: any) => [`${v} chuyến/ngày (${p.payload.days} ngày)`, "TB"]} /><Bar dataKey="avg" fill={COLORS[0]} radius={[4, 4, 0, 0]} maxBarSize={40} /></BarChart></ResponsiveContainer></Card>
        <Card title="Chuyến đến trung bình theo giờ (giờ lịch)" hint={`Khung giờ cao điểm: ${peak.map((p) => p.name).join(", ")} — dùng để bố trí xe đón, lễ tân, check-in sớm`}>
          <ResponsiveContainer width="100%" height={220}><BarChart data={hrs}><CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e5e9f0" /><XAxis dataKey="name" fontSize={11} interval={1} tickLine={false} /><YAxis fontSize={12} tickLine={false} axisLine={false} width={34} />
            <Tooltip contentStyle={{ borderRadius: 10, fontSize: 13 }} formatter={(v: any) => [`${v} chuyến/ngày`, "TB"]} /><Bar dataKey="avg" fill={COLORS[1]} radius={[4, 4, 0, 0]} maxBarSize={20} /></BarChart></ResponsiveContainer></Card>
      </div>
      <Card title="Bản đồ nhiệt: thứ × giờ (chuyến/ngày)" right={<button className="btn btn-ghost" onClick={() => csv("thu_gio.csv", ["Thứ", ...Array.from({ length: 24 }, (_, h) => `${h}h`)], d.heatmap.map((r, w) => [WD[w], ...r]))}>⬇ CSV</button>}>
        <div className="overflow-x-auto"><table className="text-xs w-full"><thead><tr><th />{Array.from({ length: 24 }, (_, h) => <th key={h} className="px-0.5 font-medium text-slate-500">{h}</th>)}</tr></thead>
          <tbody>{d.heatmap.map((r, w) => <tr key={w}><td className="pr-2 py-0.5 font-medium whitespace-nowrap">{WD[w]}</td>{r.map((v, h) => <td key={h} className="p-0.5"><div title={`${WD[w]} ${h}h: ${v} chuyến/ngày`} className="h-7 min-w-[22px] rounded grid place-items-center tabular-nums"
            style={{ background: v ? `rgba(245,158,11,${0.1 + (v / max) * 0.85})` : "#f8fafc", color: v / max > 0.6 ? "#fff" : "#475569" }}>{v ? (v >= 10 ? Math.round(v) : v) : ""}</div></td>)}</tr>)}</tbody></table></div>
      </Card>
    </div>);
}

// ───────────── container ─────────────
export const SALES_TABS = [["overview", "🎯 Tổng quan thị trường"], ["country", "🌏 Thị trường nguồn"], ["city", "📍 Điểm đi"], ["airline", "✈ Hãng bay"], ["season", "📅 Mùa vụ"], ["weekday", "🕐 Thứ & giờ cao điểm"]] as const;
export type SalesTab = (typeof SALES_TABS)[number][0];

/** Bộ lọc nào có nghĩa với từng báo cáo (lọc theo chính chiều đang phân tích sẽ làm bảng chỉ còn 1 dòng → không đưa vào). */
const FIELDS: Record<SalesTab, ("country" | "airline")[]> = { overview: [], country: ["airline"], city: ["country", "airline"], airline: ["country"], season: ["country", "airline"], weekday: ["country", "airline"] };
const FLABEL = { country: "Quốc gia", airline: "Hãng bay" };

export default function SalesReports({ tab, opt }: { tab: SalesTab; opt: Options | null }) {
  const [flt, setFlt] = useState({ country: "", airline: "" });
  const fields = FIELDS[tab]; const nflt = fields.filter((k) => flt[k]).length;
  const end = opt?.date_max ?? ""; const [pre, setPre] = useState("30"); const [cu, setCu] = useState({ from: "", to: "" });
  const [from, to] = pre === "custom" ? [cu.from, cu.to] : end ? presetRange(pre, end) : ["", ""];
  const ok = !!from && !!to && from <= to;
  const base = { country: fields.includes("country") ? flt.country : "", airline: fields.includes("airline") ? flt.airline : "" };
  const lb = LBL[pre] ?? LBL.custom; const pc = ok ? prevCalendar(pre, from, to) : null;
  const period = { ...base, date_from: from, date_to: to, ...(pc ? { prev_from: pc[0], prev_to: pc[1] } : {}) };
  const k = JSON.stringify(period);
  const need = (by: string) => tab === "overview" || tab === by;
  const co = useData(() => ok && need("country") ? get<Markets>("/stats/markets", { ...period, by: "country" }) : Promise.resolve(null), [k, tab]);
  const ci = useData(() => ok && need("city") ? get<Markets>("/stats/markets", { ...period, by: "city" }) : Promise.resolve(null), [k, tab]);
  const al = useData(() => ok && need("airline") ? get<Markets>("/stats/markets", { ...period, by: "airline" }) : Promise.resolve(null), [k, tab]);
  const usesPeriod = tab !== "season";
  const err = co.err || ci.err || al.err;
  return (
    <div className="space-y-4">
      {usesPeriod ? <div className="card p-4 flex flex-wrap items-center gap-2 text-sm">
        <span className="font-medium text-slate-700">Kỳ phân tích</span>
        {PRESETS.map(([v, l]) => <button key={v} onClick={() => setPre(v)} className={`px-3 py-1 rounded-lg ${pre === v ? "bg-brand-600 text-white" : "bg-slate-100 text-slate-600 hover:bg-slate-200"}`}>{l}</button>)}
        {pre === "custom" && <><DateInput aria-label="Từ ngày" className="field !w-[150px]" value={cu.from} onChange={(v) => setCu({ ...cu, from: v })} /><span className="text-slate-400">→</span><DateInput aria-label="Đến ngày" className="field !w-[150px]" value={cu.to} onChange={(v) => setCu({ ...cu, to: v })} /></>}
        {ok && <span className="ml-auto text-slate-500">{dmy(from)} → {dmy(to)} • so với {lb.prev}{lb.yoy ? ` và ${lb.yoy}` : ""}</span>}
      </div> : <div className="text-xs text-slate-500">Báo cáo mùa vụ dùng toàn bộ dữ liệu đang có, nên không cần chọn kỳ.</div>}
      {fields.length > 0 && <div className="card p-4 flex flex-wrap items-end gap-3">
        {fields.map((k) => <label key={k} className="text-xs font-medium text-slate-600">{FLABEL[k]}
          <select className="field mt-1 !w-auto min-w-[180px]" value={flt[k]} onChange={(e) => setFlt({ ...flt, [k]: e.target.value })}>
            <option value="">Tất cả</option>{((k === "country" ? opt?.countries : opt?.airlines) ?? []).map((x) => <option key={x}>{x}</option>)}</select></label>)}
        {nflt > 0 && <button className="text-sm text-slate-500 underline pb-2" onClick={() => setFlt({ country: "", airline: "" })}>Xóa bộ lọc</button>}</div>}
      <Err e={err} />
      {usesPeriod && !ok ? <Card><Empty text="Chọn đủ khoảng ngày" sub="" /></Card>
        : tab === "overview" ? (co.data ? <Overview co={co.data} ci={ci.data} al={al.data} lb={lb} /> : <Skeleton h={300} />)
        : tab === "country" ? (co.data ? <MarketTable d={co.data} by="country" title="Thị trường nguồn theo quốc gia" lb={lb} /> : <Skeleton h={300} />)
        : tab === "city" ? (ci.data ? <MarketTable d={ci.data} by="city" title="Điểm đi theo thành phố" lb={lb} /> : <Skeleton h={300} />)
        : tab === "airline" ? (al.data ? <MarketTable d={al.data} by="airline" title="Hãng bay" lb={lb} /> : <Skeleton h={300} />)
        : tab === "season" ? <Seasonality f={base} />
        : <WeekdayHour f={period} />}
    </div>);
}
