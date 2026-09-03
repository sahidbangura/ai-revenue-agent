"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import {
  apiFetch,
  type CurrentUserResponse,
  type MembershipSummary,
} from "@/lib/api";

type AuthContextValue = {
  user: CurrentUserResponse | null;
  loading: boolean;
  error: string | null;
  refresh: () => Promise<void>;
  logout: () => Promise<void>;
  activeMembership: MembershipSummary | null;
  setActiveSlug: (slug: string) => void;
};

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<CurrentUserResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeSlug, setActiveSlug] = useState<string | null>(null);

  const loadCurrentUser = useCallback(async () => {
    setError(null);
    try {
      const payload = await apiFetch<CurrentUserResponse>("/api/v1/auth/me");
      setUser(payload);
      setActiveSlug((current) => current ?? payload.memberships[0]?.organization_slug ?? null);
      return payload;
    } catch {
      setUser(null);
      return null;
    }
  }, []);

  const refresh = useCallback(async () => {
    setLoading(true);
    try {
      await loadCurrentUser();
    } finally {
      setLoading(false);
    }
  }, [loadCurrentUser]);

  useEffect(() => {
    let cancelled = false;

    void (async () => {
      try {
        const payload = await apiFetch<CurrentUserResponse>("/api/v1/auth/me");
        if (cancelled) {
          return;
        }
        setUser(payload);
        setActiveSlug((current) => current ?? payload.memberships[0]?.organization_slug ?? null);
      } catch {
        if (!cancelled) {
          setUser(null);
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    })();

    return () => {
      cancelled = true;
    };
  }, []);

  const logout = useCallback(async () => {
    await apiFetch<void>("/api/v1/auth/logout", { method: "POST" });
    setUser(null);
    setActiveSlug(null);
  }, []);

  const activeMembership = useMemo(() => {
    if (!user || !activeSlug) {
      return null;
    }
    return user.memberships.find((item) => item.organization_slug === activeSlug) ?? null;
  }, [user, activeSlug]);

  const value = useMemo(
    () => ({
      user,
      loading,
      error,
      refresh,
      logout,
      activeMembership,
      setActiveSlug,
    }),
    [user, loading, error, refresh, logout, activeMembership],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return context;
}
