import axios from "axios";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1";

const ACCESS_TOKEN_KEY = "nexus_access_token";
const REFRESH_TOKEN_KEY = "nexus_refresh_token";
const ACTIVE_COMPANY_KEY = "nexus_active_company_id";

let onUnauthorizedCallback = null;

export function setUnauthorizedHandler(handler) {
  onUnauthorizedCallback = handler;
}

export function getAccessToken() {
  return localStorage.getItem(ACCESS_TOKEN_KEY);
}

export function getRefreshToken() {
  return localStorage.getItem(REFRESH_TOKEN_KEY);
}

export function getActiveCompanyId() {
  return localStorage.getItem(ACTIVE_COMPANY_KEY);
}

export function setAuthTokens({ access, refresh }) {
  if (access) localStorage.setItem(ACCESS_TOKEN_KEY, access);
  if (refresh) localStorage.setItem(REFRESH_TOKEN_KEY, refresh);
}

export function setActiveCompanyId(companyId) {
  if (companyId) {
    localStorage.setItem(ACTIVE_COMPANY_KEY, companyId);
  } else {
    localStorage.removeItem(ACTIVE_COMPANY_KEY);
  }
}

export function clearAuthStorage() {
  localStorage.removeItem(ACCESS_TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
  localStorage.removeItem(ACTIVE_COMPANY_KEY);
}

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
});

api.interceptors.request.use(
  (config) => {
    const token = getAccessToken();
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    const companyId = getActiveCompanyId();
    if (companyId) {
      config.headers["X-Company-ID"] = companyId;
    }
    if (config.data instanceof FormData) {
      delete config.headers["Content-Type"];
    }
    return config;
  },
  (error) => Promise.reject(error)
);

let isRefreshing = false;
let failedQueue = [];

function processQueue(error, token = null) {
  failedQueue.forEach((prom) => {
    if (error) {
      prom.reject(error);
    } else {
      prom.resolve(token);
    }
  });
  failedQueue = [];
}

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    const status = error.response?.status;

    if (
      status === 401 &&
      !originalRequest._retry &&
      !originalRequest.url?.includes("/auth/login/") &&
      !originalRequest.url?.includes("/auth/refresh/")
    ) {
      const refreshToken = getRefreshToken();
      if (!refreshToken) {
        clearAuthStorage();
        if (onUnauthorizedCallback) onUnauthorizedCallback();
        return Promise.reject(error);
      }

      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          failedQueue.push({ resolve, reject });
        }).then((newToken) => {
          originalRequest.headers.Authorization = `Bearer ${newToken}`;
          return api(originalRequest);
        });
      }

      originalRequest._retry = true;
      isRefreshing = true;

      try {
        const res = await axios.post(`${API_BASE_URL}/auth/refresh/`, {
          refresh: refreshToken,
        });
        const newAccess = res.data?.data?.access || res.data?.access;
        const newRefresh = res.data?.data?.refresh || res.data?.refresh;
        if (!newAccess) {
          throw new Error("Missing access token in refresh response");
        }
        setAuthTokens({ access: newAccess, refresh: newRefresh });
        processQueue(null, newAccess);
        originalRequest.headers.Authorization = `Bearer ${newAccess}`;
        return api(originalRequest);
      } catch (refreshError) {
        processQueue(refreshError, null);
        clearAuthStorage();
        if (onUnauthorizedCallback) onUnauthorizedCallback();
        return Promise.reject(refreshError);
      } finally {
        isRefreshing = false;
      }
    }

    return Promise.reject(error);
  }
);

export function extractApiError(error, fallback = "An unexpected error occurred.") {
  const payload = error?.response?.data;
  if (payload?.errors) {
    if (typeof payload.errors === "string") return payload.errors;
    if (Array.isArray(payload.errors.detail)) return payload.errors.detail[0];
    const firstKey = Object.keys(payload.errors)[0];
    if (firstKey) {
      const val = payload.errors[firstKey];
      return Array.isArray(val) ? `${firstKey}: ${val[0]}` : String(val);
    }
  }
  return error?.message || fallback;
}

export default api;
