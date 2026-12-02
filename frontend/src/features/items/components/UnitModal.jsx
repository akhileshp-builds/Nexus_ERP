import { Plus, X } from "lucide-react";
import { useState } from "react";
import FormField from "../../../components/forms/FormField.jsx";
import useNotification from "../../../hooks/useNotification.js";
import { extractApiError } from "../../../services/api.js";
import unitService from "../../../services/unitService.js";

export default function UnitModal({ open, onClose, onUnitCreated }) {
  const { notifySuccess, notifyError } = useNotification();
  const [unitName, setUnitName] = useState("");
  const [symbol, setSymbol] = useState("");
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);

  if (!open) return null;

  async function handleSubmit(e) {
    e.preventDefault();
    const nextErrors = {};
    if (!unitName.trim()) nextErrors.unit_name = "Unit name is required.";
    if (!symbol.trim()) nextErrors.symbol = "Unit symbol is required.";
    if (Object.keys(nextErrors).length > 0) {
      setErrors(nextErrors);
      return;
    }

    setSaving(true);
    setErrors({});
    try {
      const created = await unitService.create({
        unit_name: unitName.trim(),
        symbol: symbol.trim(),
      });
      setUnitName("");
      setSymbol("");
      notifySuccess(`Unit "${created.unit_name}" created.`);
      onUnitCreated(created);
      onClose();
    } catch (err) {
      const serverErrors = err?.response?.data?.errors;
      if (serverErrors && typeof serverErrors === "object") {
        const mapped = {};
        for (const [k, v] of Object.entries(serverErrors)) {
          mapped[k] = Array.isArray(v) ? v.join(" ") : String(v);
        }
        setErrors(mapped);
      }
      notifyError(extractApiError(err, "Failed to create unit."));
    } finally {
      setSaving(false);
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4"
      role="dialog"
      aria-modal="true"
    >
      <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-6 shadow-lg">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <h3 className="text-base font-semibold text-slate-900">Add New Unit</h3>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close modal"
            className="rounded-md p-1 text-slate-500 hover:bg-slate-100 hover:text-slate-700"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <FormField
            label="Unit Name"
            name="unit_name"
            required
            error={errors.unit_name}
          >
            <input
              id="unit_name"
              type="text"
              placeholder="e.g. Pieces, Kilogram, Box"
              value={unitName}
              onChange={(e) => {
                setUnitName(e.target.value);
                if (errors.unit_name) setErrors((p) => ({ ...p, unit_name: undefined }));
              }}
              className="w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            />
          </FormField>

          <FormField
            label="Symbol"
            name="symbol"
            required
            error={errors.symbol}
          >
            <input
              id="symbol"
              type="text"
              placeholder="e.g. pcs, kg, box"
              value={symbol}
              onChange={(e) => {
                setSymbol(e.target.value);
                if (errors.symbol) setErrors((p) => ({ ...p, symbol: undefined }));
              }}
              className="w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            />
          </FormField>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              disabled={saving}
              onClick={onClose}
              className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              <Plus className="h-4 w-4" />
              {saving ? "Creating..." : "Create Unit"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
