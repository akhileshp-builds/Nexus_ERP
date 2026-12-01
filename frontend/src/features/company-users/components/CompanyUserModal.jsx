import { X } from "lucide-react";
import { useEffect, useState } from "react";
import FormField from "../../../components/forms/FormField.jsx";
import useNotification from "../../../hooks/useNotification.js";
import { extractApiError } from "../../../services/api.js";
import companyUserService from "../services/companyUserService.js";

export const ROLE_OPTIONS = [
  {
    value: "Admin",
    label: "Admin",
    description: "Full access: manage company setup, users, master data, transactions, and logs.",
  },
  {
    value: "Accountant",
    label: "Accountant",
    description: "Manage partners/masters, post/cancel entries, view reports and activity logs.",
  },
  {
    value: "Sales",
    label: "Sales",
    description: "View master data and create sales invoices.",
  },
  {
    value: "Purchase",
    label: "Purchase",
    description: "View master data and create purchase bills.",
  },
  {
    value: "Viewer",
    label: "Viewer",
    description: "Read-only access to company profile and master data.",
  },
];

export default function CompanyUserModal({ open, member, onClose, onSaved }) {
  const isEdit = Boolean(member);
  const { notifySuccess, notifyError } = useNotification();

  const [email, setEmail] = useState("");
  const [role, setRole] = useState("Viewer");
  const [isActive, setIsActive] = useState(true);
  const [createNewUser, setCreateNewUser] = useState(false);
  const [username, setUsername] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");

  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!open) return;
    setErrors({});
    setServerError("");
    if (member) {
      setEmail(member.user?.email || "");
      setRole(member.role || "Viewer");
      setIsActive(Boolean(member.is_active));
      setCreateNewUser(false);
    } else {
      setEmail("");
      setRole("Viewer");
      setIsActive(true);
      setCreateNewUser(false);
      setUsername("");
      setFullName("");
      setPassword("");
    }
  }, [open, member]);

  if (!open) return null;

  function validate() {
    const next = {};
    if (!isEdit) {
      if (!email.trim() || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
        next.email = "A valid user email is required.";
      }
      if (createNewUser && (!password || password.length < 8)) {
        next.password = "Password must be at least 8 characters for a new user.";
      }
    }
    setErrors(next);
    return Object.keys(next).length === 0;
  }

  async function handleSubmit(e) {
    e.preventDefault();
    if (submitting) return;
    setServerError("");
    if (!validate()) return;

    setSubmitting(true);
    try {
      if (isEdit) {
        await companyUserService.updateMember(member.id, {
          role,
          is_active: isActive,
        });
        notifySuccess("Company membership updated.");
      } else {
        const payload = {
          email: email.trim(),
          role,
        };
        if (createNewUser) {
          payload.username = username.trim();
          payload.full_name = fullName.trim();
          payload.password = password;
        }
        await companyUserService.addMember(payload);
        notifySuccess("User added to company.");
      }
      onSaved();
      onClose();
    } catch (err) {
      const apiErrors = err?.response?.data?.errors;
      if (apiErrors && typeof apiErrors === "object") {
        const mapped = {};
        Object.entries(apiErrors).forEach(([key, val]) => {
          mapped[key] = Array.isArray(val) ? val[0] : String(val);
        });
        setErrors(mapped);
      }
      const msg = extractApiError(err, "Failed to save membership.");
      setServerError(msg);
      notifyError(msg);
    } finally {
      setSubmitting(false);
    }
  }

  const selectedRoleInfo = ROLE_OPTIONS.find((r) => r.value === role);
  const inputClass =
    "w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none";

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4"
      role="dialog"
      aria-modal="true"
    >
      <div className="w-full max-w-lg rounded-xl border border-slate-200 bg-white p-6 shadow-lg">
        <div className="flex items-center justify-between border-b border-slate-200 pb-3">
          <h2 className="text-base font-semibold text-slate-900">
            {isEdit ? "Edit Company Membership" : "Add Company User"}
          </h2>
          <button
            type="button"
            onClick={onClose}
            className="rounded p-1 text-slate-400 hover:text-slate-600"
            aria-label="Close modal"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {serverError ? (
          <div
            role="alert"
            className="mt-4 rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700"
          >
            {serverError}
          </div>
        ) : null}

        <form onSubmit={handleSubmit} className="mt-4 space-y-4" noValidate>
          {isEdit ? (
            <div className="rounded-lg bg-slate-50 px-3.5 py-2.5 text-sm">
              <p className="font-medium text-slate-900">
                {member.user?.full_name || member.user?.username}
              </p>
              <p className="text-xs text-slate-500">{member.user?.email}</p>
            </div>
          ) : (
            <>
              <FormField label="User Email" name="email" error={errors.email} required>
                <input
                  id="email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="user@company.com"
                  className={inputClass}
                />
              </FormField>

              <label className="flex items-center gap-2 text-xs text-slate-600">
                <input
                  type="checkbox"
                  checked={createNewUser}
                  onChange={(e) => setCreateNewUser(e.target.checked)}
                  className="rounded border-slate-300 text-indigo-600"
                />
                <span>Create a new user account if this email is not registered yet</span>
              </label>

              {createNewUser ? (
                <div className="grid grid-cols-1 gap-3 rounded-lg border border-slate-200 bg-slate-50 p-3 sm:grid-cols-2">
                  <FormField label="Full Name" name="full_name" error={errors.full_name}>
                    <input
                      id="full_name"
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      className={inputClass}
                    />
                  </FormField>
                  <FormField label="Username" name="username" error={errors.username}>
                    <input
                      id="username"
                      value={username}
                      onChange={(e) => setUsername(e.target.value)}
                      placeholder="Defaults to email"
                      className={inputClass}
                    />
                  </FormField>
                  <div className="sm:col-span-2">
                    <FormField label="Initial Password" name="password" error={errors.password} required>
                      <input
                        id="password"
                        type="password"
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        className={inputClass}
                      />
                    </FormField>
                  </div>
                </div>
              ) : null}
            </>
          )}

          <FormField
            label="Company Role"
            name="role"
            error={errors.role}
            helpText={selectedRoleInfo?.description}
            required
          >
            <select
              id="role"
              value={role}
              onChange={(e) => setRole(e.target.value)}
              className={inputClass}
            >
              {ROLE_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </FormField>

          {isEdit ? (
            <label className="flex items-center gap-2 text-sm text-slate-700">
              <input
                type="checkbox"
                checked={isActive}
                onChange={(e) => setIsActive(e.target.checked)}
                className="rounded border-slate-300 text-indigo-600"
              />
              <span>Active membership</span>
            </label>
          ) : null}

          <div className="flex justify-end gap-3 pt-2">
            <button
              type="button"
              disabled={submitting}
              onClick={onClose}
              className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              {submitting ? "Saving..." : isEdit ? "Save Changes" : "Add User"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
