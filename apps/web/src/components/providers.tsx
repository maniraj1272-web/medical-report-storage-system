"use client";

import React, { createContext, useContext, useEffect, useState, useCallback } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { apiFetch, clearStoredTokens, getStoredToken, setStoredTokens } from "@/lib/api";
import { dictionaries, type Locale } from "@/i18n/dictionaries";

export interface AuthUser {
  id: string;
  email: string;
  full_name: string;
  phone?: string | null;
  role: "patient" | "doctor" | "hospital_admin" | "lab_staff" | "caregiver" | "pharmacist" | "platform_admin";
  is_verified: boolean;
  email_verified: boolean;
  mfa_enabled: boolean;
  preferred_language: Locale;
  patient_id?: string | null;
  medical_id?: string | null;
  doctor_id?: string | null;
  hospital_id?: string | null;
  laboratory_id?: string | null;
}

interface AppContextValue {
  user: AuthUser | null;
  loading: boolean;
  locale: Locale;
  darkMode: boolean;
  largeText: boolean;
  highContrast: boolean;
  toast: { message: string; type: "info" | "success" | "error" } | null;
  t: (key: string) => string;
  login: (email: string, password: string, totp?: string) => Promise<AuthUser>;
  register: (payload: Record<string, any>) => Promise<AuthUser>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
  setLocale: (loc: Locale) => void;
  toggleDarkMode: () => void;
  toggleLargeText: () => void;
  toggleHighContrast: () => void;
  showToast: (message: string, type?: "info" | "success" | "error") => void;
}

const AppContext = createContext<AppContextValue | null>(null);
const queryClient = new QueryClient({
  defaultOptions: { queries: { staleTime: 15_000, retry: 1 } },
});

export function AppProviders({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [locale, setLocaleState] = useState<Locale>("en");
  const [darkMode, setDarkMode] = useState(false);
  const [largeText, setLargeText] = useState(false);
  const [highContrast, setHighContrast] = useState(false);
  const [toast, setToast] = useState<{ message: string; type: "info" | "success" | "error" } | null>(null);

  const showToast = useCallback((message: string, type: "info" | "success" | "error" = "info") => {
    setToast({ message, type });
    setTimeout(() => setToast((curr) => (curr?.message === message ? null : curr)), 3800);
  }, []);

  const refreshUser = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await apiFetch<AuthUser>("/auth/me");
      setUser(me);
      if (me.preferred_language && ["en", "hi", "te"].includes(me.preferred_language)) {
        setLocaleState(me.preferred_language);
      }
    } catch {
      clearStoredTokens();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshUser();
    const savedDark = typeof window !== "undefined" && window.localStorage.getItem("mb_dark") === "1";
    const savedLocale = (typeof window !== "undefined" && window.localStorage.getItem("mb_locale")) as Locale | null;
    if (savedDark) {
      setDarkMode(true);
      document.documentElement.classList.add("dark");
    }
    if (savedLocale && ["en", "hi", "te"].includes(savedLocale)) {
      setLocaleState(savedLocale);
    }
  }, [refreshUser]);

  const setLocale = (loc: Locale) => {
    setLocaleState(loc);
    if (typeof window !== "undefined") {
      window.localStorage.setItem("mb_locale", loc);
      document.documentElement.lang = loc;
    }
    if (getStoredToken()) {
      apiFetch("/auth/me/language", {
        method: "PATCH",
        body: JSON.stringify({ preferred_language: loc }),
      }).catch(() => {
        // Ignore non-fatal sync error when offline
      });
    }
  };

  const toggleDarkMode = () => {
    setDarkMode((prev) => {
      const next = !prev;
      document.documentElement.classList.toggle("dark", next);
      window.localStorage.setItem("mb_dark", next ? "1" : "0");
      return next;
    });
  };

  const toggleLargeText = () => {
    setLargeText((prev) => {
      const next = !prev;
      document.documentElement.classList.toggle("large-text", next);
      return next;
    });
  };

  const toggleHighContrast = () => {
    setHighContrast((prev) => {
      const next = !prev;
      document.documentElement.classList.toggle("high-contrast", next);
      return next;
    });
  };

  const login = async (email: string, password: string, totp?: string) => {
    const data = await apiFetch<{ access_token: string; refresh_token: string; user: AuthUser }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password, totp_code: totp || undefined }),
    });
    setStoredTokens(data.access_token, data.refresh_token);
    setUser(data.user);
    showToast(`Welcome back, ${data.user.full_name}`, "success");
    return data.user;
  };

  const register = async (payload: Record<string, any>) => {
    const data = await apiFetch<{ access_token: string; refresh_token: string; user: AuthUser }>("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    setStoredTokens(data.access_token, data.refresh_token);
    setUser(data.user);
    showToast("Account created successfully", "success");
    return data.user;
  };

  const logout = async () => {
    try {
      await apiFetch("/auth/logout", { method: "POST" });
    } catch {
      // ignore
    }
    clearStoredTokens();
    setUser(null);
    queryClient.clear();
    showToast("Signed out securely", "info");
  };

  const t = (key: string) => dictionaries[locale]?.[key] || dictionaries.en[key] || key;

  return (
    <QueryClientProvider client={queryClient}>
      <AppContext.Provider
        value={{
          user,
          loading,
          locale,
          darkMode,
          largeText,
          highContrast,
          toast,
          t,
          login,
          register,
          logout,
          refreshUser,
          setLocale,
          toggleDarkMode,
          toggleLargeText,
          toggleHighContrast,
          showToast,
        }}
      >
        {children}
        {toast && (
          <div className="fixed bottom-5 right-5 z-50 max-w-sm">
            <div
              className={`rounded-xl border px-4 py-3 text-sm font-medium shadow-lg ${
                toast.type === "error"
                  ? "border-rose-200 bg-rose-50 text-rose-800 dark:border-rose-800 dark:bg-rose-950 dark:text-rose-200"
                  : toast.type === "success"
                    ? "border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950 dark:text-emerald-200"
                    : "border-slate-200 bg-white text-slate-800 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
              }`}
              role="status"
            >
              {toast.message}
            </div>
          </div>
        )}
      </AppContext.Provider>
    </QueryClientProvider>
  );
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used within AppProviders");
  return ctx;
}
