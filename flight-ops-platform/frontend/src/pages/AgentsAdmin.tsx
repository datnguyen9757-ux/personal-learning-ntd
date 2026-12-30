import { useEffect, useRef, useState } from "react";
import { get, postJson } from "../api";
import { Card, Err } from "../components/ui";

const EXAMPLES = ["Trang thống kê theo quốc gia báo lỗi 500 và chậm, người dùng phàn nàn số liệu sai", "Có nhiều người dùng báo lỗi ở trang Báo cáo", "Số liệu chuyến bay bị trùng và thiếu quốc gia"];
const chip = (ok: boolean | undefined, t: string) => <span className={`px-2 py-0.5 rounded-full text-xs ring-1 ${ok ? "bg-emerald-50 text-emerald-700 ring-emerald-200" : "bg-red-50 text-red-700 ring-red-200"}`}>{t}</span>;
const st = (s: string) => ({ ok: "bg-emerald-50 text-emerald-700 ring-emerald-200", partial: "bg-amber-50 text-amber-800 ring-amber-200", escalate: "bg-red-50 text-red-700 ring-red-200", running: "bg-blue-50 text-blue-700 ring-blue-200", error: "bg-red-50 text-red-700 ring-red-200" } as any)[s] || "bg-slate-100 text-slate-600 ring-slate-200";

/** Tab "Điều phối agent": admin mô tả sự cố -> orchestrator chia việc cho worker; tiến trình hiện ở khung hoạt động bên phải. */
export function Orchestrate() {
  const [text, setText] = useState(EXAMPLES[0]); const [run, setRun] = useState<any>(null); const [err, setErr] = useState(""); const timer = useRef<any>(null);
  useEffect(() => () => clearInterval(timer.current), []);
  const go = async () => {
    setErr(""); setRun({ status: "running" });
    try {
      const { run_id } = await postJson<{ run_id: string }>("/admin/orchestrator/run", { incident: text });
      clearInterval(timer.current);
      timer.current = setInterval(async () => { try { const r = await get<any>(`/admin/orchestrator/runs/${run_id}`); setRun(r); if (r.status !== "running") clearInterval(timer.current); } catch (e: any) { setErr(e.message); clearInterval(timer.current); } }, 1000);
    } catch (e: any) { setErr(e.message); setRun(null); }
  };
  const [llm, setLlm] = useState<any>(null);
  useEffect(() => { get<any>("/admin/orchestrator/llm").then(setLlm).catch(() => {}); }, []);
  const rep = run?.report;
  return (
    <div className="space-y-4">
      <Card title="Điều phối agent phân tích sự cố" right={llm && <span title={llm.mode === "deepseek" ? "Worker gọi DeepSeek: dữ liệu worker đọc (đã che bí mật) được gửi ra ngoài" : "Worker chạy bằng Claude Agent SDK (đăng nhập Claude Code): dữ liệu worker đọc (đã che bí mật) được gửi tới Claude. Có DEEPSEEK_API_KEY trong .env thì tự chuyển sang DeepSeek."} className="px-2 py-0.5 rounded-full text-xs ring-1 bg-violet-50 text-violet-700 ring-violet-200">Model: {llm.model} · {llm.mode === "claude" ? "Claude SDK" : "DeepSeek"}</span>} hint="Orchestrator chia việc cho tối đa 3 worker chạy song song (log-analyst, issue-correlator, data-quality). Chỉ đọc; hành động chỉ là đề xuất. Theo dõi từng bước ở khung bên phải.">
        <textarea className="field min-h-[84px]" value={text} onChange={(e) => setText(e.target.value)} aria-label="Mô tả sự cố" maxLength={1000} />
        <div className="flex flex-wrap items-center gap-2 mt-2">{EXAMPLES.map((x) => <button key={x} className="btn btn-ghost !py-1 !text-xs" onClick={() => setText(x)}>{x.slice(0, 40)}…</button>)}
          <button className="btn btn-primary ml-auto" disabled={run?.status === "running" || text.trim().length < 3} onClick={go}>{run?.status === "running" ? "Đang chạy…" : "Chạy phân tích"}</button></div>
        <div className="mt-2"><Err e={err} /></div>
      </Card>
      {run && (
        <Card title="Kết quả" right={<span className={`px-2 py-0.5 rounded-full text-xs ring-1 ${st(run.status)}`}>{run.status}</span>}>
          {!rep && !run.error && <div className="text-sm text-slate-500">Orchestrator đang chạy… xem tiến trình ở khung bên phải.</div>}
          {run.error && <Err e={run.error} />}
          {rep && (<div className="space-y-3 text-sm">
            <p className="font-medium">{rep.summary}</p>
            <div className="text-xs text-slate-500">trace <span className="font-mono">{rep.trace_id}</span> • {rep.tokens} token (ước tính) • {rep.wall_s}s • model: {rep.llm?.model ?? "?"} • facet: {rep.facets.join(", ") || "—"}{rep.deferred?.length ? ` • hoãn do ngân sách: ${rep.deferred.join(", ")}` : ""}</div>
            <div className="grid md:grid-cols-3 gap-3">{Object.entries<any>(rep.results).map(([n, r]) => { const e = rep.evaluation.find((x: any) => x.worker === n);
              return (<div key={n} className="card p-3 space-y-1.5"><div className="flex items-center gap-2"><b>{n}</b><span className={`px-1.5 rounded-full text-[11px] ring-1 ${st(r.status)}`}>{r.status}</span><span className="text-xs text-slate-400 ml-auto">{r.tokens} tok • lần {rep.tries?.[n]}</span></div>
                <div className="text-slate-700">{r.result?.summary ?? r.problems?.join("; ")}</div>
                {e && <div className="flex gap-1 flex-wrap">{chip(e.E1_valid, "E1 hợp lệ")}{chip(e.E2_evidence_verified, "E2 bằng chứng")}{chip(e.E3_completed, "E3 hoàn tất")}</div>}
                <details className="text-xs text-slate-500"><summary className="cursor-pointer">Bằng chứng ({r.result?.evidence?.length ?? 0})</summary><ul className="mt-1 space-y-0.5">{r.result?.evidence?.map((x: any, i: number) => <li key={i} className="font-mono break-all">{x.source} • {x.ref} • {x.excerpt}</li>)}</ul></details></div>); })}</div>
            {rep.suggested_actions.length > 0 && <div><div className="font-semibold mb-1">Đề xuất cho admin (chưa thực hiện)</div><ul className="list-disc pl-5 space-y-0.5">{rep.suggested_actions.map((a: string, i: number) => <li key={i}>{a}</li>)}</ul></div>}
          </div>)}
        </Card>)}
    </div>);
}

/** Tab "Thống kê agent": dashboard token / quyết định / input-output (cùng mã với evidence U02). */
export function AgentStats() {
  const host = useRef<HTMLDivElement>(null); const [err, setErr] = useState(""); const [empty, setEmpty] = useState(false);
  useEffect(() => {
    let dead = false;
    (async () => {
      try {
        const data = await get<any>("/admin/agent-stats"); if (dead) return; if (data.empty) { setEmpty(true); return; }
        if (!(window as any).renderDashboard) await new Promise<void>((ok, no) => { const s = document.createElement("script"); s.src = "/agent-dashboard.js"; s.onload = () => ok(); s.onerror = () => no(new Error("Không tải được agent-dashboard.js")); document.head.appendChild(s); });
        (window as any).renderDashboard(host.current, data, { getEvents: (k: string) => get<any[]>("/admin/agent-stats/events", { key: k }) });
      } catch (e: any) { if (!dead) setErr(e.message); }
    })(); return () => { dead = true; };
  }, []);
  return (<div><Err e={err} />{empty && <Card title="Thống kê agent"><div className="text-sm text-slate-500">Chưa có lần chạy nào. Vào “Điều phối agent” và chạy phân tích để có dữ liệu.</div></Card>}<div ref={host} /></div>);
}
