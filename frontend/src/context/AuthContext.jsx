import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { setUnauthorizedHandler } from "../services/api.js";
import { loginRequest, logoutRequest, meRequest, registerRequest } from "../services/authService.js";
import { clearToken, getToken, setToken } from "../services/tokenStorage.js";

const AuthContext = createContext(null);

/**
 * Holds the signed-in student and session state.
 * `loading` is true until the stored token (if any) has been checked with /auth/me, so protected
 * pages never flash before the session is known.
 */
export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(() => Boolean(getToken()));

  // Restore the session after a page refresh.
  useEffect(() => {
    if (!getToken()) { setLoading(false); return; }
    let cancelled = false;
    meRequest()
      .then((u) => { if (!cancelled) setUser(u); })
      .catch((err) => {
        // Only an auth failure discards the token; a network blip should not log the student out.
        if (err.response?.status === 401) clearToken();
        if (!cancelled) setUser(null);
      })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, []);

  // A 401 from any protected call (e.g. expired token) ends the session.
  useEffect(() => {
    setUnauthorizedHandler(() => setUser(null));
    return () => setUnauthorizedHandler(null);
  }, []);

  const login = useCallback(async ({ email, password, remember = false }) => {
    const data = await loginRequest({ email, password });
    setToken(data.access_token, remember);
    setUser(data.user);
    return data.user;
  }, []);

  const register = useCallback((form) => registerRequest(form), []);

  const logout = useCallback(async () => {
    try { await logoutRequest(); } catch { /* the token is discarded locally either way */ }
    clearToken();
    setUser(null);
  }, []);

  const value = useMemo(
    () => ({ user, isAuthenticated: Boolean(user), loading, login, register, logout }),
    [user, loading, login, register, logout]
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
