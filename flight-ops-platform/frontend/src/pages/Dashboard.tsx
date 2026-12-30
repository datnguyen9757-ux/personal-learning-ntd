import { Bar, BarChart, CartesianGrid, Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Filters, get, Named, Pt, Summary, fmt, dmy } from "../api";
import { PeriodInit, periodFromBucket } from "../components/PeriodReport";
import { Card, COLORS, Empty, Err, Icon, ICON, Skeleton, useData } from "../components/ui";

const GL: Record<string, string> = { day: "ngày", week: "tuần", month: "tháng", quarter: "quý", year: "năm" };

export default function Dashboard({ f, rev, openPeriod }: { f: Filters; rev: number; openPeriod: (i: Omit<PeriodInit, "nonce">) => void }) {
  const k = JSON.stringify(f);
  const sm = useData(() => get<Summary>("/stats/summary", f), [k, rev]);
  const ts = useData(() => get<Pt[]>("/stats/timeseries", f), [k, rev]);
  const co = useData(() => get<Named[]>("/stats/by-country", f), [k, rev]);
  const al = useData(() => get<Named[]>("/stats/top-airlines", { ...f, limit: 10 }), [k, rev]);
  const s = sm.data;
  const intlPct = s && s.total_flights ? Math.round((s.international_flights / s.total_flights) * 100) : 0;
  const kpis: [string, string, string, string, string][] = s ? [
    ["Tổng chuyến bay", fmt(s.total_flights), `${fmt(s.days_with_data ?? s.span_days)} ngày có dữ liệu`, ICON.plane, "bg-blue-50 text-blue-600"],
    ["Chuyến quốc tế", fmt(s.international_flights), `${intlPct}% tổng số chuyến`, ICON.globe, "bg-emerald-50 text-emerald-600"],
    ["Chuyến đã hủy", fmt(s.cancelled_flights ?? 0), "không tính vào tổng", ICON.x, "bg-red-50 text-red-600"],
    ["Chuyến bị hoãn", fmt(s.delayed_flights ?? 0), "không tính vào tổng", ICON.cal, "bg-amber-50 text-amber-600"],
    ["Quốc gia", fmt(s.countries), "điểm xuất phát", ICON.pin, "bg-violet-50 text-violet-600"],
    ["Thành phố", fmt(s.cities), "điểm xuất phát", ICON.pin, "bg-cyan-50 text-cyan-600"],
    ["Hãng bay", fmt(s.airlines), "đang khai thác", ICON.tag, "bg-amber-50 text-amber-600"],
    ["Trung bình / ngày", fmt(s.avg_per_day), "chuyến mỗi ngày", ICON.cal, "bg-rose-50 text-rose-600"],
  ] : [];
  const top = (co.data ?? []).slice(0, 10);
  const pie = (() => { const d = co.data ?? []; const h = d.slice(0, 6); const rest = d.slice(6).reduce((a, x) => a + x.flights, 0); return rest ? [...h, { name: "Khác", flights: rest }] : h; })();
  const tip = { contentStyle: { borderRadius: 10, border: "1px solid #e5e9f0", fontSize: 13 }, formatter: (v: any) => [fmt(Number(v)) + " chuyến", ""] as any };
  const openRange = () => openPeriod({ mode: "custom", from: f.date_from || s?.first_date || "", to: f.date_to || s?.last_date || "" });
  const empty = s && s.total_flights === 0;
  return (
    <div className="space-y-4">
      <Err e={sm.err || ts.err || co.err || al.err} />
      {s?.has_sample && <div className="bg-amber-50 border border-amber-300 text-amber-900 text-sm rounded-xl p-3">⚠ <b>Dữ liệu mẫu</b> — CSDL đang chứa dữ liệu minh họa, không phải chuyến bay thật.</div>}
      <button className="card p-4 w-full text-left flex items-center justify-between hover:bg-slate-50 transition" onClick={() => openPeriod({ mode: "day", anchor: s?.last_date ?? undefined })}>
        <span><span className="font-semibold text-slate-800">Báo cáo theo kỳ</span><span className="block text-sm text-slate-500">Xem chi tiết theo ngày, tuần, tháng, quý, năm hoặc khoảng tùy chọn{s?.last_date ? ` — mở ngày dữ liệu mới nhất (${dmy(s.last_date)})` : ""}</span></span>
        <span className="text-brand-700 text-xl">→</span></button>
      <h2 className="text-lg font-semibold text-slate-800 pt-2">Tổng hợp theo khoảng thời gian</h2>
      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-8 gap-3">
        {sm.loading && !s ? Array.from({ length: 8 }).map((_, i) => <Skeleton key={i} h={96} />) : kpis.map(([t, v, sub, ic, cl]) => (
          <div key={t} role="button" tabIndex={0} title="Xem báo cáo theo kỳ" onClick={openRange} onKeyDown={(e) => e.key === "Enter" && openRange()} className="card p-4 cursor-pointer hover:ring-2 hover:ring-brand-500/40 transition"><div className={`w-9 h-9 rounded-xl grid place-items-center mb-3 ${cl}`}><Icon d={ic} className="w-5 h-5" /></div>
            <div className="text-2xl font-bold text-slate-900 leading-none">{v}</div><div className="text-sm text-slate-600 mt-1.5">{t}</div><div className="text-xs text-slate-400">{sub}</div></div>))}
      </div>
      {s && s.unknown_country_flights > 0 && <p className="text-xs text-slate-500">{fmt(s.unknown_country_flights)} chuyến chưa xác định quốc gia (hiển thị “Chưa xác định”, không tính là quốc tế).</p>}
      {empty ? <Card><Empty text="Chưa có chuyến bay nào trong khoảng này." /></Card> : <>
        <Card title={`Số chuyến theo ${GL[f.granularity]}`} hint="Bấm vào một cột để xem báo cáo của kỳ đó • đổi cách nhóm ở mục “Xem theo” phía trên">
          {ts.loading && !ts.data ? <Skeleton h={280} /> : ts.data?.length ? <ResponsiveContainer width="100%" height={280}><BarChart data={ts.data}><CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e5e9f0" />
            <XAxis dataKey="period" tickFormatter={dmy} fontSize={12} minTickGap={24} tickLine={false} /><YAxis fontSize={12} allowDecimals={false} tickLine={false} axisLine={false} /><Tooltip {...tip} cursor={{ fill: "#f1f5f9" }} /><Bar dataKey="flights" name="Chuyến" fill={COLORS[0]} radius={[6, 6, 0, 0]} maxBarSize={48} cursor="pointer" onClick={(d: any) => openPeriod(periodFromBucket(String(d.period), 0))} /></BarChart></ResponsiveContainer> : <Empty />}</Card>
        <div className="grid lg:grid-cols-2 gap-4">
          <Card title="Tỷ trọng theo quốc gia">
            {co.loading && !co.data ? <Skeleton h={300} /> : pie.length ? <ResponsiveContainer width="100%" height={300}><PieChart><Pie data={pie} dataKey="flights" nameKey="name" outerRadius={100} innerRadius={58} paddingAngle={2}>
              {pie.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}</Pie><Tooltip {...tip} /><Legend iconType="circle" wrapperStyle={{ fontSize: 12 }} /></PieChart></ResponsiveContainer> : <Empty />}</Card>
          <Card title="Top 10 quốc gia">
            {top.length ? <ResponsiveContainer width="100%" height={300}><BarChart data={top} layout="vertical" margin={{ left: 10 }}><CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e5e9f0" />
              <XAxis type="number" fontSize={12} allowDecimals={false} tickLine={false} /><YAxis type="category" dataKey="name" width={130} fontSize={12} tickLine={false} axisLine={false} /><Tooltip {...tip} cursor={{ fill: "#f1f5f9" }} /><Bar dataKey="flights" name="Chuyến" fill={COLORS[0]} radius={[0, 6, 6, 0]} /></BarChart></ResponsiveContainer> : <Empty />}</Card>
        </div>
        <Card title="Top hãng bay">
          {al.data?.length ? <ResponsiveContainer width="100%" height={Math.max(220, al.data.length * 32)}><BarChart data={al.data} layout="vertical" margin={{ left: 10 }}><CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e5e9f0" />
            <XAxis type="number" fontSize={12} allowDecimals={false} tickLine={false} /><YAxis type="category" dataKey="name" width={170} fontSize={12} tickLine={false} axisLine={false} /><Tooltip {...tip} cursor={{ fill: "#f1f5f9" }} /><Bar dataKey="flights" name="Chuyến" fill={COLORS[1]} radius={[0, 6, 6, 0]} /></BarChart></ResponsiveContainer> : <Empty />}</Card>
      </>}
    </div>);
}
