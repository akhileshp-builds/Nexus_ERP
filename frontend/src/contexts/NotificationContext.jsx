import { createContext, useCallback, useState } from "react";

export const NotificationContext = createContext(null);

export function NotificationProvider({ children }) {
  const [notifications, setNotifications] = useState([]);

  const dismiss = useCallback((id) => {
    setNotifications((prev) => prev.filter((item) => item.id !== id));
  }, []);

  const push = useCallback((type, message, timeoutMs = 4500) => {
    const id = `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    setNotifications((prev) => [...prev, { id, type, message }]);
    if (timeoutMs > 0) {
      setTimeout(() => {
        setNotifications((prev) => prev.filter((item) => item.id !== id));
      }, timeoutMs);
    }
    return id;
  }, []);

  const notifySuccess = useCallback((msg) => push("success", msg), [push]);
  const notifyError = useCallback((msg) => push("error", msg, 6000), [push]);
  const notifyInfo = useCallback((msg) => push("info", msg), [push]);

  return (
    <NotificationContext.Provider
      value={{ notifications, dismiss, notifySuccess, notifyError, notifyInfo }}
    >
      {children}
    </NotificationContext.Provider>
  );
}
