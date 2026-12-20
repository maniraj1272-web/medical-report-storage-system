"use client";

import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { UserPlus, Users } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useApp } from "@/components/providers";
import { apiFetch, formatVerificationLabel, verificationBadgeClass } from "@/lib/api";

export default function FamilyPage() {
  const { t, showToast } = useApp();
  const qc = useQueryClient();
  const [form, setForm] = useState({ full_name: "", relation: "parent", blood_group: "O+", is_minor: false });

  const { data: members = [], isLoading } = useQuery({
    queryKey: ["family-vault"],
    queryFn: () => apiFetch<any[]>("/patients/family"),
  });

  const addMember = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/patients/family", { method: "POST", body: JSON.stringify(form) });
      showToast("Separate family profile added to your vault.", "success");
      setForm({ full_name: "", relation: "parent", blood_group: "O+", is_minor: false });
      qc.invalidateQueries({ queryKey: ["family-vault"] });
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const revoke = async (linkId: string) => {
    try {
      await apiFetch(`/patients/family/${linkId}/revoke`, { method: "POST" });
      showToast("Delegated link revoked.", "info");
      qc.invalidateQueries({ queryKey: ["family-vault"] });
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  return (
    <AppShell title={t("family")}>
      <div className="grid gap-6 lg:grid-cols-3">
        <form onSubmit={addMember} className="mb-card space-y-3 h-fit">
          <div className="flex items-center gap-2 text-sm font-bold"><UserPlus className="h-4 w-4 text-teal-600" /> Add Family Profile</div>
          <p className="text-xs text-slate-500">Medical records are strictly isolated per person and never merged.</p>
          <input required className="mb-input" placeholder="Full name" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
          <select className="mb-input" value={form.relation} onChange={(e) => setForm({ ...form, relation: e.target.value })}>
            <option value="parent">Parent</option>
            <option value="child">Child</option>
            <option value="grandparent">Grandparent</option>
            <option value="spouse">Spouse</option>
            <option value="dependent">Dependent</option>
          </select>
          <input className="mb-input" placeholder="Blood group (self-reported)" value={form.blood_group} onChange={(e) => setForm({ ...form, blood_group: e.target.value })} />
          <label className="flex items-center gap-2 text-xs">
            <input type="checkbox" checked={form.is_minor} onChange={(e) => setForm({ ...form, is_minor: e.target.checked })} className="accent-teal-600" />
            Minor dependent (requires guardian authorization)
          </label>
          <button type="submit" className="mb-btn-primary w-full text-xs">Create Separate Profile</button>
        </form>

        <div className="grid gap-4 sm:grid-cols-2 lg:col-span-2">
          {isLoading ? (
            <div className="h-36 animate-pulse rounded-2xl bg-slate-200 dark:bg-slate-800" />
          ) : (
            members.map((m) => (
              <div key={m.link_id} className="mb-card">
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-2.5">
                    <div className="rounded-xl bg-teal-50 p-2.5 text-teal-600 dark:bg-teal-950/60"><Users className="h-5 w-5" /></div>
                    <div>
                      <div className="font-bold">{m.full_name}</div>
                      <div className="text-xs text-slate-500">{m.relation} • {m.medical_id}</div>
                    </div>
                  </div>
                  <span className={`mb-badge ${verificationBadgeClass(m.status === "active" ? "verified" : "revoked")}`}>
                    {formatVerificationLabel(m.status)}
                  </span>
                </div>
                <div className="mt-4 flex gap-3 text-xs text-slate-600 dark:text-slate-300">
                  <span>Blood: <strong>{m.blood_group || "—"}</strong></span>
                  <span>Docs: <strong>{m.documents_count}</strong></span>
                  <span>Meds: <strong>{m.active_medications_count}</strong></span>
                </div>
                {m.is_guardian && <div className="mt-2 text-[11px] font-medium text-teal-600">Guardian authorization active (minor)</div>}
                {m.status === "active" && (
                  <button onClick={() => revoke(m.link_id)} className="mt-3 text-xs font-semibold text-rose-600 hover:underline">
                    Revoke access
                  </button>
                )}
              </div>
            ))
          )}
        </div>
      </div>
    </AppShell>
  );
}
