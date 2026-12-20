"use client";

import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, ShieldCheck, X } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useApp } from "@/components/providers";
import { apiFetch, formatVerificationLabel, verificationBadgeClass } from "@/lib/api";

export default function ConsentsPage() {
  const { user, t, showToast } = useApp();
  const qc = useQueryClient();
  const [reqMedId, setReqMedId] = useState("MB-ANNY-2026");
  const [purpose, setPurpose] = useState("Clinical follow-up review");
  const [duration, setDuration] = useState(24);
  const [cats, setCats] = useState<string[]>(["blood_test", "lab_report", "prescription"]);

  const { data, isLoading } = useQuery({
    queryKey: ["consents"],
    queryFn: () => apiFetch<{ requests: any[]; grants: any[] }>("/consents"),
  });

  const decide = async (requestId: string, decision: "approve" | "reject") => {
    try {
      await apiFetch(`/consents/requests/${requestId}/decide`, {
        method: "POST",
        body: JSON.stringify({ decision, duration_hours: 72 }),
      });
      showToast(`Consent request ${decision}d.`, "success");
      qc.invalidateQueries({ queryKey: ["consents"] });
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const revoke = async (grantId: string) => {
    try {
      await apiFetch(`/consents/grants/${grantId}/revoke`, {
        method: "POST",
        body: JSON.stringify({ reason: "Revoked from Consent Center" }),
      });
      showToast("Access grant revoked immediately.", "success");
      qc.invalidateQueries({ queryKey: ["consents"] });
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const sendRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/consents/requests", {
        method: "POST",
        body: JSON.stringify({
          patient_medical_id: reqMedId,
          purpose,
          requested_categories: cats,
          requested_duration_hours: Number(duration),
        }),
      });
      showToast("Consent request sent to patient.", "success");
      qc.invalidateQueries({ queryKey: ["consents"] });
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const toggleCat = (c: string) =>
    setCats((prev) => (prev.includes(c) ? prev.filter((x) => x !== c) : [...prev, c]));

  return (
    <AppShell title={t("consents")}>
      <div className="mb-6 rounded-xl border border-teal-200 bg-teal-50/70 px-4 py-3 text-xs text-teal-900 dark:border-teal-900 dark:bg-teal-950/30 dark:text-teal-200">
        <ShieldCheck className="mr-1.5 inline h-4 w-4" />
        Backend-enforced consent: revoked or expired grants immediately return HTTP 403 on all medical record endpoints.
      </div>

      {user && user.role !== "patient" && (
        <form onSubmit={sendRequest} className="mb-card mb-6 space-y-3">
          <h2 className="text-sm font-bold">Request Time-Limited Patient Access</h2>
          <div className="grid gap-3 sm:grid-cols-3">
            <input required className="mb-input" placeholder="Patient Medical ID (e.g. MB-ANNY-2026)" value={reqMedId} onChange={(e) => setReqMedId(e.target.value)} />
            <input required className="mb-input" placeholder="Purpose of access" value={purpose} onChange={(e) => setPurpose(e.target.value)} />
            <input type="number" min={1} max={720} className="mb-input" value={duration} onChange={(e) => setDuration(Number(e.target.value))} placeholder="Hours" />
          </div>
          <div className="flex flex-wrap gap-2">
            {["blood_test", "lab_report", "prescription", "discharge_summary", "mri_report", "vaccination"].map((c) => (
              <button
                type="button"
                key={c}
                onClick={() => toggleCat(c)}
                className={`rounded-full px-3 py-1 text-xs font-medium ${
                  cats.includes(c) ? "bg-teal-600 text-white" : "border border-slate-200 bg-white text-slate-600 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
                }`}
              >
                {c.replace("_", " ")}
              </button>
            ))}
          </div>
          <button type="submit" className="mb-btn-primary text-xs">Send Consent Request</button>
        </form>
      )}

      {isLoading ? (
        <div className="h-48 animate-pulse rounded-2xl bg-slate-200 dark:bg-slate-800" />
      ) : (
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="mb-card">
            <h2 className="mb-3 text-sm font-bold">Access Requests ({data?.requests.length || 0})</h2>
            <div className="space-y-3">
              {(data?.requests || []).length === 0 ? (
                <p className="text-xs text-slate-500">No consent requests found.</p>
              ) : (
                data!.requests.map((r) => (
                  <div key={r.id} className="rounded-xl border border-slate-100 p-3.5 text-sm dark:border-slate-800">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold">{r.requester_name} ({r.requester_role})</span>
                      <span className={`mb-badge ${verificationBadgeClass(r.status)}`}>{formatVerificationLabel(r.status)}</span>
                    </div>
                    <div className="mt-1 text-xs text-slate-600 dark:text-slate-400">Purpose: {r.purpose}</div>
                    <div className="mt-1 text-xs text-slate-500">
                      Categories: {(r.requested_categories || []).join(", ")} • Duration: {r.requested_duration_hours}h
                    </div>
                    {user?.role === "patient" && r.status === "pending" && (
                      <div className="mt-3 flex gap-2">
                        <button onClick={() => decide(r.id, "approve")} className="mb-btn-primary py-1.5 text-xs">
                          <Check className="h-3.5 w-3.5" /> Approve (72h)
                        </button>
                        <button onClick={() => decide(r.id, "reject")} className="mb-btn-secondary py-1.5 text-xs text-rose-600">
                          <X className="h-3.5 w-3.5" /> Reject
                        </button>
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="mb-card">
            <h2 className="mb-3 text-sm font-bold">Active &amp; Historical Grants ({data?.grants.length || 0})</h2>
            <div className="space-y-3">
              {(data?.grants || []).length === 0 ? (
                <p className="text-xs text-slate-500">No grants yet.</p>
              ) : (
                data!.grants.map((g) => (
                  <div key={g.id} className="rounded-xl border border-slate-100 p-3.5 text-sm dark:border-slate-800">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold">{g.grantee_name}</span>
                      <span className={`mb-badge ${verificationBadgeClass(g.status === "active" ? "verified" : "revoked")}`}>
                        {formatVerificationLabel(g.status)}
                      </span>
                    </div>
                    <div className="mt-1 text-xs text-slate-600 dark:text-slate-400">Purpose: {g.purpose}</div>
                    <div className="mt-1 text-xs text-slate-500">
                      Scopes: {(g.allowed_categories || []).join(", ")} • Expires: {new Date(g.expires_at).toLocaleString()}
                    </div>
                    {user?.role === "patient" && g.status === "active" && (
                      <button onClick={() => revoke(g.id)} className="mt-3 rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-100 dark:border-rose-800 dark:bg-rose-950/40 dark:text-rose-300">
                        Revoke Immediately
                      </button>
                    )}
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
