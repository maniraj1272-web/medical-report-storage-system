"use client";

import React from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Download, FileHeart, Printer, RefreshCw } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useApp } from "@/components/providers";
import { apiFetch, API_BASE, formatVerificationLabel, getStoredToken, verificationBadgeClass } from "@/lib/api";

export default function PassportPage() {
  const { showToast, t, user } = useApp();
  const qc = useQueryClient();

  const { data, isLoading } = useQuery({
    queryKey: ["health-passport"],
    queryFn: () => apiFetch<any>("/ai/health-passport/latest"),
  });

  const generateNew = async () => {
    try {
      await apiFetch("/ai/health-passport/generate", { method: "POST" });
      showToast("AI Health Passport regenerated from authorized records.", "success");
      qc.invalidateQueries({ queryKey: ["health-passport"] });
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const reviewPassport = async (id: string) => {
    try {
      await apiFetch(`/ai/health-passport/${id}/clinician-review`, { method: "POST" });
      showToast("Passport marked as clinician reviewed.", "success");
      qc.invalidateQueries({ queryKey: ["health-passport"] });
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const downloadPdf = async (id: string) => {
    try {
      const res = await fetch(`${API_BASE}/ai/health-passport/${id}/pdf`, {
        headers: { Authorization: `Bearer ${getStoredToken()}` },
      });
      if (!res.ok) throw new Error("Failed to export PDF");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `medibridge_health_passport_${id.slice(0, 8)}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
      showToast("AI Health Passport PDF exported.", "success");
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const passport = data?.passport;
  const content = passport?.content;

  return (
    <AppShell title={t("passport")}>
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm text-slate-600 dark:text-slate-400">Every statement is linked to its original authorized medical document.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button onClick={generateNew} className="mb-btn-primary text-xs">
            <RefreshCw className="h-3.5 w-3.5" /> Regenerate Passport
          </button>
          <button onClick={() => window.print()} className="mb-btn-secondary text-xs">
            <Printer className="h-3.5 w-3.5" /> Print
          </button>
          {passport && (
            <button onClick={() => downloadPdf(passport.id)} className="mb-btn-secondary text-xs">
              <Download className="h-3.5 w-3.5" /> Download PDF
            </button>
          )}
          {user?.role === "doctor" && passport && (
            <button onClick={() => reviewPassport(passport.id)} className="mb-btn-secondary text-xs">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" /> Mark Clinician Reviewed
            </button>
          )}
        </div>
      </div>

      {isLoading ? (
        <div className="h-64 animate-pulse rounded-2xl bg-slate-200 dark:bg-slate-800" />
      ) : !passport ? (
        <div className="mb-card text-center">
          <FileHeart className="mx-auto h-10 w-10 text-teal-600" />
          <p className="mt-2 text-sm text-slate-600">No AI Health Passport generated yet.</p>
          <button onClick={generateNew} className="mb-btn-primary mt-4">Generate AI Health Passport</button>
        </div>
      ) : (
        <div className="space-y-6">
          <div className="mb-card border-amber-200 bg-amber-50/70 text-xs text-amber-900 dark:border-amber-900 dark:bg-amber-950/30 dark:text-amber-200">
            <strong>Safety Notice:</strong> {content.safety_disclaimer}
          </div>

          <div className="mb-card">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-4 dark:border-slate-800">
              <div>
                <h2 className="text-xl font-bold">{content.patient_overview.full_name}</h2>
                <p className="text-xs text-slate-500">
                  Medical ID: {content.patient_overview.medical_id} • Blood Group: {content.patient_overview.blood_group || "Not recorded"} • Provider: {passport.provider_used}
                </p>
              </div>
              <span className={`mb-badge ${verificationBadgeClass(passport.verification_status)}`}>
                {formatVerificationLabel(passport.verification_status)}
              </span>
            </div>

            <div className="mt-5 grid gap-6 md:grid-cols-2">
              <div>
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">Documented Conditions</h3>
                <ul className="mt-2 space-y-1.5 text-sm">
                  {content.documented_conditions.map((c: any, idx: number) => (
                    <li key={idx} className="rounded-lg bg-slate-50 px-3 py-2 dark:bg-slate-800/60">
                      <div className="font-medium">{c.name} ({c.status})</div>
                      <div className="text-[11px] text-slate-500">Source: {c.source_title}</div>
                    </li>
                  ))}
                </ul>
              </div>
              <div>
                <h3 className="text-sm font-bold text-rose-700 dark:text-rose-300">Known Allergies</h3>
                <ul className="mt-2 space-y-1.5 text-sm">
                  {content.known_allergies.map((a: any, idx: number) => (
                    <li key={idx} className="rounded-lg bg-rose-50 px-3 py-2 dark:bg-rose-950/30">
                      <div className="font-medium">{a.substance} — {a.severity}</div>
                      <div className="text-[11px] text-rose-600/80">Source: {a.source_title}</div>
                    </li>
                  ))}
                </ul>
              </div>
              <div>
                <h3 className="text-sm font-bold">Current Recorded Medications</h3>
                <ul className="mt-2 space-y-1.5 text-sm">
                  {content.current_medications.map((m: any, idx: number) => (
                    <li key={idx} className="rounded-lg bg-slate-50 px-3 py-2 dark:bg-slate-800/60">
                      <div className="font-medium">{m.medicine_name} {m.dosage} — {m.frequency}</div>
                      <div className="text-[11px] text-slate-500">Source: {m.source_title} ({m.hospital_name})</div>
                    </li>
                  ))}
                </ul>
              </div>
              <div>
                <h3 className="text-sm font-bold">Missing / Conflicting Information</h3>
                <ul className="mt-2 space-y-1.5 text-sm">
                  {(content.missing_or_conflicting_info || []).length === 0 ? (
                    <li className="text-xs text-slate-500">No missing core profile fields flagged.</li>
                  ) : (
                    content.missing_or_conflicting_info.map((msg: string, idx: number) => (
                      <li key={idx} className="rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-800 dark:bg-amber-950/40 dark:text-amber-200">{msg}</li>
                    ))
                  )}
                </ul>
              </div>
            </div>
          </div>

          <div className="mb-card">
            <h3 className="mb-3 text-sm font-bold">Source Evidence References ({(passport.source_references || []).length})</h3>
            <div className="space-y-2 text-xs">
              {(passport.source_references || []).map((r: any) => (
                <div key={r.id || r.statement} className="rounded-xl border border-slate-100 p-3 dark:border-slate-800">
                  <div className="font-semibold">{r.section_name.toUpperCase()} — {r.statement}</div>
                  {r.excerpt && <div className="mt-0.5 text-slate-500">Excerpt: {r.excerpt}</div>}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
