"use client";

import React from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ShieldAlert, ToggleLeft, ToggleRight } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useApp } from "@/components/providers";
import { apiFetch, formatVerificationLabel, verificationBadgeClass } from "@/lib/api";

export default function AdminPortalPage() {
  const { t, showToast } = useApp();
  const qc = useQueryClient();

  const { data, isLoading } = useQuery({
    queryKey: ["admin-dashboard"],
    queryFn: () => apiFetch<any>("/admin/dashboard"),
  });

  const verify = async (type: string, id: string, decision: string) => {
    await apiFetch(`/admin/verify/${type}/${id}?decision=${decision}`, { method: "POST" });
    showToast(`${type} marked as ${decision}.`, "success");
    qc.invalidateQueries({ queryKey: ["admin-dashboard"] });
  };

  const toggleFlag = async (id: string) => {
    await apiFetch(`/admin/feature-flags/${id}/toggle`, { method: "POST" });
    qc.invalidateQueries({ queryKey: ["admin-dashboard"] });
  };

  return (
    <AppShell title={t("adminPortal")}>
      <div className="mb-4 rounded-xl border border-blue-200 bg-blue-50/70 px-4 py-3 text-xs text-blue-900 dark:border-blue-900 dark:bg-blue-950/30 dark:text-blue-200">
        <strong>Principle of Least Privilege:</strong> {data?.least_privilege_notice || "Platform admins do NOT have automatic access to patient clinical contents."}
      </div>

      {isLoading ? (
        <div className="h-48 animate-pulse rounded-2xl bg-slate-200 dark:bg-slate-800" />
      ) : (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-4">
            {[
              ["Users", data?.metrics?.total_users],
              ["Patients", data?.metrics?.total_patients],
              ["Verified/Pending Doctors", data?.metrics?.total_doctors],
              ["Open Security Events", data?.metrics?.open_security_events],
            ].map(([lbl, v]) => (
              <div key={String(lbl)} className="mb-card">
                <div className="text-xs text-slate-500">{lbl}</div>
                <div className="mt-1 text-2xl font-bold">{v ?? 0}</div>
              </div>
            ))}
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <div className="mb-card">
              <h3 className="mb-3 text-sm font-bold">Healthcare Verification Queue</h3>
              <div className="space-y-2 text-xs">
                {(data?.verification_queue?.doctors || []).map((d: any) => (
                  <div key={d.id} className="flex items-center justify-between rounded-xl border border-slate-100 p-3 dark:border-slate-800">
                    <div>
                      <div className="font-bold">Doctor: {d.registration_number}</div>
                      <div className="text-slate-500">{d.specialization}</div>
                    </div>
                    <button onClick={() => verify("doctor", d.id, "verified")} className="mb-btn-primary py-1.5 text-xs">Verify</button>
                  </div>
                ))}
                {(data?.verification_queue?.hospitals || []).map((h: any) => (
                  <div key={h.id} className="flex items-center justify-between rounded-xl border border-slate-100 p-3 dark:border-slate-800">
                    <div><div className="font-bold">Hospital: {h.name}</div></div>
                    <button onClick={() => verify("hospital", h.id, "verified")} className="mb-btn-primary py-1.5 text-xs">Verify</button>
                  </div>
                ))}
                {(data?.verification_queue?.doctors?.length === 0 && data?.verification_queue?.hospitals?.length === 0 && data?.verification_queue?.labs?.length === 0) && (
                  <p className="text-slate-500">All verification queues are clear.</p>
                )}
              </div>
            </div>

            <div className="mb-card">
              <h3 className="mb-3 text-sm font-bold">Feature Flags &amp; Integrations</h3>
              <div className="space-y-2 text-xs">
                {(data?.feature_flags || []).map((f: any) => (
                  <div key={f.id} className="flex items-center justify-between rounded-xl border border-slate-100 p-2.5 dark:border-slate-800">
                    <div>
                      <div className="font-semibold">{f.key}</div>
                      <div className="text-slate-500">{f.description}</div>
                    </div>
                    <button onClick={() => toggleFlag(f.id)} aria-label={`Toggle ${f.key}`}>
                      {f.enabled ? <ToggleRight className="h-6 w-6 text-teal-600" /> : <ToggleLeft className="h-6 w-6 text-slate-400" />}
                    </button>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="mb-card">
            <h3 className="mb-3 flex items-center gap-2 text-sm font-bold"><ShieldAlert className="h-4 w-4 text-rose-600" /> Security Events</h3>
            <div className="space-y-2 text-xs">
              {(data?.security_events || []).length === 0 ? (
                <p className="text-slate-500">No security alerts triggered.</p>
              ) : (
                data.security_events.map((ev: any) => (
                  <div key={ev.id} className="flex items-center justify-between rounded-xl border border-slate-100 p-3 dark:border-slate-800">
                    <div>
                      <div className="font-bold">{ev.event_type}</div>
                      <div className="text-slate-500">{ev.summary}</div>
                    </div>
                    <span className={`mb-badge ${verificationBadgeClass(ev.severity === "high" ? "revoked" : "ai_extracted")}`}>
                      {formatVerificationLabel(ev.severity)}
                    </span>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
