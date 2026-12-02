import { BrowserRouter } from "react-router-dom";
import { AuthProvider } from "../contexts/AuthContext.jsx";
import { CompanyProvider } from "../contexts/CompanyContext.jsx";
import { NotificationProvider } from "../contexts/NotificationContext.jsx";
import AppRoutes from "./routes.jsx";

export default function App() {
  return (
    <BrowserRouter>
      <NotificationProvider>
        <AuthProvider>
          <CompanyProvider>
            <AppRoutes />
          </CompanyProvider>
        </AuthProvider>
      </NotificationProvider>
    </BrowserRouter>
  );
}
