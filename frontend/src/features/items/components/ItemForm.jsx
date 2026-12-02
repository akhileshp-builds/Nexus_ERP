import { Package, PlusCircle, Upload, X } from "lucide-react";
import { useRef } from "react";
import StatusBadge from "../../../components/common/StatusBadge.jsx";
import FormField from "../../../components/forms/FormField.jsx";

export const MAX_IMAGE_BYTES = 2 * 1024 * 1024;
export const ALLOWED_IMAGE_TYPES = ["image/png", "image/jpeg", "image/webp"];

export default function ItemForm({
  formData,
  errors,
  onChange,
  onImageFileSelect,
  onRemoveImage,
  units,
  onOpenUnitModal,
  isEditing,
  mode,
}) {
  const fileInputRef = useRef(null);

  const inputBaseClass = (hasError) =>
    `w-full rounded-lg border px-3.5 py-2 text-sm transition-colors focus:outline-none focus:ring-2 ${
      hasError
        ? "border-rose-400 focus:border-rose-500 focus:ring-rose-500/20"
        : "border-slate-300 focus:border-indigo-500 focus:ring-indigo-500/20"
    } ${
      isEditing
        ? "bg-white text-slate-900"
        : "bg-slate-50 text-slate-700 cursor-default"
    }`;

  function handleFileChange(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    onImageFileSelect(file);
  }

  const displayImage = formData.image_preview || formData.image_url;

  return (
    <div className="mx-auto w-full max-w-2xl">
      <div className="space-y-5 rounded-xl border border-dashed border-slate-300 bg-white p-6 shadow-sm">
        <div className="flex items-center justify-between border-b border-slate-100 pb-4">
          <div>
            <h2 className="text-base font-semibold text-slate-900">
              {mode === "add"
                ? "Create Item"
                : mode === "edit"
                  ? "Edit Item"
                  : "Item Details"}
            </h2>
            <p className="text-xs text-slate-500">
              {isEditing
                ? "Enter item details, base unit, price, and optional image."
                : "Select Edit to modify this item."}
            </p>
          </div>
          {mode !== "add" ? <StatusBadge active={formData.is_active} /> : null}
        </div>

        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
          <FormField
            label="Item Code"
            name="item_code"
            required
            error={errors.item_code}
            helpText="Unique code within the company (e.g. ITM-001)"
          >
            <input
              id="item_code"
              name="item_code"
              type="text"
              placeholder="Enter item code"
              value={formData.item_code}
              onChange={(e) => onChange("item_code", e.target.value)}
              disabled={!isEditing}
              className={inputBaseClass(errors.item_code)}
            />
          </FormField>

          <FormField
            label="Price"
            name="base_price"
            required
            error={errors.base_price}
          >
            <input
              id="base_price"
              name="base_price"
              type="number"
              step="0.01"
              min="0"
              placeholder="0.00"
              value={formData.base_price}
              onChange={(e) => onChange("base_price", e.target.value)}
              disabled={!isEditing}
              className={inputBaseClass(errors.base_price)}
            />
          </FormField>
        </div>

        <FormField
          label="Item Name"
          name="item_name"
          required
          error={errors.item_name}
        >
          <input
            id="item_name"
            name="item_name"
            type="text"
            placeholder="Enter item name"
            value={formData.item_name}
            onChange={(e) => onChange("item_name", e.target.value)}
            disabled={!isEditing}
            className={inputBaseClass(errors.item_name)}
          />
        </FormField>

        <div className="space-y-1.5">
          <div className="flex items-center justify-between">
            <label
              htmlFor="unit"
              className="block text-sm font-medium text-slate-700"
            >
              Base Unit <span className="ml-0.5 text-rose-600">*</span>
            </label>
            {isEditing ? (
              <button
                type="button"
                onClick={onOpenUnitModal}
                className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:text-indigo-700"
              >
                <PlusCircle className="h-3.5 w-3.5" />
                New Unit
              </button>
            ) : null}
          </div>
          <select
            id="unit"
            name="unit"
            value={formData.unit}
            onChange={(e) => onChange("unit", e.target.value)}
            disabled={!isEditing}
            className={inputBaseClass(errors.unit)}
          >
            <option value="">Select base unit</option>
            {units.map((u) => (
              <option key={u.id} value={u.id}>
                {u.unit_name} ({u.symbol})
              </option>
            ))}
          </select>
          {errors.unit ? (
            <p className="text-xs font-medium text-rose-600">{errors.unit}</p>
          ) : null}
        </div>

        {/* Item Image Upload */}
        <div className="space-y-2">
          <label className="block text-sm font-medium text-slate-700">
            Item Image
          </label>
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center">
            <div className="flex h-24 w-24 shrink-0 items-center justify-center overflow-hidden rounded-xl border border-slate-200 bg-slate-50">
              {displayImage ? (
                <img
                  src={displayImage}
                  alt={formData.item_name || "Item preview"}
                  className="h-full w-full object-cover"
                />
              ) : (
                <Package className="h-8 w-8 text-slate-400" />
              )}
            </div>

            {isEditing ? (
              <div className="space-y-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50">
                    <Upload className="h-4 w-4" />
                    <span>{displayImage ? "Change Image" : "Choose Image"}</span>
                    <input
                      ref={fileInputRef}
                      type="file"
                      aria-label="Item image upload"
                      accept=".png,.jpg,.jpeg,.webp,image/png,image/jpeg,image/webp"
                      onChange={handleFileChange}
                      className="sr-only"
                    />
                  </label>

                  {displayImage ? (
                    <button
                      type="button"
                      onClick={() => {
                        onRemoveImage();
                        if (fileInputRef.current) fileInputRef.current.value = "";
                      }}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-600 hover:bg-slate-50"
                    >
                      <X className="h-4 w-4" />
                      Remove
                    </button>
                  ) : null}
                </div>
                <p className="text-xs text-slate-500">
                  PNG, JPG, JPEG, or WEBP up to 2 MB (stored in Supabase Storage).
                </p>
              </div>
            ) : !displayImage ? (
              <p className="text-xs italic text-slate-400">No image uploaded</p>
            ) : null}
          </div>
          {errors.image ? (
            <p className="text-xs font-medium text-rose-600">{errors.image}</p>
          ) : null}
        </div>

        <div className="flex items-center gap-2.5 pt-1">
          <input
            id="item_is_active"
            name="is_active"
            type="checkbox"
            checked={formData.is_active}
            onChange={(e) => onChange("is_active", e.target.checked)}
            disabled={!isEditing}
            className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500 disabled:opacity-60"
          />
          <label
            htmlFor="item_is_active"
            className="text-sm font-medium text-slate-700"
          >
            Active Item
          </label>
        </div>
      </div>
    </div>
  );
}
