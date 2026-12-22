"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  Activity,
  ArrowRight,
  Building2,
  CheckCircle2,
  FileHeart,
  FileSearch,
  HeartPulse,
  Lock,
  QrCode,
  ShieldCheck,
  Sparkles,
  Stethoscope,
  Users,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useApp } from "@/components/providers";

export function PublicLanding() {
  const { showToast, t, locale, setLocale } = useApp();
  const [contact, setContact] = useState({ name: "", email: "", subject: "", message: "" });
  const [sending, setSending] = useState(false);

  const handleContact = async (e: React.FormEvent) => {
    e.preventDefault();
    setSending(true);
    try {
      await apiFetch("/public/contact", {
        method: "POST",
        body: JSON.stringify(contact),
      });
      showToast("Inquiry submitted to Medical Report Storage System demo support queue.", "success");
      setContact({ name: "", email: "", subject: "", message: "" });
    } catch (err: any) {
      showToast(err.message || "Could not submit form", "error");
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="min-h-screen bg-white text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      <div className="bg-gradient-to-r from-teal-900 via-teal-800 to-blue-900 px-4 py-1.5 text-center text-xs font-medium text-teal-50 print:hidden">
        {t("demoBanner")}
      </div>

      {/* Navbar */}
      <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/90 backdrop-blur dark:border-slate-800 dark:bg-slate-950/90">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-teal-500 to-blue-600 text-white">
              <HeartPulse className="h-5 w-5" />
            </div>
            <span className="text-base font-bold tracking-tight">{t("appName")}</span>
          </div>
          <nav className="hidden items-center gap-6 text-sm font-medium text-slate-600 dark:text-slate-300 md:flex">
            <a href="#how-it-works" className="hover:text-teal-600">{t("navHowItWorks")}</a>
            <a href="#features" className="hover:text-teal-600">{t("navFeatures")}</a>
            <a href="#security" className="hover:text-teal-600">{t("navSecurity")}</a>
            <a href="#faq" className="hover:text-teal-600">{t("navFaq")}</a>
            <a href="#contact" className="hover:text-teal-600">{t("navContact")}</a>
          </nav>
          <div className="flex items-center gap-2">
            <select
              value={locale}
              onChange={(e) => setLocale(e.target.value as any)}
              aria-label="Language"
              className="rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-xs font-medium dark:border-slate-700 dark:bg-slate-900"
            >
              <option value="en">EN</option>
              <option value="hi">हिंदी</option>
              <option value="te">తెలుగు</option>
            </select>
            <Link href="/auth?mode=login" className="mb-btn-secondary py-2">
              {t("signIn")}
            </Link>
            <Link href="/auth?mode=register" className="mb-btn-primary py-2">
              {t("register")}
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden border-b border-slate-100 bg-gradient-to-b from-teal-50/80 via-white to-white py-20 dark:border-slate-800 dark:from-teal-950/30 dark:via-slate-950 dark:to-slate-950 sm:py-24">
        <div className="mb-grid-bg pointer-events-none absolute inset-0 [mask-image:radial-gradient(ellipse_at_center,black_40%,transparent_80%)]" />
        <div className="pointer-events-none absolute -top-24 right-0 h-80 w-80 rounded-full bg-teal-300/20 blur-3xl dark:bg-teal-600/10" />
        <div className="pointer-events-none absolute bottom-0 left-10 h-64 w-64 rounded-full bg-blue-300/20 blur-3xl dark:bg-blue-600/10" />
        <div className="relative mx-auto grid max-w-7xl items-center gap-12 px-4 sm:px-6 lg:grid-cols-2">
          <div>
            <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-teal-200 bg-teal-50 px-3 py-1 text-xs font-semibold text-teal-800 dark:border-teal-800 dark:bg-teal-950/60 dark:text-teal-300">
              <Sparkles className="h-3.5 w-3.5" />
              {t("heroBadge")}
            </div>
            <h1 className="text-4xl font-extrabold tracking-tight text-slate-900 dark:text-white sm:text-5xl">
              {t("heroTitle1")} <span className="text-teal-600 dark:text-teal-400">{t("heroTitle2")}</span>
            </h1>
            <p className="mt-5 max-w-xl text-lg leading-relaxed text-slate-600 dark:text-slate-300">
              {t("heroDesc")}
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link href="/auth?mode=register" className="mb-btn-primary px-6 py-3 text-base">
                {t("getStarted")} <ArrowRight className="h-4 w-4" />
              </Link>
              <Link href="/auth?mode=login" className="mb-btn-secondary px-6 py-3 text-base">
                {t("tryDemo")}
              </Link>
            </div>
            <p className="mt-4 text-xs text-slate-500">
              {t("heroDisclaimer")}
            </p>
          </div>

          <div className="rounded-3xl border border-slate-200/90 bg-white/95 p-6 shadow-2xl shadow-slate-900/5 ring-1 ring-slate-900/5 backdrop-blur dark:border-slate-800 dark:bg-slate-900/95 dark:ring-white/5">
            <div className="flex items-center justify-between border-b border-slate-100 pb-4 dark:border-slate-800">
              <div>
                <div className="text-xs font-semibold uppercase tracking-wider text-teal-600">AI Health Passport Preview</div>
                <div className="text-lg font-bold">Ananya Rao • MB-ANNY-2026</div>
              </div>
              <span className="mb-badge bg-emerald-50 text-emerald-700 border border-emerald-200">
                <CheckCircle2 className="h-3.5 w-3.5" /> Source-Linked
              </span>
            </div>
            <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
              <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-800/70">
                <div className="text-xs text-slate-500">Blood Group (Lab Verified)</div>
                <div className="mt-0.5 text-lg font-bold text-slate-900 dark:text-white">B+</div>
              </div>
              <div className="rounded-xl bg-rose-50 p-3 dark:bg-rose-950/40">
                <div className="text-xs text-rose-600 dark:text-rose-300">Severe Allergy Alert</div>
                <div className="mt-0.5 text-lg font-bold text-rose-800 dark:text-rose-200">Penicillin</div>
              </div>
            </div>
            <div className="mt-4 space-y-2 text-xs">
              <div className="flex items-center justify-between rounded-xl border border-slate-100 px-3 py-2 dark:border-slate-800">
                <span className="font-medium">HbA1c (Kaveri Diagnostics → Oct 2026)</span>
                <span className="font-bold text-teal-600">5.9%</span>
              </div>
              <div className="flex items-center justify-between rounded-xl border border-slate-100 px-3 py-2 dark:border-slate-800">
                <span className="font-medium">HbA1c (Deccan Care → Jun 2026)</span>
                <span className="font-bold text-slate-600 dark:text-slate-300">6.4%</span>
              </div>
              <div className="flex items-center justify-between rounded-xl border border-amber-200 bg-amber-50/70 px-3 py-2 dark:border-amber-900 dark:bg-amber-950/30">
                <span className="font-medium text-amber-800 dark:text-amber-200">Cross-hospital reconciliation alert</span>
                <span className="font-semibold text-amber-700 dark:text-amber-300">2 Metformin entries</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* How it works */}
      <section id="how-it-works" className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <div className="text-center">
          <h2 className="text-3xl font-bold tracking-tight">{t("howItWorksTitle")}</h2>
          <p className="mt-2 text-slate-600 dark:text-slate-400">{t("howItWorksSub")}</p>
        </div>
        <div className="mt-10 grid gap-6 md:grid-cols-4">
          {[
            { step: "01", title: "Private Upload", desc: "Upload PDFs or images from any hospital or lab. Files are validated, malware-checked, and stored privately." },
            { step: "02", title: "OCR & Review", desc: "Automated extraction flags lab values, medicines, and dates with uncertain fields held for human confirmation." },
            { step: "03", title: "Connected Insights", desc: "Historical labs compare across hospitals with unit normalization, source links, and conflict detection." },
            { step: "04", title: "Consent-Based Sharing", desc: "Approve time-limited, category-scoped access for doctors. Revoke instantly and monitor every view." },
          ].map((it) => (
            <div key={it.step} className="mb-card-interactive relative">
              <div className="inline-flex rounded-full bg-teal-50 px-2.5 py-0.5 text-[11px] font-bold tracking-widest text-teal-700 dark:bg-teal-950/60 dark:text-teal-300">STEP {it.step}</div>
              <h3 className="mt-2 text-base font-bold">{it.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-400">{it.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Features */}
      <section id="features" className="border-y border-slate-100 bg-slate-50/70 py-16 dark:border-slate-800 dark:bg-slate-900/40">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <h2 className="text-center text-3xl font-bold tracking-tight">{t("stakeholdersTitle")}</h2>
          <div className="mt-10 grid gap-6 md:grid-cols-3">
            {[
              { icon: FileHeart, title: "AI Health Passport", desc: "Structured medical summary with exact source-document citations, clinician review, and printable export." },
              { icon: QrCode, title: "Emergency Medical QR Card", desc: "Revocable, rate-limited QR showing only patient-approved emergency fields — never your entire history." },
              { icon: FileSearch, title: "OCR & Conflict Detection", desc: "Flags duplicate documents, inconsistent lab units, contradictory allergies, and cross-hospital prescriptions." },
              { icon: Stethoscope, title: "Doctor Portal", desc: "Consent-gated patient access, AI passport review, encounter authoring, and discharge planning." },
              { icon: Building2, title: "Hospital & Lab Portals", desc: "Strict tenant isolation for hospitals plus verified lab report delivery with patient notifications." },
              { icon: Users, title: "Family Health Vault", desc: "Separate timelines for parents, children, and dependents with guardian authorization workflows." },
            ].map((f) => {
              const Icon = f.icon;
              return (
                <div key={f.title} className="mb-card-interactive">
                  <div className="mb-3 inline-flex rounded-xl bg-gradient-to-br from-teal-50 to-blue-50 p-2.5 text-teal-600 ring-1 ring-teal-500/10 dark:from-teal-950/60 dark:to-blue-950/40 dark:text-teal-300">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="text-base font-bold">{f.title}</h3>
                  <p className="mt-1.5 text-sm text-slate-600 dark:text-slate-400">{f.desc}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Security */}
      <section id="security" className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <div className="grid gap-8 lg:grid-cols-2 lg:items-center">
          <div>
            <div className="inline-flex items-center gap-2 text-sm font-semibold text-teal-600">
              <ShieldCheck className="h-4 w-4" /> Security by Architecture
            </div>
            <h2 className="mt-2 text-3xl font-bold tracking-tight">Deny-by-Default Authorization on Every Endpoint</h2>
            <p className="mt-3 text-slate-600 dark:text-slate-400">
              Engineered using OWASP ASVS, OWASP API Security, and OWASP MASVS guidance. Even platform administrators cannot access patient clinical contents without authorization.
            </p>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            {[
              { icon: Lock, label: "Argon2id + Rotating JWT + TOTP MFA" },
              { icon: ShieldCheck, label: "Record & Category-Level Consent Grants" },
              { icon: Activity, label: "Immutable Access Audit Logging" },
              { icon: Sparkles, label: "Prompt-Injection Sanitized AI RAG" },
            ].map((s) => {
              const Icon = s.icon;
              return (
                <div key={s.label} className="flex items-center gap-3 rounded-xl border border-slate-200 bg-white p-4 text-sm font-medium dark:border-slate-800 dark:bg-slate-900">
                  <Icon className="h-5 w-5 shrink-0 text-teal-600" />
                  <span>{s.label}</span>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* FAQ */}
      <section id="faq" className="border-t border-slate-100 bg-slate-50/70 py-16 dark:border-slate-800 dark:bg-slate-900/40">
        <div className="mx-auto max-w-4xl px-4 sm:px-6">
          <h2 className="text-center text-3xl font-bold tracking-tight">{t("faqTitle")}</h2>
          <div className="mt-8 space-y-4">
            {[
              { q: "Is Medical Report Storage System officially certified under ABDM or DPDP Act 2023?", a: "No. Medical Report Storage System is a production-oriented engineering foundation designed with HL7 FHIR R4 and ABDM-ready sandbox adapters. Legal compliance review, NHA onboarding, clinical validation, and security audits are required before production healthcare use." },
              { q: "Can doctors or admins view my medical records automatically?", a: "No. Every sensitive backend endpoint enforces deny-by-default patient ownership, active non-expired consent grants, or logged emergency break-glass access with justification." },
              { q: "Does the AI diagnose diseases or prescribe medicines?", a: "Never. AI summaries and chat answers cite strictly authorized source documents and explicitly state uncertainties. Always consult a qualified doctor." },
            ].map((item) => (
              <div key={item.q} className="mb-card">
                <h3 className="text-sm font-bold">{item.q}</h3>
                <p className="mt-1.5 text-sm text-slate-600 dark:text-slate-400">{item.a}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Contact */}
      <section id="contact" className="mx-auto max-w-3xl px-4 py-16 sm:px-6">
        <h2 className="text-center text-3xl font-bold tracking-tight">{t("contactTitle")}</h2>
        <form onSubmit={handleContact} className="mb-card mt-8 space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <input required className="mb-input" placeholder="Your name" value={contact.name} onChange={(e) => setContact({ ...contact, name: e.target.value })} />
            <input required type="email" className="mb-input" placeholder="Email address" value={contact.email} onChange={(e) => setContact({ ...contact, email: e.target.value })} />
          </div>
          <input required className="mb-input" placeholder="Subject" value={contact.subject} onChange={(e) => setContact({ ...contact, subject: e.target.value })} />
          <textarea required rows={4} className="mb-input" placeholder="How can we help?" value={contact.message} onChange={(e) => setContact({ ...contact, message: e.target.value })} />
          <button disabled={sending} type="submit" className="mb-btn-primary w-full">
            {sending ? t("sending") : t("sendMessage")}
          </button>
        </form>
      </section>

      <footer className="border-t border-slate-200 py-8 text-center text-xs text-slate-500 dark:border-slate-800">
        <p>© 2026 Medical Report Storage System (Synthetic Development Prototype).</p>
        <div className="mt-2 flex justify-center gap-4">
          <Link href="/privacy" className="hover:text-teal-600 hover:underline">Privacy Policy (Draft)</Link>
          <Link href="/terms" className="hover:text-teal-600 hover:underline">Terms of Service (Draft)</Link>
        </div>
      </footer>
    </div>
  );
}
