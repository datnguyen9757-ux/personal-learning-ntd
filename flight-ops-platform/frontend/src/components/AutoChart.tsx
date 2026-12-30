import { Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { fmt } from "../api";
import { COLORS } from "./ui";

export interface ChartSpec { type: "bar" | "line" | "pie"; title?: string; x: string; y: string; data: Record<string, any>[] }

/** Vẽ biểu đồ từ spec do tool của chatbot trả về (spec đã được backend kiểm tra hình dạng). */
export default function AutoChart({ spec }: { spec: ChartSpec }) {
  const data = spec.data.map((r) => ({ ...r, [spec.y]: Number(r[spec.y]) || 0, [spec.x]: String(r[spec.x] ?? "—") }));
  const tip = { contentStyle: { borderRadius: 10, border: "1px solid #e5e9f0", fontSize: 13 }, formatter: (v: any) => [fmt(Number(v)), spec.y] as any };
  return (
    <div className="card p-3 mt-2">
      {spec.title && <div className="text-sm font-semibold text-slate-700 mb-1">{spec.title}</div>}
      <div style={{ width: "100%", height: 260 }}>
        <ResponsiveContainer>
          {spec.type === "pie" ? (
            <PieChart><Pie data={data} dataKey={spec.y} nameKey={spec.x} outerRadius={90} label>{data.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}</Pie><Tooltip {...tip} /><Legend /></PieChart>
          ) : spec.type === "line" ? (
            <LineChart data={data}><CartesianGrid strokeDasharray="3 3" stroke="#eef1f6" /><XAxis dataKey={spec.x} fontSize={12} /><YAxis fontSize={12} /><Tooltip {...tip} />
              <Line type="monotone" dataKey={spec.y} stroke={COLORS[0]} strokeWidth={2} dot={data.length < 40} /></LineChart>
          ) : (
            <BarChart data={data}><CartesianGrid strokeDasharray="3 3" stroke="#eef1f6" /><XAxis dataKey={spec.x} fontSize={12} interval={0} angle={data.length > 8 ? -30 : 0} textAnchor={data.length > 8 ? "end" : "middle"} height={data.length > 8 ? 70 : 30} /><YAxis fontSize={12} /><Tooltip {...tip} />
              <Bar dataKey={spec.y} fill={COLORS[0]} radius={[4, 4, 0, 0]} /></BarChart>
          )}
        </ResponsiveContainer>
      </div>
    </div>);
}
