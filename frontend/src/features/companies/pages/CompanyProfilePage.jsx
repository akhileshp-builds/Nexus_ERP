import { Pencil } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import EmptyState from "../../../components/common/EmptyState.jsx";
import LoadingSpinner from "../../../components/common/LoadingSpinner.jsx";
import StatusBadge from "../../../components/common/StatusBadge.jsx";
import useCompany from "../../../hooks/useCompany.js";
import useNotification from "../../../hooks/useNotification.js";
import { extractApiError } from "../../../services/api.js";
import CompanyLogoUploader from "../components/CompanyLogoUploader.jsx";
import companyService from "../services/companyService.js";

const MONTH_NAMES = [
  "",
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
];

function DetailItem({ label, value }) {
  return (
    <div>
      <dt className="text-xs font-medium uppercase tracking-wider text-slate-500">
        {label}
      </dt>
      <dd className="mt-1 text-sm font-medium text-slate-900">
        {value || "—"}
      </dd>
    </div>
  );
}

export default function CompanyProfilePage() {
  const { activeCompany, hasPermission } = useCompany();
  const { notifyError } = useNotification();
  const canEdit = hasPermission("company:update");

  const [company, setCompany] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError("");
      try {
        const data = await companyService.getActiveCompany();
        if (!cancelled) setCompany(data);
      } catch (err) {
        if (!cancelled) {
          const msg = extractApiError(err, "Failed to load company profile.");
          setError(msg);
          notifyError(msg);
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

  if (loading) {
    return <LoadingSpinner label="Loading company profile..." />;
  }

  if (error || !company) {
    return (
      <EmptyState
        title="Unable to load company profile"
        description={error || "No active company found."}
      />
    );
  }

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-xl font-semibold text-slate-900">{company.name}</h1>
            <StatusBadge active={company.is_active} />
          </div>
          <p className="mt-1 text-sm text-slate-600">
            Company profile, tax details, address, and accounting configuration.
          </p>
        </div>

        {canEdit ? (
          <Link
            to="/company/edit"
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
          >
            <Pencil className="h-4 w-4" />
            <span>Edit Company</span>
          </Link>
        ) : null}
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="mb-4 text-sm font-semibold uppercase tracking-wider text-slate-700">
          Company Logo
        </h2>
        <CompanyLogoUploader
          company={company}
          canEdit={canEdit}
          onUploaded={(updated) => setCompany(updated)}
        />
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="mb-4 text-sm font-semibold uppercase tracking-wider text-slate-700">
          Organization Details
        </h2>
        <dl className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
          <DetailItem label="Company Name" value={company.name} />
          <DetailItem label="Legal Name" value={company.legal_name} />
          <DetailItem label="Tax Number" value={company.tax_number} />
          <DetailItem label="Email" value={company.email} />
          <DetailItem label="Phone" value={company.phone} />
          <DetailItem label="Currency Code" value={company.currency_code} />
          <DetailItem
            label="Fiscal Year Start Month"
            value={
              MONTH_NAMES[company.fiscal_year_start_month] ||
              company.fiscal_year_start_month
            }
          />
        </dl>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="mb-4 text-sm font-semibold uppercase tracking-wider text-slate-700">
          Registered Address
        </h2>
        <dl className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
          <div className="sm:col-span-2 lg:col-span-4">
            <DetailItem label="Address" value={company.address} />
          </div>
          <DetailItem label="City" value={company.city} />
          <DetailItem label="State" value={company.state} />
          <DetailItem label="Country" value={company.country} />
          <DetailItem label="Pincode" value={company.pincode} />
        </dl>
      </div>
    </div>
  );
}
