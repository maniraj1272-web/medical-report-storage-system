"use client";

import React, { Suspense, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { Eye, EyeOff, HeartPulse, ShieldCheck } from "lucide-react";
import { useApp } from "@/components/providers";

const DEMO_ACCOUNTS = [
  { label: "Patient (Ananya)", email: "ananya.rao@demo.medibridge.in", role: "patient" },
  { label: "Doctor (Dr. Arjun)", email: "dr.arjun.mehta@demo.medibridge.in", role: "doctor" },
  { label: "Hospital Admin", email: "admin.deccan@demo.medibridge.in", role: "hospital_admin" },
  { label: "Lab Staff (Kaveri)", email: "lab.kaveri@demo.medibridge.in", role: "lab_staff" },
  { label: "Caregiver (Ravi)", email: "ravi.rao@demo.medibridge.in", role: "caregiver" },
  { label: "Pharmacist (Sita)", email: "pharma.sita@demo.medibridge.in", role: "pharmacist" },
  { label: "Platform Admin", email: "sysadmin@demo.medibridge.in", role: "platform_admin" },
];

function routeForRole(role: string): string {
  switch (role) {
    case "doctor":
      return "/doctor";
    case "hospital_admin":
      return "/hospital";
    case "lab_staff":
      return "/lab";
    case "pharmacist":
      return "/pharmacist";
    case "platform_admin":
      return "/admin";
    default:
      return "/dashboard";
  }
}

function AuthInner() {
  const sp = useSearchParams();
  const initialMode = sp.get("mode") === "register" ? "register" : "login";
  const [mode, setMode] = useState<"login" | "register">(initialMode);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [totp, setTotp] = useState("");
  const [needMfa, setNeedMfa] = useState(false);
  const [fullName, setFullName] = useState("");
  const [role, setRole] = useState("patient");
  const [bloodGroup, setBloodGroup] = useState("B+");
  const [orgName, setOrgName] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const { login, register, t, locale, setLocale } = useApp();
  const router = useRouter();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      if (mode === "login") {
        const u = await login(email, password, needMfa ? totp : undefined);
        router.push(routeForRole(u.role));
      } else {
        const u = await register({
          email,
          password,
          full_name: fullName,
          role,
          blood_group: role === "patient" ? bloodGroup : undefined,
          organization_name: orgName || undefined,
        });
        router.push(routeForRole(u.role));
      }
    } catch (err: any) {
      const msg = err.message || "Authentication failed";
      if (msg.includes("MFA_REQUIRED")) setNeedMfa(true);
      setError(msg);
    } finally {
      setSubmitting(false);
    }
  };

  const quickLogin = async (demoEmail: string) => {
    setError("");
    setSubmitting(true);
    try {
      const u = await login(demoEmail, "MediBridge@2026!");
      router.push(routeForRole(u.role));
    } catch (err: any) {
      setError(err.message || "Demo login failed. Ensure backend is seeded.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="relative flex min-h-screen flex-col items-center justify-center overflow-hidden bg-gradient-to-b from-teal-50/70 via-slate-50 to-slate-100/70 px-4 py-12 dark:from-slate-950 dark:via-slate-950 dark:to-teal-950/20">
      <div className="mb-grid-bg pointer-events-none absolute inset-0 [mask-image:radial-gradient(ellipse_at_center,black_30%,transparent_75%)]" />
      <Link href="/" className="relative mb-6 flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-teal-500 to-blue-600 text-white shadow-sm">
          <HeartPulse className="h-6 w-6" />
        </div>
        <div>
          <div className="text-lg font-bold tracking-tight text-slate-900 dark:text-white">{t("appName")}</div>
          <div className="text-[11px] font-medium text-teal-600 dark:text-teal-400">{t("tagline")}</div>
        </div>
      </Link>

      <div className="mb-4">
        <select
          value={locale}
          onChange={(e) => setLocale(e.target.value as any)}
          aria-label="Language"
          className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium dark:border-slate-700 dark:bg-slate-900"
        >
          <option value="en">English (EN)</option>
          <option value="hi">हिंदी (HI)</option>
          <option value="te">తెలుగు (TE)</option>
        </select>
      </div>

      <div className="relative grid w-full max-w-4xl gap-6 lg:grid-cols-5">
        <div className="mb-card lg:col-span-3">
          <div className="mb-5 flex rounded-xl bg-slate-100 p-1 dark:bg-slate-800">
            <button
              type="button"
              onClick={() => { setMode("login"); setError(""); }}
              className={`flex-1 rounded-lg py-2 text-sm font-semibold transition ${
                mode === "login" ? "bg-white text-slate-900 shadow-sm dark:bg-slate-900 dark:text-white" : "text-slate-500"
              }`}
            >
              {t("signIn")}
            </button>
            <button
              type="button"
              onClick={() => { setMode("register"); setError(""); }}
              className={`flex-1 rounded-lg py-2 text-sm font-semibold transition ${
                mode === "register" ? "bg-white text-slate-900 shadow-sm dark:bg-slate-900 dark:text-white" : "text-slate-500"
              }`}
            >
              {t("register")}
            </button>
          </div>

          {error && (
            <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700 dark:border-rose-800 dark:bg-rose-950/40 dark:text-rose-300">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === "register" && (
              <>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">{t("fullNameLabel")}</label>
                  <input required className="mb-input" value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="e.g. Aarav Kumar" />
                </div>
                <div className="grid gap-3 sm:grid-cols-2">
                  <div>
                    <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">{t("roleLabel")}</label>
                    <select className="mb-input" value={role} onChange={(e) => setRole(e.target.value)}>
                      <option value="patient">Patient</option>
                      <option value="doctor">Doctor</option>
                      <option value="hospital_admin">Hospital Administrator</option>
                      <option value="lab_staff">Diagnostic Lab Staff</option>
                      <option value="caregiver">Authorized Caregiver</option>
                      <option value="pharmacist">Pharmacist</option>
                    </select>
                  </div>
                  {role === "patient" ? (
                    <div>
                      <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">Blood Group (self-reported)</label>
                      <select className="mb-input" value={bloodGroup} onChange={(e) => setBloodGroup(e.target.value)}>
                        {["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"].map((bg) => (
                          <option key={bg} value={bg}>{bg}</option>
                        ))}
                      </select>
                    </div>
                  ) : (
                    <div>
                      <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">Organization / Hospital</label>
                      <input className="mb-input" value={orgName} onChange={(e) => setOrgName(e.target.value)} placeholder="Optional" />
                    </div>
                  )}
                </div>
              </>
            )}

            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">{t("emailLabel")}</label>
              <input required type="email" className="mb-input" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" />
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">{t("passwordLabel")}</label>
              <div className="relative">
                <input required type={showPw ? "text" : "password"} className="mb-input pr-10" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Minimum 10 characters with symbols" />
                <button
                  type="button"
                  onClick={() => setShowPw((v) => !v)}
                  aria-label={showPw ? "Hide password" : "Show password"}
                  className="absolute right-2.5 top-2.5 rounded-lg p-1 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
                >
                  {showPw ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>

            {needMfa && mode === "login" && (
              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">6-digit Authenticator Code (MFA)</label>
                <input required className="mb-input" value={totp} onChange={(e) => setTotp(e.target.value)} placeholder="123456" />
              </div>
            )}

            <button disabled={submitting} type="submit" className="mb-btn-primary w-full">
              {submitting ? t("authenticating") : mode === "login" ? t("signInSecurely") : t("register")}
            </button>
          </form>
        </div>

        <div className="mb-card lg:col-span-2">
          <div className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
            <ShieldCheck className="h-4 w-4 text-teal-600" />
            {t("demoAccountsTitle")}
          </div>
          <p className="mt-1 text-xs text-slate-500">
            {t("demoAccountsHint")} <code className="rounded bg-slate-100 px-1 py-0.5 dark:bg-slate-800">MediBridge@2026!</code>)
          </p>
          <div className="mt-4 space-y-2">
            {DEMO_ACCOUNTS.map((acc) => (
              <button
                key={acc.email}
                disabled={submitting}
                onClick={() => quickLogin(acc.email)}
                className="flex w-full items-center justify-between rounded-xl border border-slate-200 px-3 py-2.5 text-left text-xs transition hover:border-teal-400 hover:bg-teal-50/50 dark:border-slate-700 dark:hover:bg-teal-950/30"
              >
                <span className="font-semibold text-slate-800 dark:text-slate-100">{acc.label}</span>
                <span className="rounded-md bg-slate-100 px-2 py-0.5 text-[10px] font-medium uppercase text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                  {acc.role.replace("_", " ")}
                </span>
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

export default function AuthPage() {
  return (
    <Suspense fallback={<div className="flex min-h-screen items-center justify-center text-sm text-slate-500">Loading...</div>}>
      <AuthInner />
    </Suspense>
  );
}
