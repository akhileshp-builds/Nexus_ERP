import { useCallback, useEffect, useMemo, useState } from "react";
import { Pencil, Plus, RefreshCw, Search, Trash2, X } from "lucide-react";
import useCompany from "../../../hooks/useCompany.js";
import useNotification from "../../../hooks/useNotification.js";
import api, { extractApiError } from "../../../services/api.js";
import itemService from "../../../services/itemService.js";
import ledgerService from "../../../services/ledgerService.js";
import saleService from "../../../services/saleService.js";

const today = () => new Date().toISOString().slice(0, 10);
const blank = () => ({ invoice_number: "", customer: "", sale_date: today(), payment_method: "CASH", payment_ledger: "", sales_ledger: "", notes: "", items: [{ item: "", quantity: "1", unit_price: "0.0000" }] });
const amount = (value) => Number(value || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export default function SalesPage() {
  const { activeCompany, hasPermission } = useCompany();
  const { notifySuccess, notifyError } = useNotification();
  const canView = hasPermission("sales:view");
  const canManage = hasPermission("sales:create");
  const [sales, setSales] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [items, setItems] = useState([]);
  const [ledgers, setLedgers] = useState([]);
  const [revenueLedgers, setRevenueLedgers] = useState([]);
  const [query, setQuery] = useState("");
  const [form, setForm] = useState(blank);
  const [editing, setEditing] = useState(null);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const loadSales = useCallback(async () => {
    if (!canView) { setLoading(false); return; }
    setLoading(true);
    try {
      const data = await saleService.list({ page_size: 100, search: query.trim() });
      setSales(data?.results || []);
    } catch (err) { notifyError(extractApiError(err, "Could not load sales.")); }
    finally { setLoading(false); }
  }, [activeCompany?.id, canView, notifyError, query]);

  useEffect(() => { const t = setTimeout(loadSales, 180); return () => clearTimeout(t); }, [loadSales]);
  useEffect(() => {
    let alive = true;
    Promise.all([
      api.get("/partners/", { params: { page_size: 100, is_active: true } }).then((r) => r.data?.data?.results || []),
      itemService.list({ page_size: 100, is_active: true }).then((r) => r?.results || []),
      ledgerService.list({ page_size: 100, is_active: true }).then((r) => r?.results || []),
    ]).then(([partners, itemRows, ledgerRows]) => {
      if (!alive) return;
      setCustomers(partners.filter((p) => ["CUSTOMER", "BOTH"].includes(p.partner_type)));
      setItems(itemRows);
      setLedgers(ledgerRows.filter((l) => l.account_group_detail?.group_type === "Asset"));
      setRevenueLedgers(ledgerRows.filter((l) => l.account_group_detail?.group_type === "Income"));
    }).catch((err) => { if (alive) notifyError(extractApiError(err, "Could not load sales form options.")); });
    return () => { alive = false; };
  }, [activeCompany?.id, notifyError]);

  const total = useMemo(() => form.items.reduce((sum, line) => sum + (Number(line.quantity) || 0) * (Number(line.unit_price) || 0), 0), [form.items]);
  const setField = (key, value) => setForm((current) => ({ ...current, [key]: value }));
  const setLine = (index, key, value) => setForm((current) => ({ ...current, items: current.items.map((line, i) => i === index ? { ...line, [key]: value } : line) }));

  const startCreate = () => { setEditing(null); setForm(blank()); setOpen(true); };
  const startEdit = (sale) => {
    setEditing(sale.id);
    setForm({ invoice_number: sale.invoice_number, customer: sale.customer, sale_date: sale.sale_date, payment_method: sale.payment_method, payment_ledger: sale.payment_ledger || "", sales_ledger: sale.sales_ledger || "", notes: sale.notes || "", items: sale.items.map((line) => ({ item: line.item, quantity: line.quantity, unit_price: line.unit_price })) });
    setOpen(true);
  };

  const submit = async (event) => {
    event.preventDefault();
    if (!form.invoice_number.trim() || !form.customer || !form.items.length || form.items.some((l) => !l.item || Number(l.quantity) <= 0 || Number(l.unit_price) < 0)) {
      notifyError("Enter an invoice number, customer, and valid sale item lines."); return;
    }
    if (form.payment_method !== "CREDIT" && !form.payment_ledger) { notifyError("Select a cash or bank ledger."); return; }
    const payload = { ...form, invoice_number: form.invoice_number.trim(), sales_ledger: form.sales_ledger || null, payment_ledger: form.payment_method === "CREDIT" ? null : form.payment_ledger, items: form.items.map((l) => ({ item: l.item, quantity: l.quantity, unit_price: l.unit_price })) };
    setSaving(true);
    try {
      if (editing) await saleService.update(editing, payload); else await saleService.create(payload);
      notifySuccess(editing ? "Sale updated." : "Sale created.");
      setOpen(false); await loadSales();
    } catch (err) { notifyError(extractApiError(err, "Could not save the sale.")); }
    finally { setSaving(false); }
  };

  const remove = async (sale) => {
    if (!window.confirm(`Delete sales invoice ${sale.invoice_number}?`)) return;
    try { await saleService.remove(sale.id); notifySuccess("Sale deleted."); await loadSales(); }
    catch (err) { notifyError(extractApiError(err, "Could not delete the sale.")); }
  };

  const accountingAction = async (sale, action) => {
    try { await api.post(`/sales/${sale.id}/${action}/`); await loadSales(); notifySuccess("Sale updated."); }
    catch (err) { notifyError(extractApiError(err)); }
  };

  if (!canView) return <section className="p-6"><h1 className="text-xl font-semibold">Sales</h1><p className="mt-2 text-sm text-slate-600">You don’t have access to view sales.</p></section>;

  return <section className="space-y-5 p-6">
    <header className="flex flex-wrap items-center justify-between gap-3"><div><h1 className="text-2xl font-semibold text-slate-900">Sales</h1><p className="mt-1 text-sm text-slate-500">Manage customer invoices and sales items.</p></div><div className="flex gap-2">
      <button onClick={loadSales} className="inline-flex items-center gap-2 rounded-lg border bg-white px-3 py-2 text-sm"><RefreshCw size={16}/> Refresh</button>
      {canManage && <button onClick={startCreate} className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-3 py-2 text-sm font-medium text-white"><Plus size={16}/> New Sale</button>}
    </div></header>
    <div className="relative max-w-md"><Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400"/><input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search invoice or customer" className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm"/></div>
    <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white"><table className="min-w-full text-left text-sm"><thead className="bg-slate-50 text-xs uppercase text-slate-500"><tr>{["Invoice", "Date", "Customer", "Payment", "Total", ""].map((h) => <th key={h} className="px-4 py-3">{h}</th>)}</tr></thead><tbody className="divide-y divide-slate-100">{loading ? <tr><td className="px-4 py-8 text-center text-slate-500" colSpan="6">Loading sales…</td></tr> : sales.length === 0 ? <tr><td className="px-4 py-8 text-center text-slate-500" colSpan="6">No sales found.</td></tr> : sales.map((sale) => <tr key={sale.id} className="hover:bg-slate-50"><td className="px-4 py-3 font-medium text-slate-900">{sale.invoice_number}</td><td className="px-4 py-3">{sale.sale_date}</td><td className="px-4 py-3">{sale.customer_detail?.name}</td><td className="px-4 py-3">{sale.payment_method}{sale.payment_ledger_detail ? ` · ${sale.payment_ledger_detail.ledger_name}` : ""}</td><td className="px-4 py-3">{amount(sale.total)}</td><td className="px-4 py-3 text-right">{hasPermission("accounting:post") && sale.status !== "REVERSED" && <button className="mr-2 text-indigo-700" onClick={() => accountingAction(sale, sale.status === "DRAFT" ? "post" : "reverse")}>{sale.status === "DRAFT" ? "Post" : "Reverse"}</button>}{canManage && sale.status === "DRAFT" && <div className="inline-flex gap-2"><button title="Edit" onClick={() => startEdit(sale)} className="rounded p-1.5 text-indigo-700 hover:bg-indigo-50"><Pencil size={16}/></button><button title="Delete" onClick={() => remove(sale)} className="rounded p-1.5 text-rose-700 hover:bg-rose-50"><Trash2 size={16}/></button></div>}</td></tr>)}</tbody></table></div>

    {open && <div className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-slate-900/40 p-4"><form onSubmit={submit} className="my-6 w-full max-w-3xl space-y-5 rounded-xl bg-white p-5 shadow-xl"><div className="flex items-center justify-between"><h2 className="text-lg font-semibold">{editing ? "Edit Sale" : "Create Sale"}</h2><button type="button" onClick={() => setOpen(false)} className="rounded p-1 text-slate-500 hover:bg-slate-100"><X size={20}/></button></div>
      <div className="grid gap-4 sm:grid-cols-2"><label className="space-y-1 text-sm"><span>Invoice number *</span><input required value={form.invoice_number} onChange={(e) => setField("invoice_number", e.target.value)} className="w-full rounded border px-3 py-2"/></label><label className="space-y-1 text-sm"><span>Sales date *</span><input required type="date" value={form.sale_date} onChange={(e) => setField("sale_date", e.target.value)} className="w-full rounded border px-3 py-2"/></label><label className="space-y-1 text-sm"><span>Customer *</span><select required value={form.customer} onChange={(e) => setField("customer", e.target.value)} className="w-full rounded border px-3 py-2"><option value="">Select customer</option>{customers.map((p) => <option key={p.id} value={p.id}>{p.partner_code} · {p.name}</option>)}</select></label><label className="space-y-1 text-sm"><span>Payment method *</span><select value={form.payment_method} onChange={(e) => setForm((v) => ({ ...v, payment_method: e.target.value, payment_ledger: e.target.value === "CREDIT" ? "" : v.payment_ledger }))} className="w-full rounded border px-3 py-2"><option value="CASH">Cash</option><option value="BANK">Bank</option><option value="CREDIT">Credit</option></select></label>
        {form.payment_method !== "CREDIT" && <label className="space-y-1 text-sm"><span>Cash / bank ledger *</span><select required value={form.payment_ledger} onChange={(e) => setField("payment_ledger", e.target.value)} className="w-full rounded border px-3 py-2"><option value="">Select ledger</option>{ledgers.map((l) => <option key={l.id} value={l.id}>{l.ledger_code} · {l.ledger_name}</option>)}</select></label>}</div>
      <label className="block text-sm">Sales income ledger<select className="w-full rounded border px-3 py-2" value={form.sales_ledger} onChange={(e) => setField("sales_ledger", e.target.value)}><option value="">Select income ledger</option>{revenueLedgers.map((l) => <option key={l.id} value={l.id}>{l.ledger_code} � {l.ledger_name}</option>)}</select></label>
      <div className="space-y-3"><div className="flex items-center justify-between"><h3 className="font-medium">Sale items</h3><button type="button" onClick={() => setForm((v) => ({ ...v, items: [...v.items, { item: "", quantity: "1", unit_price: "0.0000" }] }))} className="text-sm font-medium text-indigo-700">+ Add item</button></div>{form.items.map((line, i) => <div key={i} className="grid gap-2 rounded-lg border p-3 sm:grid-cols-[2fr_1fr_1fr_auto]"><select required value={line.item} onChange={(e) => { const found = items.find((x) => x.id === e.target.value); setForm((v) => ({ ...v, items: v.items.map((x, ix) => ix === i ? { ...x, item: e.target.value, unit_price: found?.base_price ?? x.unit_price } : x) })); }} className="rounded border px-3 py-2 text-sm"><option value="">Select item</option>{items.map((it) => <option key={it.id} value={it.id}>{it.item_code} · {it.item_name}</option>)}</select><input required type="number" min="0.0001" step="0.0001" aria-label="Quantity" value={line.quantity} onChange={(e) => setLine(i, "quantity", e.target.value)} className="rounded border px-3 py-2 text-sm"/><input required type="number" min="0" step="0.0001" aria-label="Unit price" value={line.unit_price} onChange={(e) => setLine(i, "unit_price", e.target.value)} className="rounded border px-3 py-2 text-sm"/><button disabled={form.items.length === 1} type="button" onClick={() => setForm((v) => ({ ...v, items: v.items.filter((_, ix) => ix !== i) }))} className="rounded p-2 text-rose-700 disabled:opacity-30"><Trash2 size={16}/></button><p className="text-right text-xs text-slate-500 sm:col-span-4">Line total: {amount((Number(line.quantity) || 0) * (Number(line.unit_price) || 0))}</p></div>)}</div>
      <label className="block space-y-1 text-sm"><span>Notes</span><textarea value={form.notes} onChange={(e) => setField("notes", e.target.value)} rows="2" className="w-full rounded border px-3 py-2"/></label><div className="flex items-center justify-between border-t pt-4"><span className="font-semibold">Total: {amount(total)}</span><div className="flex gap-2"><button type="button" onClick={() => setOpen(false)} className="rounded-lg border px-4 py-2 text-sm">Cancel</button><button disabled={saving} className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-60">{saving ? "Saving…" : editing ? "Save changes" : "Create sale"}</button></div></div>
    </form></div>}
  </section>;
}
