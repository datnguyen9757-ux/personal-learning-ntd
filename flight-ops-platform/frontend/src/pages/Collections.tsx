import { useState } from "react";
import { get, postJson, fmt, dmy } from "../api";
import { Card, Empty, Err, useData } from "../components/ui";

const ST: Record<string, [string, string]> = {
  success: ["Thành công", "bg-emerald-50 text-emerald-700 ring-emerald-200"], failed: ["Lỗi", "bg-red-50 text-red-700 ring-red-200"],
  blocked: ["Bị chặn", "bg-amber-50 text-amber-800 ring-amber-200"], stopped: ["Đã dừng", "bg-slate-100 text-slate-700 ring-slate-300"], running: ["Đang chạy", "bg-blue-50 text-blue-700 ring-blue-200"],
};
const period = (d?: string | null) => {
  if (!d) return "—";
  if (d.includes("→")) return dmy(d);
  const a = d.split(","); return a.length > 1 ? `${dmy(a[0])} → ${dmy(a[a.length - 1])} (${a.length} ngày)` : dmy(d);
};
const TR: Record<string, string> = { manual: "Thủ công", scheduled: "Theo lịch", import: "Nhập file" };  // các dòng cũ có thể còn "manual/scheduled"

export default function Collections({ onDone }: { onDone: () => void }) {
  const [n, setN] = useState(0); const [busy, setBusy] = useState(false); const [msg, setMsg] = useState<{ ok: boolean; t: string } | null>(null);
  const { data, err } = useData(() => get<any[]>("/collections"), [n]);
  const last = data?.find((r) => r.status === "success");
  async function pick(files: FileList | null) {
    if (!files?.length) return;
    setBusy(true); setMsg(null); let nw = 0, up = 0, bad = 0;
    for (const f of Array.from(files)) {
      try { const r = await postJson<{ new: number; updated: number }>("/import", JSON.parse(await f.text())); nw += r.new; up += r.updated; }
      catch (e: any) { bad++; setMsg({ ok: false, t: `${f.name}: ${e.message}` }); }
    }
    if (!bad) setMsg({ ok: true, t: `Đã nhập ${files.length} file: ${fmt(nw)} chuyến mới, ${fmt(up)} cập nhật.` });
    setBusy(false); setN((x) => x + 1); onDone();
  }
  return (
    <div className="space-y-4">
      <Card title="Nhập dữ liệu từ file JSON" hint="Không có đồng bộ tự động từ nguồn. Chọn một hoặc nhiều file JSON (định dạng nguồn: FlightId, Airline, Route, City, Country, ScheduledDatetime, …).">
        <p className="text-sm text-slate-600 mb-3">Lần nhập thành công gần nhất: <b>{last ? dmy(last.started_at.slice(0, 10)) + " " + last.started_at.slice(11, 16) : "chưa có"}</b>{last ? ` (+${fmt(last.records_new)} chuyến mới)` : ""}</p>
        <label className={`btn btn-primary inline-block cursor-pointer ${busy ? "opacity-60 pointer-events-none" : ""}`}>{busy ? "Đang nhập…" : "Chọn file JSON…"}
          <input type="file" accept=".json,application/json" multiple className="hidden" onChange={(e) => { pick(e.target.files); e.target.value = ""; }} /></label>
        {msg && <p role="status" className={`text-sm mt-2 ${msg.ok ? "text-emerald-700" : "text-red-700"}`}>{msg.ok ? "✓ " : "✕ "}{msg.t}</p>}
        <p className="text-xs text-slate-500 mt-3">Chuyến đã có sẽ được cập nhật, không bị trùng. Nạp cả thư mục <code>backend/data</code>: <code>python scripts/import_json.py</code>.</p>
      </Card>
      <Card title="Lịch sử">
        <Err e={err} />
        {data && !data.length ? <Empty text="Chưa có lần cập nhật nào." sub="" /> : (
          <div className="overflow-x-auto -mx-2"><table className="w-full text-sm"><thead><tr className="text-left text-xs uppercase tracking-wide text-slate-500 border-b [&>th]:py-2"><th className="px-2">#</th><th className="px-2">Thời gian</th><th className="px-2">Cách chạy</th><th className="px-2">Khoảng ngày (period)</th><th className="px-2">Trạng thái</th><th className="px-2">Lấy về</th><th className="px-2">Mới</th><th className="px-2">Cập nhật</th><th className="px-2" title="Chuyến đã có sẵn trong CSDL và không thay đổi (hoặc bị bỏ qua vì thiếu số hiệu) = Lấy về − Mới − Cập nhật">Đã có</th><th className="px-2">Ghi chú / lỗi</th></tr></thead>
            <tbody>{data?.map((r) => { const [l, c] = ST[r.status] ?? [r.status, ""]; return (
              <tr key={r.id} className="border-b border-slate-100 align-top hover:bg-slate-50 [&>td]:py-2"><td className="px-2 text-slate-400">{r.id}</td><td className="px-2 whitespace-nowrap">{r.started_at ? dmy(r.started_at.slice(0, 10)) + " " + r.started_at.slice(11, 19) : ""}</td><td className="px-2">{TR[r.trigger] ?? r.trigger}</td><td className="px-2 whitespace-nowrap tabular-nums">{period(r.dates)}</td>
                <td className="px-2"><span className={`px-2 py-0.5 rounded-full text-xs font-medium ring-1 whitespace-nowrap ${c}`}>{l}</span></td><td className="px-2">{fmt(r.records_fetched)}</td><td className="px-2">{fmt(r.records_new)}</td><td className="px-2">{fmt(r.records_updated)}</td><td className="px-2 text-slate-500">{fmt(Math.max(0, (r.records_fetched ?? 0) - (r.records_new ?? 0) - (r.records_updated ?? 0)))}</td><td className="px-2 text-xs max-w-md text-slate-500">{r.error}</td></tr>); })}</tbody></table></div>)}
      </Card>
    </div>);
}
