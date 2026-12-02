import { BookOpen, Pencil, Plus, PowerOff, RefreshCw, Save, X } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import ConfirmDialog from "../../../components/common/ConfirmDialog.jsx";
import EmptyState from "../../../components/common/EmptyState.jsx";
import useCompany from "../../../hooks/useCompany.js";
import useNotification from "../../../hooks/useNotification.js";
import accountGroupService from "../../../services/accountGroupService.js";
import { extractApiError } from "../../../services/api.js";
import ledgerService from "../../../services/ledgerService.js";
import LedgerForm from "../components/LedgerForm.jsx";
import LedgerList, { BALANCE_TYPES } from "../components/LedgerList.jsx";

const EMPTY_FORM = {
  ledger_code: "",
  ledger_name: "",
  account_group: "",
  opening_balance: "0.00",
  balance_type: "Debit",
  notes: "",
  is_active: true,
};

const PAGE_SIZE = 20;

function validateForm(formData) {
  const errors = {};
  if (!formData.ledger_code.trim()) {
    errors.ledger_code = "Ledger code is required.";
  }
  if (!formData.ledger_name.trim()) {
    errors.ledger_name = "Ledger name is required.";
  }
  if (!formData.account_group) {
    errors.account_group = "Account group is required.";
  }
  const balanceRaw = String(formData.opening_balance ?? "").trim();
  const parsedBalance = Number(balanceRaw === "" ? "0" : balanceRaw);
  if (Number.isNaN(parsedBalance) || parsedBalance < 0) {
    errors.opening_balance = "Opening balance must be zero or a positive amount.";
  }
  if (!BALANCE_TYPES.includes(formData.balance_type)) {
    errors.balance_type = "Balance type must be Debit or Credit.";
  }
  return errors;
}

function mapServerFieldErrors(err) {
  const serverErrors = err?.response?.data?.errors;
  if (!serverErrors || typeof serverErrors !== "object") return {};
  const mapped = {};
  for (const [key, val] of Object.entries(serverErrors)) {
    if (key === "detail" || key === "non_field_errors") continue;
    mapped[key] = Array.isArray(val) ? val.join(" ") : String(val);
  }
  return mapped;
}

export default function LedgersPage() {
  const { activeCompany, hasPermission } = useCompany();
  const { notifySuccess, notifyError } = useNotification();

  const canView = hasPermission("ledgers:view");
  const canManage = hasPermission("ledgers:manage");

  const [ledgers, setLedgers] = useState([]);
  const [accountGroups, setAccountGroups] = useState([]);
  const [totalCount, setTotalCount] = useState(0);
  const [page, setPage] = useState(1);
  const [selectedLedger, setSelectedLedger] = useState(null);
  const [formData, setFormData] = useState(EMPTY_FORM);
  const [mode, setMode] = useState("view"); // "view" | "add" | "edit"
  const [errors, setErrors] = useState({});
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [saving, setSaving] = useState(false);
  const [deactivating, setDeactivating] = useState(false);
  const [confirmDeactivateOpen, setConfirmDeactivateOpen] = useState(false);

  const [searchQuery, setSearchQuery] = useState("");
  const [groupFilter, setGroupFilter] = useState("");
  const [balanceTypeFilter, setBalanceTypeFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");

  const fetchAccountGroups = useCallback(async () => {
    if (!canView) return;
    try {
      const data = await accountGroupService.list({ page_size: 100 });
      setAccountGroups(data?.results || []);
    } catch {
      setAccountGroups([]);
    }
  }, [activeCompany?.id, canView]);

  const fetchLedgers = useCallback(async () => {
    if (!canView) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setLoadError("");
    try {
      const data = await ledgerService.list({
        page,
        page_size: PAGE_SIZE,
        search: searchQuery.trim(),
        account_group: groupFilter,
        balance_type: balanceTypeFilter,
        is_active: statusFilter,
      });
      setLedgers(data?.results || []);
      setTotalCount(data?.count ?? (data?.results?.length || 0));
    } catch (err) {
      const msg = extractApiError(err, "Failed to load ledgers.");
      setLoadError(msg);
      notifyError(msg);
    } finally {
      setLoading(false);
    }
  }, [
    activeCompany?.id,
    balanceTypeFilter,
    canView,
    groupFilter,
    notifyError,
    page,
    searchQuery,
    statusFilter,
  ]);

  useEffect(() => {
    fetchAccountGroups();
  }, [fetchAccountGroups]);

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchLedgers();
    }, 200);
    return () => clearTimeout(timer);
  }, [fetchLedgers]);

  useEffect(() => {
    setPage(1);
  }, [activeCompany?.id, searchQuery, groupFilter, balanceTypeFilter, statusFilter]);

  useEffect(() => {
    setSelectedLedger(null);
    setFormData(EMPTY_FORM);
    setMode("view");
    setErrors({});
  }, [activeCompany?.id]);

  if (!canView) {
    return (
      <EmptyState
        title="Access Restricted"
        description="You do not have permission to view ledgers for this company."
      />
    );
  }

  const populateForm = (ledger) => {
    setSelectedLedger(ledger);
    setFormData({
      ledger_code: ledger.ledger_code || "",
      ledger_name: ledger.ledger_name || "",
      account_group: ledger.account_group || ledger.account_group_detail?.id || "",
      opening_balance: ledger.opening_balance ?? "0.00",
      balance_type: ledger.balance_type || "Debit",
      notes: ledger.notes || "",
      is_active: Boolean(ledger.is_active),
    });
    setErrors({});
    setMode("view");
  };

  const handleAddNew = () => {
    setSelectedLedger(null);
    setFormData(EMPTY_FORM);
    setErrors({});
    setMode("add");
  };

  const handleEdit = () => {
    if (!selectedLedger) return;
    setErrors({});
    setMode("edit");
  };

  const handleCancel = () => {
    setErrors({});
    if (mode === "add") {
      setSelectedLedger(null);
      setFormData(EMPTY_FORM);
      setMode("view");
    } else if (selectedLedger) {
      populateForm(selectedLedger);
    }
  };

  const handleFieldChange = (field, value) => {
    setFormData((prev) => ({ ...prev, [field]: value }));
    if (errors[field]) {
      setErrors((prev) => ({ ...prev, [field]: undefined }));
    }
  };

  const handleSave = async () => {
    const validationErrors = validateForm(formData);
    if (Object.keys(validationErrors).length > 0) {
      setErrors(validationErrors);
      return;
    }

    setSaving(true);
    setErrors({});
    const rawBalance = String(formData.opening_balance ?? "").trim();
    const payload = {
      ledger_code: formData.ledger_code.trim(),
      ledger_name: formData.ledger_name.trim(),
      account_group: formData.account_group,
      opening_balance: rawBalance === "" ? "0.0000" : rawBalance,
      balance_type: formData.balance_type,
      notes: formData.notes.trim(),
      is_active: formData.is_active,
    };

    try {
      let saved;
      if (mode === "add") {
        saved = await ledgerService.create(payload);
        notifySuccess(`Ledger "${saved.ledger_name}" created.`);
      } else {
        saved = await ledgerService.update(selectedLedger.id, payload);
        notifySuccess(`Ledger "${saved.ledger_name}" updated.`);
      }
      await fetchLedgers();
      populateForm(saved);
    } catch (err) {
      const fieldErrors = mapServerFieldErrors(err);
      if (Object.keys(fieldErrors).length > 0) {
        setErrors(fieldErrors);
      }
      notifyError(extractApiError(err, "Failed to save ledger."));
    } finally {
      setSaving(false);
    }
  };

  const handleRefresh = async () => {
    setSearchQuery("");
    setGroupFilter("");
    setBalanceTypeFilter("");
    setStatusFilter("");
    setPage(1);
    setSelectedLedger(null);
    setFormData(EMPTY_FORM);
    setMode("view");
    setErrors({});
    await Promise.all([fetchAccountGroups(), fetchLedgers()]);
  };

  const handleDeactivate = async () => {
    if (!selectedLedger || deactivating) return;
    setDeactivating(true);
    try {
      const updated = await ledgerService.deactivate(selectedLedger.id);
      notifySuccess(`Ledger "${selectedLedger.ledger_name}" deactivated.`);
      setConfirmDeactivateOpen(false);
      await fetchLedgers();
      populateForm(updated || { ...selectedLedger, is_active: false });
    } catch (err) {
      notifyError(extractApiError(err, "Failed to deactivate ledger."));
      setConfirmDeactivateOpen(false);
    } finally {
      setDeactivating(false);
    }
  };

  const isEditing = mode === "add" || mode === "edit";

  return (
    <div className="flex h-[calc(100vh-8rem)] flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
      {/* Top Action Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-white px-5 py-3.5">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600">
            <BookOpen className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-lg font-semibold text-slate-900">Ledgers</h1>
            <p className="text-xs text-slate-500">
              Manage chart-of-accounts ledgers, groups, and opening balances
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {isEditing ? (
            <>
              <button
                type="button"
                onClick={handleCancel}
                disabled={saving}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
              >
                <X className="h-4 w-4" />
                Cancel
              </button>
              <button
                type="button"
                onClick={handleSave}
                disabled={saving}
                className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3.5 py-2 text-sm font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
              >
                <Save className="h-4 w-4" />
                {saving ? "Saving..." : "Save"}
              </button>
            </>
          ) : (
            <>
              {canManage && selectedLedger ? (
                <button
                  type="button"
                  onClick={handleEdit}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
                >
                  <Pencil className="h-4 w-4" />
                  Edit
                </button>
              ) : null}
              {canManage ? (
                <button
                  type="button"
                  onClick={handleAddNew}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-sm font-medium text-white hover:bg-indigo-700"
                >
                  <Plus className="h-4 w-4" />
                  New Ledger
                </button>
              ) : null}
              <button
                type="button"
                onClick={handleRefresh}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                <RefreshCw className="h-4 w-4" />
                Refresh
              </button>
              {canManage && selectedLedger && selectedLedger.is_active ? (
                <button
                  type="button"
                  onClick={() => setConfirmDeactivateOpen(true)}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-rose-600 px-3.5 py-2 text-sm font-medium text-white hover:bg-rose-700"
                >
                  <PowerOff className="h-4 w-4" />
                  Deactivate
                </button>
              ) : null}
            </>
          )}
        </div>
      </div>

      {/* Split Master-Detail Content */}
      <div className="flex flex-1 flex-col overflow-hidden lg:flex-row">
        <LedgerList
          ledgers={ledgers}
          totalCount={totalCount}
          page={page}
          pageSize={PAGE_SIZE}
          onPageChange={setPage}
          accountGroups={accountGroups}
          selectedLedger={selectedLedger}
          onSelectLedger={populateForm}
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
          groupFilter={groupFilter}
          onGroupFilterChange={setGroupFilter}
          balanceTypeFilter={balanceTypeFilter}
          onBalanceTypeFilterChange={setBalanceTypeFilter}
          statusFilter={statusFilter}
          onStatusFilterChange={setStatusFilter}
          loading={loading}
          error={loadError}
          onRetry={fetchLedgers}
          canManage={canManage}
          onAddNew={handleAddNew}
        />

        <div className="flex-1 overflow-y-auto bg-slate-50 p-6">
          {mode === "view" && !selectedLedger ? (
            <div className="flex h-full items-center justify-center">
              <EmptyState
                title="Select a ledger or create a new one"
                description="Choose a ledger from the left panel to view or update its details."
                action={
                  canManage ? (
                    <button
                      type="button"
                      onClick={handleAddNew}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
                    >
                      <Plus className="h-4 w-4" />
                      New Ledger
                    </button>
                  ) : null
                }
              />
            </div>
          ) : (
            <LedgerForm
              formData={formData}
              errors={errors}
              onChange={handleFieldChange}
              accountGroups={accountGroups}
              isEditing={isEditing}
              mode={mode}
            />
          )}
        </div>
      </div>

      <ConfirmDialog
        open={confirmDeactivateOpen}
        title={`Deactivate "${selectedLedger?.ledger_name}"?`}
        message="This ledger will be marked inactive for new transactions while preserving historical accounting records."
        confirmLabel="Yes, Deactivate"
        destructive
        loading={deactivating}
        onConfirm={handleDeactivate}
        onCancel={() => setConfirmDeactivateOpen(false)}
      />
    </div>
  );
}
