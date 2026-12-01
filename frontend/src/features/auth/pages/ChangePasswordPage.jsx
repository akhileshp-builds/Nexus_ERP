import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import FormField from "../../../components/forms/FormField.jsx";
import useNotification from "../../../hooks/useNotification.js";
import { extractApiError } from "../../../services/api.js";
import authService from "../services/authService.js";

export default function ChangePasswordPage() {
  const navigate = useNavigate();
  const { notifySuccess, notifyError } = useNotification();

  const [form, setForm] = useState({
    old_password: "",
    new_password: "",
    new_password_confirm: "",
  });
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  function handleChange(e) {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
    if (errors[name]) {
      setErrors((prev) => ({ ...prev, [name]: "" }));
    }
  }

  function validate() {
    const next = {};
    if (!form.old_password) next.old_password = "Current password is required.";
    if (!form.new_password || form.new_password.length < 8) {
      next.new_password = "New password must be at least 8 characters.";
    }
    if (form.new_password !== form.new_password_confirm) {
      next.new_password_confirm = "New passwords do not match.";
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
      await authService.changePassword(form);
      notifySuccess("Password updated successfully.");
      navigate("/profile", { replace: true });
    } catch (err) {
      const apiErrors = err?.response?.data?.errors;
      if (apiErrors && typeof apiErrors === "object") {
        const mapped = {};
        Object.entries(apiErrors).forEach(([key, val]) => {
          mapped[key] = Array.isArray(val) ? val[0] : String(val);
        });
        setErrors(mapped);
      }
      const msg = extractApiError(err, "Failed to update password.");
      setServerError(msg);
      notifyError(msg);
    } finally {
      setSubmitting(false);
    }
  }

  const inputClass =
    "w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none";

  return (
    <div className="max-w-lg rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h1 className="text-xl font-semibold text-slate-900">Change Password</h1>
      <p className="mt-1 text-sm text-slate-600">
        Update your account password. Use at least 8 characters.
      </p>

      {serverError ? (
        <div
          role="alert"
          className="mt-4 rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700"
        >
          {serverError}
        </div>
      ) : null}

      <form onSubmit={handleSubmit} className="mt-5 space-y-4" noValidate>
        <FormField label="Current Password" name="old_password" error={errors.old_password} required>
          <input
            id="old_password"
            name="old_password"
            type="password"
            value={form.old_password}
            onChange={handleChange}
            className={inputClass}
          />
        </FormField>

        <FormField label="New Password" name="new_password" error={errors.new_password} required>
          <input
            id="new_password"
            name="new_password"
            type="password"
            value={form.new_password}
            onChange={handleChange}
            className={inputClass}
          />
        </FormField>

        <FormField
          label="Confirm New Password"
          name="new_password_confirm"
          error={errors.new_password_confirm}
          required
        >
          <input
            id="new_password_confirm"
            name="new_password_confirm"
            type="password"
            value={form.new_password_confirm}
            onChange={handleChange}
            className={inputClass}
          />
        </FormField>

        <div className="flex items-center justify-end gap-3 pt-2">
          <Link
            to="/profile"
            className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Cancel
          </Link>
          <button
            type="submit"
            disabled={submitting}
            className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {submitting ? "Updating..." : "Update Password"}
          </button>
        </div>
      </form>
    </div>
  );
}
