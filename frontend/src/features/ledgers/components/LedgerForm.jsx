import StatusBadge from "../../../components/common/StatusBadge.jsx";
import FormField from "../../../components/forms/FormField.jsx";
import { BALANCE_TYPES } from "./LedgerList.jsx";

export default function LedgerForm({
  formData,
  errors,
  onChange,
  accountGroups,
  isEditing,
  mode,
}) {
  const inputBaseClass = (hasError) =>
    `w-full rounded-lg border px-3.5 py-2 text-sm transition-colors focus:outline-none focus:ring-2 ${
      hasError
        ? "border-rose-400 focus:border-rose-500 focus:ring-rose-500/20"
        : "border-slate-300 focus:border-indigo-500 focus:ring-indigo-500/20"
    } ${
      isEditing
        ? "bg-white text-slate-900"
        : "bg-slate-50 text-slate-700 cursor-default"
    }`;

  return (
    <div className="mx-auto w-full max-w-2xl">
      <div className="space-y-5 rounded-xl border border-dashed border-slate-300 bg-white p-6 shadow-sm">
        <div className="flex items-center justify-between border-b border-slate-100 pb-4">
          <div>
            <h2 className="text-base font-semibold text-slate-900">
              {mode === "add"
                ? "Create Ledger"
                : mode === "edit"
                  ? "Edit Ledger"
                  : "Ledger Details"}
            </h2>
            <p className="text-xs text-slate-500">
              {isEditing
                ? "Configure the ledger code, account group, and opening balance."
                : "Select Edit to update this ledger."}
            </p>
          </div>
          {mode !== "add" ? <StatusBadge active={formData.is_active} /> : null}
        </div>

        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
          <FormField
            label="Ledger Code"
            name="ledger_code"
            required
            error={errors.ledger_code}
            helpText="Unique code within the company (e.g. LDG-001)"
          >
            <input
              id="ledger_code"
              name="ledger_code"
              type="text"
              placeholder="Enter ledger code"
              value={formData.ledger_code}
              onChange={(e) => onChange("ledger_code", e.target.value)}
              disabled={!isEditing}
              className={inputBaseClass(errors.ledger_code)}
            />
          </FormField>

          <FormField
            label="Account Group"
            name="account_group"
            required
            error={errors.account_group}
          >
            <select
              id="account_group"
              name="account_group"
              value={formData.account_group}
              onChange={(e) => onChange("account_group", e.target.value)}
              disabled={!isEditing}
              className={inputBaseClass(errors.account_group)}
            >
              <option value="">Select Group</option>
              {accountGroups.map((group) => {
                const isInactiveCurrent =
                  !group.is_active && group.id === formData.account_group;
                if (!group.is_active && !isInactiveCurrent) return null;
                return (
                  <option key={group.id} value={group.id}>
                    {group.group_name} ({group.group_type})
                    {!group.is_active ? " [Inactive]" : ""}
                  </option>
                );
              })}
            </select>
          </FormField>
        </div>

        <FormField
          label="Ledger Name"
          name="ledger_name"
          required
          error={errors.ledger_name}
        >
          <input
            id="ledger_name"
            name="ledger_name"
            type="text"
            placeholder="Enter ledger name"
            value={formData.ledger_name}
            onChange={(e) => onChange("ledger_name", e.target.value)}
            disabled={!isEditing}
            className={inputBaseClass(errors.ledger_name)}
          />
        </FormField>

        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
          <FormField
            label="Opening Balance"
            name="opening_balance"
            error={errors.opening_balance}
            helpText="Stored opening balance amount (non-negative)"
          >
            <input
              id="opening_balance"
              name="opening_balance"
              type="number"
              step="0.01"
              min="0"
              placeholder="0.00"
              value={formData.opening_balance}
              onChange={(e) => onChange("opening_balance", e.target.value)}
              disabled={!isEditing}
              className={inputBaseClass(errors.opening_balance)}
            />
          </FormField>

          <FormField
            label="Balance Type"
            name="balance_type"
            required
            error={errors.balance_type}
          >
            <select
              id="balance_type"
              name="balance_type"
              value={formData.balance_type}
              onChange={(e) => onChange("balance_type", e.target.value)}
              disabled={!isEditing}
              className={inputBaseClass(errors.balance_type)}
            >
              {BALANCE_TYPES.map((type) => (
                <option key={type} value={type}>
                  {type}
                </option>
              ))}
            </select>
          </FormField>
        </div>

        <FormField label="Notes" name="notes" error={errors.notes}>
          <textarea
            id="notes"
            name="notes"
            rows={3}
            placeholder="Enter optional notes or description..."
            value={formData.notes}
            onChange={(e) => onChange("notes", e.target.value)}
            disabled={!isEditing}
            className={inputBaseClass(errors.notes)}
          />
        </FormField>

        <div className="flex items-center gap-2.5 pt-1">
          <input
            id="ledger_is_active"
            name="is_active"
            type="checkbox"
            checked={formData.is_active}
            onChange={(e) => onChange("is_active", e.target.checked)}
            disabled={!isEditing}
            className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500 disabled:opacity-60"
          />
          <label
            htmlFor="ledger_is_active"
            className="text-sm font-medium text-slate-700"
          >
            Active Ledger
          </label>
        </div>
      </div>
    </div>
  );
}
