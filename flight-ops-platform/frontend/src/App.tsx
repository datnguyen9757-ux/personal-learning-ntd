import { useEffect, useState } from "react";
import { Filters, emptyFilters, get, Options, Summary, qs, dmy, track } from "./api";
import Dashboard from "./pages/Dashboard";
import FlightsPage from "./pages/Flights";
import Reports from "./pages/Reports";
import Collections from "./pages/Collections";
import Chat from "./pages/Chat";
import Admin from "./pages/Admin";
import ReportIssue from "./components/ReportIssue";
import ActivityPanel from "./components/ActivityPanel";
import { PeriodInit, periodFromBucket } from "./components/PeriodReport";
import ExportBar from "./components/ExportBar";
import FilterBar from "./components/FilterBar";
import { Icon, ICON } from "./components/ui";

const TABS = [
  ["dash", "Tổng quan", "Số liệu chính trong nháy mắt", ICON.home],
  ["reports", "Báo cáo", "Báo cáo theo kỳ (ngày, tuần, tháng, quý, năm) và báo cáo sales & marketing", ICON.cal],
  ["flights", "Chuyến bay", "Tra cứu từng chuyến bay đến", ICON.plane],
  ["chat", "Hỏi đáp", "Hỏi bằng ngôn ngữ tự nhiên, có biểu đồ", ICON.chat],
  ["collect", "Dữ liệu", "Nhập dữ liệu từ file JSON và lịch sử nhập", ICON.sync],
  ["admin", "Quản trị", "Nhật ký hoạt động, log server và quản lý issue", ICON.tag],
] as const;

/** Mỗi menu có link riêng dạng #/ten-menu (Báo cáo: #/reports/ten-bao-cao) — copy/dán, đánh dấu trang, nút Back đều dùng được. */
const hashParts = () => location.hash.replace(/^#\/?/, "").split("/");
const tabFromHash = (): (typeof TABS)[number][0] => { const t = hashParts()[0]; return (TABS.find((x) => x[0] === t)?.[0] ?? "dash") as (typeof TABS)[number][0]; };

export default function App() { return <Main />; }

function Main() {
  const [tab, setTab] = useState<(typeof TABS)[number][0]>(tabFromHash);
  useEffect(() => { const h = () => setTab(tabFromHash()); window.addEventListener("hashchange", h); return () => window.removeEventListener("hashchange", h); }, []);
  const tabs = TABS;
  const [f, setF] = useState<Filters>(emptyFilters);
  const [opt, setOpt] = useState<Options | null>(null);
  const [rev, setRev] = useState(0);
  const [reporting, setReporting] = useState(false);
  const [panel, setPanel] = useState(() => localStorage.getItem("cr_activity_panel") !== "off");  // khung hoạt động (chỉ admin)
  const setPanelPref = (v: boolean) => { localStorage.setItem("cr_activity_panel", v ? "on" : "off"); setPanel(v); };
  const [pinit, setPinit] = useState<PeriodInit | null>(null);
  const openPeriod = (i: Omit<PeriodInit, "nonce">) => { setPinit({ ...i, nonce: Date.now() }); location.hash = "/reports/period"; };
  useEffect(() => { get<Options>("/filters/options").then(setOpt).catch(() => {}); }, [rev]);
  useEffect(() => { track("view." + tab, undefined, tab); }, [tab]);
  useEffect(() => { const t = TABS.find((x) => x[0] === tab); if (t) document.title = `${t[1]} · Cam Ranh Flight Analytics`; }, [tab]);
  const cur = TABS.find((t) => t[0] === tab)!;
  const noFilter = tab === "collect" || tab === "reports" || tab === "admin" || tab === "chat";
  return (
    <div className="min-h-screen text-slate-800 lg:flex">
      <aside className="lg:w-60 lg:min-h-screen lg:sticky lg:top-0 lg:h-screen bg-brand-900 text-white p-4 flex lg:flex-col gap-4 items-center lg:items-stretch">
        <div className="flex items-center gap-2 px-1 lg:mb-4">
          <div className="w-9 h-9 rounded-xl bg-white/15 grid place-items-center"><Icon d={ICON.plane} /></div>
          <div className="leading-tight hidden sm:block"><div className="font-semibold">Cam Ranh</div><div className="text-xs text-blue-200">Flight Analytics</div></div></div>
        <nav className="flex lg:flex-col gap-1 flex-1 lg:flex-none overflow-x-auto">{tabs.map(([k, l, , ic]) => (
          <a key={k} href={`#/${k}`} aria-current={tab === k ? "page" : undefined} className={`flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm whitespace-nowrap transition ${tab === k ? "bg-white text-brand-900 font-semibold" : "text-blue-100 hover:bg-white/10"}`}>
            <Icon d={ic} className="w-5 h-5" />{l}</a>))}</nav>
        <button onClick={() => { track("issue.open_form", undefined, tab); setReporting(true); }} className="flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm text-blue-100 hover:bg-white/10 whitespace-nowrap lg:mt-auto"><Icon d={ICON.x} className="w-5 h-5 rotate-45" />Báo lỗi / Cần hỗ trợ</button>
        {!panel && <button onClick={() => setPanelPref(true)} className="hidden xl:flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm text-blue-100 hover:bg-white/10 whitespace-nowrap"><Icon d={ICON.sync} className="w-5 h-5" />Hiện hoạt động</button>}
        <div className="hidden lg:block text-xs text-blue-200/80 px-1">Chuyến bay <b>đến</b> sân bay quốc tế Cam Ranh (CXR)</div>
      </aside>
      <div className="flex-1 min-w-0 flex">
       <div className="flex-1 min-w-0">
        <header className="px-6 pt-6 pb-2 flex flex-wrap items-center gap-3 justify-between max-w-[1400px] mx-auto">
          <div><h1 className="text-2xl font-bold text-slate-900">{cur[1]}</h1><p className="text-sm text-slate-500">{cur[2]}{opt?.date_min && !noFilter ? ` • Dữ liệu từ ${dmy(opt.date_min)} đến ${dmy(opt.date_max)}` : ""}</p></div>
          {!noFilter && <ExportBar f={f} />}
        </header>
        <main className="px-6 pb-10 max-w-[1400px] mx-auto space-y-4">
          {!noFilter && <FilterBar f={f} setF={setF} opt={opt} variant={tab === "flights" ? "flights" : "dash"} />}
          {tab === "dash" && <Dashboard f={f} rev={rev} openPeriod={openPeriod} />}
          {tab === "reports" && <Reports opt={opt} rev={rev} init={pinit} />}
          {tab === "flights" && <FlightsPage f={f} setF={setF} opt={opt} rev={rev} />}
          {tab === "chat" && <Chat />}
          {tab === "collect" && <Collections onDone={() => setRev(rev + 1)} />}
          {tab === "admin" && <Admin />}
        </main>
       </div>
       {panel && <ActivityPanel onHide={() => setPanelPref(false)} />}
      </div>
    {reporting && <ReportIssue page={tab} context={{ filters: Object.fromEntries(Object.entries(f).filter(([, v]) => v)), url: location.href }} onClose={() => setReporting(false)} />}
    </div>
  );
}
export { qs, periodFromBucket };
export type { Summary };
