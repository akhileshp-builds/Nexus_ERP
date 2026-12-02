import { Package, Pencil, Plus, PowerOff, RefreshCw, Save, X } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import ConfirmDialog from "../../../components/common/ConfirmDialog.jsx";
import EmptyState from "../../../components/common/EmptyState.jsx";
import useCompany from "../../../hooks/useCompany.js";
import useNotification from "../../../hooks/useNotification.js";
import { extractApiError } from "../../../services/api.js";
import itemService from "../../../services/itemService.js";
import unitService from "../../../services/unitService.js";
import ItemForm, { ALLOWED_IMAGE_TYPES, MAX_IMAGE_BYTES } from "../components/ItemForm.jsx";
import ItemList from "../components/ItemList.jsx";
import UnitModal from "../components/UnitModal.jsx";

const EMPTY_FORM = {
  item_code: "",
  item_name: "",
  unit: "",
  base_price: "0.00",
  image_url: "",
  image_file: null,
  image_preview: "",
  is_active: true,
};

const PAGE_SIZE = 20;

function validateForm(formData) {
  const errors = {};
  if (!formData.item_code.trim()) {
    errors.item_code = "Item code is required.";
  }
  if (!formData.item_name.trim()) {
    errors.item_name = "Item name is required.";
  }
  if (!formData.unit) {
    errors.unit = "Base unit is required.";
  }
  const priceRaw = String(formData.base_price ?? "").trim();
  const parsedPrice = Number(priceRaw === "" ? "0" : priceRaw);
  if (priceRaw === "" || Number.isNaN(parsedPrice) || parsedPrice < 0) {
    errors.base_price = "Price must be zero or a positive amount.";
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

export default function ItemsPage() {
  const { activeCompany, hasPermission } = useCompany();
  const { notifySuccess, notifyError } = useNotification();

  const canView = hasPermission("items:view");
  const canManage = hasPermission("items:manage");

  const [items, setItems] = useState([]);
  const [units, setUnits] = useState([]);
  const [totalCount, setTotalCount] = useState(0);
  const [page, setPage] = useState(1);
  const [selectedItem, setSelectedItem] = useState(null);
  const [formData, setFormData] = useState(EMPTY_FORM);
  const [mode, setMode] = useState("view"); // "view" | "add" | "edit"
  const [errors, setErrors] = useState({});
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [saving, setSaving] = useState(false);
  const [deactivating, setDeactivating] = useState(false);
  const [unitModalOpen, setUnitModalOpen] = useState(false);
  const [confirmDeactivateOpen, setConfirmDeactivateOpen] = useState(false);

  const [searchQuery, setSearchQuery] = useState("");
  const [unitFilter, setUnitFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");

  useEffect(() => {
    return () => {
      if (formData.image_preview) URL.revokeObjectURL(formData.image_preview);
    };
  }, [formData.image_preview]);

  const fetchUnits = useCallback(async () => {
    if (!canView) return;
    try {
      const data = await unitService.list({ page_size: 100 });
      setUnits(data?.results || []);
    } catch {
      setUnits([]);
    }
  }, [activeCompany?.id, canView]);

  const fetchItems = useCallback(async () => {
    if (!canView) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setLoadError("");
    try {
      const data = await itemService.list({
        page,
        page_size: PAGE_SIZE,
        search: searchQuery.trim(),
        unit: unitFilter,
        is_active: statusFilter,
      });
      setItems(data?.results || []);
      setTotalCount(data?.count ?? (data?.results?.length || 0));
    } catch (err) {
      const msg = extractApiError(err, "Failed to load items.");
      setLoadError(msg);
      notifyError(msg);
    } finally {
      setLoading(false);
    }
  }, [activeCompany?.id, canView, notifyError, page, searchQuery, statusFilter, unitFilter]);

  useEffect(() => {
    fetchUnits();
  }, [fetchUnits]);

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchItems();
    }, 200);
    return () => clearTimeout(timer);
  }, [fetchItems]);

  useEffect(() => {
    setPage(1);
  }, [activeCompany?.id, searchQuery, unitFilter, statusFilter]);

  useEffect(() => {
    setSelectedItem(null);
    setFormData(EMPTY_FORM);
    setMode("view");
    setErrors({});
  }, [activeCompany?.id]);

  if (!canView) {
    return (
      <EmptyState
        title="Access Restricted"
        description="You do not have permission to view items for this company."
      />
    );
  }

  const populateForm = (item) => {
    setSelectedItem(item);
    setFormData({
      item_code: item.item_code || "",
      item_name: item.item_name || "",
      unit: item.unit || item.unit_detail?.id || "",
      base_price: item.base_price ?? "0.00",
      image_url: item.image_url || "",
      image_file: null,
      image_preview: "",
      is_active: Boolean(item.is_active),
    });
    setErrors({});
    setMode("view");
  };

  const handleAddNew = () => {
    setSelectedItem(null);
    setFormData(EMPTY_FORM);
    setErrors({});
    setMode("add");
  };

  const handleEdit = () => {
    if (!selectedItem) return;
    setErrors({});
    setMode("edit");
  };

  const handleCancel = () => {
    setErrors({});
    if (mode === "add") {
      setSelectedItem(null);
      setFormData(EMPTY_FORM);
      setMode("view");
    } else if (selectedItem) {
      populateForm(selectedItem);
    }
  };

  const handleFieldChange = (field, value) => {
    setFormData((prev) => ({ ...prev, [field]: value }));
    if (errors[field]) {
      setErrors((prev) => ({ ...prev, [field]: undefined }));
    }
  };

  const handleImageFileSelect = (file) => {
    if (file.type && !ALLOWED_IMAGE_TYPES.includes(file.type)) {
      setErrors((prev) => ({
        ...prev,
        image: "Allowed formats: PNG, JPG, JPEG, and WEBP.",
      }));
      return;
    }
    if (file.size > MAX_IMAGE_BYTES) {
      setErrors((prev) => ({
        ...prev,
        image: "Image file size must not exceed 2 MB.",
      }));
      return;
    }

    if (formData.image_preview) URL.revokeObjectURL(formData.image_preview);
    setFormData((prev) => ({
      ...prev,
      image_file: file,
      image_preview: URL.createObjectURL(file),
    }));
    setErrors((prev) => ({ ...prev, image: undefined }));
  };

  const handleRemoveImage = () => {
    if (formData.image_preview) URL.revokeObjectURL(formData.image_preview);
    setFormData((prev) => ({
      ...prev,
      image_file: null,
      image_preview: "",
      image_url: "",
    }));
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
      item_code: formData.item_code.trim(),
      item_name: formData.item_name.trim(),
      unit: formData.unit,
      base_price: String(formData.base_price).trim(),
      image_url: formData.image_url,
      is_active: formData.is_active,
    };

    try {
      let saved;
      if (mode === "add") {
        saved = await itemService.create(payload);
      } else {
        saved = await itemService.update(selectedItem.id, payload);
      }

      if (formData.image_file) {
        try {
          saved = await itemService.uploadImage(saved.id, formData.image_file);
        } catch (imgErr) {
          notifyError(
            extractApiError(imgErr, "Item saved, but image upload to storage failed.")
          );
        }
      }

      notifySuccess(
        mode === "add"
          ? `Item "${saved.item_name}" created.`
          : `Item "${saved.item_name}" updated.`
      );
      await fetchItems();
      populateForm(saved);
    } catch (err) {
      const fieldErrors = mapServerFieldErrors(err);
      if (Object.keys(fieldErrors).length > 0) {
        setErrors(fieldErrors);
      }
      notifyError(extractApiError(err, "Failed to save item."));
    } finally {
      setSaving(false);
    }
  };

  const handleRefresh = async () => {
    setSearchQuery("");
    setUnitFilter("");
    setStatusFilter("");
    setPage(1);
    setSelectedItem(null);
    setFormData(EMPTY_FORM);
    setMode("view");
    setErrors({});
    await Promise.all([fetchUnits(), fetchItems()]);
  };

  const handleDeactivate = async () => {
    if (!selectedItem || deactivating) return;
    setDeactivating(true);
    try {
      const updated = await itemService.deactivate(selectedItem.id);
      notifySuccess(`Item "${selectedItem.item_name}" deactivated.`);
      setConfirmDeactivateOpen(false);
      await fetchItems();
      populateForm(updated || { ...selectedItem, is_active: false });
    } catch (err) {
      notifyError(extractApiError(err, "Failed to deactivate item."));
      setConfirmDeactivateOpen(false);
    } finally {
      setDeactivating(false);
    }
  };

  const handleUnitCreated = async (newUnit) => {
    await fetchUnits();
    handleFieldChange("unit", newUnit.id);
  };

  const isEditing = mode === "add" || mode === "edit";

  return (
    <div className="flex h-[calc(100vh-8rem)] flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
      {/* Top Action Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-white px-5 py-3.5">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600">
            <Package className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-lg font-semibold text-slate-900">Item Master</h1>
            <p className="text-xs text-slate-500">
              Manage goods, units of measure, base prices, and item images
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
              {canManage && selectedItem ? (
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
                  New Item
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
              {canManage && selectedItem && selectedItem.is_active ? (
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
        <ItemList
          items={items}
          totalCount={totalCount}
          page={page}
          pageSize={PAGE_SIZE}
          onPageChange={setPage}
          units={units}
          selectedItem={selectedItem}
          onSelectItem={populateForm}
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
          unitFilter={unitFilter}
          onUnitFilterChange={setUnitFilter}
          statusFilter={statusFilter}
          onStatusFilterChange={setStatusFilter}
          loading={loading}
          error={loadError}
          onRetry={fetchItems}
          canManage={canManage}
          onAddNew={handleAddNew}
        />

        <div className="flex-1 overflow-y-auto bg-slate-50 p-6">
          {mode === "view" && !selectedItem ? (
            <div className="flex h-full items-center justify-center">
              <EmptyState
                title="Select an item or create a new one"
                description="Choose an item from the left panel to view or update its details."
                action={
                  canManage ? (
                    <button
                      type="button"
                      onClick={handleAddNew}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
                    >
                      <Plus className="h-4 w-4" />
                      New Item
                    </button>
                  ) : null
                }
              />
            </div>
          ) : (
            <ItemForm
              formData={formData}
              errors={errors}
              onChange={handleFieldChange}
              onImageFileSelect={handleImageFileSelect}
              onRemoveImage={handleRemoveImage}
              units={units}
              onOpenUnitModal={() => setUnitModalOpen(true)}
              isEditing={isEditing}
              mode={mode}
            />
          )}
        </div>
      </div>

      <UnitModal
        open={unitModalOpen}
        onClose={() => setUnitModalOpen(false)}
        onUnitCreated={handleUnitCreated}
      />

      <ConfirmDialog
        open={confirmDeactivateOpen}
        title={`Deactivate "${selectedItem?.item_name}"?`}
        message="This item will be marked inactive for new transactions while preserving historical invoice records."
        confirmLabel="Yes, Deactivate"
        destructive
        loading={deactivating}
        onConfirm={handleDeactivate}
        onCancel={() => setConfirmDeactivateOpen(false)}
      />
    </div>
  );
}
