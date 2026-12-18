import { useCallback, useEffect, useState } from "react";
import { Activity, RefreshCw } from "lucide-react";
import EmptyState from "../../../components/common/EmptyState.jsx";
import LoadingSpinner from "../../../components/common/LoadingSpinner.jsx";
import useCompany from "../../../hooks/useCompany.js";
import useNotification from "../../../hooks/useNotification.js";
import { extractApiError } from "../../../services/api.js";
import accountingService from "../../../services/accountingService.js";

const money = (value) => Number(value || 0).toLocaleString(undefined,
  { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export default function AccountingPage() {
  const { activeCompany, hasPermission } = useCompany();
  const { notifyError } = useNotification();
  const canView = hasPermission("accounting:view");
  const [entries, setEntries] = useState([]);
  const [balances, setBalances] = useState([]);
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    if (!canView) { setLoading(false); return; }
    setLoading(true); setError("");
    try {
      const [entryData, balanceData] = await Promise.all([
        accountingService.journalEntries({ page_size: 100 }),
        accountingService.supplierOutstanding({ page_size: 100 }),
      ]);
      const journalEntries = entryData?.results || [];
      setEntries(journalEntries);
      setBalances(balanceData?.results || []);
      setSelected((current) => journalEntries.find((entry) => entry.id === current?.id) || journalEntries[0] || null);
    } catch (err) {
      const message = extractApiError(err, "Could not load accounting information.");
      setError(message); notifyError(message);
    } finally { setLoading(false); }
  }, [activeCompany?.id, canView, notifyError]);

  useEffect(() => { load(); }, [load]);

  if (!canView) return <EmptyState title="Access Restricted" description="You cannot view accounting information for this company." />;

  return <div className="space-y-5">
    <div className="flex flex-wrap items-center justify-between gap-3">
      <div><h1 className="text-xl font-semibold text-slate-900">Purchase & Payment Accounting</h1>
        <p className="mt-1 text-sm text-slate-500">Posted journal entries and supplier balances for {activeCompany?.name || "this company"}.</p></div>
      <button onClick={load} className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-700"><RefreshCw className="mr-1 inline h-4 w-4"/>Refresh</button>
    </div>
    {error && <div role="alert" className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</div>}
    {loading ? <LoadingSpinner label="Loading accounting entries…"/> : <>
      <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b px-5 py-4"><h2 className="font-semibold text-slate-900">Supplier outstanding</h2>
          <p className="mt-1 text-xs text-slate-500">Opening credit balance plus posted credit purchases minus posted supplier payments.</p></div>
        {balances.length ? <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="bg-slate-50 text-xs uppercase text-slate-500"><tr><th className="px-5 py-3">Supplier</th><th className="px-5 py-3 text-right">Opening</th><th className="px-5 py-3 text-right">Purchases</th><th className="px-5 py-3 text-right">Payments</th><th className="px-5 py-3 text-right">Outstanding</th></tr></thead><tbody>{balances.map((row) => <tr key={row.supplier_id} className="border-t"><td className="px-5 py-3"><span className="font-medium text-slate-800">{row.supplier_name}</span><span className="ml-2 text-xs text-slate-500">{row.supplier_code}</span></td><td className="px-5 py-3 text-right">{money(row.opening_balance)}</td><td className="px-5 py-3 text-right">{money(row.posted_purchases)}</td><td className="px-5 py-3 text-right">{money(row.posted_payments)}</td><td className={`px-5 py-3 text-right font-semibold ${Number(row.outstanding) < 0 ? "text-emerald-700" : "text-slate-900"}`}>{money(row.outstanding)}</td></tr>)}</tbody></table></div> : <div className="p-5"><EmptyState title="No supplier balances" description="Supplier balances appear here when suppliers are added."/></div>}
      </section>

      <section className="grid min-h-[420px] overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm lg:grid-cols-[minmax(260px,0.8fr)_minmax(460px,1.5fr)]">
        <aside className="border-b p-3 lg:border-b-0 lg:border-r"><div className="flex items-center gap-2 px-2 pb-2"><Activity className="h-4 w-4 text-indigo-600"/><h2 className="text-sm font-semibold text-slate-700">Journal entries ({entries.length})</h2></div>
          {entries.length ? <ul className="space-y-1">{entries.map((entry) => <li key={entry.id}><button onClick={() => setSelected(entry)} className={`w-full rounded-lg border-l-4 p-3 text-left ${selected?.id === entry.id ? "border-indigo-600 bg-indigo-50" : "border-transparent hover:bg-slate-50"}`}><p className="font-medium text-slate-800">{entry.entry_number}</p><p className="mt-1 text-xs text-slate-500">{entry.entry_date} · {entry.entry_type}</p><p className="mt-1 truncate text-xs text-slate-500">{entry.description}</p></button></li>)}</ul> : <p className="px-3 py-5 text-sm text-slate-500">No posted journal entries yet.</p>}
        </aside>
        <div className="p-5">{selected ? <>
          <div className="flex flex-wrap justify-between gap-3 border-b pb-4"><div><h3 className="text-lg font-semibold">{selected.entry_number}</h3><p className="mt-1 text-sm text-slate-500">{selected.entry_date} · {selected.description}</p></div><span className="h-fit rounded-full bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700">{selected.entry_type}</span></div>
          <div className="mt-4 overflow-x-auto"><table className="w-full text-left text-sm"><thead className="border-b text-xs uppercase text-slate-500"><tr><th className="py-2">Ledger / supplier</th><th className="py-2 text-right">Debit</th><th className="py-2 text-right">Credit</th></tr></thead><tbody>{selected.lines.map((line) => <tr key={line.id} className="border-b"><td className="py-3"><p className="font-medium">{line.ledger_detail?.ledger_name}</p><p className="text-xs text-slate-500">{line.partner_detail?.name || line.ledger_detail?.account_group}</p></td><td className="py-3 text-right">{line.debit === "0.0000" ? "—" : money(line.debit)}</td><td className="py-3 text-right">{line.credit === "0.0000" ? "—" : money(line.credit)}</td></tr>)}</tbody><tfoot className="font-semibold"><tr><td className="py-3">Balanced total</td><td className="py-3 text-right">{money(selected.debit_total)}</td><td className="py-3 text-right">{money(selected.credit_total)}</td></tr></tfoot></table></div>
          {selected.reversal_of_id && <p className="mt-4 text-xs text-amber-700">This entry reverses another journal entry.</p>}
        </> : <EmptyState title="Select a journal entry" description="Choose an entry to inspect its debit and credit lines."/>}</div>
      </section>
    </>}
  </div>;
}
