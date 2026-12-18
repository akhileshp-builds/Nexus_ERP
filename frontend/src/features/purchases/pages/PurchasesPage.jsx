import { useCallback, useEffect, useMemo, useState } from "react";
import { FileText, Pencil, Plus, RefreshCw, RotateCcw, Save, Trash2, X } from "lucide-react";
import EmptyState from "../../../components/common/EmptyState.jsx";
import LoadingSpinner from "../../../components/common/LoadingSpinner.jsx";
import useCompany from "../../../hooks/useCompany.js";
import useNotification from "../../../hooks/useNotification.js";
import { extractApiError } from "../../../services/api.js";
import api from "../../../services/api.js";
import itemService from "../../../services/itemService.js";
import ledgerService from "../../../services/ledgerService.js";
import purchaseService from "../../../services/purchaseService.js";

const blankLine = () => ({ item: "", quantity: "1", unit_price: "0.0000" });
const blankForm = () => ({ supplier: "", invoice_number: "", purchase_date: new Date().toISOString().slice(0, 10),
  payment_method: "CREDIT", payment_ledger: "", purchase_ledger: "", notes: "", lines: [blankLine()] });
const money = (v) => Number(v || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export default function PurchasesPage() {
  const { activeCompany, hasPermission } = useCompany();
  const { notifySuccess, notifyError } = useNotification();
  const canView = hasPermission("purchases:view");
  const canManage = hasPermission("purchases:create");
  const canPost = hasPermission("accounting:post");
  const [purchases, setPurchases] = useState([]);
  const [suppliers, setSuppliers] = useState([]);
  const [items, setItems] = useState([]);
  const [ledgers, setLedgers] = useState([]);
  const [selected, setSelected] = useState(null);
  const [form, setForm] = useState(blankForm);
  const [editing, setEditing] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    if (!canView) { setLoading(false); return; }
    setLoading(true); setError("");
    try {
      const [purchaseData, partnerRes, itemData, ledgerData] = await Promise.all([
        purchaseService.list({ page_size: 100 }), api.get("/partners/", { params: { page_size: 100 } }),
        itemService.list({ page_size: 100, is_active: "true" }), ledgerService.list({ page_size: 100, is_active: "true" }),
      ]);
      setPurchases(purchaseData?.results || []);
      const allPartners = partnerRes.data?.data?.results || [];
      setSuppliers(allPartners.filter((p) => ["SUPPLIER", "BOTH"].includes(p.partner_type) && p.is_active));
      setItems(itemData?.results || []); setLedgers(ledgerData?.results || []);
    } catch (err) {
      const message = extractApiError(err, "Could not load purchases."); setError(message); notifyError(message);
    } finally { setLoading(false); }
  }, [activeCompany?.id, canView, notifyError]);

  useEffect(() => { load(); }, [load]);
  useEffect(() => { setSelected(null); setForm(blankForm()); setEditing(false); }, [activeCompany?.id]);

  const amount = useMemo(() => form.lines.reduce((sum, line) =>
    sum + (Number(line.quantity) || 0) * (Number(line.unit_price) || 0), 0), [form.lines]);

  if (!canView) return <EmptyState title="Access Restricted" description="You cannot view purchases for this company." />;

  const showPurchase = (purchase) => {
    setSelected(purchase); setEditing(false);
    setForm({ supplier: purchase.supplier, invoice_number: purchase.invoice_number,
      purchase_date: purchase.purchase_date, payment_method: purchase.payment_method,
      payment_ledger: purchase.payment_ledger || "", purchase_ledger: purchase.purchase_ledger || "",
      notes: purchase.notes || "",
      lines: purchase.lines.map((l) => ({ item: l.item, quantity: l.quantity, unit_price: l.unit_price })) });
  };
  const startNew = () => { setSelected(null); setForm(blankForm()); setEditing(true); };
  const change = (key, value) => setForm((prev) => ({ ...prev, [key]: value }));
  const changeLine = (index, key, value) => setForm((prev) => ({ ...prev, lines: prev.lines.map((l, i) => i === index ? { ...l, [key]: value } : l) }));
  const save = async (event) => {
    event.preventDefault();
    if (!form.supplier || !form.invoice_number.trim() || !form.lines.length || form.lines.some((l) => !l.item || Number(l.quantity) <= 0 || Number(l.unit_price) < 0)) {
      notifyError("Enter an invoice number, supplier, and valid item lines."); return;
    }
    if (!form.purchase_ledger) { notifyError("Choose a purchase expense ledger."); return; }
    if (form.payment_method !== "CREDIT" && !form.payment_ledger) { notifyError("Choose a cash or bank ledger."); return; }
    const payload = { ...form, invoice_number: form.invoice_number.trim(),
      payment_ledger: form.payment_method === "CREDIT" ? null : form.payment_ledger,
      purchase_ledger: form.purchase_ledger,
      lines: form.lines.map(({ item, quantity, unit_price }) => ({ item, quantity: String(quantity), unit_price: String(unit_price) })) };
    setSaving(true);
    try {
      const saved = selected ? await purchaseService.update(selected.id, payload) : await purchaseService.create(payload);
      notifySuccess(selected ? "Purchase updated." : "Purchase created."); await load(); showPurchase(saved);
    } catch (err) { notifyError(extractApiError(err, "Could not save purchase.")); }
    finally { setSaving(false); }
  };
  const remove = async () => {
    if (!selected || !window.confirm(`Delete purchase ${selected.invoice_number}?`)) return;
    try { await purchaseService.remove(selected.id); notifySuccess("Purchase deleted."); setSelected(null); setForm(blankForm()); await load(); }
    catch (err) { notifyError(extractApiError(err, "Could not delete purchase.")); }
  };
  const postSelected = async () => {
    if (!selected) return;
    try {
      const posted = await purchaseService.post(selected.id);
      notifySuccess(`Purchase ${posted.invoice_number} posted to accounting.`);
      await load(); showPurchase(posted);
    } catch (err) { notifyError(extractApiError(err, "Could not post purchase.")); }
  };
  const reverseSelected = async () => {
    if (!selected || !window.confirm(`Reverse posted purchase ${selected.invoice_number}?`)) return;
    try {
      const reversed = await purchaseService.reverse(selected.id);
      notifySuccess(`Purchase ${reversed.invoice_number} reversed.`);
      await load(); showPurchase(reversed);
    } catch (err) { notifyError(extractApiError(err, "Could not reverse purchase.")); }
  };
  const purchaseLedgers = ledgers.filter((ledger) => ledger.account_group_detail?.group_type === "Expense");
  const assetLedgers = ledgers.filter((ledger) => ledger.account_group_detail?.group_type === "Asset");

  return <div className="flex min-h-[calc(100vh-8rem)] flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
    <header className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-5 py-4">
      <div className="flex items-center gap-3"><span className="rounded-lg bg-indigo-50 p-2 text-indigo-600"><FileText className="h-5 w-5" /></span><div><h1 className="text-lg font-semibold text-slate-900">Purchases</h1><p className="text-xs text-slate-500">Supplier invoices and purchase items</p></div></div>
      <div className="flex gap-2">{canManage && !editing && <button onClick={startNew} className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-3 py-2 text-sm font-medium text-white"><Plus className="h-4 w-4"/>New Purchase</button>}
        {editing && <><button onClick={() => selected ? showPurchase(selected) : (setEditing(false), setSelected(null))} className="rounded-lg border px-3 py-2 text-sm"><X className="mr-1 inline h-4 w-4"/>Cancel</button><button form="purchase-form" disabled={saving} className="rounded-lg bg-emerald-600 px-3 py-2 text-sm text-white"><Save className="mr-1 inline h-4 w-4"/>{saving ? "Saving…" : "Save Purchase"}</button></>}
        {!editing && selected?.status === "DRAFT" && canPost && <button onClick={postSelected} className="rounded-lg bg-emerald-600 px-3 py-2 text-sm text-white">Post to Accounting</button>}
        {!editing && selected?.status === "POSTED" && canPost && <button onClick={reverseSelected} className="rounded-lg border border-amber-300 px-3 py-2 text-sm text-amber-800"><RotateCcw className="mr-1 inline h-4 w-4"/>Reverse</button>}
        {!editing && selected?.status === "DRAFT" && canManage && <><button onClick={() => setEditing(true)} className="rounded-lg border px-3 py-2 text-sm"><Pencil className="mr-1 inline h-4 w-4"/>Edit</button><button onClick={remove} className="rounded-lg border border-rose-200 px-3 py-2 text-sm text-rose-700"><Trash2 className="mr-1 inline h-4 w-4"/>Delete</button></>}
        {!editing && <button onClick={load} className="rounded-lg border px-3 py-2 text-sm"><RefreshCw className="mr-1 inline h-4 w-4"/>Refresh</button>}</div>
    </header>
    <div className="grid flex-1 lg:grid-cols-[minmax(280px,0.8fr)_minmax(480px,1.6fr)]">
      <aside className="border-b border-slate-200 p-3 lg:border-b-0 lg:border-r"><p className="px-2 pb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">Invoices ({purchases.length})</p>
        {loading ? <LoadingSpinner label="Loading purchases…"/> : error && purchases.length === 0 ? <div className="p-4 text-sm text-rose-600">{error}<button onClick={load} className="ml-2 underline">Retry</button></div> : purchases.length ? <ul className="space-y-1">{purchases.map((p) => <li key={p.id}><button onClick={() => showPurchase(p)} className={`w-full rounded-lg border-l-4 p-3 text-left ${selected?.id === p.id ? "border-indigo-600 bg-indigo-50" : "border-transparent hover:bg-slate-50"}`}><div className="flex justify-between gap-2"><span className="font-medium text-slate-800">{p.invoice_number}</span><span className="text-sm font-semibold">{money(p.total)}</span></div><p className="mt-1 text-xs text-slate-500">{p.supplier_detail?.name} · {p.purchase_date} · {p.status}</p></button></li>)}</ul> : <EmptyState title="No purchases yet" description="Create a supplier invoice to get started."/>}</aside>
      <section className="p-5">
        {editing ? <form id="purchase-form" onSubmit={save} className="space-y-5">
          <div className="grid gap-4 sm:grid-cols-2"><label className="text-sm font-medium text-slate-700">Supplier<select required value={form.supplier} onChange={(e)=>change("supplier",e.target.value)} className="mt-1 w-full rounded-lg border p-2.5"><option value="">Select supplier</option>{suppliers.map((s)=><option key={s.id} value={s.id}>{s.partner_code} · {s.name}</option>)}</select></label>
            <label className="text-sm font-medium text-slate-700">Invoice number<input required value={form.invoice_number} onChange={(e)=>change("invoice_number",e.target.value)} className="mt-1 w-full rounded-lg border p-2.5"/></label>
            <label className="text-sm font-medium text-slate-700">Purchase date<input required type="date" value={form.purchase_date} onChange={(e)=>change("purchase_date",e.target.value)} className="mt-1 w-full rounded-lg border p-2.5"/></label>
            <label className="text-sm font-medium text-slate-700">Payment method<select value={form.payment_method} onChange={(e)=>change("payment_method",e.target.value)} className="mt-1 w-full rounded-lg border p-2.5"><option value="CREDIT">Credit</option><option value="CASH">Cash</option><option value="BANK">Bank</option></select></label>
            <label className="text-sm font-medium text-slate-700 sm:col-span-2">Purchase expense ledger<select required value={form.purchase_ledger} onChange={(e)=>change("purchase_ledger",e.target.value)} className="mt-1 w-full rounded-lg border p-2.5"><option value="">Select expense ledger</option>{purchaseLedgers.map((l)=><option key={l.id} value={l.id}>{l.ledger_code} · {l.ledger_name}</option>)}</select></label>
            {form.payment_method !== "CREDIT" && <label className="text-sm font-medium text-slate-700 sm:col-span-2">Cash / bank ledger<select required value={form.payment_ledger} onChange={(e)=>change("payment_ledger",e.target.value)} className="mt-1 w-full rounded-lg border p-2.5"><option value="">Select ledger</option>{assetLedgers.map((l)=><option key={l.id} value={l.id}>{l.ledger_code} · {l.ledger_name}</option>)}</select></label>}
          </div>
          <div><div className="mb-2 flex items-center justify-between"><h2 className="font-semibold text-slate-800">Purchase items</h2><button type="button" onClick={()=>change("lines",[...form.lines,blankLine()])} className="text-sm font-medium text-indigo-700"><Plus className="mr-1 inline h-4 w-4"/>Add line</button></div>
            <div className="space-y-2">{form.lines.map((line,index)=><div key={index} className="grid gap-2 rounded-lg bg-slate-50 p-3 sm:grid-cols-[minmax(150px,2fr)_1fr_1fr_auto]">
              <select required value={line.item} onChange={(e)=>changeLine(index,"item",e.target.value)} className="rounded-md border bg-white p-2 text-sm"><option value="">Select item</option>{items.map((i)=><option key={i.id} value={i.id}>{i.item_code} · {i.item_name}</option>)}</select>
              <input required type="number" min="0.0001" step="0.0001" aria-label="Quantity" value={line.quantity} onChange={(e)=>changeLine(index,"quantity",e.target.value)} className="rounded-md border p-2 text-sm"/>
              <input required type="number" min="0" step="0.0001" aria-label="Unit price" value={line.unit_price} onChange={(e)=>changeLine(index,"unit_price",e.target.value)} className="rounded-md border p-2 text-sm"/>
              <button type="button" disabled={form.lines.length===1} onClick={()=>change("lines",form.lines.filter((_,i)=>i!==index))} aria-label="Remove line" className="rounded-md p-2 text-rose-600 disabled:opacity-30"><X className="h-4 w-4"/></button>
            </div>)}</div>
          </div>
          <label className="block text-sm font-medium text-slate-700">Notes<textarea rows="2" value={form.notes} onChange={(e)=>change("notes",e.target.value)} className="mt-1 w-full rounded-lg border p-2.5"/></label>
          <div className="flex justify-end border-t pt-4 text-right"><div><p className="text-sm text-slate-500">Total</p><p className="text-2xl font-semibold text-slate-900">{activeCompany?.currency_code || ""} {money(amount)}</p></div></div>
        </form> : selected ? <><div className="flex flex-wrap justify-between gap-3 border-b pb-4"><div><h2 className="text-xl font-semibold">{selected.invoice_number}</h2><p className="mt-1 text-sm text-slate-500">{selected.supplier_detail?.name} · {selected.purchase_date}</p></div><span className="h-fit rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-700">{selected.status} · {selected.payment_method}</span></div>
          <div className="mt-5 overflow-x-auto"><table className="w-full text-left text-sm"><thead className="border-b text-xs uppercase text-slate-500"><tr><th className="py-2">Item</th><th className="py-2 text-right">Qty</th><th className="py-2 text-right">Unit price</th><th className="py-2 text-right">Amount</th></tr></thead><tbody>{selected.lines.map((line)=><tr key={line.id} className="border-b"><td className="py-3">{line.item_detail?.item_name}</td><td className="py-3 text-right">{line.quantity}</td><td className="py-3 text-right">{money(line.unit_price)}</td><td className="py-3 text-right">{money(line.line_total)}</td></tr>)}</tbody></table></div>
          <div className="mt-5 flex justify-end"><div className="min-w-52 border-t pt-3 text-right"><p className="text-sm text-slate-500">Invoice total</p><p className="text-2xl font-semibold">{activeCompany?.currency_code || ""} {money(selected.total)}</p></div></div>{selected.journal_entry_detail && <p className="mt-4 text-right text-xs text-slate-500">Journal: {selected.journal_entry_detail.entry_number}{selected.journal_entry_detail.reversal_entry_number ? ` · Reversal: ${selected.journal_entry_detail.reversal_entry_number}` : ""}</p>}{selected.notes && <p className="mt-5 text-sm text-slate-600">{selected.notes}</p>}</> : <EmptyState title="Select a purchase" description="Choose an invoice to see its details or create a new purchase." action={canManage ? <button onClick={startNew} className="rounded-lg bg-indigo-600 px-4 py-2 text-sm text-white"><Plus className="mr-1 inline h-4 w-4"/>New Purchase</button> : null}/>}
      </section>
    </div>
  </div>;
}
