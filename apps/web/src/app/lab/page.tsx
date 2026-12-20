"use client";

import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { FlaskConical } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useApp } from "@/components/providers";
import { apiFetch, formatVerificationLabel, verificationBadgeClass } from "@/lib/api";

export default function LabPortalPage() {
  const { t, showToast } = useApp();
  const qc = useQueryClient();
  const [form, setForm] = useState({
    patient_medical_id: "MB-ANNY-2026",
    test_name: "HbA1c",
    canonical_name: "hba1c",
    value_numeric: "5.7",
    unit: "%",
    reference_low: "4.0",
    reference_high: "5.6",
    reference_range_text: "4.0 - 5.6 %",
  });

  const { data, isLoading } = useQuery({
    queryKey: ["lab-dashboard"],
    queryFn: () => apiFetch<any>("/lab/dashboard"),
  });

  const publishResult = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/lab/results/publish", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          value_numeric: Number(form.value_numeric),
          reference_low: Number(form.reference_low),
          reference_high: Number(form.reference_high),
        }),
      });
      showToast("Verified lab result published & patient notified.", "success");
      qc.invalidateQueries({ queryKey: ["lab-dashboard"] });
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  return (
    <AppShell title={t("labPortal")}>
      {isLoading ? (
        <div className="h-48 animate-pulse rounded-2xl bg-slate-200 dark:bg-slate-800" />
      ) : (
        <div className="grid gap-6 lg:grid-cols-2">
          <form onSubmit={publishResult} className="mb-card space-y-3">
            <div className="flex items-center gap-2 text-sm font-bold"><FlaskConical className="h-4 w-4 text-teal-600" /> Publish Verified Lab Result</div>
            <p className="text-xs text-slate-500">Laboratory: <strong>{data?.laboratory?.name}</strong></p>
            <input required className="mb-input" placeholder="Patient Medical ID" value={form.patient_medical_id} onChange={(e) => setForm({ ...form, patient_medical_id: e.target.value })} />
            <div className="grid gap-3 sm:grid-cols-2">
              <input required className="mb-input" placeholder="Test name" value={form.test_name} onChange={(e) => setForm({ ...form, test_name: e.target.value })} />
              <input required className="mb-input" placeholder="Canonical key" value={form.canonical_name} onChange={(e) => setForm({ ...form, canonical_name: e.target.value })} />
              <input required type="number" step="0.01" className="mb-input" placeholder="Value" value={form.value_numeric} onChange={(e) => setForm({ ...form, value_numeric: e.target.value })} />
              <input required className="mb-input" placeholder="Unit" value={form.unit} onChange={(e) => setForm({ ...form, unit: e.target.value })} />
            </div>
            <button type="submit" className="mb-btn-primary w-full text-xs">Publish Lab-Verified Result</button>
          </form>

          <div className="mb-card">
            <h3 className="mb-3 text-sm font-bold">Published Reports ({data?.published_reports?.length || 0})</h3>
            <div className="space-y-2 text-xs">
              {(data?.published_reports || []).map((r: any) => (
                <div key={r.id} className="flex items-center justify-between rounded-xl border border-slate-100 p-3 dark:border-slate-800">
                  <div>
                    <div className="font-bold">{r.title}</div>
                    <div className="text-slate-500">{r.category}</div>
                  </div>
                  <span className={`mb-badge ${verificationBadgeClass(r.verification_status)}`}>{formatVerificationLabel(r.verification_status)}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
