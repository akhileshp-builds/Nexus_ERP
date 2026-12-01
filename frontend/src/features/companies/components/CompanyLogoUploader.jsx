import { Building2, Upload, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import useAuth from "../../../hooks/useAuth.js";
import useNotification from "../../../hooks/useNotification.js";
import { extractApiError } from "../../../services/api.js";
import companyService from "../services/companyService.js";

const MAX_LOGO_BYTES = 2 * 1024 * 1024;
const ALLOWED_TYPES = ["image/png", "image/jpeg", "image/webp"];

export default function CompanyLogoUploader({ company, canEdit, onUploaded }) {
  const fileInputRef = useRef(null);
  const { refreshProfile } = useAuth();
  const { notifySuccess, notifyError } = useNotification();

  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [error, setError] = useState("");
  const [uploading, setUploading] = useState(false);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  function clearSelection() {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(null);
    setPreviewUrl("");
    setError("");
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  function handleFileChange(e) {
    const file = e.target.files?.[0];
    setError("");
    if (!file) {
      clearSelection();
      return;
    }

    if (!ALLOWED_TYPES.includes(file.type)) {
      clearSelection();
      setError("Allowed formats: PNG, JPG, JPEG, and WEBP.");
      return;
    }

    if (file.size > MAX_LOGO_BYTES) {
      clearSelection();
      setError("Logo file size must not exceed 2 MB.");
      return;
    }

    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
  }

  async function handleUpload() {
    if (!selectedFile || uploading) return;
    setUploading(true);
    setError("");
    try {
      const updated = await companyService.uploadLogo(selectedFile);
      clearSelection();
      await refreshProfile();
      if (onUploaded) onUploaded(updated);
      notifySuccess("Company logo updated successfully.");
    } catch (err) {
      const msg = extractApiError(err, "Failed to upload company logo.");
      setError(msg);
      notifyError(msg);
    } finally {
      setUploading(false);
    }
  }

  const displaySrc = previewUrl || company?.logo_url;

  return (
    <div className="flex flex-col sm:flex-row sm:items-center gap-5">
      <div className="flex h-20 w-20 shrink-0 items-center justify-center overflow-hidden rounded-xl border border-slate-200 bg-slate-50">
        {displaySrc ? (
          <img
            src={displaySrc}
            alt={`${company?.name || "Company"} logo`}
            className="h-full w-full object-contain"
          />
        ) : (
          <Building2 className="h-8 w-8 text-slate-400" />
        )}
      </div>

      {canEdit ? (
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50">
              <Upload className="h-4 w-4" />
              <span>Choose Logo</span>
              <input
                ref={fileInputRef}
                type="file"
                accept=".png,.jpg,.jpeg,.webp,image/png,image/jpeg,image/webp"
                onChange={handleFileChange}
                className="sr-only"
              />
            </label>

            {selectedFile ? (
              <>
                <button
                  type="button"
                  disabled={uploading}
                  onClick={handleUpload}
                  className="rounded-lg bg-indigo-600 px-3.5 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
                >
                  {uploading ? "Uploading..." : "Upload Logo"}
                </button>
                <button
                  type="button"
                  disabled={uploading}
                  onClick={clearSelection}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-600 hover:bg-slate-50 disabled:opacity-50"
                >
                  <X className="h-4 w-4" />
                  <span>Cancel</span>
                </button>
              </>
            ) : null}
          </div>
          <p className="text-xs text-slate-500">
            PNG, JPG, JPEG, or WEBP up to 2 MB.
          </p>
          {error ? (
            <p className="text-xs font-medium text-rose-600">{error}</p>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
