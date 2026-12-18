import { useCallback, useEffect, useState } from "react";
import useCompany from "../../../hooks/useCompany.js";
import api, { extractApiError } from "../../../services/api.js";

const format = (n) => Number(n || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export default function DashboardPage() {
  const { activeCompany } = useCompany();
  const [data, setData] = useState(null), [error, setError] = useState(""), [loading, setLoading] = useState(true);
  const load = useCallback(async () => {
    setLoading(true); setError("");
    try { const res = await api.get("/dashboard/"); setData(res.data?.data); }
    catch (err) { setError(extractApiError(err, "Could not load dashboard.")); }
    finally { setLoading(false); }
  }, [activeCompany?.id]);
  useEffect(() => { load(); }, [load]);
  const max = Math.max(1, ...(data?.sales_comparison || []).flatMap((m) => [Number(m.current), Number(m.previous)]));
  return <section className="space-y-5 p-6"><header className="flex items-center justify-between"><div><h1 className="text-2xl font-semibold text-slate-900">Dashboard</h1><p className="text-sm text-slate-500">{activeCompany?.name}</p></div><button onClick={load} className="rounded border bg-white px-4 py-2 text-sm">Refresh</button></header>
    {loading && <p>Loading dashboard…</p>}{error && <p role="alert" className="text-rose-700">{error}</p>}
    {data && !loading && !error && <><div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{[["Supplier outstanding", data.supplier_outstanding], ["Customer receivables", data.receivables], ["Credit sales", data.credit_sales], ["Posted receipts", data.posted_receipts]].map(([label, value]) => <article key={label} className="rounded-xl border bg-white p-5 shadow-sm"><p className="text-sm text-slate-500">{label}</p><p className="mt-2 text-2xl font-semibold">{format(value)}</p></article>)}</div>
      <section className="rounded-xl border bg-white p-5"><h2 className="font-semibold">Sales comparison</h2><p className="text-sm text-slate-500">Posted sales by month</p><div className="mt-4 flex gap-4 text-xs"><span className="text-indigo-700">● {data.years[0]}</span><span className="text-sky-600">● {data.years[1]}</span></div>
        <div className="mt-4 flex h-52 items-end gap-1 sm:gap-3" role="img" aria-label="Monthly sales comparison">{data.sales_comparison.map((m) => <div key={m.month} className="flex h-full flex-1 flex-col justify-end"><div className="flex flex-1 items-end gap-0.5"><div title={`${data.years[0]} ${months[m.month - 1]}: ${format(m.current)}`} className="w-1/2 rounded-t bg-indigo-600" style={{ height: `${Number(m.current) / max * 100}%` }}/><div title={`${data.years[1]} ${months[m.month - 1]}: ${format(m.previous)}`} className="w-1/2 rounded-t bg-sky-400" style={{ height: `${Number(m.previous) / max * 100}%` }}/></div><span className="pt-2 text-center text-xs text-slate-500">{months[m.month - 1]}</span></div>)}</div>
      </section><section className="rounded-xl border bg-white p-5"><h2 className="font-semibold">Recent activity</h2>{data.recent_activity.length ? <ul className="mt-3 divide-y">{data.recent_activity.map((a) => <li key={a.id} className="flex justify-between gap-3 py-3 text-sm"><span>{a.description} <small className="text-slate-500">{a.number}</small></span><span className="text-slate-500">{a.date}</span></li>)}</ul> : <p className="mt-3 text-sm text-slate-500">No journal activity yet.</p>}</section></>}
  </section>;
}
