import { createContext, useCallback, useContext, useState } from "react";
import api, { setActiveCompanyId } from "../services/api.js";
import { AuthContext } from "./AuthContext.jsx";

export const CompanyContext = createContext(null);

export function CompanyProvider({ children }) {
  const auth = useContext(AuthContext);
  const [isSwitching, setIsSwitching] = useState(false);

  const activeCompany = auth?.authData?.active_company || null;
  const memberships = auth?.authData?.memberships || [];
  const currentRole = auth?.authData?.current_role || null;
  const permissions = auth?.authData?.permissions || [];

  const hasPermission = useCallback(
    (perm) => permissions.includes(perm),
    [permissions]
  );

  const switchCompany = useCallback(
    async (companyId) => {
      setIsSwitching(true);
      try {
        const res = await api.post("/auth/switch-company/", {
          company_id: companyId,
        });
        const data = res.data?.data;
        if (data?.active_company?.id) {
          setActiveCompanyId(data.active_company.id);
        }
        auth?.applyAuthPayload(data);
        return data;
      } finally {
        setIsSwitching(false);
      }
    },
    [auth]
  );

  const value = {
    activeCompany,
    memberships,
    currentRole,
    permissions,
    isSwitching,
    hasPermission,
    switchCompany,
  };

  return (
    <CompanyContext.Provider value={value}>{children}</CompanyContext.Provider>
  );
}
