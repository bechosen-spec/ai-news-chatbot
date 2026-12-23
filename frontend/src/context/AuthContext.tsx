import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import {
  api,
  setSessionCsrfToken,
  validateAuth,
  validateCsrf,
} from "../lib/api";
import type { AuthResponse, User } from "../types";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (
    email: string,
    displayName: string,
    password: string,
  ) => Promise<void>;
  logout: () => Promise<void>;
  refresh: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const refresh = async () => {
    try {
      const currentUser = await api<User>("/api/v1/auth/me");
      const csrf = await api<{ csrf_token: string }>(
        "/api/v1/auth/csrf",
        {},
        validateCsrf,
      );
      setSessionCsrfToken(csrf.csrf_token);
      setUser(currentUser);
    } catch {
      setSessionCsrfToken(undefined);
      setUser(null);
    }
  };
  useEffect(() => {
    void refresh().finally(() => setLoading(false));
  }, []);
  const login = async (email: string, password: string) => {
    const result = await api<AuthResponse>(
      "/api/v1/auth/login",
      { method: "POST", body: JSON.stringify({ email, password }) },
      validateAuth,
    );
    setSessionCsrfToken(result.csrf_token);
    setUser(result.user);
  };
  const register = async (
    email: string,
    displayName: string,
    password: string,
  ) => {
    const result = await api<AuthResponse>(
      "/api/v1/auth/register",
      {
        method: "POST",
        body: JSON.stringify({ email, display_name: displayName, password }),
      },
      validateAuth,
    );
    setSessionCsrfToken(result.csrf_token);
    setUser(result.user);
  };
  const logout = async () => {
    await api("/api/v1/auth/logout", { method: "POST" });
    setSessionCsrfToken(undefined);
    setUser(null);
  };
  const value = useMemo(
    () => ({ user, loading, login, register, logout, refresh }),
    [user, loading],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used within AuthProvider");
  return context;
}
