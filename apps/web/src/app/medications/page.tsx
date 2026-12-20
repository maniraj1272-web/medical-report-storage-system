"use client";

import React from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, CheckCircle2, Pill } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useApp } from "@/components/providers";
import { apiFetch, formatVerificationLabel, verificationBadgeClass } from "@/lib/api";

export default function MedicationsPage() {
  const { t, showToast } = useApp();
  const qc = useQueryClient();

  const { data, isLoading } = useQuery({
    queryKey: ["medications"],
    queryFn: () => apiFetch<any>("/records/medications"),
  });

  const confirmMed = async (id: string) => {
    try {
      await apiFetch(`/records/medications/${id}/confirm`, { method: "POST" });
      showToast("Medication confirmed as currently used.", "success");
      qc.invalidateQueries({ queryKey: ["medications"] });
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const logDose = async (id: string, status: string) => {
    try {
      await apiFetch(`/records/medications/${id}/adherence`, {
        method: "POST",
        body: JSON.stringify({ scheduled_time: "08:00", status }),
      });
      showToast(`Dose logged as ${status}.`, "success");
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const alerts = data?.reconciliation?.alerts || [];

  return (
    <AppShell title={t("medications")}>
      <div className="mb-4 rounded-xl border border-amber-200 bg-amber-50/70 px-4 py-3 text-xs text-amber-900 dark:border-amber-900 dark:bg-amber-950/30 dark:text-amber-200">
        {data?.reconciliation?.dataset_notice || "Medication safety alerts use a clearly labeled synthetic dataset and require review by a qualified doctor or pharmacist."}
      </div>

      {isLoading ? (
        <div className="h-48 animate-pulse rounded-2xl bg-slate-200 dark:bg-slate-800" />
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="space-y-3 lg:col-span-2">
            <h2 className="text-sm font-bold">Active &amp; Historical Medications</h2>
            {(data?.medications || []).map((m: any) => (
              <div key={m.id} className="mb-card flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-start gap-3">
                  <div className="rounded-xl bg-blue-50 p-2.5 text-blue-600 dark:bg-blue-950/60 dark:text-blue-300">
                    <Pill className="h-5 w-5" />
                  </div>
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-bold">{m.medicine_name} {m.dosage}</span>
                      <span className={`mb-badge ${verificationBadgeClass(m.verification_status)}`}>
                        {formatVerificationLabel(m.verification_status)}
                      </span>
                      {m.patient_confirmed ? (
                        <span className="mb-badge bg-emerald-50 text-emerald-700">Confirmed</span>
                      ) : (
                        <span className="mb-badge bg-amber-50 text-amber-700">Needs Confirmation</span>
                      )}
                    </div>
                    <div className="mt-1 text-xs text-slate-500">
                      {m.frequency} • Ingredient: {m.active_ingredient || "—"} • {m.hospital_name || "Recorded"}
                    </div>
                  </div>
                </div>
                <div className="flex flex-wrap gap-2">
                  {!m.patient_confirmed && (
                    <button onClick={() => confirmMed(m.id)} className="mb-btn-primary py-1.5 text-xs">
                      <CheckCircle2 className="h-3.5 w-3.5" /> Confirm Using
                    </button>
                  )}
                  <button onClick={() => logDose(m.id, "taken")} className="mb-btn-secondary py-1.5 text-xs">Mark Taken</button>
                </div>
              </div>
            ))}
          </div>

          <div className="space-y-3">
            <h2 className="flex items-center gap-1.5 text-sm font-bold text-amber-700 dark:text-amber-300">
              <AlertTriangle className="h-4 w-4" /> Reconciliation Alerts ({alerts.length})
            </h2>
            {alerts.length === 0 ? (
              <div className="mb-card text-xs text-slate-500">No reconciliation alerts detected.</div>
            ) : (
              alerts.map((al: any, i: number) => (
                <div key={i} className={`mb-card ${al.severity === "high" ? "border-rose-300 bg-rose-50/50 dark:bg-rose-950/30" : "border-amber-200 bg-amber-50/40 dark:bg-amber-950/20"}`}>
                  <div className="text-xs font-bold uppercase tracking-wide text-amber-700 dark:text-amber-300">{al.alert_type.replace(/_/g, " ")}</div>
                  <div className="mt-1 text-sm font-semibold">{al.title}</div>
                  <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">{al.description}</p>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </AppShell>
  );
}
