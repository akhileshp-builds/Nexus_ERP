import FormField from "../../../components/forms/FormField.jsx";
import StatusBadge from "../../../components/common/StatusBadge.jsx";
import { GROUP_TYPES } from "./AccountGroupList.jsx";

export default function AccountGroupForm({
  formData,
  errors,
  onChange,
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
      <div className="rounded-xl border border-dashed border-slate-300 bg-white p-6 shadow-sm space-y-5">
        <div className="flex items-center justify-between border-b border-slate-100 pb-4">
          <div>
            <h2 className="text-base font-semibold text-slate-900">
              {mode === "add"
                ? "Create Account Group"
                : mode === "edit"
                  ? "Edit Account Group"
                  : "Account Group Details"}
            </h2>
            <p className="text-xs text-slate-500">
              {isEditing
                ? "Fill in the required fields below and click Save."
                : "Select Edit to update this account group."}
            </p>
          </div>
          {mode !== "add" ? <StatusBadge active={formData.is_active} /> : null}
        </div>

        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
          <FormField
            label="Group Code"
            name="group_code"
            required
            error={errors.group_code}
            helpText="Unique code within the company (e.g. AST-01)"
          >
            <input
              id="group_code"
              name="group_code"
              type="text"
              placeholder="Enter group code"
              value={formData.group_code}
              onChange={(e) => onChange("group_code", e.target.value)}
              disabled={!isEditing}
              className={inputBaseClass(errors.group_code)}
            />
          </FormField>

          <FormField
            label="Group Type"
            name="group_type"
            required
            error={errors.group_type}
          >
            <select
              id="group_type"
              name="group_type"
              value={formData.group_type}
              onChange={(e) => onChange("group_type", e.target.value)}
              disabled={!isEditing}
              className={inputBaseClass(errors.group_type)}
            >
              <option value="">Select group type</option>
              {GROUP_TYPES.map((type) => (
                <option key={type} value={type}>
                  {type}
                </option>
              ))}
            </select>
          </FormField>
        </div>

        <FormField
          label="Group Name"
          name="group_name"
          required
          error={errors.group_name}
        >
          <input
            id="group_name"
            name="group_name"
            type="text"
            placeholder="Enter account group name"
            value={formData.group_name}
            onChange={(e) => onChange("group_name", e.target.value)}
            disabled={!isEditing}
            className={inputBaseClass(errors.group_name)}
          />
        </FormField>

        <FormField
          label="Description"
          name="description"
          error={errors.description}
        >
          <textarea
            id="description"
            name="description"
            rows={3}
            placeholder="Optional description or accounting notes..."
            value={formData.description}
            onChange={(e) => onChange("description", e.target.value)}
            disabled={!isEditing}
            className={inputBaseClass(errors.description)}
          />
        </FormField>

        <div className="flex items-center gap-2.5 pt-1">
          <input
            id="group_is_active"
            name="is_active"
            type="checkbox"
            checked={formData.is_active}
            onChange={(e) => onChange("is_active", e.target.checked)}
            disabled={!isEditing}
            className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500 disabled:opacity-60"
          />
          <label
            htmlFor="group_is_active"
            className="text-sm font-medium text-slate-700"
          >
            Active Account Group
          </label>
        </div>
      </div>
    </div>
  );
}
