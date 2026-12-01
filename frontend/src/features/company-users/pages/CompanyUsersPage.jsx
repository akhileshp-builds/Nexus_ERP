import { Pencil, Search, UserPlus, UserX } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import ConfirmDialog from "../../../components/common/ConfirmDialog.jsx";
import EmptyState from "../../../components/common/EmptyState.jsx";
import StatusBadge from "../../../components/common/StatusBadge.jsx";
import DataTable from "../../../components/tables/DataTable.jsx";
import useCompany from "../../../hooks/useCompany.js";
import useNotification from "../../../hooks/useNotification.js";
import { extractApiError } from "../../../services/api.js";
import CompanyUserModal, { ROLE_OPTIONS } from "../components/CompanyUserModal.jsx";
import companyUserService from "../services/companyUserService.js";

export default function CompanyUsersPage() {
  const { activeCompany, hasPermission } = useCompany();
  const { notifySuccess, notifyError } = useNotification();
  const canManage = hasPermission("company_users:manage");

  const [rows, setRows] = useState([]);
  const [totalCount, setTotalCount] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [roleFilter, setRoleFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [editingMember, setEditingMember] = useState(null);
  const [confirmTarget, setConfirmTarget] = useState(null);
  const [deactivating, setDeactivating] = useState(false);

  const loadMembers = useCallback(async () => {
    if (!canManage) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError("");
    try {
      const data = await companyUserService.list({
        page,
        search: search.trim(),
        role: roleFilter,
        is_active: statusFilter,
      });
      setRows(data?.results || []);
      setTotalCount(data?.count || 0);
    } catch (err) {
      const msg = extractApiError(err, "Failed to load company users.");
      setError(msg);
      notifyError(msg);
    } finally {
      setLoading(false);
    }
  }, [activeCompany?.id, canManage, notifyError, page, roleFilter, search, statusFilter]);

  useEffect(() => {
    loadMembers();
  }, [loadMembers]);

  useEffect(() => {
    setPage(1);
  }, [activeCompany?.id]);

  async function handleDeactivate() {
    if (!confirmTarget || deactivating) return;
    setDeactivating(true);
    try {
      await companyUserService.deactivateMember(confirmTarget.id);
      notifySuccess("Membership deactivated.");
      setConfirmTarget(null);
      loadMembers();
    } catch (err) {
      notifyError(extractApiError(err, "Failed to deactivate membership."));
    } finally {
      setDeactivating(false);
    }
  }

  if (!canManage) {
    return (
      <EmptyState
        title="Access Restricted"
        description="Only company Admins can view and manage company users."
      />
    );
  }

  const columns = [
    {
      key: "name",
      header: "User",
      render: (row) => (
        <div>
          <p className="font-medium text-slate-900">
            {row.user?.full_name || row.user?.username}
          </p>
          <p className="text-xs text-slate-500">{row.user?.email}</p>
        </div>
      ),
    },
    {
      key: "role",
      header: "Role",
      render: (row) => (
        <span className="inline-flex rounded-md bg-indigo-50 px-2.5 py-0.5 text-xs font-medium text-indigo-700">
          {row.role}
        </span>
      ),
    },
    {
      key: "is_active",
      header: "Status",
      render: (row) => <StatusBadge active={row.is_active} />,
    },
    {
      key: "created_at",
      header: "Added",
      render: (row) =>
        row.created_at ? new Date(row.created_at).toLocaleDateString() : "—",
    },
    {
      key: "actions",
      header: "Actions",
      render: (row) => (
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => {
              setEditingMember(row);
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
              <UserX className="h-3.5 w-3.5" />
              <span>Deactivate</span>
            </button>
          ) : null}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Company Users</h1>
          <p className="mt-1 text-sm text-slate-600">
            Manage memberships and roles for{" "}
            <strong>{activeCompany?.name || "active company"}</strong>.
          </p>
        </div>

        <button
          type="button"
          onClick={() => {
            setEditingMember(null);
            setModalOpen(true);
          }}
          className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
        >
          <UserPlus className="h-4 w-4" />
          <span>Add User</span>
        </button>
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
            placeholder="Search by name or email..."
            className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-indigo-500 focus:outline-none"
          />
        </div>

        <select
          value={roleFilter}
          onChange={(e) => {
            setRoleFilter(e.target.value);
            setPage(1);
          }}
          aria-label="Filter by role"
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
        >
          <option value="">All Roles</option>
          {ROLE_OPTIONS.map((r) => (
            <option key={r.value} value={r.value}>
              {r.label}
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
        emptyTitle="No company users found"
        emptyDescription="Add a user or adjust your search and filters."
        page={page}
        pageSize={20}
        totalCount={totalCount}
        onPageChange={setPage}
      />

      <CompanyUserModal
        open={modalOpen}
        member={editingMember}
        onClose={() => setModalOpen(false)}
        onSaved={loadMembers}
      />

      <ConfirmDialog
        open={Boolean(confirmTarget)}
        title="Deactivate Membership"
        message={`Are you sure you want to deactivate ${
          confirmTarget?.user?.email || "this user"
        } from ${activeCompany?.name || "this company"}?`}
        confirmLabel="Deactivate"
        destructive
        loading={deactivating}
        onConfirm={handleDeactivate}
        onCancel={() => setConfirmTarget(null)}
      />
    </div>
  );
}
