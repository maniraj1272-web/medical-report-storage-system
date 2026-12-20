"use client";

import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { KeyRound, ShieldAlert } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useApp } from "@/components/providers";
import { apiFetch, formatVerificationLabel, verificationBadgeClass } from "@/lib/api";

export default function SecurityPage() {
  const { user, t, showToast, refreshUser } = useApp();
  const qc = useQueryClient();
  const [mfaSecret, setMfaSecret] = useState<string | null>(null);
  const [totpCode, setTotpCode] = useState("");

  const { data: sessions = [] } = useQuery({
    queryKey: ["sessions"],
    queryFn: () => apiFetch<any[]>("/auth/sessions"),
  });

  const { data: loginHistory = [] } = useQuery({
    queryKey: ["login-history"],
    queryFn: () => apiFetch<any[]>("/auth/login-history"),
  });

  const { data: patSec } = useQuery({
    queryKey: ["patient-security"],
    queryFn: () => apiFetch<any>("/patients/security/activity"),
    enabled: user?.role === "patient",
  });

  const startMfa = async () => {
    const res = await apiFetch<any>("/auth/mfa/setup", { method: "POST" });
    setMfaSecret(res.secret);
    showToast("Add this secret to your authenticator app and confirm the 6-digit code.", "info");
  };

  const enableMfa = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/auth/mfa/enable", { method: "POST", body: JSON.stringify({ code: totpCode }) });
      showToast("MFA enabled on your account!", "success");
      setMfaSecret(null);
      setTotpCode("");
      await refreshUser();
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const revokeSession = async (id: string) => {
    await apiFetch(`/auth/sessions/${id}`, { method: "DELETE" });
    showToast("Session revoked.", "info");
    qc.invalidateQueries({ queryKey: ["sessions"] });
  };

  return (
    <AppShell title={t("security")}>
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="mb-card">
          <h2 className="flex items-center gap-2 text-sm font-bold"><KeyRound className="h-4 w-4 text-teal-600" /> Multifactor Authentication (TOTP)</h2>
          <p className="mt-1 text-xs text-slate-500">Status: <strong>{user?.mfa_enabled ? "Enabled" : "Not Enabled"}</strong></p>
          {!user?.mfa_enabled && !mfaSecret && (
            <button onClick={startMfa} className="mb-btn-primary mt-3 text-xs">Configure Authenticator MFA</button>
          )}
          {mfaSecret && (
            <form onSubmit={enableMfa} className="mt-3 space-y-2">
              <div className="rounded-lg bg-slate-100 p-2.5 font-mono text-xs break-all dark:bg-slate-800">{mfaSecret}</div>
              <input required className="mb-input" placeholder="Enter 6-digit code" value={totpCode} onChange={(e) => setTotpCode(e.target.value)} />
              <button type="submit" className="mb-btn-primary text-xs">Verify &amp; Enable MFA</button>
            </form>
          )}
        </div>

        <div className="mb-card">
          <h2 className="mb-3 text-sm font-bold">Active Sessions &amp; Devices</h2>
          <div className="space-y-2 text-xs">
            {sessions.slice(0, 6).map((s) => (
              <div key={s.id} className="flex items-center justify-between rounded-xl border border-slate-100 p-2.5 dark:border-slate-800">
                <div>
                  <div className="font-semibold">{s.device_name}</div>
                  <div className="text-slate-500">{s.ip_address || "Local"} • {new Date(s.created_at).toLocaleString()}</div>
                </div>
                {s.is_revoked ? (
                  <span className="mb-badge bg-slate-100 text-slate-500">Revoked</span>
                ) : (
                  <button onClick={() => revokeSession(s.id)} className="text-rose-600 font-semibold hover:underline">Revoke</button>
                )}
              </div>
            ))}
          </div>
        </div>

        {patSec && (
          <div className="mb-card lg:col-span-2">
            <h2 className="mb-3 flex items-center gap-2 text-sm font-bold"><ShieldAlert className="h-4 w-4 text-teal-600" /> Medical Record Access Audit Trail</h2>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-100 text-slate-500 dark:border-slate-800">
                  <tr>
                    <th className="py-2 pr-3">Time</th>
                    <th className="py-2 pr-3">Actor</th>
                    <th className="py-2 pr-3">Action</th>
                    <th className="py-2 pr-3">Auth Basis</th>
                    <th className="py-2">Outcome</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {(patSec.access_logs || []).map((a: any) => (
                    <tr key={a.id}>
                      <td className="py-2 pr-3">{new Date(a.created_at).toLocaleString()}</td>
                      <td className="py-2 pr-3 font-medium">{a.actor_name} ({a.actor_role})</td>
                      <td className="py-2 pr-3">{a.action}</td>
                      <td className="py-2 pr-3">{a.auth_basis}</td>
                      <td className="py-2">
                        <span className={`mb-badge ${verificationBadgeClass(a.outcome === "allowed" ? "verified" : "revoked")}`}>
                          {formatVerificationLabel(a.outcome)}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        <div className="mb-card lg:col-span-2">
          <h2 className="mb-3 text-sm font-bold">Recent Login Activity</h2>
          <div className="space-y-1.5 text-xs">
            {loginHistory.slice(0, 8).map((lh) => (
              <div key={lh.id} className="flex items-center justify-between border-b border-slate-100 py-1.5 last:border-0 dark:border-slate-800">
                <span>{new Date(lh.created_at).toLocaleString()} — {lh.ip_address}</span>
                <span className={lh.success ? "font-semibold text-emerald-600" : "font-semibold text-rose-600"}>
                  {lh.success ? "Success" : `Failed (${lh.failure_reason})`}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </AppShell>
  );
}
