"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Activity,
  AlertTriangle,
  Bell,
  Bot,
  Building2,
  CalendarCheck,
  ChevronLeft,
  ChevronRight,
  ClipboardList,
  Contrast,
  FileHeart,
  FileText,
  FlaskConical,
  HeartPulse,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Pill,
  QrCode,
  Receipt,
  Search,
  Settings,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Stethoscope,
  Sun,
  Type,
  Users,
  X,
} from "lucide-react";
import { useApp } from "@/components/providers";
import { apiFetch } from "@/lib/api";
import type { Locale } from "@/i18n/dictionaries";

interface NavItem {
  href: string;
  labelKey: string;
  icon: React.ComponentType<{ className?: string }>;
  roles?: string[];
}

const NAV_ITEMS: NavItem[] = [
  { href: "/dashboard", labelKey: "dashboard", icon: LayoutDashboard, roles: ["patient", "caregiver"] },
  { href: "/records", labelKey: "records", icon: FileText, roles: ["patient", "caregiver"] },
  { href: "/timeline", labelKey: "timeline", icon: Activity, roles: ["patient", "caregiver"] },
  { href: "/passport", labelKey: "passport", icon: FileHeart, roles: ["patient", "doctor", "caregiver"] },
  { href: "/assistant", labelKey: "assistant", icon: Bot, roles: ["patient", "caregiver"] },
  { href: "/analytics", labelKey: "analytics", icon: HeartPulse, roles: ["patient", "doctor", "caregiver"] },
  { href: "/medications", labelKey: "medications", icon: Pill, roles: ["patient", "doctor", "pharmacist", "caregiver"] },
  { href: "/consents", labelKey: "consents", icon: ShieldCheck, roles: ["patient", "doctor", "hospital_admin", "lab_staff", "pharmacist"] },
  { href: "/emergency", labelKey: "emergency", icon: QrCode, roles: ["patient"] },
  { href: "/family", labelKey: "family", icon: Users, roles: ["patient", "caregiver"] },
  { href: "/recovery", labelKey: "recovery", icon: ClipboardList, roles: ["patient", "doctor", "caregiver"] },
  { href: "/appointments", labelKey: "appointments", icon: CalendarCheck, roles: ["patient", "caregiver"] },
  { href: "/conflicts", labelKey: "conflicts", icon: AlertTriangle, roles: ["patient", "doctor"] },
  { href: "/expenses", labelKey: "expenses", icon: Receipt, roles: ["patient"] },
  { href: "/security", labelKey: "security", icon: ShieldAlert, roles: ["patient", "doctor", "hospital_admin", "lab_staff", "caregiver", "pharmacist", "platform_admin"] },
  { href: "/profile", labelKey: "profile", icon: Users, roles: ["patient", "doctor", "hospital_admin", "lab_staff", "caregiver", "pharmacist"] },
  { href: "/fhir", labelKey: "fhir", icon: Sparkles, roles: ["patient", "doctor", "hospital_admin", "lab_staff", "platform_admin"] },
  { href: "/doctor", labelKey: "doctorPortal", icon: Stethoscope, roles: ["doctor"] },
  { href: "/hospital", labelKey: "hospitalPortal", icon: Building2, roles: ["hospital_admin"] },
  { href: "/lab", labelKey: "labPortal", icon: FlaskConical, roles: ["lab_staff"] },
  { href: "/pharmacist", labelKey: "pharmacistPortal", icon: Pill, roles: ["pharmacist"] },
  { href: "/admin", labelKey: "adminPortal", icon: Settings, roles: ["platform_admin"] },
];

export function AppShell({ children, title }: { children: React.ReactNode; title?: string }) {
  const { user, logout, t, locale, setLocale, darkMode, toggleDarkMode, largeText, toggleLargeText, highContrast, toggleHighContrast } = useApp();
  const pathname = usePathname();
  const router = useRouter();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [searchQ, setSearchQ] = useState("");
  const [searchRes, setSearchRes] = useState<any | null>(null);

  const runSearch = async (val: string) => {
    setSearchQ(val);
    if (val.trim().length < 2 || user?.role !== "patient") {
      setSearchRes(null);
      return;
    }
    try {
      const r = await apiFetch<any>(`/patients/me/search?q=${encodeURIComponent(val.trim())}`);
      setSearchRes(r);
    } catch {
      setSearchRes(null);
    }
  };

  const items = NAV_ITEMS.filter((it) => !it.roles || (user && it.roles.includes(user.role)));

  const handleLogout = async () => {
    await logout();
    router.push("/");
  };

  return (
    <div className="flex min-h-screen flex-col bg-slate-50 dark:bg-slate-950">
      {/* Persistent synthetic demo notice */}
      <div className="bg-gradient-to-r from-teal-900 via-teal-800 to-blue-900 px-4 py-1.5 text-center text-xs font-medium text-teal-50 print:hidden">
        {t("demoBanner")}
      </div>

      <div className="flex flex-1">
        {/* Desktop Sidebar */}
        <aside
          className={`hidden border-r border-slate-200/80 bg-white transition-all duration-200 print:hidden dark:border-slate-800 dark:bg-slate-900 lg:flex lg:flex-col ${
            collapsed ? "w-20" : "w-64"
          }`}
        >
          <div className="flex h-16 items-center justify-between border-b border-slate-100 px-4 dark:border-slate-800">
            <Link href={user?.role === "patient" ? "/dashboard" : `/${user?.role === "hospital_admin" ? "hospital" : user?.role === "lab_staff" ? "lab" : user?.role === "platform_admin" ? "admin" : user?.role || ""}`} className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-teal-500 to-blue-600 text-white shadow-sm">
                <HeartPulse className="h-5 w-5" />
              </div>
              {!collapsed && (
                <div className="leading-tight">
                  <div className="text-xs font-bold leading-tight tracking-tight text-slate-900 dark:text-white">{t("appName")}</div>
                  <div className="text-[10px] font-medium uppercase tracking-wider text-teal-600 dark:text-teal-400">
                    {user?.role.replace("_", " ") || "Health OS"}
                  </div>
                </div>
              )}
            </Link>
            <button
              onClick={() => setCollapsed((c) => !c)}
              className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 dark:hover:bg-slate-800"
              aria-label="Toggle sidebar"
            >
              {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
            </button>
          </div>

          <nav className="flex-1 space-y-1 overflow-y-auto p-3" aria-label="Primary">
            {items.map((item) => {
              const Icon = item.icon;
              const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  title={t(item.labelKey)}
                  className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                    active
                      ? "bg-gradient-to-r from-teal-50 to-teal-50/40 text-teal-800 ring-1 ring-teal-500/15 dark:from-teal-950/80 dark:to-teal-950/30 dark:text-teal-200"
                      : "text-slate-600 hover:bg-slate-100/80 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800/80 dark:hover:text-slate-100"
                  }`}
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  {!collapsed && <span className="truncate">{t(item.labelKey)}</span>}
                </Link>
              );
            })}
          </nav>

          <div className="border-t border-slate-100 p-3 dark:border-slate-800">
            {user && !collapsed && (
              <div className="mb-2 rounded-xl bg-slate-50 px-3 py-2 dark:bg-slate-800/60">
                <div className="truncate text-xs font-semibold text-slate-900 dark:text-white">{user.full_name}</div>
                <div className="truncate text-[11px] text-slate-500 dark:text-slate-400">
                  {user.medical_id || user.email}
                </div>
              </div>
            )}
            <button
              onClick={handleLogout}
              className="flex w-full items-center justify-center gap-2 rounded-xl px-3 py-2 text-sm font-medium text-rose-600 transition hover:bg-rose-50 dark:text-rose-400 dark:hover:bg-rose-950/40"
            >
              <LogOut className="h-4 w-4" />
              {!collapsed && <span>{t("signOut")}</span>}
            </button>
          </div>
        </aside>

        {/* Mobile drawer */}
        {mobileOpen && (
          <div className="fixed inset-0 z-50 flex lg:hidden">
            <div className="fixed inset-0 bg-slate-900/50" onClick={() => setMobileOpen(false)} />
            <div className="relative z-10 flex w-72 flex-col bg-white dark:bg-slate-900">
              <div className="flex h-16 items-center justify-between border-b border-slate-200 px-4 dark:border-slate-800">
                <span className="text-sm font-bold text-slate-900 dark:text-white">{t("appName")}</span>
                <button onClick={() => setMobileOpen(false)} className="rounded-lg p-1.5 text-slate-500" aria-label="Close menu">
                  <X className="h-5 w-5" />
                </button>
              </div>
              <nav className="flex-1 space-y-1 overflow-y-auto p-3">
                {items.map((item) => {
                  const Icon = item.icon;
                  const active = pathname === item.href;
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      onClick={() => setMobileOpen(false)}
                      className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium ${
                        active ? "bg-teal-50 text-teal-700 dark:bg-teal-950/60 dark:text-teal-300" : "text-slate-600 dark:text-slate-300"
                      }`}
                    >
                      <Icon className="h-4 w-4" />
                      <span>{t(item.labelKey)}</span>
                    </Link>
                  );
                })}
              </nav>
            </div>
          </div>
        )}

        {/* Main Content */}
        <div className="flex flex-1 flex-col min-w-0">
          <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-200 bg-white/90 px-4 backdrop-blur dark:border-slate-800 dark:bg-slate-900/90 lg:px-6">
            <div className="flex items-center gap-3">
              <button
                onClick={() => setMobileOpen(true)}
                className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden dark:text-slate-300 dark:hover:bg-slate-800"
                aria-label="Open menu"
              >
                <Menu className="h-5 w-5" />
              </button>
              <h1 className="truncate text-lg font-bold tracking-tight text-slate-900 dark:text-white">
                {title || t("appName")}
              </h1>
            </div>

            <div className="flex items-center gap-1.5 sm:gap-2">
              {user?.role === "patient" && (
                <div className="relative hidden md:block">
                  <Search className="absolute left-2.5 top-2.5 h-3.5 w-3.5 text-slate-400" />
                  <input
                    type="search"
                    value={searchQ}
                    onChange={(e) => runSearch(e.target.value)}
                    placeholder={t("searchPlaceholder")}
                    aria-label="Global medical record search"
                    className="w-56 rounded-lg border border-slate-200 bg-slate-50 py-1.5 pl-8 pr-3 text-xs focus:border-teal-500 focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-800"
                  />
                  {searchRes && (
                    <div className="absolute right-0 top-10 z-50 w-80 rounded-xl border border-slate-200 bg-white p-3 text-xs shadow-xl dark:border-slate-700 dark:bg-slate-900">
                      <div className="mb-1.5 flex justify-between font-bold text-slate-500">
                        <span>{t("searchResults")}</span>
                        <button onClick={() => { setSearchQ(""); setSearchRes(null); }}>{t("close")}</button>
                      </div>
                      {(searchRes.documents?.length || 0) + (searchRes.medications?.length || 0) + (searchRes.labs?.length || 0) === 0 ? (
                        <div className="py-2 text-slate-500">{t("noMatches")}</div>
                      ) : (
                        <div className="space-y-1.5 max-h-64 overflow-auto">
                          {searchRes.documents?.map((d: any) => (
                            <Link key={d.id} href="/records" onClick={() => setSearchRes(null)} className="block rounded-lg px-2 py-1.5 hover:bg-slate-50 dark:hover:bg-slate-800">
                              <span className="font-semibold">{d.title}</span> <span className="text-slate-400">({d.category})</span>
                            </Link>
                          ))}
                          {searchRes.medications?.map((m: any) => (
                            <Link key={m.id} href="/medications" onClick={() => setSearchRes(null)} className="block rounded-lg px-2 py-1.5 hover:bg-slate-50 dark:hover:bg-slate-800">
                              <span className="font-semibold">Rx: {m.medicine_name}</span> <span className="text-slate-400">{m.dosage}</span>
                            </Link>
                          ))}
                          {searchRes.labs?.slice(0, 3).map((l: any) => (
                            <Link key={l.id} href="/analytics" onClick={() => setSearchRes(null)} className="block rounded-lg px-2 py-1.5 hover:bg-slate-50 dark:hover:bg-slate-800">
                              <span className="font-semibold">{l.test_name}:</span> {l.value} {l.unit}
                            </Link>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}
              <select
                value={locale}
                onChange={(e) => setLocale(e.target.value as Locale)}
                aria-label="Select language"
                className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
              >
                <option value="en">EN</option>
                <option value="hi">हिंदी</option>
                <option value="te">తెలుగు</option>
              </select>

              <button
                onClick={toggleLargeText}
                title="Toggle large text"
                aria-label="Toggle large text"
                className={`rounded-lg p-2 text-slate-500 transition hover:bg-slate-100 dark:hover:bg-slate-800 ${
                  largeText ? "bg-teal-50 text-teal-700 dark:bg-teal-950 dark:text-teal-300" : ""
                }`}
              >
                <Type className="h-4 w-4" />
              </button>

              <button
                onClick={toggleHighContrast}
                title="Toggle high contrast"
                aria-label="Toggle high contrast"
                className={`rounded-lg p-2 text-slate-500 transition hover:bg-slate-100 dark:hover:bg-slate-800 ${
                  highContrast ? "bg-teal-50 text-teal-700 dark:bg-teal-950 dark:text-teal-300" : ""
                }`}
              >
                <Contrast className="h-4 w-4" />
              </button>

              <button
                onClick={toggleDarkMode}
                title="Toggle theme"
                aria-label="Toggle theme"
                className="rounded-lg p-2 text-slate-500 transition hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
              >
                {darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
              </button>

              <Link
                href="/notifications"
                className="rounded-lg p-2 text-slate-500 transition hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
                aria-label="Notifications"
              >
                <Bell className="h-4 w-4" />
              </Link>
            </div>
          </header>

          <main className="mx-auto w-full max-w-7xl flex-1 p-4 pb-24 lg:p-6 lg:pb-10">
            {children}
          </main>

          {/* Mobile bottom nav */}
          <nav className="fixed bottom-0 left-0 right-0 z-30 flex items-center justify-around border-t border-slate-200 bg-white py-2 dark:border-slate-800 dark:bg-slate-900 lg:hidden">
            {[
              { href: "/dashboard", label: t("navHome"), icon: LayoutDashboard },
              { href: "/records", label: t("navRecords"), icon: FileText },
              { href: "/passport", label: t("navPassport"), icon: FileHeart },
              { href: "/consents", label: t("navConsent"), icon: ShieldCheck },
              { href: "/emergency", label: t("navSos"), icon: QrCode },
            ].map((m) => {
              const Icon = m.icon;
              const active = pathname === m.href;
              return (
                <Link
                  key={m.href}
                  href={m.href}
                  className={`flex flex-col items-center gap-0.5 text-[11px] font-medium ${
                    active ? "text-teal-600 dark:text-teal-400" : "text-slate-500 dark:text-slate-400"
                  }`}
                >
                  <Icon className="h-5 w-5" />
                  <span>{m.label}</span>
                </Link>
              );
            })}
          </nav>
        </div>
      </div>
    </div>
  );
}
