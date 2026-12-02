import { FolderTree, Pencil, Plus, RefreshCw, Save, Trash2, X } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import ConfirmDialog from "../../../components/common/ConfirmDialog.jsx";
import EmptyState from "../../../components/common/EmptyState.jsx";
import useCompany from "../../../hooks/useCompany.js";
import useNotification from "../../../hooks/useNotification.js";
import accountGroupService from "../../../services/accountGroupService.js";
import { extractApiError } from "../../../services/api.js";
import AccountGroupForm from "../components/AccountGroupForm.jsx";
import AccountGroupList, { GROUP_TYPES } from "../components/AccountGroupList.jsx";

const EMPTY_FORM = {
  group_code: "",
  group_name: "",
  group_type: "",
  description: "",
  is_active: true,
};

function validateForm(formData) {
  const errors = {};
  if (!formData.group_code.trim()) {
    errors.group_code = "Account group code is required.";
  }
  if (!formData.group_name.trim()) {
    errors.group_name = "Account group name is required.";
  }
  if (!formData.group_type || !GROUP_TYPES.includes(formData.group_type)) {
    errors.group_type = "Please select a valid group type.";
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

export default function AccountGroupsPage() {
  const { activeCompany, hasPermission } = useCompany();
  const { notifySuccess, notifyError } = useNotification();

  const canView = hasPermission("account_groups:view");
  const canManage = hasPermission("account_groups:manage");

  const [groups, setGroups] = useState([]);
  const [totalCount, setTotalCount] = useState(0);
  const [selectedGroup, setSelectedGroup] = useState(null);
  const [formData, setFormData] = useState(EMPTY_FORM);
  const [mode, setMode] = useState("view"); // "view" | "add" | "edit"
  const [errors, setErrors] = useState({});
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [saving, setSaving] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [confirmDeleteOpen, setConfirmDeleteOpen] = useState(false);

  const [searchQuery, setSearchQuery] = useState("");
  const [typeFilter, setTypeFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");

  const fetchGroups = useCallback(async () => {
    if (!canView) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setLoadError("");
    try {
      const data = await accountGroupService.list({
        search: searchQuery.trim(),
        group_type: typeFilter,
        is_active: statusFilter,
        page_size: 100,
      });
      setGroups(data?.results || []);
      setTotalCount(data?.count ?? (data?.results?.length || 0));
    } catch (err) {
      const msg = extractApiError(err, "Failed to load account groups.");
      setLoadError(msg);
      notifyError(msg);
    } finally {
      setLoading(false);
    }
  }, [activeCompany?.id, canView, notifyError, searchQuery, statusFilter, typeFilter]);

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchGroups();
    }, 200);
    return () => clearTimeout(timer);
  }, [fetchGroups]);

  useEffect(() => {
    setSelectedGroup(null);
    setFormData(EMPTY_FORM);
    setMode("view");
    setErrors({});
  }, [activeCompany?.id]);

  if (!canView) {
    return (
      <EmptyState
        title="Access Restricted"
        description="You do not have permission to view account groups for this company."
      />
    );
  }

  const populateForm = (group) => {
    setSelectedGroup(group);
    setFormData({
      group_code: group.group_code || "",
      group_name: group.group_name || "",
      group_type: group.group_type || "",
      description: group.description || "",
      is_active: Boolean(group.is_active),
    });
    setErrors({});
    setMode("view");
  };

  const handleAddNew = () => {
    setSelectedGroup(null);
    setFormData(EMPTY_FORM);
    setErrors({});
    setMode("add");
  };

  const handleEdit = () => {
    if (!selectedGroup) return;
    setErrors({});
    setMode("edit");
  };

  const handleCancel = () => {
    setErrors({});
    if (mode === "add") {
      setSelectedGroup(null);
      setFormData(EMPTY_FORM);
      setMode("view");
    } else if (selectedGroup) {
      populateForm(selectedGroup);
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
    const payload = {
      group_code: formData.group_code.trim(),
      group_name: formData.group_name.trim(),
      group_type: formData.group_type,
      description: formData.description.trim(),
      is_active: formData.is_active,
    };

    try {
      let saved;
      if (mode === "add") {
        saved = await accountGroupService.create(payload);
        notifySuccess(`Account group "${saved.group_name}" created.`);
      } else {
        saved = await accountGroupService.update(selectedGroup.id, payload);
        notifySuccess(`Account group "${saved.group_name}" updated.`);
      }
      await fetchGroups();
      populateForm(saved);
    } catch (err) {
      const fieldErrors = mapServerFieldErrors(err);
      if (Object.keys(fieldErrors).length > 0) {
        setErrors(fieldErrors);
      }
      notifyError(extractApiError(err, "Failed to save account group."));
    } finally {
      setSaving(false);
    }
  };

  const handleRefresh = async () => {
    setSearchQuery("");
    setTypeFilter("");
    setStatusFilter("");
    setSelectedGroup(null);
    setFormData(EMPTY_FORM);
    setMode("view");
    setErrors({});
    await fetchGroups();
  };

  const handleDelete = async () => {
    if (!selectedGroup || deleting) return;
    setDeleting(true);
    try {
      await accountGroupService.remove(selectedGroup.id);
      notifySuccess(`Account group "${selectedGroup.group_name}" deleted.`);
      setConfirmDeleteOpen(false);
      setSelectedGroup(null);
      setFormData(EMPTY_FORM);
      setMode("view");
      await fetchGroups();
    } catch (err) {
      notifyError(extractApiError(err, "Failed to delete account group."));
      setConfirmDeleteOpen(false);
    } finally {
      setDeleting(false);
    }
  };

  const isEditing = mode === "add" || mode === "edit";

  return (
    <div className="flex h-[calc(100vh-8rem)] flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
      {/* Top Action Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-white px-5 py-3.5">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600">
            <FolderTree className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-lg font-semibold text-slate-900">Account Groups</h1>
            <p className="text-xs text-slate-500">
              Categorize accounts into Asset, Liability, Income, Expense, and Equity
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
              {canManage && selectedGroup ? (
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
                  New Group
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
              {canManage && selectedGroup ? (
                <button
                  type="button"
                  onClick={() => setConfirmDeleteOpen(true)}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-rose-600 px-3.5 py-2 text-sm font-medium text-white hover:bg-rose-700"
                >
                  <Trash2 className="h-4 w-4" />
                  Delete
                </button>
              ) : null}
            </>
          )}
        </div>
      </div>

      {/* Split Master-Detail Content */}
      <div className="flex flex-1 flex-col overflow-hidden lg:flex-row">
        <AccountGroupList
          groups={groups}
          totalCount={totalCount}
          selectedGroup={selectedGroup}
          onSelectGroup={populateForm}
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
          typeFilter={typeFilter}
          onTypeFilterChange={setTypeFilter}
          statusFilter={statusFilter}
          onStatusFilterChange={setStatusFilter}
          loading={loading}
          error={loadError}
          onRetry={fetchGroups}
          canManage={canManage}
          onAddNew={handleAddNew}
        />

        <div className="flex-1 overflow-y-auto bg-slate-50 p-6">
          {mode === "view" && !selectedGroup ? (
            <div className="flex h-full items-center justify-center">
              <EmptyState
                title="Select an account group or create a new one"
                description="Choose an account group from the left panel to view or edit its details."
                action={
                  canManage ? (
                    <button
                      type="button"
                      onClick={handleAddNew}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
                    >
                      <Plus className="h-4 w-4" />
                      New Group
                    </button>
                  ) : null
                }
              />
            </div>
          ) : (
            <AccountGroupForm
              formData={formData}
              errors={errors}
              onChange={handleFieldChange}
              isEditing={isEditing}
              mode={mode}
            />
          )}
        </div>
      </div>

      <ConfirmDialog
        open={confirmDeleteOpen}
        title={`Delete "${selectedGroup?.group_name}"?`}
        message="This action cannot be undone. Account groups referenced by existing ledgers cannot be deleted."
        confirmLabel="Yes, Delete"
        destructive
        loading={deleting}
        onConfirm={handleDelete}
        onCancel={() => setConfirmDeleteOpen(false)}
      />
    </div>
  );
}
