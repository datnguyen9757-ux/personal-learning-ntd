import { useEffect, useState } from "react";
import { Filters, Options, get, fmt, dmy } from "../api";
import { Card, Empty, Err, Skeleton, StatusBadge, useData } from "../components/ui";

interface Row { id: number; flight_number: string; arrival_date: string; airline: string | null; airport: string; city: string | null; country: string | null; scheduled_at: string; estimated_at: string | null; status: string | null; source: string }
const COLS: [string, string][] = [["arrival_date", "Ngày"], ["scheduled_at", "Giờ đến"], ["flight_number", "Số hiệu"], ["airline", "Hãng bay"], ["city", "Từ"], ["country", "Quốc gia"], ["status", "Trạng thái"]];
const PS = 25;

export default function FlightsPage({ f, setF, opt, rev }: { f: Filters; setF: (f: Filters) => void; opt: Options | null; rev: number }) {
  const [page, setPage] = useState(1); const [sort, setSort] = useState("scheduled_at"); const [order, setOrder] = useState("asc"); const [q, setQ] = useState("");
  useEffect(() => setPage(1), [JSON.stringify(f), q]);
  const g = { ...f, flight_number: q || f.flight_number, exclude_irregular: false };
  const { data, err, loading } = useData(() => get<{ total: number; items: Row[] }>("/flights", { ...g, page, page_size: PS, sort, order }), [JSON.stringify(g), page, sort, order, rev]);
  const pages = data ? Math.max(1, Math.ceil(data.total / PS)) : 1;
  const from = data && data.total ? (page - 1) * PS + 1 : 0; const to = data ? Math.min(page * PS, data.total) : 0;
  return (
    <Card title={`Danh sách chuyến bay${data ? ` — ${fmt(data.total)} chuyến` : ""}`} right={
      <div className="flex flex-wrap gap-2">
        <select aria-label="Lọc theo trạng thái" className="field !w-auto" value={f.status} onChange={(e) => setF({ ...f, status: e.target.value })}>
          <option value="">Mọi trạng thái</option>{(opt?.statuses ?? []).map((s) => <option key={s}>{s}</option>)}</select>
        <input className="field !w-64" placeholder="🔍 Tìm theo số hiệu (VD: VJ5289)" value={q} onChange={(e) => setQ(e.target.value)} /></div>}>
      <Err e={err} />
      {loading && !data ? <Skeleton h={300} /> : data && !data.items.length ? <Empty /> : (
        <div className="overflow-x-auto -mx-2"><table className="w-full text-sm"><thead><tr className="text-left text-xs uppercase tracking-wide text-slate-500 border-b">
          {COLS.map(([k, l]) => <th key={k} className="py-2 px-2 cursor-pointer whitespace-nowrap select-none hover:text-slate-800" onClick={() => { setOrder(sort === k && order === "asc" ? "desc" : "asc"); setSort(k); }}>{l}<span className="text-brand-600">{sort === k ? (order === "asc" ? " ▲" : " ▼") : ""}</span></th>)}</tr></thead>
          <tbody className={loading ? "opacity-50" : ""}>{data?.items.map((r) => (
            <tr key={r.id} className="border-b border-slate-100 last:border-0 hover:bg-slate-50">
              <td className="px-2 py-2.5 text-slate-600 whitespace-nowrap">{dmy(r.arrival_date)}</td>
              <td className="px-2 font-medium tabular-nums">{r.scheduled_at.slice(11, 16)}{r.estimated_at && r.estimated_at.slice(11, 16) !== r.scheduled_at.slice(11, 16) && <span className="block text-xs text-amber-600 font-normal">dự kiến {r.estimated_at.slice(11, 16)}</span>}</td>
              <td className="px-2 font-semibold text-brand-700">{r.flight_number}</td>
              <td className="px-2">{r.airline ?? "Chưa xác định"}</td>
              <td className="px-2">{r.city ?? "Chưa xác định"}</td>
              <td className="px-2 text-slate-600">{r.country ?? "Chưa xác định"}</td>
              <td className="px-2"><StatusBadge s={r.status} /></td></tr>))}</tbody></table></div>)}
      <div className="flex flex-wrap items-center justify-between gap-2 mt-4 text-sm text-slate-600">
        <span>Hiển thị {fmt(from)}–{fmt(to)} / {fmt(data?.total ?? 0)}</span>
        <div className="flex items-center gap-2">
          <button disabled={page <= 1} className="btn btn-ghost !py-1.5" onClick={() => setPage(page - 1)}>‹ Trước</button>
          <span>Trang {page}/{pages}</span>
          <button disabled={page >= pages} className="btn btn-ghost !py-1.5" onClick={() => setPage(page + 1)}>Sau ›</button></div></div>
    </Card>);
}
