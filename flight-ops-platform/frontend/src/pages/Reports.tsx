import { useEffect, useState } from "react";
import { Options } from "../api";
import PeriodReport, { PeriodInit } from "../components/PeriodReport";
import SalesReports, { SALES_TABS, SalesTab } from "./SalesReports";

type Tab = "period" | SalesTab;
const TABS: readonly (readonly [Tab, string])[] = [["period", "🗓 Theo kỳ"], ...SALES_TABS];
/** Link dạng #/reports/<báo cáo>; thiếu hoặc sai thì mở "Theo kỳ". */
const subFromHash = (): Tab => { const s = location.hash.replace(/^#\/?/, "").split("/")[1]; return (TABS.find((t) => t[0] === s)?.[0] ?? "period") as Tab; };

/** Menu Báo cáo: báo cáo theo kỳ + báo cáo sales & marketing. Mỗi báo cáo tự có bộ lọc riêng, chỉ gồm những gì có nghĩa với nó. */
export default function Reports({ opt, rev, init }: { opt: Options | null; rev: number; init: PeriodInit | null }) {
  const [tab, setTab] = useState<Tab>(subFromHash);
  useEffect(() => { const h = () => setTab(subFromHash()); window.addEventListener("hashchange", h); return () => window.removeEventListener("hashchange", h); }, []);
  return (
    <div className="space-y-4">
      <div className="inline-flex flex-wrap bg-white border rounded-xl p-1 gap-1">{TABS.map(([v, l]) =>
        <a key={v} href={`#/reports/${v}`} aria-current={tab === v ? "page" : undefined} className={`px-4 py-1.5 rounded-lg text-sm transition ${tab === v ? "bg-brand-600 text-white" : "text-slate-600 hover:bg-slate-100"}`}>{l}</a>)}</div>
      {tab === "period" ? <PeriodReport rev={rev} dateMax={opt?.date_max} dateMin={opt?.date_min} init={init} /> : <SalesReports tab={tab} opt={opt} />}
    </div>);
}
