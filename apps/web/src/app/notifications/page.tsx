"use client";

import React from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, CheckCircle2, ShieldCheck } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useApp } from "@/components/providers";
import { apiFetch } from "@/lib/api";

export default function NotificationsPage() {
  const { showToast } = useApp();
  const qc = useQueryClient();

  const { data, isLoading } = useQuery({
    queryKey: ["notifications"],
    queryFn: () => apiFetch<any>("/patients/notifications"),
  });

  const markRead = async (id: string) => {
    await apiFetch(`/patients/notifications/${id}/read`, { method: "POST" });
    qc.invalidateQueries({ queryKey: ["notifications"] });
  };

  const togglePref = async (key: string) => {
    const next = { ...(data?.preferences || {}), [key]: !data?.preferences?.[key] };
    await apiFetch("/patients/notifications/preferences", {
      method: "PUT",
      body: JSON.stringify(next),
    });
    showToast("Notification preference updated.", "success");
    qc.invalidateQueries({ queryKey: ["notifications"] });
  };

  return (
    <AppShell title="Notifications & Preferences">
      <div className="mb-4 rounded-xl border border-teal-200 bg-teal-50/70 px-4 py-3 text-xs text-teal-900 dark:border-teal-900 dark:bg-teal-950/30 dark:text-teal-200">
        <ShieldCheck className="mr-1.5 inline h-4 w-4" />
        Privacy-first alerts: lock-screen and email notifications omit sensitive diagnoses, lab values, and medication names by default.
      </div>

      {isLoading ? (
        <div className="h-48 animate-pulse rounded-2xl bg-slate-200 dark:bg-slate-800" />
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="space-y-3 lg:col-span-2">
            <h2 className="text-sm font-bold">Recent Alerts ({data?.notifications?.length || 0})</h2>
            {(data?.notifications || []).length === 0 ? (
              <div className="mb-card text-xs text-slate-500">You&apos;re all caught up.</div>
            ) : (
              data.notifications.map((n: any) => (
                <div key={n.id} className={`mb-card flex items-start justify-between gap-4 ${n.is_read ? "opacity-75" : "border-teal-300"}`}>
                  <div className="flex gap-3">
                    <Bell className={`mt-0.5 h-4 w-4 shrink-0 ${n.is_read ? "text-slate-400" : "text-teal-600"}`} />
                    <div>
                      <div className="text-sm font-bold">{n.title}</div>
                      <p className="mt-0.5 text-xs text-slate-600 dark:text-slate-300">{n.message}</p>
                      <div className="mt-1 text-[11px] text-slate-400">{n.category} • {new Date(n.created_at).toLocaleString()}</div>
                    </div>
                  </div>
                  {!n.is_read && (
                    <button onClick={() => markRead(n.id)} className="mb-btn-secondary py-1.5 text-xs shrink-0">
                      <CheckCircle2 className="h-3.5 w-3.5" /> Mark Read
                    </button>
                  )}
                </div>
              ))
            )}
          </div>

          <div className="mb-card h-fit">
            <h3 className="mb-3 text-sm font-bold">Channel &amp; Privacy Preferences</h3>
            <div className="space-y-2 text-xs">
              {[
                ["in_app_enabled", "In-app notifications"],
                ["email_enabled", "Email alerts (console dev adapter)"],
                ["push_enabled", "Mobile push architecture"],
                ["hide_sensitive_details", "Hide sensitive medical details on lock screens"],
              ].map(([key, label]) => (
                <label key={key} className="flex cursor-pointer items-center justify-between rounded-xl border border-slate-100 p-2.5 dark:border-slate-800">
                  <span>{label}</span>
                  <input
                    type="checkbox"
                    checked={Boolean(data?.preferences?.[key])}
                    onChange={() => togglePref(key)}
                    className="h-4 w-4 accent-teal-600"
                  />
                </label>
              ))}
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
