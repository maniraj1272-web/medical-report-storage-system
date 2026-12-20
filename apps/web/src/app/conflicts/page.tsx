"use client";

import React from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useApp } from "@/components/providers";
import { apiFetch, formatVerificationLabel, verificationBadgeClass } from "@/lib/api";

export default function ConflictsPage() {
  const { t, showToast } = useApp();
  const qc = useQueryClient();

  const { data: conflicts = [], isLoading } = useQuery({
    queryKey: ["conflicts"],
    queryFn: () => apiFetch<any[]>("/records/conflicts"),
  });

  const decide = async (id: string, status: string) => {
    await apiFetch(`/records/conflicts/${id}`, { method: "PATCH", body: JSON.stringify({ status }) });
    showToast(`Marked as ${status}.`, "success");
    qc.invalidateQueries({ queryKey: ["conflicts"] });
  };

  return (
    <AppShell title={t("conflicts")}>
      <div className="mb-4 rounded-xl border border-slate-200 bg-white px-4 py-3 text-xs text-slate-600 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300">
        Medical Report Storage System never automatically overwrites or merges conflicting clinical records. All inconsistencies are queued here for human review.
      </div>
      {isLoading ? (
        <div className="h-40 animate-pulse rounded-2xl bg-slate-200 dark:bg-slate-800" />
      ) : conflicts.length === 0 ? (
        <div className="mb-card text-center text-sm text-slate-500">No record inconsistencies detected.</div>
      ) : (
        <div className="space-y-3">
          {conflicts.map((c) => (
            <div key={c.id} className="mb-card flex flex-wrap items-start justify-between gap-4">
              <div className="flex gap-3">
                <AlertTriangle className="h-5 w-5 text-amber-600 shrink-0 mt-0.5" />
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-bold text-sm">{c.summary}</span>
                    <span className={`mb-badge ${verificationBadgeClass(c.status === "open" ? "ai_extracted" : "verified")}`}>
                      {formatVerificationLabel(c.status)}
                    </span>
                  </div>
                  <div className="mt-1 text-xs text-slate-500">Type: {c.conflict_type.replace(/_/g, " ")} • Severity: {c.severity}</div>
                </div>
              </div>
              {c.status === "open" && (
                <div className="flex gap-2">
                  <button onClick={() => decide(c.id, "reviewed")} className="mb-btn-secondary py-1.5 text-xs">Mark Reviewed</button>
                  <button onClick={() => decide(c.id, "resolved")} className="mb-btn-primary py-1.5 text-xs">Resolve</button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </AppShell>
  );
}
