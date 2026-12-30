import { FormEvent, useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { postJson } from "../api";
import AutoChart, { ChartSpec } from "../components/AutoChart";
import { Err } from "../components/ui";

interface Msg { role: "user" | "assistant"; text: string; charts?: ChartSpec[]; tools?: string[] }
const EXAMPLES = ["Tổng số chuyến đến theo từng tháng?", "10 quốc gia có nhiều chuyến đến nhất, vẽ biểu đồ cột", "Hãng bay nào có nhiều chuyến nhất?", "So sánh tháng gần nhất với tháng trước"];
const MAX = 1000;

interface Props { endpoint?: string; examples?: string[]; heading?: string; hint?: string; placeholder?: string; offset?: number; busyText?: string }
export default function Chat({ endpoint = "/chat", examples = EXAMPLES, heading = "Hỏi về dữ liệu chuyến bay đến Cam Ranh",
  hint = "Chatbot chỉ đọc dữ liệu qua các công cụ phân tích; không chạy lệnh hay sửa dữ liệu.", placeholder = "Ví dụ: tháng 7 năm ngoái có bao nhiêu chuyến từ Nga?",
  offset = 170, busyText = "Đang phân tích dữ liệu… (có thể mất 10–40 giây)" }: Props) {
  const [msgs, setMsgs] = useState<Msg[]>([]); const [q, setQ] = useState(""); const [busy, setBusy] = useState(false); const [err, setErr] = useState("");
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [msgs, busy]);
  async function send(text: string) {
    text = text.trim(); if (!text || busy) return;
    const history = msgs.map((m) => ({ role: m.role, text: m.text }));
    setMsgs((m) => [...m, { role: "user", text }]); setQ(""); setBusy(true); setErr("");
    try {
      const r = await postJson<{ answer: string; charts: ChartSpec[]; tools_used: string[] }>(endpoint, { question: text, history });
      setMsgs((m) => [...m, { role: "assistant", text: r.answer, charts: r.charts, tools: r.tools_used }]);
    } catch (e: any) { setErr(e.message); }
    setBusy(false);
  }
  const submit = (e: FormEvent) => { e.preventDefault(); send(q); };
  return (
    <div className="card flex flex-col" style={{ height: `calc(100vh - ${offset}px)`, minHeight: 420 }}>
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {msgs.length === 0 && (
          <div className="text-center py-10">
            <div className="text-4xl mb-2">💬</div>
            <div className="font-medium text-slate-700">{heading}</div>
            <div className="text-sm text-slate-500 mt-1">{hint}</div>
            <div className="flex flex-wrap gap-2 justify-center mt-4">{examples.map((e) => <button key={e} className="btn btn-ghost text-xs" onClick={() => send(e)}>{e}</button>)}</div>
          </div>)}
        {msgs.map((m, i) => m.role === "user" ? (
          <div key={i} className="flex justify-end"><div className="bg-brand-500 text-white rounded-2xl rounded-br-sm px-4 py-2 max-w-[80%] whitespace-pre-wrap">{m.text}</div></div>
        ) : (
          <div key={i} className="flex"><div className="max-w-[90%] min-w-0">
            <div className="bg-slate-50 border border-slate-200 rounded-2xl rounded-bl-sm px-4 py-2 text-sm leading-relaxed overflow-x-auto
              [&_table]:border-collapse [&_th]:border [&_td]:border [&_th]:px-2 [&_td]:px-2 [&_th]:bg-slate-100 [&_ul]:list-disc [&_ul]:pl-5 [&_p]:my-1">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>{m.text}</ReactMarkdown></div>
            {m.charts?.map((c, j) => <AutoChart key={j} spec={c} />)}
            {!!m.tools?.length && <div className="text-[11px] text-slate-400 mt-1 px-1">Đã dùng: {[...new Set(m.tools)].join(", ")}</div>}
          </div></div>))}
        {busy && <div className="text-sm text-slate-500 px-1 animate-pulse">{busyText}</div>}
        <div ref={end} />
      </div>
      <div className="border-t border-slate-200 p-3 space-y-2">
        <Err e={err} />
        <form onSubmit={submit} className="flex gap-2">
          <input className="field" placeholder={placeholder} maxLength={MAX} value={q} onChange={(e) => setQ(e.target.value)} disabled={busy} aria-label="Câu hỏi" />
          <button className="btn btn-primary" disabled={busy || !q.trim()}>Gửi</button>
          {msgs.length > 0 && <button type="button" className="btn btn-ghost" disabled={busy} onClick={() => { setMsgs([]); setErr(""); }}>Xóa</button>}
        </form>
      </div>
    </div>);
}
