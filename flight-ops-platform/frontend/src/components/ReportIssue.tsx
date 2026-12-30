import { FormEvent, useState } from "react";
import { postJson, track } from "../api";

/** Modal for "Báo lỗi / Cần hỗ trợ". `page` and `context` are attached so the admin can reproduce. */
export default function ReportIssue({ page, context, onClose }: { page: string; context: Record<string, unknown>; onClose: () => void }) {
  const [kind, setKind] = useState<"issue" | "help">("issue"); const [title, setTitle] = useState(""); const [desc, setDesc] = useState("");
  const [busy, setBusy] = useState(false); const [err, setErr] = useState(""); const [done, setDone] = useState<number | null>(null);
  async function submit(e: FormEvent) {
    e.preventDefault(); setBusy(true); setErr("");
    try { const r = await postJson<{ id: number }>("/issues", { kind, title, description: desc, page, context }); setDone(r.id); track("issue.submitted", `#${r.id}`, page); }
    catch (x: any) { setErr(x.message); }
    setBusy(false);
  }
  return (
    <div className="fixed inset-0 z-50 bg-black/40 grid place-items-center p-4" role="dialog" aria-modal="true" aria-label="Báo lỗi hoặc cần hỗ trợ" onClick={onClose}>
      <div className="card bg-white w-full max-w-md p-5" onClick={(e) => e.stopPropagation()}>
        {done ? (<div className="space-y-3"><p className="text-emerald-700 font-medium">✓ Đã gửi báo cáo #{done}. Quản trị viên sẽ xem và phản hồi.</p><button className="btn btn-primary" onClick={onClose}>Đóng</button></div>) : (
          <form onSubmit={submit} className="space-y-3">
            <h2 className="font-semibold text-slate-900">Báo lỗi / Cần hỗ trợ</h2>
            <div className="flex gap-2">{([["issue", "🐞 Báo lỗi"], ["help", "🙋 Cần hỗ trợ"]] as const).map(([k, l]) => (
              <button type="button" key={k} onClick={() => setKind(k)} aria-pressed={kind === k} className={`btn flex-1 justify-center ${kind === k ? "btn-primary" : "btn-ghost"}`}>{l}</button>))}</div>
            <label className="block text-xs font-medium text-slate-600">Tiêu đề<input className="field mt-1" autoFocus maxLength={200} value={title} onChange={(e) => setTitle(e.target.value)} placeholder={kind === "issue" ? "VD: Số chuyến tháng 3 không khớp" : "VD: Làm sao xuất báo cáo theo quý?"} /></label>
            <label className="block text-xs font-medium text-slate-600">Mô tả chi tiết (không bắt buộc)<textarea className="field mt-1 h-28" maxLength={5000} value={desc} onChange={(e) => setDesc(e.target.value)} /></label>
            <p className="text-xs text-slate-500">Kèm theo tự động: trang hiện tại ({page}) và bộ lọc đang chọn.</p>
            {err && <p role="alert" className="text-sm text-red-700">✕ {err}</p>}
            <div className="flex justify-end gap-2"><button type="button" className="btn btn-ghost" onClick={onClose}>Hủy</button><button className="btn btn-primary" disabled={busy || title.trim().length < 3}>{busy ? "Đang gửi…" : "Gửi"}</button></div>
          </form>)}
      </div>
    </div>);
}
