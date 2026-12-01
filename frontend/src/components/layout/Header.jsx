import { LogOut, Menu } from "lucide-react";
import { useNavigate } from "react-router-dom";
import useAuth from "../../hooks/useAuth.js";
import useCompany from "../../hooks/useCompany.js";
import useNotification from "../../hooks/useNotification.js";
import { extractApiError } from "../../services/api.js";

export default function Header({ onMenuClick }) {
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const { activeCompany, memberships, isSwitching, switchCompany } = useCompany();
  const { notifyError, notifySuccess } = useNotification();

  async function handleCompanyChange(e) {
    const nextId = e.target.value;
    if (!nextId || nextId === activeCompany?.id) return;
    try {
      const data = await switchCompany(nextId);
      notifySuccess(`Switched to ${data?.active_company?.name || "company"}`);
    } catch (err) {
      notifyError(extractApiError(err, "Failed to switch company."));
    }
  }

  async function handleLogout() {
    await logout();
    navigate("/login", { replace: true });
  }

  return (
    <header className="flex h-16 items-center justify-between border-b border-slate-200 bg-white px-4 lg:px-6">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onMenuClick}
          className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
          aria-label="Toggle sidebar"
        >
          <Menu className="h-5 w-5" />
        </button>

        {memberships.length > 0 ? (
          <div className="flex items-center gap-2">
            <label htmlFor="company-switcher" className="sr-only">
              Active Company
            </label>
            <select
              id="company-switcher"
              value={activeCompany?.id || ""}
              disabled={isSwitching}
              onChange={handleCompanyChange}
              className="rounded-lg border border-slate-300 bg-slate-50 px-3 py-1.5 text-sm font-medium text-slate-800 focus:border-indigo-500 focus:outline-none"
            >
              {memberships.map((m) => (
                <option key={m.company_id} value={m.company_id}>
                  {m.company_name} ({m.role})
                </option>
              ))}
            </select>
          </div>
        ) : null}
      </div>

      <div className="flex items-center gap-4">
        <div className="hidden sm:block text-right">
          <p className="text-sm font-medium text-slate-900">
            {user?.full_name || user?.username}
          </p>
          <p className="text-xs text-slate-500">{user?.email}</p>
        </div>
        <button
          type="button"
          onClick={handleLogout}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >
          <LogOut className="h-4 w-4" />
          <span className="hidden sm:inline">Logout</span>
        </button>
      </div>
    </header>
  );
}
