import {
  Activity,
  BookOpen,
  Building2,
  FolderTree,
  Handshake,
  LayoutDashboard,
  Package,
  Wallet,
  ShoppingCart,
  ShieldCheck,
  UserCog,
  Users,
} from "lucide-react";
import { NavLink } from "react-router-dom";
import useCompany from "../../hooks/useCompany.js";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, permission: null },
  { to: "/company", label: "Company Profile", icon: Building2, permission: "company:view" },
  { to: "/company-users", label: "Company Users", icon: Users, permission: "company_users:manage" },
  { to: "/items", label: "Items", icon: Package, permission: "items:view" },
  { to: "/account-groups", label: "Account Groups", icon: FolderTree, permission: "account_groups:view" },
  { to: "/ledgers", label: "Ledgers", icon: BookOpen, permission: "ledgers:view" },
  { to: "/partners", label: "Business Partners", icon: Handshake, permission: "partners:view" },
  { to: "/purchases", label: "Purchases", icon: ShoppingCart, permission: "purchases:view" },
  { to: "/payments", label: "Supplier Payments", icon: Wallet, permission: "payments:view" },
  { to: "/accounting", label: "Accounting Entries", icon: Activity, permission: "accounting:view" },
  { to: "/sales", label: "Sales", icon: ShoppingCart, permission: "sales:view" },
  { to: "/receipts", label: "Customer Receipts", icon: Wallet, permission: "sales:view" },
  { to: "/activity-logs", label: "Activity Logs", icon: Activity, permission: "activity_logs:view" },
  { to: "/profile", label: "Account & Security", icon: UserCog, permission: null },
];

export default function Sidebar({ open, onClose }) {
  const { activeCompany, currentRole, hasPermission } = useCompany();

  const visibleItems = NAV_ITEMS.filter(
    (item) => !item.permission || hasPermission(item.permission)
  );

  return (
    <>
      {open ? (
        <div
          className="fixed inset-0 z-30 bg-slate-900/40 lg:hidden"
          onClick={onClose}
        />
      ) : null}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-slate-200 bg-white transition-transform lg:static lg:translate-x-0 ${
          open ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-16 items-center gap-2.5 border-b border-slate-200 px-5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600 text-white font-bold text-sm">
            N
          </div>
          <div className="min-w-0">
            <p className="text-sm font-semibold text-slate-900 truncate">Nexus ERP</p>
            <p className="text-xs text-slate-500 truncate">
              {activeCompany?.name || "Multi-Company"}
            </p>
          </div>
        </div>

        <nav className="flex-1 space-y-1 p-3 overflow-y-auto">
          {visibleItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                onClick={onClose}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-indigo-50 text-indigo-700"
                      : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        {currentRole ? (
          <div className="border-t border-slate-200 p-4">
            <div className="flex items-center gap-2 text-xs text-slate-600">
              <ShieldCheck className="h-4 w-4 text-indigo-600 shrink-0" />
              <span>
                Role: <strong className="text-slate-900">{currentRole}</strong>
              </span>
            </div>
          </div>
        ) : null}
      </aside>
    </>
  );
}
