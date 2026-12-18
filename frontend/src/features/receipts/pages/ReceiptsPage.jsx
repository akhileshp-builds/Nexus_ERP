import { useCallback, useEffect, useState } from "react";
import useCompany from "../../../hooks/useCompany.js";
import useNotification from "../../../hooks/useNotification.js";
import api, { extractApiError } from "../../../services/api.js";

const empty = () => ({ reference_number: "", receipt_date: new Date().toISOString().slice(0, 10), customer: "", ledger: "", method: "CASH", amount: "", notes: "", allocations: [] });
const field = "w-full rounded border border-slate-300 px-3 py-2 text-sm";
const money = (v) => Number(v || 0).toFixed(2);

export default function ReceiptsPage() {
  const { activeCompany, hasPermission } = useCompany();
  const { notifyError, notifySuccess } = useNotification();
  const [rows, setRows] = useState([]), [partners, setPartners] = useState([]), [ledgers, setLedgers] = useState([]), [sales, setSales] = useState([]);
  const [form, setForm] = useState(null), [editing, setEditing] = useState(null), [busy, setBusy] = useState(false);
  const load = useCallback(async () => {
    try {
      const results = await Promise.all(["/receipts/", "/partners/", "/ledgers/", "/sales/"].map((url) => api.get(url, { params: { page_size: 100 } })));
      const [r, p, l, s] = results.map((res) => res.data?.data?.results || []);
      setRows(r); setPartners(p.filter((x) => x.is_active && ["CUSTOMER", "BOTH"].includes(x.partner_type)));
      setLedgers(l.filter((x) => x.is_active && x.account_group_detail?.group_type === "Asset"));
      setSales(s.filter((x) => x.payment_method === "CREDIT"));
    } catch (err) { notifyError(extractApiError(err)); }
  }, [activeCompany?.id, notifyError]);
  useEffect(() => { if (hasPermission("sales:view")) load(); }, [load, hasPermission]);
  const set = (key, value) => setForm((f) => ({ ...f, [key]: value }));
  const save = async (e) => {
    e.preventDefault(); setBusy(true);
    try {
      const payload = { ...form, allocations: form.allocations.filter((a) => a.sale && Number(a.amount) > 0).map(({ sale, amount }) => ({ sale, amount })) };
      if (editing) await api.patch(`/receipts/${editing}/`, payload); else await api.post("/receipts/", payload);
      setForm(null); notifySuccess("Receipt saved."); await load();
    } catch (err) { notifyError(extractApiError(err)); } finally { setBusy(false); }
  };
  const remove = async (id) => {
    if (!window.confirm("Delete this draft receipt?")) return;
    try { await api.delete(`/receipts/${id}/`); await load(); } catch (err) { notifyError(extractApiError(err)); }
  };
  const action = async (id, name) => {
    try { await api.post(`/receipts/${id}/${name}/`); await load(); notifySuccess("Receipt updated."); } catch (err) { notifyError(extractApiError(err)); }
  };
  if (!hasPermission("sales:view")) return <p>Access restricted.</p>;
  return <section className="space-y-4 p-6"><header className="flex justify-between"><h1 className="text-2xl font-semibold">Customer Receipts</h1>{hasPermission("sales:create") && <button className="rounded bg-indigo-600 px-4 py-2 text-white" onClick={() => { setEditing(null); setForm(empty()); }}>New receipt</button>}</header>
    <div className="overflow-x-auto rounded border bg-white"><table className="w-full text-left text-sm"><thead><tr>{["Reference", "Date", "Customer", "Method", "Amount", "Status", "Actions"].map((x) => <th key={x} className="p-3">{x}</th>)}</tr></thead><tbody>{rows.map((r) => <tr key={r.id} className="border-t"><td className="p-3">{r.reference_number}</td><td>{r.receipt_date}</td><td>{r.customer_name}</td><td>{r.method}</td><td>{money(r.amount)}</td><td>{r.status}</td><td className="space-x-2">{r.status === "DRAFT" && hasPermission("sales:create") && <><button onClick={() => { setEditing(r.id); setForm({ reference_number: r.reference_number, receipt_date: r.receipt_date, customer: r.customer, ledger: r.ledger, method: r.method, amount: r.amount, notes: r.notes, allocations: r.allocations }); }}>Edit</button><button onClick={() => remove(r.id)}>Delete</button></>}{r.status === "DRAFT" && hasPermission("accounting:post") && <button onClick={() => action(r.id, "post")}>Post</button>}{r.status === "POSTED" && hasPermission("accounting:post") && <button onClick={() => action(r.id, "reverse")}>Reverse</button>}</td></tr>)}</tbody></table></div>
    {form && <div className="fixed inset-0 z-50 overflow-y-auto bg-black/40 p-4"><form onSubmit={save} className="mx-auto my-8 max-w-2xl space-y-4 rounded-xl bg-white p-6"><h2 className="text-lg font-semibold">{editing ? "Edit" : "Create"} receipt</h2><div className="grid gap-3 sm:grid-cols-2">
      {[["reference_number", "Reference number", "text"], ["receipt_date", "Date", "date"], ["amount", "Amount", "number"]].map(([key, label, type]) => <label key={key}>{label}<input required type={type} min={type === "number" ? "0.0001" : undefined} step={type === "number" ? "0.0001" : undefined} className={field} value={form[key]} onChange={(e) => set(key, e.target.value)}/></label>)}
      <label>Customer<select required className={field} value={form.customer} onChange={(e) => setForm((f) => ({ ...f, customer: e.target.value, allocations: [] }))}><option value="">Select</option>{partners.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select></label>
      <label>Method<select className={field} value={form.method} onChange={(e) => set("method", e.target.value)}><option>CASH</option><option>BANK</option></select></label>
      <label>Ledger<select required className={field} value={form.ledger} onChange={(e) => set("ledger", e.target.value)}><option value="">Select</option>{ledgers.map((l) => <option key={l.id} value={l.id}>{l.ledger_name}</option>)}</select></label></div>
      <h3 className="font-medium">Invoice allocations</h3>{form.allocations.map((a, i) => <div key={i} className="flex gap-2"><select required className={field} value={a.sale} onChange={(e) => set("allocations", form.allocations.map((v, j) => j === i ? { ...v, sale: e.target.value } : v))}><option value="">Select invoice</option>{sales.filter((s) => s.customer === form.customer).map((s) => <option key={s.id} value={s.id}>{s.invoice_number} · {money(s.total)}</option>)}</select><input required type="number" min="0.0001" step="0.0001" className={field} value={a.amount} onChange={(e) => set("allocations", form.allocations.map((v, j) => j === i ? { ...v, amount: e.target.value } : v))}/><button type="button" onClick={() => set("allocations", form.allocations.filter((_, j) => j !== i))}>Remove</button></div>)}
      <button type="button" className="text-indigo-700" onClick={() => set("allocations", [...form.allocations, { sale: "", amount: "" }])}>+ Allocate invoice</button><label className="block">Notes<textarea className={field} value={form.notes} onChange={(e) => set("notes", e.target.value)}/></label><div className="flex justify-end gap-3"><button type="button" onClick={() => setForm(null)}>Cancel</button><button disabled={busy} className="rounded bg-indigo-600 px-4 py-2 text-white">Save</button></div></form></div>}
  </section>;
}
