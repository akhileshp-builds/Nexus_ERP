import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import EmptyState from "../../../components/common/EmptyState.jsx";
import LoadingSpinner from "../../../components/common/LoadingSpinner.jsx";
import FormField from "../../../components/forms/FormField.jsx";
import useAuth from "../../../hooks/useAuth.js";
import useCompany from "../../../hooks/useCompany.js";
import useNotification from "../../../hooks/useNotification.js";
import { extractApiError } from "../../../services/api.js";
import companyService from "../services/companyService.js";

const MONTHS = [
  { value: 1, label: "January" },
  { value: 2, label: "February" },
  { value: 3, label: "March" },
  { value: 4, label: "April" },
  { value: 5, label: "May" },
  { value: 6, label: "June" },
  { value: 7, label: "July" },
  { value: 8, label: "August" },
  { value: 9, label: "September" },
  { value: 10, label: "October" },
  { value: 11, label: "November" },
  { value: 12, label: "December" },
];

export default function EditCompanyPage() {
  const navigate = useNavigate();
  const { refreshProfile } = useAuth();
  const { activeCompany, hasPermission } = useCompany();
  const { notifySuccess, notifyError } = useNotification();
  const canEdit = hasPermission("company:update");

  const [companyId, setCompanyId] = useState("");
  const [form, setForm] = useState({
    name: "",
    legal_name: "",
    tax_number: "",
    email: "",
    phone: "",
    address: "",
    city: "",
    state: "",
    country: "",
    pincode: "",
    currency_code: "USD",
    fiscal_year_start_month: 1,
  });
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState("");

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      try {
        const data = await companyService.getActiveCompany();
        if (!cancelled && data) {
          setCompanyId(data.id);
          setForm({
            name: data.name || "",
            legal_name: data.legal_name || "",
            tax_number: data.tax_number || "",
            email: data.email || "",
            phone: data.phone || "",
            address: data.address || "",
            city: data.city || "",
            state: data.state || "",
            country: data.country || "",
            pincode: data.pincode || "",
            currency_code: data.currency_code || "USD",
            fiscal_year_start_month: data.fiscal_year_start_month || 1,
          });
        }
      } catch (err) {
        if (!cancelled) {
          notifyError(extractApiError(err, "Failed to load company details."));
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [activeCompany?.id, notifyError]);

  if (!canEdit) {
    return (
      <EmptyState
        title="Access Restricted"
        description="Only company Admins can edit company settings."
        action={
          <Link
            to="/company"
            className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
          >
            Back to Company Profile
          </Link>
        }
      />
    );
  }

  if (loading) {
    return <LoadingSpinner label="Loading company settings..." />;
  }

  function handleChange(e) {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
    if (errors[name]) {
      setErrors((prev) => ({ ...prev, [name]: "" }));
    }
  }

  function validate() {
    const next = {};
    if (!form.name.trim()) next.name = "Company name is required.";
    const curr = form.currency_code.trim().toUpperCase();
    if (curr.length !== 3 || !/^[A-Z]{3}$/.test(curr)) {
      next.currency_code = "Currency code must be a 3-letter ISO code.";
    }
    if (form.email.trim() && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) {
      next.email = "Enter a valid email address.";
    }
    const month = Number(form.fiscal_year_start_month);
    if (month < 1 || month > 12) {
      next.fiscal_year_start_month = "Fiscal year start month must be between 1 and 12.";
    }
    setErrors(next);
    return Object.keys(next).length === 0;
  }

  async function handleSubmit(e) {
    e.preventDefault();
    if (submitting || !companyId) return;
    setServerError("");
    if (!validate()) return;

    setSubmitting(true);
    try {
      await companyService.updateCompany(companyId, {
        ...form,
        name: form.name.trim(),
        legal_name: form.legal_name.trim(),
        tax_number: form.tax_number.trim(),
        email: form.email.trim(),
        phone: form.phone.trim(),
        address: form.address.trim(),
        city: form.city.trim(),
        state: form.state.trim(),
        country: form.country.trim(),
        pincode: form.pincode.trim(),
        currency_code: form.currency_code.trim().toUpperCase(),
        fiscal_year_start_month: Number(form.fiscal_year_start_month),
      });
      await refreshProfile();
      notifySuccess("Company profile updated.");
      navigate("/company", { replace: true });
    } catch (err) {
      const apiErrors = err?.response?.data?.errors;
      if (apiErrors && typeof apiErrors === "object") {
        const mapped = {};
        Object.entries(apiErrors).forEach(([key, val]) => {
          mapped[key] = Array.isArray(val) ? val[0] : String(val);
        });
        setErrors(mapped);
      }
      const msg = extractApiError(err, "Failed to update company profile.");
      setServerError(msg);
      notifyError(msg);
    } finally {
      setSubmitting(false);
    }
  }

  const inputClass =
    "w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none";

  return (
    <div className="max-w-3xl rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-6">
        <h1 className="text-xl font-semibold text-slate-900">Edit Company Profile</h1>
        <p className="mt-1 text-sm text-slate-600">
          Update your organization details and fiscal configuration.
        </p>
      </div>

      {serverError ? (
        <div
          role="alert"
          className="mb-4 rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700"
        >
          {serverError}
        </div>
      ) : null}

      <form onSubmit={handleSubmit} className="space-y-6" noValidate>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <FormField label="Company Name" name="name" error={errors.name} required>
            <input id="name" name="name" value={form.name} onChange={handleChange} className={inputClass} />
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

          <FormField label="Tax Number" name="tax_number" error={errors.tax_number}>
            <input
              id="tax_number"
              name="tax_number"
              value={form.tax_number}
              onChange={handleChange}
              className={inputClass}
            />
          </FormField>

          <FormField label="Email" name="email" error={errors.email}>
            <input
              id="email"
              name="email"
              type="email"
              value={form.email}
              onChange={handleChange}
              className={inputClass}
            />
          </FormField>

          <FormField label="Phone" name="phone" error={errors.phone}>
            <input id="phone" name="phone" value={form.phone} onChange={handleChange} className={inputClass} />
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

          <FormField label="City" name="city" error={errors.city}>
            <input id="city" name="city" value={form.city} onChange={handleChange} className={inputClass} />
          </FormField>

          <FormField label="State" name="state" error={errors.state}>
            <input id="state" name="state" value={form.state} onChange={handleChange} className={inputClass} />
          </FormField>

          <FormField label="Country" name="country" error={errors.country}>
            <input
              id="country"
              name="country"
              value={form.country}
              onChange={handleChange}
              className={inputClass}
            />
          </FormField>

          <FormField label="Pincode" name="pincode" error={errors.pincode}>
            <input
              id="pincode"
              name="pincode"
              value={form.pincode}
              onChange={handleChange}
              className={inputClass}
            />
          </FormField>
        </div>

        <div className="flex items-center justify-end gap-3 pt-2">
          <Link
            to="/company"
            className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Cancel
          </Link>
          <button
            type="submit"
            disabled={submitting}
            className="rounded-lg bg-indigo-600 px-5 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {submitting ? "Saving..." : "Save Changes"}
          </button>
        </div>
      </form>
    </div>
  );
}
