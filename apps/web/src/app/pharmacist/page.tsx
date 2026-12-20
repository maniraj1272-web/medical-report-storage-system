"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Pill } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useApp } from "@/components/providers";
import { apiFetch } from "@/lib/api";

export default function PharmacistPortalPage() {
  const { t } = useApp();
  const { data, isLoading } = useQuery({
    queryKey: ["pharmacist-dashboard"],
    queryFn: () => apiFetch<any>("/pharmacist/dashboard"),
  });

  return (
    <AppShell title={t("pharmacistPortal")}>
      {isLoading ? (
        <div className="h-40 animate-pulse rounded-2xl bg-slate-200 dark:bg-slate-800" />
      ) : (
        <div className="space-y-6">
          <div className="mb-card flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="rounded-xl bg-teal-50 p-3 text-teal-600 dark:bg-teal-950/60"><Pill className="h-6 w-6" /></div>
              <div>
                <h2 className="text-lg font-bold">{data?.pharmacist?.full_name}</h2>
                <p className="text-xs text-slate-500">{data?.dataset_notice}</p>
              </div>
            </div>
            <Link href="/consents" className="mb-btn-primary text-xs">Request Prescription Consent</Link>
          </div>
          <div className="mb-card">
            <h3 className="mb-2 text-sm font-bold">Active Patient Prescription Consents</h3>
            {(data?.active_patient_consents || []).length === 0 ? (
              <p className="text-xs text-slate-500">No active prescription consents. Request consent from the patient first.</p>
            ) : (
              data.active_patient_consents.map((g: any) => (
                <div key={g.grant_id} className="rounded-xl border border-slate-100 p-3 text-xs dark:border-slate-800">
                  Patient: {g.patient_id} • Purpose: {g.purpose}
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </AppShell>
  );
}
