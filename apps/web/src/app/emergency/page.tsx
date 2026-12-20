"use client";

import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Printer, QrCode, RefreshCw, ShieldOff } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useApp } from "@/components/providers";
import { apiFetch, API_BASE } from "@/lib/api";

export default function EmergencyPage() {
  const { t, showToast } = useApp();
  const qc = useQueryClient();
  const [freshToken, setFreshToken] = useState<string | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: ["emergency-profile"],
    queryFn: () => apiFetch<any>("/emergency/profile"),
  });

  const generateQr = async () => {
    try {
      const res = await apiFetch<any>("/emergency/qr/generate", { method: "POST" });
      setFreshToken(res.qr_token);
      showToast("New revocable Emergency QR code generated.", "success");
      qc.invalidateQueries({ queryKey: ["emergency-profile"] });
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const revokeQr = async () => {
    try {
      await apiFetch("/emergency/qr/revoke", { method: "POST" });
      setFreshToken(null);
      showToast("Emergency QR token revoked.", "info");
      qc.invalidateQueries({ queryKey: ["emergency-profile"] });
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const toggleSetting = async (key: string) => {
    const next = { ...(data?.settings || {}), [key]: !data?.settings?.[key] };
    try {
      await apiFetch("/emergency/settings", { method: "PUT", body: JSON.stringify(next) });
      qc.invalidateQueries({ queryKey: ["emergency-profile"] });
      showToast("Emergency privacy preference updated.", "success");
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const profile = data?.profile;
  const displayToken = freshToken || "DEMO_ANANYA_EMERGENCY_QR_2026";

  return (
    <AppShell title={t("emergency")}>
      {isLoading ? (
        <div className="h-64 animate-pulse rounded-2xl bg-slate-200 dark:bg-slate-800" />
      ) : (
        <div className="grid gap-6 lg:grid-cols-2">
          {/* Printable Emergency Wallet Card */}
          <div className="mb-card border-rose-200 bg-gradient-to-br from-rose-50/70 via-white to-white dark:border-rose-900 dark:from-rose-950/30 dark:to-slate-900">
            <div className="flex items-start justify-between">
              <div>
                <div className="text-xs font-bold uppercase tracking-wider text-rose-600">Emergency Medical Card</div>
                <h2 className="mt-1 text-2xl font-bold">{profile?.patient_name}</h2>
                <div className="text-xs font-medium text-slate-500">Medical ID: {profile?.medical_id}</div>
              </div>
              <div className="rounded-xl bg-rose-600 px-3 py-1.5 text-lg font-extrabold text-white">
                {profile?.blood_group || "N/A"}
              </div>
            </div>

            <div className="mt-5 grid gap-3 text-sm sm:grid-cols-2">
              <div className="rounded-xl bg-white p-3 shadow-sm dark:bg-slate-800">
                <div className="text-[11px] font-semibold uppercase text-rose-600">Allergies</div>
                <div className="mt-1 font-medium">{(profile?.allergies || []).join(", ") || "None shared"}</div>
              </div>
              <div className="rounded-xl bg-white p-3 shadow-sm dark:bg-slate-800">
                <div className="text-[11px] font-semibold uppercase text-slate-500">Emergency Contact</div>
                <div className="mt-1 font-medium">{profile?.emergency_contact_name || "Hidden"}</div>
                <div className="text-xs text-slate-500">{profile?.emergency_contact_phone || ""}</div>
              </div>
              <div className="rounded-xl bg-white p-3 shadow-sm dark:bg-slate-800 sm:col-span-2">
                <div className="text-[11px] font-semibold uppercase text-slate-500">Key Conditions &amp; Medications</div>
                <div className="mt-1 text-xs">Conditions: {(profile?.conditions || []).join(", ") || "None shared"}</div>
                <div className="mt-1 text-xs">Medications: {(profile?.medications || []).join(", ") || "None shared"}</div>
              </div>
            </div>

            <div className="mt-5 flex flex-wrap items-center gap-4 border-t border-rose-100 pt-4 dark:border-rose-900">
              {data?.active_qr ? (
                <img
                  src={`${API_BASE}/emergency/qr/image/${encodeURIComponent(displayToken)}`}
                  alt="Emergency QR Code"
                  className="h-28 w-28 rounded-xl border border-slate-200 bg-white p-1"
                />
              ) : (
                <div className="flex h-28 w-28 items-center justify-center rounded-xl border border-dashed border-slate-300 text-xs text-slate-500">
                  <QrCode className="h-6 w-6" />
                </div>
              )}
              <div className="flex-1 space-y-2">
                <div className="text-xs text-slate-600 dark:text-slate-300">
                  {data?.active_qr ? `Active QR: ${data.active_qr.preview}` : "No active QR token."}
                </div>
                <div className="flex flex-wrap gap-2">
                  <button onClick={generateQr} className="mb-btn-primary py-1.5 text-xs">
                    <RefreshCw className="h-3.5 w-3.5" /> Rotate / Generate QR
                  </button>
                  <button onClick={revokeQr} className="mb-btn-secondary py-1.5 text-xs text-rose-600">
                    <ShieldOff className="h-3.5 w-3.5" /> Revoke
                  </button>
                  <button onClick={() => window.print()} className="mb-btn-secondary py-1.5 text-xs">
                    <Printer className="h-3.5 w-3.5" /> Print Card
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* Privacy Controls & Access Logs */}
          <div className="space-y-6">
            <div className="mb-card">
              <h3 className="mb-3 text-sm font-bold">Patient-Approved Emergency Fields</h3>
              <p className="mb-3 text-xs text-slate-500">Your full medical history is NEVER exposed via a public QR code.</p>
              <div className="space-y-2.5 text-sm">
                {[
                  ["show_blood_group", "Blood Group"],
                  ["show_allergies", "Known Allergies"],
                  ["show_conditions", "Important Medical Conditions"],
                  ["show_medications", "Relevant Recorded Medications"],
                  ["show_emergency_contact", "Emergency Contact Phone"],
                ].map(([key, label]) => (
                  <label key={key} className="flex cursor-pointer items-center justify-between rounded-xl border border-slate-100 px-3 py-2.5 dark:border-slate-800">
                    <span>{label}</span>
                    <input
                      type="checkbox"
                      checked={Boolean(data?.settings?.[key])}
                      onChange={() => toggleSetting(key)}
                      className="h-4 w-4 accent-teal-600"
                    />
                  </label>
                ))}
              </div>
            </div>

            <div className="mb-card">
              <h3 className="mb-3 text-sm font-bold">Emergency Access Audit History</h3>
              {(data?.recent_emergency_accesses || []).length === 0 ? (
                <p className="text-xs text-slate-500">No emergency scans or break-glass events recorded.</p>
              ) : (
                <div className="space-y-2 text-xs">
                  {data.recent_emergency_accesses.map((ev: any) => (
                    <div key={ev.id} className="rounded-xl bg-slate-50 p-3 dark:bg-slate-800/60">
                      <div className="font-semibold uppercase text-rose-600">{ev.access_type.replace("_", " ")}</div>
                      <div>{ev.justification}</div>
                      <div className="mt-0.5 text-slate-500">{new Date(ev.created_at).toLocaleString()}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
