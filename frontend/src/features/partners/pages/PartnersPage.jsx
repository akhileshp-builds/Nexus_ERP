import { Eye, Handshake, Pencil, Plus, Power, PowerOff, Search } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import ConfirmDialog from "../../../components/common/ConfirmDialog.jsx";
import EmptyState from "../../../components/common/EmptyState.jsx";
import StatusBadge from "../../../components/common/StatusBadge.jsx";
import DataTable from "../../../components/tables/DataTable.jsx";
import useCompany from "../../../hooks/useCompany.js";
import useNotification from "../../../hooks/useNotification.js";
import { extractApiError } from "../../../services/api.js";
import PartnerModal, { PARTNER_TYPE_OPTIONS } from "../components/PartnerModal.jsx";
import partnerService from "../services/partnerService.js";

const PAGE_SIZE = 20;

const TYPE_BADGE_MAP = {
  CUSTOMER: { label: "Customer", cls: "bg-sky-50 text-sky-700" },
  SUPPLIER: { label: "Supplier", cls: "bg-amber-50 text-amber-700" },
};

export default function PartnersPage() {
  const { activeCompany, hasPermission } = useCompany();
  const { notifySuccess, notifyError } = useNotification();

  const canView = hasPermission("partners:view");
  const canManage = hasPermission("partners:manage");

  const [rows, setRows] = useState([]);
  const [totalCount, setTotalCount] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [modalViewOnly, setModalViewOnly] = useState(false);
  const [editingPartner, setEditingPartner] = useState(null);
  const [confirmTarget, setConfirmTarget] = useState(null);
  const [toggling, setToggling] = useState(false);

  const loadPartners = useCallback(async () => {
    if (!canView) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError("");
    try {
      const data = await partnerService.list({
        page,
        page_size: PAGE_SIZE,
        search: search.trim(),
        partner_type: typeFilter,
        is_active: statusFilter,
      });
      setRows(data?.results || []);
      setTotalCount(data?.count ?? (data?.results?.length || 0));
    } catch (err) {
      const msg = extractApiError(err, "Failed to load business partners.");
      setError(msg);
      notifyError(msg);
    } finally {
      setLoading(false);
    }
  }, [activeCompany?.id, canView, notifyError, page, search, statusFilter, typeFilter]);

  useEffect(() => {
    const timer = setTimeout(() => {
      loadPartners();
    }, 150);
    return () => clearTimeout(timer);
  }, [loadPartners]);

  useEffect(() => {
    setPage(1);
  }, [activeCompany?.id]);

  async function handleToggleActive() {
    if (!confirmTarget || toggling) return;
    setToggling(true);
    const willActivate = !confirmTarget.is_active;
    try {
      if (willActivate) {
        await partnerService.activate(confirmTarget.id);
        notifySuccess(`Partner "${confirmTarget.name}" activated.`);
      } else {
        await partnerService.deactivate(confirmTarget.id);
        notifySuccess(`Partner "${confirmTarget.name}" deactivated.`);
      }
      setConfirmTarget(null);
      loadPartners();
    } catch (err) {
      notifyError(
        extractApiError(
          err,
          `Failed to ${willActivate ? "activate" : "deactivate"} partner.`
        )
      );
    } finally {
      setToggling(false);
    }
  }

  if (!canView) {
    return (
      <EmptyState
        title="Access Restricted"
        description="You do not have permission to view business partners for this company."
      />
    );
  }

  const columns = [
    {
      key: "name",
      header: "Partner",
      render: (row) => (
        <div>
          <p className="font-medium text-slate-900">{row.name}</p>
          <p className="text-xs font-mono text-slate-500">{row.partner_code}</p>
        </div>
      ),
    },
    {
      key: "partner_type",
      header: "Type",
      render: (row) => {
        const badge = TYPE_BADGE_MAP[row.partner_type] || {
          label: row.partner_type,
          cls: "bg-slate-100 text-slate-700",
        };
        return (
          <span
            className={`inline-flex rounded-md px-2.5 py-0.5 text-xs font-medium ${badge.cls}`}
          >
            {badge.label}
          </span>
        );
      },
    },
    {
      key: "contact",
      header: "Contact",
      render: (row) => (
        <span className="text-sm text-slate-700">{row.phone || "—"}</span>
      ),
    },
    {
      key: "opening_balance",
      header: "Balance",
      render: (row) => (
        <div className="text-sm font-medium text-slate-800">
          {Number(row.opening_balance || 0).toFixed(2)}{" "}
          <span className="text-xs font-normal text-slate-500">
            {row.balance_type === "CREDIT" ? "Cr" : "Dr"}
          </span>
        </div>
      ),
    },
    {
      key: "is_active",
      header: "Status",
      render: (row) => <StatusBadge active={row.is_active} />,
    },
    {
      key: "actions",
      header: "Actions",
      render: (row) => (
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => {
              setEditingPartner(row);
              setModalViewOnly(true);
              setModalOpen(true);
            }}
            aria-label={`View ${row.name}`}
            title="View details"
            className="inline-flex items-center justify-center rounded-md border border-slate-300 bg-white p-1.5 text-slate-700 hover:bg-slate-50"
          >
            <Eye className="h-3.5 w-3.5" />
          </button>
          {canManage ? (
            <>
              <button
                type="button"
                onClick={() => {
                  setEditingPartner(row);
                  setModalViewOnly(false);
                  setModalOpen(true);
                }}
                className="inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
              >
                <Pencil className="h-3.5 w-3.5" />
                <span>Edit</span>
              </button>
              {row.is_active ? (
                <button
                  type="button"
                  onClick={() => setConfirmTarget(row)}
                  className="inline-flex items-center gap-1 rounded-md border border-rose-200 bg-rose-50 px-2.5 py-1 text-xs font-medium text-rose-700 hover:bg-rose-100"
                >
                  <PowerOff className="h-3.5 w-3.5" />
                  <span>Deactivate</span>
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => setConfirmTarget(row)}
                  className="inline-flex items-center gap-1 rounded-md border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-700 hover:bg-emerald-100"
                >
                  <Power className="h-3.5 w-3.5" />
                  <span>Activate</span>
                </button>
              )}
            </>
          ) : null}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600">
            <Handshake className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-xl font-semibold text-slate-900">Business Partners</h1>
            <p className="mt-0.5 text-sm text-slate-600">
              Manage customers and suppliers for{" "}
              <strong>{activeCompany?.name || "active company"}</strong>.
            </p>
          </div>
        </div>

        {canManage ? (
          <button
            type="button"
            onClick={() => {
              setEditingPartner(null);
              setModalViewOnly(false);
              setModalOpen(true);
            }}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
          >
            <Plus className="h-4 w-4" />
            <span>Add Partner</span>
          </button>
        ) : null}
      </div>

      <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-3">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
            aria-label="Search partners"
            placeholder="Search by name, code, email, or city..."
            className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-indigo-500 focus:outline-none"
          />
        </div>

        <select
          value={typeFilter}
          onChange={(e) => {
            setTypeFilter(e.target.value);
            setPage(1);
          }}
          aria-label="Filter by partner type"
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
        >
          <option value="">All Partner Types</option>
          {PARTNER_TYPE_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>

        <select
          value={statusFilter}
          onChange={(e) => {
            setStatusFilter(e.target.value);
            setPage(1);
          }}
          aria-label="Filter by status"
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
        >
          <option value="">All Statuses</option>
          <option value="true">Active</option>
          <option value="false">Inactive</option>
        </select>
      </div>

      {error ? (
        <div
          role="alert"
          className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700"
        >
          {error}
        </div>
      ) : null}

      <DataTable
        columns={columns}
        rows={rows}
        loading={loading}
        emptyTitle="No business partners found"
        emptyDescription="Add a customer or supplier, or adjust your search and filters."
        page={page}
        pageSize={PAGE_SIZE}
        totalCount={totalCount}
        onPageChange={setPage}
      />

      <PartnerModal
        open={modalOpen}
        partner={editingPartner}
        viewOnly={modalViewOnly}
        onClose={() => {
          setModalOpen(false);
          setModalViewOnly(false);
        }}
        onSaved={loadPartners}
      />

      <ConfirmDialog
        open={Boolean(confirmTarget)}
        title={
          confirmTarget?.is_active
            ? `Deactivate "${confirmTarget?.name}"?`
            : `Activate "${confirmTarget?.name}"?`
        }
        message={
          confirmTarget?.is_active
            ? "This partner will be marked inactive for new transactions while preserving historical records."
            : "This partner will be marked active and available for transactions again."
        }
        confirmLabel={confirmTarget?.is_active ? "Yes, Deactivate" : "Yes, Activate"}
        destructive={Boolean(confirmTarget?.is_active)}
        loading={toggling}
        onConfirm={handleToggleActive}
        onCancel={() => setConfirmTarget(null)}
      />
    </div>
  );
}
