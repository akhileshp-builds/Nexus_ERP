import { useCallback, useEffect, useMemo, useState } from "react";
import { Plus, RefreshCw, RotateCcw, Save, Trash2, Wallet, X } from "lucide-react";
import EmptyState from "../../../components/common/EmptyState.jsx";
import LoadingSpinner from "../../../components/common/LoadingSpinner.jsx";
import useCompany from "../../../hooks/useCompany.js";
import useNotification from "../../../hooks/useNotification.js";
import { extractApiError } from "../../../services/api.js";
import api from "../../../services/api.js";
import ledgerService from "../../../services/ledgerService.js";
import paymentService from "../../../services/paymentService.js";
import purchaseService from "../../../services/purchaseService.js";

const newAllocation = () => ({ purchase: "", amount: "" });
const blankForm = () => ({ supplier: "", payment_date: new Date().toISOString().slice(0, 10),
  payment_method: "BANK", payment_ledger: "", reference_number: "", amount: "", notes: "",
  allocations: [] });
const money = (value) => Number(value || 0).toLocaleString(undefined,
  { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export default function PaymentsPage() {
  const { activeCompany, hasPermission } = useCompany();
  const { notifySuccess, notifyError } = useNotification();
  const canView = hasPermission("payments:view");
  const canManage = hasPermission("payments:create");
  const canPost = hasPermission("accounting:post");
  const [payments, setPayments] = useState([]);
  const [suppliers, setSuppliers] = useState([]);
  const [ledgers, setLedgers] = useState([]);
  const [creditPurchases, setCreditPurchases] = useState([]);
  const [selected, setSelected] = useState(null);
  const [form, setForm] = useState(blankForm);
  const [editing, setEditing] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [loadError, setLoadError] = useState("");

  const load = useCallback(async () => {
    if (!canView) { setLoading(false); return; }
    setLoading(true); setLoadError("");
    try {
      const [paymentData, partnerResponse, ledgerData, purchaseData] = await Promise.all([
        paymentService.list({ page_size: 100 }),
        api.get("/partners/", { params: { page_size: 100 } }),
        ledgerService.list({ page_size: 100, is_active: "true" }),
        purchaseService.list({ page_size: 100, payment_method: "CREDIT" }),
      ]);
      setPayments(paymentData?.results || []);
      const partners = partnerResponse.data?.data?.results || [];
      setSuppliers(partners.filter((p) => p.is_active && ["SUPPLIER", "BOTH"].includes(p.partner_type)));
      setLedgers(ledgerData?.results || []);
      setCreditPurchases(purchaseData?.results || []);
    } catch (err) {
      const message = extractApiError(err, "Could not load supplier payments.");
      setLoadError(message); notifyError(message);
    } finally { setLoading(false); }
  }, [activeCompany?.id, canView, notifyError]);

  useEffect(() => { load(); }, [load]);
  useEffect(() => { setSelected(null); setForm(blankForm()); setEditing(false); }, [activeCompany?.id]);

  const allocationTotal = useMemo(() => form.allocations.reduce(
    (sum, allocation) => sum + (Number(allocation.amount) || 0), 0), [form.allocations]);
  const availableInvoices = (paymentForm = form) => creditPurchases.filter((purchase) => {
    if (purchase.status !== "POSTED") return false;
    if (purchase.supplier !== paymentForm.supplier) return false;
    const allocatedElsewhere = payments.reduce((sum, payment) => {
      if (payment.status === "REVERSED" || payment.id === selected?.id) return sum;
      return sum + (payment.allocations || []).reduce((lineSum, line) =>
        lineSum + (line.purchase === purchase.id ? Number(line.amount) : 0), 0);
    }, 0);
    return Number(purchase.total) - allocatedElsewhere > 0;
  });
  const remainingForInvoice = (purchaseId) => {
    const purchase = creditPurchases.find((row) => row.id === purchaseId);
    if (!purchase) return 0;
    const allocatedElsewhere = payments.reduce((sum, payment) => {
      if (payment.status === "REVERSED" || payment.id === selected?.id) return sum;
      return sum + (payment.allocations || []).reduce((lineSum, line) =>
        lineSum + (line.purchase === purchaseId ? Number(line.amount) : 0), 0);
    }, 0);
    const amountOnForm = form.allocations.reduce((sum, row) =>
      sum + (row.purchase === purchaseId ? Number(row.amount) || 0 : 0), 0);
    return Math.max(0, Number(purchase.total) - allocatedElsewhere - amountOnForm);
  };

  if (!canView) return <EmptyState title="Access Restricted" description="You cannot view payments for this company." />;

  const displayPayment = (payment) => {
    setSelected(payment); setEditing(false);
    setForm({ supplier: payment.supplier, payment_date: payment.payment_date,
      payment_method: payment.payment_method, payment_ledger: payment.payment_ledger,
      reference_number: payment.reference_number, amount: payment.amount, notes: payment.notes || "",
      allocations: (payment.allocations || []).map((line) => ({ purchase: line.purchase, amount: line.amount })) });
  };
  const startNew = () => { setSelected(null); setForm(blankForm()); setEditing(true); };
  const change = (key, value) => setForm((previous) => ({ ...previous, [key]: value }));
  const changeAllocation = (index, key, value) => setForm((previous) => ({
    ...previous, allocations: previous.allocations.map((line, i) => i === index ? { ...line, [key]: value } : line),
  }));

  const save = async (event) => {
    event.preventDefault();
    if (!form.supplier || !form.reference_number.trim() || !form.payment_ledger || Number(form.amount) <= 0) {
      notifyError("Enter a supplier, reference number, ledger, and positive payment amount."); return;
    }
    if (allocationTotal > Number(form.amount)) {
      notifyError("Allocated amount cannot exceed the payment amount."); return;
    }
    if (form.allocations.some((line) => !line.purchase || Number(line.amount) <= 0)) {
      notifyError("Choose an invoice and enter a positive allocation for every allocation line."); return;
    }
    const payload = { ...form, reference_number: form.reference_number.trim(),
      amount: String(form.amount),
      allocations: form.allocations.map((line) => ({ purchase: line.purchase, amount: String(line.amount) })) };
    setSaving(true);
    try {
      const saved = selected
        ? await paymentService.update(selected.id, payload)
        : await paymentService.create(payload);
      notifySuccess(selected ? "Supplier payment updated." : "Supplier payment created.");
      await load(); displayPayment(saved);
    } catch (err) { notifyError(extractApiError(err, "Could not save supplier payment.")); }
    finally { setSaving(false); }
  };

  const remove = async () => {
    if (!selected || !window.confirm(`Delete payment ${selected.reference_number}?`)) return;
    try {
      await paymentService.remove(selected.id); notifySuccess("Supplier payment deleted.");
      setSelected(null); setForm(blankForm()); await load();
    } catch (err) { notifyError(extractApiError(err, "Could not delete supplier payment.")); }
  };
  const postSelected = async () => {
    if (!selected) return;
    try {
      const posted = await paymentService.post(selected.id);
      notifySuccess(`Payment ${posted.reference_number} posted to accounting.`);
      await load(); displayPayment(posted);
    } catch (err) { notifyError(extractApiError(err, "Could not post supplier payment.")); }
  };
  const reverseSelected = async () => {
    if (!selected || !window.confirm(`Reverse posted payment ${selected.reference_number}?`)) return;
    try {
      const reversed = await paymentService.reverse(selected.id);
      notifySuccess(`Payment ${reversed.reference_number} reversed.`);
      await load(); displayPayment(reversed);
    } catch (err) { notifyError(extractApiError(err, "Could not reverse supplier payment.")); }
  };

  return <div className="flex min-h-[calc(100vh-8rem)] flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
    <header className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-5 py-4">
      <div className="flex items-center gap-3"><span className="rounded-lg bg-indigo-50 p-2 text-indigo-600"><Wallet className="h-5 w-5"/></span><div><h1 className="text-lg font-semibold text-slate-900">Supplier Payments</h1><p className="text-xs text-slate-500">Record cash or bank payments and allocate them to purchase invoices</p></div></div>
      <div className="flex gap-2">{canManage && !editing && <button onClick={startNew} className="rounded-lg bg-indigo-600 px-3 py-2 text-sm font-medium text-white"><Plus className="mr-1 inline h-4 w-4"/>New Payment</button>}
        {editing && <><button onClick={() => selected ? displayPayment(selected) : (setEditing(false), setSelected(null))} className="rounded-lg border px-3 py-2 text-sm"><X className="mr-1 inline h-4 w-4"/>Cancel</button><button form="payment-form" disabled={saving} className="rounded-lg bg-emerald-600 px-3 py-2 text-sm text-white"><Save className="mr-1 inline h-4 w-4"/>{saving ? "Saving…" : "Save Payment"}</button></>}
        {!editing && selected?.status === "DRAFT" && canPost && <button onClick={postSelected} className="rounded-lg bg-emerald-600 px-3 py-2 text-sm text-white">Post to Accounting</button>}
        {!editing && selected?.status === "POSTED" && canPost && <button onClick={reverseSelected} className="rounded-lg border border-amber-300 px-3 py-2 text-sm text-amber-800"><RotateCcw className="mr-1 inline h-4 w-4"/>Reverse</button>}
        {!editing && selected?.status === "DRAFT" && canManage && <><button onClick={() => setEditing(true)} className="rounded-lg border px-3 py-2 text-sm">Edit</button><button onClick={remove} className="rounded-lg border border-rose-200 px-3 py-2 text-sm text-rose-700"><Trash2 className="mr-1 inline h-4 w-4"/>Delete</button></>}
        {!editing && <button onClick={load} className="rounded-lg border px-3 py-2 text-sm"><RefreshCw className="mr-1 inline h-4 w-4"/>Refresh</button>}</div>
    </header>
    <div className="grid flex-1 lg:grid-cols-[minmax(280px,0.8fr)_minmax(480px,1.6fr)]">
      <aside className="border-b border-slate-200 p-3 lg:border-b-0 lg:border-r"><p className="px-2 pb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">Payments ({payments.length})</p>
        {loading ? <LoadingSpinner label="Loading payments…"/> : loadError && !payments.length ? <div className="p-4 text-sm text-rose-600">{loadError}<button onClick={load} className="ml-2 underline">Retry</button></div> : payments.length ? <ul className="space-y-1">{payments.map((payment) => <li key={payment.id}><button onClick={() => displayPayment(payment)} className={`w-full rounded-lg border-l-4 p-3 text-left ${selected?.id === payment.id ? "border-indigo-600 bg-indigo-50" : "border-transparent hover:bg-slate-50"}`}><div className="flex justify-between gap-2"><span className="font-medium text-slate-800">{payment.reference_number}</span><span className="text-sm font-semibold">{money(payment.amount)}</span></div><p className="mt-1 text-xs text-slate-500">{payment.supplier_detail?.name} · {payment.payment_date} · {payment.payment_method} · {payment.status}</p><p className="mt-1 text-xs text-slate-500">Unallocated: {money(payment.unallocated_amount)}</p></button></li>)}</ul> : <EmptyState title="No payments yet" description="Create a supplier payment to get started."/>}</aside>
      <section className="p-5">
        {editing ? <form id="payment-form" onSubmit={save} className="space-y-5">
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="text-sm font-medium text-slate-700">Supplier<select required value={form.supplier} onChange={(event) => setForm((previous) => ({ ...previous, supplier: event.target.value, allocations: [] }))} className="mt-1 w-full rounded-lg border p-2.5"><option value="">Select supplier</option>{suppliers.map((supplier) => <option key={supplier.id} value={supplier.id}>{supplier.partner_code} · {supplier.name}</option>)}</select></label>
            <label className="text-sm font-medium text-slate-700">Reference number<input required value={form.reference_number} onChange={(event) => change("reference_number", event.target.value)} className="mt-1 w-full rounded-lg border p-2.5"/></label>
            <label className="text-sm font-medium text-slate-700">Payment date<input required type="date" value={form.payment_date} onChange={(event) => change("payment_date", event.target.value)} className="mt-1 w-full rounded-lg border p-2.5"/></label>
            <label className="text-sm font-medium text-slate-700">Payment amount<input required type="number" min="0.0001" step="0.0001" value={form.amount} onChange={(event) => change("amount", event.target.value)} className="mt-1 w-full rounded-lg border p-2.5"/></label>
            <label className="text-sm font-medium text-slate-700">Payment method<select value={form.payment_method} onChange={(event) => change("payment_method", event.target.value)} className="mt-1 w-full rounded-lg border p-2.5"><option value="BANK">Bank</option><option value="CASH">Cash</option></select></label>
            <label className="text-sm font-medium text-slate-700">{form.payment_method === "CASH" ? "Cash" : "Bank"} ledger<select required value={form.payment_ledger} onChange={(event) => change("payment_ledger", event.target.value)} className="mt-1 w-full rounded-lg border p-2.5"><option value="">Select ledger</option>{ledgers.map((ledger) => <option key={ledger.id} value={ledger.id}>{ledger.ledger_code} · {ledger.ledger_name}</option>)}</select></label>
          </div>
          <div><div className="mb-2 flex items-center justify-between"><h2 className="font-semibold text-slate-800">Purchase invoice allocations</h2><button type="button" disabled={!form.supplier} onClick={() => change("allocations", [...form.allocations, newAllocation()])} className="text-sm font-medium text-indigo-700 disabled:opacity-40"><Plus className="mr-1 inline h-4 w-4"/>Add allocation</button></div>
            <div className="space-y-2">{form.allocations.map((allocation, index) => {
              const selectedIds = new Set(form.allocations.filter((_, i) => i !== index).map((line) => line.purchase));
              const choices = availableInvoices().filter((purchase) => !selectedIds.has(purchase.id) || purchase.id === allocation.purchase);
              return <div key={index} className="grid gap-2 rounded-lg bg-slate-50 p-3 sm:grid-cols-[minmax(180px,2fr)_1fr_auto]">
                <select required value={allocation.purchase} onChange={(event) => changeAllocation(index, "purchase", event.target.value)} className="rounded-md border bg-white p-2 text-sm"><option value="">Select credit invoice</option>{choices.map((purchase) => <option key={purchase.id} value={purchase.id}>{purchase.invoice_number} · {money(purchase.total)}</option>)}</select>
                <input required aria-label="Allocated amount" type="number" min="0.0001" step="0.0001" value={allocation.amount} onChange={(event) => changeAllocation(index, "amount", event.target.value)} className="rounded-md border p-2 text-sm" placeholder="Amount"/>
                <button type="button" aria-label="Remove allocation" onClick={() => change("allocations", form.allocations.filter((_, i) => i !== index))} className="rounded-md p-2 text-rose-600"><X className="h-4 w-4"/></button>
                {allocation.purchase && <p className="sm:col-span-3 text-xs text-slate-500">Remaining before this allocation: {money(remainingForInvoice(allocation.purchase))}</p>}
              </div>;
            })}</div>
          </div>
          <label className="block text-sm font-medium text-slate-700">Notes<textarea rows="2" value={form.notes} onChange={(event) => change("notes", event.target.value)} className="mt-1 w-full rounded-lg border p-2.5"/></label>
          <div className="flex justify-end border-t pt-4"><div className="text-right"><p className="text-sm text-slate-500">Allocated / unallocated</p><p className="font-semibold">{activeCompany?.currency_code || ""} {money(allocationTotal)} / {money(Math.max(0, Number(form.amount || 0) - allocationTotal))}</p></div></div>
        </form> : selected ? <><div className="flex flex-wrap justify-between gap-3 border-b pb-4"><div><h2 className="text-xl font-semibold">{selected.reference_number}</h2><p className="mt-1 text-sm text-slate-500">{selected.supplier_detail?.name} · {selected.payment_date}</p></div><span className="h-fit rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-700">{selected.status} · {selected.payment_method}</span></div>
          <div className="mt-5 grid gap-4 sm:grid-cols-3"><div><p className="text-xs text-slate-500">Payment amount</p><p className="text-lg font-semibold">{money(selected.amount)}</p></div><div><p className="text-xs text-slate-500">Allocated</p><p className="text-lg font-semibold">{money(selected.allocated_amount)}</p></div><div><p className="text-xs text-slate-500">Unallocated</p><p className="text-lg font-semibold">{money(selected.unallocated_amount)}</p></div></div>
          <div className="mt-6"><h3 className="mb-2 font-semibold">Invoice allocations</h3>{selected.allocations.length ? <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="border-b text-xs uppercase text-slate-500"><tr><th className="py-2">Purchase invoice</th><th className="py-2">Date</th><th className="py-2 text-right">Allocated</th></tr></thead><tbody>{selected.allocations.map((line) => <tr key={line.id} className="border-b"><td className="py-3">{line.purchase_detail?.invoice_number}</td><td className="py-3">{line.purchase_detail?.purchase_date}</td><td className="py-3 text-right">{money(line.amount)}</td></tr>)}</tbody></table></div> : <p className="text-sm text-slate-500">No purchase invoices allocated.</p>}</div>{selected.journal_entry_detail && <p className="mt-4 text-right text-xs text-slate-500">Journal: {selected.journal_entry_detail.entry_number}{selected.journal_entry_detail.reversal_entry_number ? ` · Reversal: ${selected.journal_entry_detail.reversal_entry_number}` : ""}</p>}{selected.notes && <p className="mt-5 text-sm text-slate-600">{selected.notes}</p>}</> : <EmptyState title="Select a payment" description="Choose a supplier payment to see its details or create a new payment." action={canManage ? <button onClick={startNew} className="rounded-lg bg-indigo-600 px-4 py-2 text-sm text-white"><Plus className="mr-1 inline h-4 w-4"/>New Payment</button> : null}/>}
      </section>
    </div>
  </div>;
}
