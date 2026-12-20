"use client";

import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Building2 } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useApp } from "@/components/providers";
import { apiFetch, formatVerificationLabel, verificationBadgeClass } from "@/lib/api";

export default function HospitalPortalPage() {
  const { t, showToast } = useApp();
  const qc = useQueryClient();
  const [deptName, setDeptName] = useState("");
  const { data, isLoading } = useQuery({
    queryKey: ["hospital-dashboard"],
    queryFn: () => apiFetch<any>("/hospital/dashboard"),
  });

  const addDepartment = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/hospital/departments", { method: "POST", body: JSON.stringify({ name: deptName }) });
      setDeptName("");
      showToast("Department added to your hospital tenant.", "success");
      qc.invalidateQueries({ queryKey: ["hospital-dashboard"] });
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  return (
    <AppShell title={t("hospitalPortal")}>
      {isLoading ? (
        <div className="h-48 animate-pulse rounded-2xl bg-slate-200 dark:bg-slate-800" />
      ) : (
        <div className="space-y-6">
          <div className="mb-card flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="rounded-xl bg-blue-50 p-3 text-blue-600 dark:bg-blue-950/60"><Building2 className="h-6 w-6" /></div>
              <div>
                <h2 className="text-lg font-bold">{data?.hospital?.name}</h2>
                <p className="text-xs text-slate-500">Reg: {data?.hospital?.registration_number} • {data?.hospital?.city}, {data?.hospital?.state}</p>
              </div>
            </div>
            <span className={`mb-badge ${verificationBadgeClass(data?.hospital?.verification_status || "pending")}`}>
              {formatVerificationLabel(data?.hospital?.verification_status || "pending")}
            </span>
          </div>

          <div className="grid gap-4 sm:grid-cols-4">
            {[
              ["Tenant Staff", data?.tenant_metrics?.staff_count],
              ["Doctors", data?.tenant_metrics?.doctors_count],
              ["Hospital Encounters", data?.tenant_metrics?.encounters_count],
              ["Uploaded Docs", data?.tenant_metrics?.documents_uploaded],
            ].map(([label, val]) => (
              <div key={String(label)} className="mb-card">
                <div className="text-xs text-slate-500">{label}</div>
                <div className="mt-1 text-2xl font-bold">{val ?? 0}</div>
              </div>
            ))}
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <div className="mb-card">
              <h3 className="mb-3 text-sm font-bold">Hospital Doctors (Tenant-Isolated)</h3>
              <div className="space-y-2 text-xs">
                {(data?.doctors || []).map((d: any) => (
                  <div key={d.id} className="flex items-center justify-between rounded-xl border border-slate-100 p-3 dark:border-slate-800">
                    <div>
                      <div className="font-bold">{d.full_name}</div>
                      <div className="text-slate-500">{d.specialization} • {d.registration_number}</div>
                    </div>
                    <span className={`mb-badge ${verificationBadgeClass(d.verification_status)}`}>{formatVerificationLabel(d.verification_status)}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="mb-card">
              <h3 className="mb-3 text-sm font-bold">Hospital Departments</h3>
              <div className="flex flex-wrap gap-2">
                {(data?.hospital?.departments || []).map((dep: string) => (
                  <span key={dep} className="mb-badge border border-teal-200 bg-teal-50 text-teal-800 dark:border-teal-800 dark:bg-teal-950/50 dark:text-teal-300">
                    {dep}
                  </span>
                ))}
              </div>
              <div className="mt-4 text-xs text-slate-500">
                Strict tenant isolation enabled: other hospitals&apos; records and staff are hidden unless authorized via patient consent.
              </div>
              <form onSubmit={addDepartment} className="mt-4 flex gap-2">
                <input required className="mb-input py-1.5 text-xs" placeholder="New department (e.g. Pediatrics)" value={deptName} onChange={(e) => setDeptName(e.target.value)} />
                <button type="submit" className="mb-btn-primary py-1.5 text-xs shrink-0">Add</button>
              </form>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
