import { createContext, useCallback, useEffect, useState } from "react";
import api, {
  clearAuthStorage,
  extractApiError,
  getAccessToken,
  getRefreshToken,
  setActiveCompanyId,
  setAuthTokens,
  setUnauthorizedHandler,
} from "../services/api.js";

export const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [authData, setAuthData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  const clearSession = useCallback(() => {
    clearAuthStorage();
    setUser(null);
    setAuthData(null);
  }, []);

  const applyAuthPayload = useCallback((data) => {
    if (!data) return;
    if (data.access || data.refresh) {
      setAuthTokens({ access: data.access, refresh: data.refresh });
    }
    if (data.active_company?.id) {
      setActiveCompanyId(data.active_company.id);
    }
    setUser(data.user || null);
    setAuthData({
      active_company: data.active_company || null,
      memberships: data.memberships || [],
      current_role: data.current_role || null,
      permissions: data.permissions || [],
    });
  }, []);

  const refreshProfile = useCallback(async () => {
    const token = getAccessToken();
    if (!token) {
      clearSession();
      setIsLoading(false);
      return null;
    }
    try {
      const res = await api.get("/auth/me/");
      const data = res.data?.data;
      applyAuthPayload(data);
      return data;
    } catch {
      clearSession();
      return null;
    } finally {
      setIsLoading(false);
    }
  }, [applyAuthPayload, clearSession]);

  useEffect(() => {
    setUnauthorizedHandler(clearSession);
    refreshProfile();
    return () => setUnauthorizedHandler(null);
  }, [clearSession, refreshProfile]);

  const logout = useCallback(async () => {
    const refresh = getRefreshToken();
    try {
      if (refresh && getAccessToken()) {
        await api.post("/auth/logout/", { refresh });
      }
    } catch {
      // Clear local session even if token was already expired/blacklisted
    } finally {
      clearSession();
    }
  }, [clearSession]);

  const value = {
    user,
    authData,
    isAuthenticated: Boolean(user),
    isLoading,
    applyAuthPayload,
    refreshProfile,
    clearSession,
    logout,
    extractApiError,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
