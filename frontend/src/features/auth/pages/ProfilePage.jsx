import { Building2, KeyRound, ShieldCheck, User } from "lucide-react";
import { Link } from "react-router-dom";
import StatusBadge from "../../../components/common/StatusBadge.jsx";
import useAuth from "../../../hooks/useAuth.js";
import useCompany from "../../../hooks/useCompany.js";

export default function ProfilePage() {
  const { user } = useAuth();
  const { activeCompany, memberships, currentRole } = useCompany();

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Account & Security</h1>
          <p className="mt-1 text-sm text-slate-600">
            View your user profile, active company context, and memberships.
          </p>
        </div>
        <Link
          to="/change-password"
          className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
        >
          <KeyRound className="h-4 w-4" />
          <span>Change Password</span>
        </Link>
      </div>

      <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
            <User className="h-4 w-4 text-indigo-600" />
            <span>User Profile</span>
          </div>
          <dl className="space-y-2 text-sm">
            <div className="flex justify-between gap-4">
              <dt className="text-slate-500">Full Name</dt>
              <dd className="font-medium text-slate-900">{user?.full_name || "—"}</dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-slate-500">Username</dt>
              <dd className="font-medium text-slate-900">{user?.username}</dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-slate-500">Email</dt>
              <dd className="font-medium text-slate-900">{user?.email}</dd>
            </div>
          </dl>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
            <ShieldCheck className="h-4 w-4 text-indigo-600" />
            <span>Active Company Context</span>
          </div>
          <dl className="space-y-2 text-sm">
            <div className="flex justify-between gap-4">
              <dt className="text-slate-500">Company</dt>
              <dd className="font-medium text-slate-900">{activeCompany?.name || "—"}</dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-slate-500">Currency</dt>
              <dd className="font-medium text-slate-900">{activeCompany?.currency_code || "—"}</dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-slate-500">Current Role</dt>
              <dd className="font-semibold text-indigo-700">{currentRole || "—"}</dd>
            </div>
          </dl>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4 flex items-center gap-2 text-sm font-semibold text-slate-900">
          <Building2 className="h-4 w-4 text-indigo-600" />
          <span>Authorized Company Memberships</span>
        </div>
        <div className="divide-y divide-slate-100">
          {memberships.map((m) => (
            <div
              key={m.id}
              className="flex items-center justify-between py-3 text-sm"
            >
              <div>
                <p className="font-medium text-slate-900">{m.company_name}</p>
                <p className="text-xs text-slate-500">
                  Role: {m.role} · Currency: {m.currency_code}
                </p>
              </div>
              <StatusBadge
                active={m.company_id === activeCompany?.id}
                activeText="Active"
                inactiveText="Available"
              />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
