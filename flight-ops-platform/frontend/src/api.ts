export interface Filters {
  date_from: string; date_to: string; country: string; city: string; airport: string; airline: string;
  flight_number: string; status: string; granularity: "day" | "week" | "month" | "quarter" | "year";
}
export const emptyFilters: Filters = { date_from: "", date_to: "", country: "", city: "", airport: "", airline: "", flight_number: "", status: "", granularity: "month" };

export function qs(f: Partial<Filters> & Record<string, any>): string {
  const p = new URLSearchParams();
  Object.entries(f).forEach(([k, v]) => { if (v !== "" && v != null) p.set(k, String(v)); });
  return p.toString();
}
// Không có đăng nhập. Mã phiên ngẫu nhiên theo từng tab trình duyệt chỉ để gom hoạt động của một phiên xem (không phải xác thực).
const SID = (() => { try { const k = "cr_sid"; let v = sessionStorage.getItem(k); if (!v) { v = Math.random().toString(36).slice(2, 12) + Date.now().toString(36); sessionStorage.setItem(k, v); } return v; } catch { return "anon" + Date.now().toString(36); } })();
export async function authFetch(url: string, init: RequestInit = {}): Promise<Response> {
  const h = new Headers(init.headers); h.set("X-Session-Id", SID);
  return fetch(url, { ...init, headers: h });
}

export async function get<T>(path: string, f: Record<string, any> = {}): Promise<T> {
  const r = await authFetch(`/api${path}?${qs(f)}`);
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText);
  return r.json();
}
export async function post(path: string) {
  const r = await authFetch(`/api${path}`, { method: "POST" });
  if (!r.ok) throw new Error(r.statusText);
  return r.json();
}
export interface Summary {
  total_flights: number; cancelled_flights?: number; delayed_flights?: number; international_flights: number; unknown_country_flights: number; countries: number; cities: number;
  airlines: number; avg_per_day: number; span_days: number; days_with_data?: number; first_date: string | null; last_date: string | null; has_sample: boolean;
}
export interface Options { countries: string[]; cities: string[]; airports: string[]; airlines: string[]; statuses?: string[]; date_min: string | null; date_max: string | null }
export interface Pt { period: string; flights: number; growth_pct?: number | null }
export interface Named { name: string; flights: number; share?: number; cities?: number; country?: string }
export const fmt = (n: number | null | undefined) => (n == null ? "—" : n.toLocaleString("vi-VN"));
export async function postJson<T>(path: string, body: unknown): Promise<T> {
  const r = await authFetch(`/api${path}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail?.toString() || r.statusText);
  return r.json();
}

/** Display helpers: ISO yyyy-mm-dd -> dd-mm-yyyy (data/API stay ISO). */
export const dmy = (s?: string | null) => (s ? s.replace(/(\d{4})-(\d{2})-(\d{2})/g, "$3-$2-$1") : "");

/** Fire-and-forget UI event for the admin activity log. Never throws. */
export function track(action: string, detail?: string, page?: string) {
  authFetch("/api/events", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action, detail: detail?.slice(0, 1000), page }) }).catch(() => {});
}
export async function patchJson<T>(path: string, body: unknown): Promise<T> {
  const r = await authFetch(`/api${path}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail?.toString() || r.statusText);
  return r.json();
}
export async function del(path: string) {
  const r = await authFetch(`/api${path}`, { method: "DELETE" });
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail?.toString() || r.statusText);
}
/** Download a protected file (needs the bearer token, so a plain <a href> will not work). */
export async function download(path: string, name: string) {
  const r = await authFetch(`/api${path}`); if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText);
  const u = URL.createObjectURL(await r.blob()); const a = document.createElement("a"); a.href = u; a.download = name; a.click(); URL.revokeObjectURL(u);
}
