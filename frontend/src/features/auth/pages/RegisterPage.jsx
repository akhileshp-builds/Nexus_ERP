import { Eye, EyeOff } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import FormField from "../../../components/forms/FormField.jsx";
import useAuth from "../../../hooks/useAuth.js";
import useNotification from "../../../hooks/useNotification.js";
import { extractApiError } from "../../../services/api.js";
import authService from "../services/authService.js";

const INITIAL_FORM = {
  company_name: "",
  legal_name: "",
  company_email: "",
  phone: "",
  address: "",
  currency_code: "USD",
  fiscal_year_start_month: "1",
  full_name: "",
  username: "",
  email: "",
  password: "",
  password_confirm: "",
};

const MONTHS = [
  { value: "1", label: "January" },
  { value: "2", label: "February" },
  { value: "3", label: "March" },
  { value: "4", label: "April" },
  { value: "5", label: "May" },
  { value: "6", label: "June" },
  { value: "7", label: "July" },
  { value: "8", label: "August" },
  { value: "9", label: "September" },
  { value: "10", label: "October" },
  { value: "11", label: "November" },
  { value: "12", label: "December" },
];

export default function RegisterPage() {
  const navigate = useNavigate();
  const { applyAuthPayload } = useAuth();
  const { notifySuccess, notifyError } = useNotification();

  const [form, setForm] = useState(INITIAL_FORM);
  const [showPassword, setShowPassword] = useState(false);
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
    if (!form.company_name.trim()) next.company_name = "Company name is required.";
    if (form.currency_code.trim().length !== 3) {
      next.currency_code = "Currency code must be 3 letters (e.g. USD, INR).";
    }
    if (!form.username.trim()) next.username = "Username is required.";
    if (!form.email.trim() || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) {
      next.email = "A valid email address is required.";
    }
    if (form.company_email.trim() && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.company_email.trim())) {
      next.company_email = "Enter a valid company email address.";
    }
    if (!form.password || form.password.length < 8) {
      next.password = "Password must be at least 8 characters.";
    }
    if (form.password !== form.password_confirm) {
      next.password_confirm = "Passwords do not match.";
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
      const payload = {
        ...form,
        company_name: form.company_name.trim(),
        legal_name: form.legal_name.trim(),
        company_email: form.company_email.trim(),
        phone: form.phone.trim(),
        address: form.address.trim(),
        currency_code: form.currency_code.trim().toUpperCase(),
        fiscal_year_start_month: Number(form.fiscal_year_start_month),
        full_name: form.full_name.trim(),
        username: form.username.trim(),
        email: form.email.trim(),
      };
      const data = await authService.register(payload);
      applyAuthPayload(data);
      notifySuccess("Company registered successfully.");
      navigate("/", { replace: true });
    } catch (err) {
      const apiErrors = err?.response?.data?.errors;
      if (apiErrors && typeof apiErrors === "object") {
        const mapped = {};
        Object.entries(apiErrors).forEach(([key, val]) => {
          mapped[key] = Array.isArray(val) ? val[0] : String(val);
        });
        setErrors(mapped);
      }
      const msg = extractApiError(err, "Registration failed.");
      setServerError(msg);
      notifyError(msg);
    } finally {
      setSubmitting(false);
    }
  }

  const inputClass =
    "w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none";

  return (
    <div className="min-h-screen bg-slate-50 px-4 py-10">
      <div className="mx-auto max-w-3xl rounded-xl border border-slate-200 bg-white p-6 sm:p-8 shadow-sm">
        <div className="mb-6">
          <h1 className="text-xl font-semibold text-slate-900">Register Company</h1>
          <p className="mt-1 text-sm text-slate-600">
            Create your company workspace and primary Administrator account.
          </p>
        </div>

        {serverError ? (
          <div
            role="alert"
            className="mb-5 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700"
          >
            {serverError}
          </div>
        ) : null}

        <form onSubmit={handleSubmit} className="space-y-8" noValidate>
          <section className="space-y-4">
            <h2 className="border-b border-slate-200 pb-2 text-sm font-semibold uppercase tracking-wider text-slate-700">
              Company Information
            </h2>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <FormField label="Company Name" name="company_name" error={errors.company_name} required>
                <input
                  id="company_name"
                  name="company_name"
                  value={form.company_name}
                  onChange={handleChange}
                  className={inputClass}
                />
              </FormField>

              <FormField label="Legal Name" name="legal_name" error={errors.legal_name}>
                <input
                  id="legal_name"
                  name="legal_name"
                  value={form.legal_name}
                  onChange={handleChange}
                  className={inputClass}
                />
              </FormField>

              <FormField label="Company Email" name="company_email" error={errors.company_email}>
                <input
                  id="company_email"
                  name="company_email"
                  type="email"
                  value={form.company_email}
                  onChange={handleChange}
                  className={inputClass}
                />
              </FormField>

              <FormField label="Phone" name="phone" error={errors.phone}>
                <input
                  id="phone"
                  name="phone"
                  value={form.phone}
                  onChange={handleChange}
                  className={inputClass}
                />
              </FormField>

              <FormField label="Currency Code" name="currency_code" error={errors.currency_code} required>
                <input
                  id="currency_code"
                  name="currency_code"
                  maxLength={3}
                  value={form.currency_code}
                  onChange={handleChange}
                  className={inputClass}
                />
              </FormField>

              <FormField
                label="Fiscal Year Start Month"
                name="fiscal_year_start_month"
                error={errors.fiscal_year_start_month}
              >
                <select
                  id="fiscal_year_start_month"
                  name="fiscal_year_start_month"
                  value={form.fiscal_year_start_month}
                  onChange={handleChange}
                  className={inputClass}
                >
                  {MONTHS.map((m) => (
                    <option key={m.value} value={m.value}>
                      {m.label}
                    </option>
                  ))}
                </select>
              </FormField>

              <div className="sm:col-span-2">
                <FormField label="Address" name="address" error={errors.address}>
                  <textarea
                    id="address"
                    name="address"
                    rows={2}
                    value={form.address}
                    onChange={handleChange}
                    className={inputClass}
                  />
                </FormField>
              </div>
            </div>
          </section>

          <section className="space-y-4">
            <h2 className="border-b border-slate-200 pb-2 text-sm font-semibold uppercase tracking-wider text-slate-700">
              Administrator Information
            </h2>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <FormField label="Full Name" name="full_name" error={errors.full_name}>
                <input
                  id="full_name"
                  name="full_name"
                  value={form.full_name}
                  onChange={handleChange}
                  className={inputClass}
                />
              </FormField>

              <FormField label="Username" name="username" error={errors.username} required>
                <input
                  id="username"
                  name="username"
                  value={form.username}
                  onChange={handleChange}
                  className={inputClass}
                />
              </FormField>

              <div className="sm:col-span-2">
                <FormField label="Administrator Email" name="email" error={errors.email} required>
                  <input
                    id="email"
                    name="email"
                    type="email"
                    value={form.email}
                    onChange={handleChange}
                    className={inputClass}
                  />
                </FormField>
              </div>

              <FormField label="Password" name="password" error={errors.password} required>
                <div className="relative">
                  <input
                    id="password"
                    name="password"
                    type={showPassword ? "text" : "password"}
                    value={form.password}
                    onChange={handleChange}
                    className={`${inputClass} pr-10`}
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((prev) => !prev)}
                    className="absolute right-2.5 top-2 text-slate-400 hover:text-slate-600"
                    aria-label={showPassword ? "Hide password" : "Show password"}
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </FormField>

              <FormField
                label="Confirm Password"
                name="password_confirm"
                error={errors.password_confirm}
                required
              >
                <input
                  id="password_confirm"
                  name="password_confirm"
                  type={showPassword ? "text" : "password"}
                  value={form.password_confirm}
                  onChange={handleChange}
                  className={inputClass}
                />
              </FormField>
            </div>
          </section>

          <div className="flex flex-col-reverse gap-3 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-sm text-slate-600">
              Already have an account?{" "}
              <Link to="/login" className="font-medium text-indigo-600 hover:text-indigo-700">
                Sign in
              </Link>
            </p>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-lg bg-indigo-600 px-6 py-2.5 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              {submitting ? "Creating Workspace..." : "Create Company & Account"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
