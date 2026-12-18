import { X } from "lucide-react";
import { useEffect, useState } from "react";
import FormField from "../../../components/forms/FormField.jsx";
import useNotification from "../../../hooks/useNotification.js";
import ledgerService from "../../../services/ledgerService.js";
import { extractApiError } from "../../../services/api.js";
import partnerService from "../services/partnerService.js";

export const PARTNER_TYPE_OPTIONS = [
  { value: "CUSTOMER", label: "Customer" },
  { value: "SUPPLIER", label: "Supplier" },
];

export const BALANCE_TYPE_OPTIONS = [
  { value: "DEBIT", label: "Debit (Dr)" },
  { value: "CREDIT", label: "Credit (Cr)" },
];

function getBalanceTypeForPartnerType(partnerType) {
  return partnerType === "SUPPLIER" ? "CREDIT" : "DEBIT";
}

const INITIAL_FORM = {
  partner_code: "",
  name: "",
  partner_type: "CUSTOMER",
  email: "",
  phone: "",
  address: "",
  city: "",
  state: "",
  country: "",
  pincode: "",
  opening_balance: "0.0000",
  balance_type: "DEBIT",
  supplier_ledger: "",
  customer_ledger: "",
  is_active: true,
};

export default function PartnerModal({ open, partner, viewOnly = false, onClose, onSaved }) {
  const isEdit = Boolean(partner) && !viewOnly;
  const isView = Boolean(partner) && viewOnly;
  const { notifySuccess, notifyError } = useNotification();

  const [formData, setFormData] = useState(INITIAL_FORM);
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [loadingCode, setLoadingCode] = useState(false);
  const [supplierLedgers, setSupplierLedgers] = useState([]);
  const [customerLedgers, setCustomerLedgers] = useState([]);

  useEffect(() => {
    if (!open) return;
    let cancelled = false;
    ledgerService.list({ page_size: 100, is_active: "true" }).then((data) => {
      if (!cancelled) {
        setCustomerLedgers((data?.results || []).filter((ledger) => ledger.account_group_detail?.group_type === "Asset"));
        setSupplierLedgers((data?.results || []).filter(
          (ledger) => ledger.account_group_detail?.group_type === "Liability"
        ));
      }
    }).catch(() => {
      if (!cancelled) setSupplierLedgers([]);
    });
    return () => { cancelled = true; };
  }, [open]);

  useEffect(() => {
    if (!open) return;
    setErrors({});
    setServerError("");
    if (partner) {
      const normalizedType =
        partner.partner_type === "SUPPLIER" ? "SUPPLIER" : "CUSTOMER";
      setFormData({
        partner_code: partner.partner_code || "",
        name: partner.name || "",
        partner_type: normalizedType,
        email: partner.email || "",
        phone: partner.phone || "",
        address: partner.address || "",
        city: partner.city || "",
        state: partner.state || "",
        country: partner.country || "",
        pincode: partner.pincode || "",
        opening_balance: partner.opening_balance ?? "0.0000",
        balance_type: getBalanceTypeForPartnerType(normalizedType),
        supplier_ledger: partner.supplier_ledger || "",
        customer_ledger: partner.customer_ledger || "",
        is_active: Boolean(partner.is_active),
      });
      setLoadingCode(false);
    } else {
      setFormData(INITIAL_FORM);
    }
  }, [open, partner]);

  useEffect(() => {
    if (!open || isEdit || isView) return;
    let cancelled = false;
    setLoadingCode(true);
    partnerService
      .nextCode(formData.partner_type)
      .then((data) => {
        if (!cancelled && data?.partner_code) {
          setFormData((prev) => ({
            ...prev,
            partner_code: data.partner_code,
          }));
          setErrors((prev) => ({ ...prev, partner_code: undefined }));
        }
      })
      .catch(() => {
        // Keep current value; backend validation will surface any issue on submit
      })
      .finally(() => {
        if (!cancelled) setLoadingCode(false);
      });
    return () => {
      cancelled = true;
    };
  }, [open, isEdit, formData.partner_type]);

  if (!open) return null;

  function handleChange(field, value) {
    setFormData((prev) => {
      const next = { ...prev, [field]: value };
      if (field === "partner_type") {
        next.balance_type = getBalanceTypeForPartnerType(value);
        if (value !== "SUPPLIER") next.supplier_ledger = "";
      }
      return next;
    });
    if (errors[field] || (field === "partner_type" && errors.balance_type)) {
      setErrors((prev) => ({
        ...prev,
        [field]: undefined,
        ...(field === "partner_type" ? { balance_type: undefined } : {}),
      }));
    }
  }

  function validate() {
    const next = {};
    if (!formData.partner_code.trim()) {
      next.partner_code = "Partner code is required.";
    }
    if (!formData.name.trim()) {
      next.name = "Partner name is required.";
    }
    if (!formData.partner_type) {
      next.partner_type = "Partner type is required.";
    }
    if (
      formData.email.trim() &&
      !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.email.trim())
    ) {
      next.email = "Enter a valid email address.";
    }
    const balRaw = String(formData.opening_balance ?? "").trim();
    const balNum = Number(balRaw === "" ? "0" : balRaw);
    if (balRaw === "" || Number.isNaN(balNum) || balNum < 0) {
      next.opening_balance = "Opening balance cannot be negative.";
    }
    setErrors(next);
    return Object.keys(next).length === 0;
  }

  async function handleSubmit(e) {
    e.preventDefault();
    if (isView || submitting) return;
    setServerError("");
    if (!validate()) return;

    setSubmitting(true);
    const payload = {
      partner_code: formData.partner_code.trim(),
      name: formData.name.trim(),
      partner_type: formData.partner_type,
      email: formData.email.trim(),
      phone: formData.phone.trim(),
      address: formData.address.trim(),
      city: formData.city.trim(),
      state: formData.state.trim(),
      country: formData.country.trim(),
      pincode: formData.pincode.trim(),
      opening_balance: String(formData.opening_balance).trim() || "0.0000",
      balance_type: getBalanceTypeForPartnerType(formData.partner_type),
      supplier_ledger: formData.partner_type === "SUPPLIER" ? formData.supplier_ledger : null,
      customer_ledger: formData.partner_type === "CUSTOMER" ? formData.customer_ledger || null : null,
      is_active: formData.is_active,
    };

    try {
      if (isEdit) {
        const updated = await partnerService.update(partner.id, payload);
        notifySuccess(`Partner "${updated?.name || payload.name}" updated.`);
      } else {
        const created = await partnerService.create(payload);
        notifySuccess(`Partner "${created?.name || payload.name}" created.`);
      }
      onSaved();
      onClose();
    } catch (err) {
      const apiErrors = err?.response?.data?.errors;
      if (apiErrors && typeof apiErrors === "object") {
        const mapped = {};
        Object.entries(apiErrors).forEach(([key, val]) => {
          if (key === "detail" || key === "non_field_errors") return;
          mapped[key] = Array.isArray(val) ? val[0] : String(val);
        });
        setErrors(mapped);
      }
      const msg = extractApiError(err, "Failed to save business partner.");
      setServerError(msg);
      notifyError(msg);
    } finally {
      setSubmitting(false);
    }
  }

  const computedBalanceType = getBalanceTypeForPartnerType(formData.partner_type);
  const inputClass =
    "w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none disabled:cursor-not-allowed disabled:bg-slate-100 disabled:text-slate-500";

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4"
      role="dialog"
      aria-modal="true"
    >
      <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-xl border border-slate-200 bg-white p-6 shadow-lg">
        <div className="flex items-center justify-between border-b border-slate-200 pb-3">
          <h2 className="text-base font-semibold text-slate-900">
            {isView
              ? "Business Partner Details"
              : isEdit
              ? "Edit Business Partner"
              : "Add Business Partner"}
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
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <FormField
              label="Partner Code"
              name="partner_code"
              error={errors.partner_code}
              helpText="Auto-generated based on partner type."
              required
            >
              <input
                id="partner_code"
                value={formData.partner_code}
                disabled
                placeholder={loadingCode ? "Generating..." : "e.g. CUST-001"}
                className={inputClass}
              />
            </FormField>

            <FormField label="Partner Type" name="partner_type" error={errors.partner_type} required>
              <select
                id="partner_type"
                value={formData.partner_type}
                onChange={(e) => handleChange("partner_type", e.target.value)}
                disabled={isView}
                className={inputClass}
              >
                {PARTNER_TYPE_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </FormField>

            <div className="sm:col-span-2">
              <FormField label="Partner Name" name="name" error={errors.name} required>
                <input
                  id="name"
                  value={formData.name}
                  onChange={(e) => handleChange("name", e.target.value)}
                  disabled={isView}
                  placeholder="Company or individual name"
                  className={inputClass}
                />
              </FormField>
            </div>

            <FormField label="Email" name="email" error={errors.email}>
              <input
                id="email"
                type="email"
                value={formData.email}
                onChange={(e) => handleChange("email", e.target.value)}
                disabled={isView}
                placeholder="contact@partner.com"
                className={inputClass}
              />
            </FormField>

            <FormField label="Phone" name="phone" error={errors.phone}>
              <input
                id="phone"
                value={formData.phone}
                onChange={(e) => handleChange("phone", e.target.value)}
                disabled={isView}
                placeholder="+91 98765 43210"
                className={inputClass}
              />
            </FormField>

            <FormField
              label="Opening Balance"
              name="opening_balance"
              error={errors.opening_balance}
            >
              <input
                id="opening_balance"
                type="number"
                step="0.01"
                min="0"
                value={formData.opening_balance}
                onChange={(e) => handleChange("opening_balance", e.target.value)}
                disabled={isView}
                className={inputClass}
              />
            </FormField>

            <FormField
              label="Balance Type"
              name="balance_type"
              error={errors.balance_type}
              helpText="Automatically set based on partner type (Customer: Debit, Supplier: Credit)."
            >
              <select
                id="balance_type"
                value={computedBalanceType}
                disabled
                className={inputClass}
              >
                {BALANCE_TYPE_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </FormField>

            {formData.partner_type === "CUSTOMER" && <div className="sm:col-span-2"><FormField label="Customer receivable ledger" name="customer_ledger" error={errors.customer_ledger}>
              <select id="customer_ledger" className={inputClass} disabled={isView} value={formData.customer_ledger} onChange={(e) => handleChange("customer_ledger", e.target.value)}>
                <option value="">Select asset ledger</option>{customerLedgers.map((l) => <option key={l.id} value={l.id}>{l.ledger_code} · {l.ledger_name}</option>)}
              </select></FormField></div>}
            {formData.partner_type === "SUPPLIER" ? (
              <div className="sm:col-span-2">
                <FormField
                  label="Supplier Ledger"
                  name="supplier_ledger"
                  error={errors.supplier_ledger}
                  helpText="Choose a ledger in a Liability account group. Posting supplier purchases and payments uses this ledger."
                >
                  <select
                    id="supplier_ledger"
                    value={formData.supplier_ledger}
                    onChange={(e) => handleChange("supplier_ledger", e.target.value)}
                    disabled={isView}
                    className={inputClass}
                  >
                    <option value="">Select supplier ledger</option>
                    {supplierLedgers.map((ledger) => (
                      <option key={ledger.id} value={ledger.id}>
                        {ledger.ledger_code} · {ledger.ledger_name}
                      </option>
                    ))}
                  </select>
                </FormField>
                {!formData.supplier_ledger && !isView ? (
                  <p className="mt-1 text-xs text-amber-700">
                    Assign a Liability ledger before posting purchases or payments for this supplier.
                  </p>
                ) : null}
                {isView && partner?.supplier_ledger_detail ? (
                  <p className="mt-1 text-xs text-slate-500">
                    {partner.supplier_ledger_detail.ledger_code} · {partner.supplier_ledger_detail.ledger_name}
                  </p>
                ) : null}
              </div>
            ) : null}

            <div className="sm:col-span-2">
              <FormField label="Address" name="address" error={errors.address}>
                <textarea
                  id="address"
                  rows={2}
                  value={formData.address}
                  onChange={(e) => handleChange("address", e.target.value)}
                  disabled={isView}
                  placeholder="Street address"
                  className={inputClass}
                />
              </FormField>
            </div>

            <FormField label="City" name="city" error={errors.city}>
              <input
                id="city"
                value={formData.city}
                onChange={(e) => handleChange("city", e.target.value)}
                disabled={isView}
                className={inputClass}
              />
            </FormField>

            <FormField label="State" name="state" error={errors.state}>
              <input
                id="state"
                value={formData.state}
                onChange={(e) => handleChange("state", e.target.value)}
                disabled={isView}
                className={inputClass}
              />
            </FormField>

            <FormField label="Country" name="country" error={errors.country}>
              <input
                id="country"
                value={formData.country}
                onChange={(e) => handleChange("country", e.target.value)}
                disabled={isView}
                className={inputClass}
              />
            </FormField>

            <FormField label="Pincode" name="pincode" error={errors.pincode}>
              <input
                id="pincode"
                value={formData.pincode}
                onChange={(e) => handleChange("pincode", e.target.value)}
                disabled={isView}
                className={inputClass}
              />
            </FormField>
          </div>

          {isEdit || isView ? (
            <label className="flex items-center gap-2 text-sm text-slate-700">
              <input
                type="checkbox"
                checked={formData.is_active}
                onChange={(e) => handleChange("is_active", e.target.checked)}
                disabled={isView}
                className="rounded border-slate-300 text-indigo-600 disabled:cursor-not-allowed"
              />
              <span>Active partner</span>
            </label>
          ) : null}

          <div className="flex justify-end gap-3 border-t border-slate-200 pt-4">
            <button
              type="button"
              disabled={submitting}
              onClick={onClose}
              className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              {isView ? "Close" : "Cancel"}
            </button>
            {!isView ? (
              <button
                type="submit"
                disabled={submitting}
                className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
              >
                {submitting ? "Saving..." : isEdit ? "Save Changes" : "Create Partner"}
              </button>
            ) : null}
          </div>
        </form>
      </div>
    </div>
  );
}
