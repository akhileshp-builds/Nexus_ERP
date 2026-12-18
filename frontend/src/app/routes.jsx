import { Navigate, Outlet, Route, Routes } from "react-router-dom";
import LoadingSpinner from "../components/common/LoadingSpinner.jsx";
import NotificationBanner from "../components/common/NotificationBanner.jsx";
import AppLayout from "../components/layout/AppLayout.jsx";
import ChangePasswordPage from "../features/auth/pages/ChangePasswordPage.jsx";
import LoginPage from "../features/auth/pages/LoginPage.jsx";
import ProfilePage from "../features/auth/pages/ProfilePage.jsx";
import RegisterPage from "../features/auth/pages/RegisterPage.jsx";
import CompanyProfilePage from "../features/companies/pages/CompanyProfilePage.jsx";
import EditCompanyPage from "../features/companies/pages/EditCompanyPage.jsx";
import CompanyUsersPage from "../features/company-users/pages/CompanyUsersPage.jsx";
import AccountGroupsPage from "../features/account-groups/pages/AccountGroupsPage.jsx";
import ItemsPage from "../features/items/pages/ItemsPage.jsx";
import LedgersPage from "../features/ledgers/pages/LedgersPage.jsx";
import PartnersPage from "../features/partners/pages/PartnersPage.jsx";
import PurchasesPage from "../features/purchases/pages/PurchasesPage.jsx";
import PaymentsPage from "../features/payments/pages/PaymentsPage.jsx";
import AccountingPage from "../features/accounting/pages/AccountingPage.jsx";
import SalesPage from "../features/sales/pages/SalesPage.jsx";
import ReceiptsPage from "../features/receipts/pages/ReceiptsPage.jsx";
import DashboardPage from "../features/dashboard/pages/DashboardPage.jsx";
import useAuth from "../hooks/useAuth.js";
import useCompany from "../hooks/useCompany.js";

function ProtectedRoute() {
  const { isAuthenticated, isLoading } = useAuth();
  if (isLoading) return <LoadingSpinner fullScreen label="Restoring session..." />;
  return isAuthenticated ? <Outlet /> : <Navigate to="/login" replace />;
}

function PublicRoute() {
  const { isAuthenticated, isLoading } = useAuth();
  if (isLoading) return <LoadingSpinner fullScreen label="Loading..." />;
  if (isAuthenticated) return <Navigate to="/" replace />;
  return (
    <>
      <NotificationBanner />
      <Outlet />
    </>
  );
}

function DashboardOverview() {
  const { user } = useAuth();
  const { activeCompany, currentRole } = useCompany();

  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h1 className="text-xl font-semibold text-slate-900">
          Welcome, {user?.full_name || user?.username}
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Active Company: <strong>{activeCompany?.name || "—"}</strong> · Role:{" "}
          <strong>{currentRole || "—"}</strong>
        </p>
      </div>
    </div>
  );
}

function StagePlaceholder({ title, stage }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h1 className="text-lg font-semibold text-slate-900">{title}</h1>
      <p className="mt-1 text-sm text-slate-600">
        Scheduled for {stage}.
      </p>
    </div>
  );
}

export default function AppRoutes() {
  return (
    <Routes>
      <Route element={<PublicRoute />}>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
      </Route>

      <Route element={<ProtectedRoute />}>
        <Route element={<AppLayout />}>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/company" element={<CompanyProfilePage />} />
          <Route path="/company/edit" element={<EditCompanyPage />} />
          <Route path="/company-users" element={<CompanyUsersPage />} />
          <Route path="/account-groups" element={<AccountGroupsPage />} />
          <Route path="/ledgers" element={<LedgersPage />} />
          <Route path="/items" element={<ItemsPage />} />
          <Route path="/partners" element={<PartnersPage />} />
          <Route path="/purchases" element={<PurchasesPage />} />
          <Route path="/payments" element={<PaymentsPage />} />
          <Route path="/accounting" element={<AccountingPage />} />
          <Route path="/sales" element={<SalesPage />} />
          <Route path="/receipts" element={<ReceiptsPage />} />
          <Route path="/activity-logs" element={<StagePlaceholder title="Activity Logs" stage="Stage 5.6" />} />
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="/change-password" element={<ChangePasswordPage />} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
