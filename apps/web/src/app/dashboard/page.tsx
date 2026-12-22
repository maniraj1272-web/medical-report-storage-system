"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  AlertTriangle,
  Bot,
  CalendarCheck,
  FileHeart,
  FileText,
  Pill,
  QrCode,
  ShieldCheck,
  Upload,
} from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useApp } from "@/components/providers";
import { apiFetch, formatVerificationLabel, verificationBadgeClass } from "@/lib/api";

export default function PatientDashboardPage() {
  const { t, user } = useApp();
  const { data, isLoading, error } = useQuery({
    queryKey: ["patient-dashboard"],
    queryFn: () => apiFetch("/patients/me/dashboard"),
    enabled: !!user,
  });

  if (isLoading) {
    return (
      <AppShell title={t("dashboard")}>
        <div className="grid gap-4 md:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-28 animate-pulse rounded-2xl bg-slate-200 dark:bg-slate-800" />
          ))}
        </div>
      </AppShell>
    );
  }

  if (error || !data) {
    return (
      <AppShell title={t("dashboard")}>
        <div className="mb-card border-amber-200 bg-amber-50 dark:bg-amber-950/30">
          <p className="text-sm font-medium text-amber-800 dark:text-amber-200">
            {(error as Error)?.message || "Sign in with a Patient account to view your personal health dashboard."}
          </p>
          <Link href="/auth?mode=login" className="mb-btn-primary mt-3">Go to Sign in</Link>
        </div>
      </AppShell>
    );
  }

  const p = data.patient;
  const s = data.stats;

  return (
    <AppShell title={t("dashboard")}>
      {/* Top Patient Identity Hero */}
      <div className="relative mb-6 flex flex-wrap items-center justify-between gap-4 overflow-hidden rounded-3xl bg-gradient-to-br from-teal-700 via-teal-600 to-blue-700 p-6 text-white shadow-xl shadow-teal-900/15 sm:p-7">
        <div className="pointer-events-none absolute -right-12 -top-12 h-48 w-48 rounded-full bg-white/10 blur-2xl" />
        <div className="pointer-events-none absolute -bottom-16 left-1/3 h-40 w-40 rounded-full bg-cyan-300/15 blur-2xl" />
        <div className="relative">
          <div className="flex flex-wrap items-center gap-2 text-xs font-medium text-teal-100">
            <span className="rounded-full bg-white/15 px-2.5 py-0.5">{t("medicalId")}: {p.medical_id}</span>
            <span className="rounded-full bg-white/15 px-2.5 py-0.5">
              {t("bloodGroup")}: {p.blood_group || "—"} ({formatVerificationLabel(p.blood_group_status)})
            </span>
          </div>
          <h2 className="mt-2 text-2xl font-bold tracking-tight">{t("welcome")}, {p.full_name}</h2>
          <p className="mt-1 text-sm text-teal-100">
            {t("emergencyContact")}: {p.emergency_contact_name || "—"} {p.emergency_contact_phone ? `• ${p.emergency_contact_phone}` : ""}
          </p>
        </div>
        <div className="relative flex flex-wrap gap-2">
          <Link href="/records" className="inline-flex items-center gap-2 rounded-xl bg-white px-4 py-2.5 text-sm font-semibold text-teal-800 shadow-sm hover:bg-teal-50">
            <Upload className="h-4 w-4" /> {t("uploadRecord")}
          </Link>
          <Link href="/emergency" className="inline-flex items-center gap-2 rounded-xl bg-white/15 px-4 py-2.5 text-sm font-semibold text-white hover:bg-white/25">
            <QrCode className="h-4 w-4" /> {t("emergency")}
          </Link>
        </div>
      </div>

      {/* KPI Row */}
      <div className="mb-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: t("totalRecords"), value: s.total_documents, icon: FileText, href: "/records", color: "text-teal-600 bg-teal-50 dark:bg-teal-950/60" },
          { label: t("activeMedications"), value: s.active_medications, icon: Pill, href: "/medications", color: "text-blue-600 bg-blue-50 dark:bg-blue-950/60" },
          { label: t("knownAllergies"), value: s.allergies_count, icon: AlertTriangle, href: "/passport", color: "text-rose-600 bg-rose-50 dark:bg-rose-950/60" },
          { label: t("pendingRequests"), value: s.pending_consent_requests, icon: ShieldCheck, href: "/consents", color: "text-amber-600 bg-amber-50 dark:bg-amber-950/60" },
        ].map((k) => {
          const Icon = k.icon;
          return (
            <Link key={k.label} href={k.href} className="mb-card-interactive flex items-center justify-between">
              <div>
                <div className="text-xs font-medium text-slate-500 dark:text-slate-400">{k.label}</div>
                <div className="mt-1.5 text-3xl font-extrabold tabular-nums tracking-tight text-slate-900 dark:text-white">{k.value}</div>
              </div>
              <div className={`rounded-2xl p-3.5 ${k.color}`}>
                <Icon className="h-5 w-5" />
              </div>
            </Link>
          );
        })}
      </div>

      {/* Main Grid */}
      <div className="grid gap-6 lg:grid-cols-3">
        {/* Left 2 columns */}
        <div className="space-y-6 lg:col-span-2">
          {/* AI Health Passport Callout */}
          <div className="mb-card border-teal-200/80 bg-gradient-to-br from-teal-50/60 to-white dark:border-teal-900 dark:from-teal-950/30 dark:to-slate-900">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2 text-sm font-bold text-teal-700 dark:text-teal-300">
                  <FileHeart className="h-4 w-4" /> {t("aiPassportTitle")}
                </div>
                <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">
                  {data.ai_summary_preview
                    ? `Last generated from ${data.ai_summary_preview.authorized_document_count} authorized documents • Status: ${formatVerificationLabel(data.ai_summary_preview.verification_status)}`
                    : "Generate a structured, source-cited health summary from your authorized records."}
                </p>
              </div>
              <div className="flex gap-2">
                <Link href="/passport" className="mb-btn-primary py-2 text-xs">{t("viewPassport")}</Link>
                <Link href="/assistant" className="mb-btn-secondary py-2 text-xs">
                  <Bot className="h-3.5 w-3.5" /> {t("askAi")}
                </Link>
              </div>
            </div>
          </div>

          {/* Recent Lab Results */}
          <div className="mb-card">
            <div className="mb-3 flex items-center justify-between">
              <h3 className="text-sm font-bold">{t("recentLabs")}</h3>
              <Link href="/analytics" className="text-xs font-semibold text-teal-600 hover:underline">{t("compareTrends")}</Link>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-100 text-xs text-slate-500 dark:border-slate-800">
                  <tr>
                    <th className="py-2 pr-3">{t("colTest")}</th>
                    <th className="py-2 pr-3">{t("colResult")}</th>
                    <th className="py-2 pr-3">{t("colReference")}</th>
                    <th className="py-2 pr-3">{t("colSource")}</th>
                    <th className="py-2">{t("colStatus")}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {data.recent_labs.slice(0, 6).map((l: any) => (
                    <tr key={l.id}>
                      <td className="py-2.5 pr-3 font-medium">{l.test_name}</td>
                      <td className="py-2.5 pr-3 font-bold text-slate-900 dark:text-white">{l.value} {l.unit}</td>
                      <td className="py-2.5 pr-3 text-xs text-slate-500">{l.reference_range_text || "—"}</td>
                      <td className="py-2.5 pr-3 text-xs text-slate-500">{l.source_hospital}</td>
                      <td className="py-2.5">
                        <span className={`mb-badge ${verificationBadgeClass(l.verification_status)}`}>
                          {formatVerificationLabel(l.verification_status)}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Recent Visits */}
          <div className="mb-card">
            <div className="mb-3 flex items-center justify-between">
              <h3 className="text-sm font-bold">{t("recentVisits")}</h3>
              <Link href="/timeline" className="text-xs font-semibold text-teal-600 hover:underline">{t("fullTimeline")}</Link>
            </div>
            <div className="space-y-3">
              {data.recent_visits.map((v: any) => (
                <div key={v.id} className="flex items-start justify-between rounded-xl border border-slate-100 p-3 dark:border-slate-800">
                  <div>
                    <div className="text-sm font-semibold">{v.hospital_name} — {v.doctor_name}</div>
                    <div className="text-xs text-slate-500">{v.chief_complaint || v.encounter_type}</div>
                  </div>
                  <span className="text-xs font-medium text-slate-500">{new Date(v.started_at).toLocaleDateString()}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Right column */}
        <div className="space-y-6">
          {/* Active Medications */}
          <div className="mb-card">
            <div className="mb-3 flex items-center justify-between">
              <h3 className="text-sm font-bold">{t("currentMeds")}</h3>
              <Link href="/medications" className="text-xs font-semibold text-teal-600 hover:underline">{t("safetyCheck")}</Link>
            </div>
            <div className="space-y-2.5">
              {data.medications.map((m: any) => (
                <div key={m.id} className="rounded-xl bg-slate-50 p-3 text-xs dark:bg-slate-800/60">
                  <div className="font-semibold text-slate-900 dark:text-white">{m.medicine_name} {m.dosage}</div>
                  <div className="text-slate-500">{m.frequency}</div>
                </div>
              ))}
            </div>
          </div>

          {/* Allergies & Conditions */}
          <div className="mb-card">
            <h3 className="mb-2 text-sm font-bold">{t("allergiesConditions")}</h3>
            <div className="flex flex-wrap gap-1.5">
              {data.allergies.map((a: any) => (
                <span key={a.id} className="mb-badge border border-rose-200 bg-rose-50 text-rose-700 dark:border-rose-800 dark:bg-rose-950/50 dark:text-rose-300">
                  Allergy: {a.substance}
                </span>
              ))}
              {data.conditions.map((c: any) => (
                <span key={c.id} className="mb-badge border border-blue-200 bg-blue-50 text-blue-700 dark:border-blue-800 dark:bg-blue-950/50 dark:text-blue-300">
                  {c.name}
                </span>
              ))}
            </div>
          </div>

          {/* Upcoming Appointments */}
          <div className="mb-card">
            <div className="mb-3 flex items-center justify-between">
              <h3 className="flex items-center gap-1.5 text-sm font-bold"><CalendarCheck className="h-4 w-4 text-teal-600" /> {t("upcomingAppts")}</h3>
              <Link href="/appointments" className="text-xs font-semibold text-teal-600 hover:underline">{t("prepare")}</Link>
            </div>
            {data.upcoming_appointments.map((a: any) => (
              <div key={a.id} className="rounded-xl border border-slate-100 p-3 text-xs dark:border-slate-800">
                <div className="font-semibold">{a.doctor_name} • {a.department}</div>
                <div className="text-slate-500">{a.hospital_name}</div>
                <div className="mt-1 font-medium text-teal-600">{new Date(a.scheduled_at).toLocaleString()}</div>
              </div>
            ))}
          </div>

          {/* Recovery Progress */}
          {data.recovery_progress.length > 0 && (
            <div className="mb-card">
              <div className="mb-2 flex items-center justify-between">
                <h3 className="text-sm font-bold">{t("recoveryProgress")}</h3>
                <Link href="/recovery" className="text-xs font-semibold text-teal-600 hover:underline">{t("checklist")}</Link>
              </div>
              {data.recovery_progress.map((rp: any) => (
                <div key={rp.id}>
                  <div className="flex justify-between text-xs font-medium">
                    <span>{rp.title}</span>
                    <span>{rp.percent}%</span>
                  </div>
                  <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                    <div className="h-full rounded-full bg-teal-600 transition-all" style={{ width: `${rp.percent}%` }} />
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Recent Access Activity */}
          <div className="mb-card">
            <div className="mb-2 flex items-center justify-between">
              <h3 className="flex items-center gap-1.5 text-sm font-bold"><Activity className="h-4 w-4 text-teal-600" /> {t("recentAccessLog")}</h3>
              <Link href="/security" className="text-xs font-semibold text-teal-600 hover:underline">{t("monitor")}</Link>
            </div>
            <div className="space-y-2 text-xs">
              {data.recent_access_activity.slice(0, 4).map((ac: any) => (
                <div key={ac.id} className="flex items-center justify-between border-b border-slate-100 pb-1.5 last:border-0 dark:border-slate-800">
                  <div>
                    <span className="font-semibold">{ac.actor_name}</span>
                    <span className="ml-1 text-slate-500">({ac.action})</span>
                  </div>
                  <span className={`font-semibold ${ac.outcome === "denied" ? "text-rose-600" : "text-emerald-600"}`}>{ac.outcome}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
