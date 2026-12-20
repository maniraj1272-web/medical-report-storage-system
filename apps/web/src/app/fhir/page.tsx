"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Download, Sparkles } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useApp } from "@/components/providers";
import { apiFetch } from "@/lib/api";

export default function FhirAbdmPage() {
  const { t, showToast, user } = useApp();
  const [bundlePreview, setBundlePreview] = useState<string>("");
  const [importJson, setImportJson] = useState<string>("");
  const [abhaInput, setAbhaInput] = useState("");
  const [abhaResult, setAbhaResult] = useState<any | null>(null);

  const { data: meta } = useQuery({
    queryKey: ["fhir-meta"],
    queryFn: () => apiFetch<any>("/fhir/resources"),
  });

  const exportBundle = async () => {
    try {
      const b = await apiFetch<any>("/fhir/export");
      setBundlePreview(JSON.stringify(b, null, 2));
      showToast(`Exported HL7 FHIR R4 Bundle (${b.total} resources).`, "success");
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const importBundle = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const parsed = JSON.parse(importJson);
      const res = await apiFetch<any>("/fhir/import", {
        method: "POST",
        body: JSON.stringify(parsed),
      });
      showToast(
        `Imported ${res.imported.observations} Observation(s), ${res.imported.conditions} Condition(s), ${res.imported.allergies} Allergy(ies).`,
        "success"
      );
      setImportJson("");
    } catch (err: any) {
      showToast(err.message || "Invalid FHIR R4 JSON Bundle", "error");
    }
  };

  const simulateAbha = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await apiFetch<any>("/patients/abdm/link-preview", {
        method: "POST",
        body: JSON.stringify({ identifier: abhaInput }),
      });
      setAbhaResult(res);
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  return (
    <AppShell title={t("fhir")}>
      <div className="mb-6 rounded-xl border border-amber-200 bg-amber-50/70 px-4 py-3 text-xs text-amber-900 dark:border-amber-900 dark:bg-amber-950/30 dark:text-amber-200">
        <strong>Sandbox Notice:</strong> {meta?.abdm_status?.notice || "ABDM adapter operates in MOCK/SANDBOX mode only. Never claims official NHA certification or generates fake ABHA numbers."}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="mb-card">
          <h2 className="flex items-center gap-2 text-sm font-bold"><Sparkles className="h-4 w-4 text-teal-600" /> Supported HL7 FHIR R4 Resources</h2>
          <div className="mt-3 flex flex-wrap gap-1.5">
            {(meta?.supported_resources || []).map((r: string) => (
              <span key={r} className="mb-badge border border-teal-200 bg-teal-50 text-teal-800 dark:border-teal-800 dark:bg-teal-950/50 dark:text-teal-300">
                {r}
              </span>
            ))}
          </div>
          {user?.role === "patient" && (
            <button onClick={exportBundle} className="mb-btn-primary mt-5 text-xs">
              <Download className="h-4 w-4" /> Export Authorized FHIR R4 Bundle
            </button>
          )}
          {bundlePreview && (
            <pre className="mt-4 max-h-72 overflow-auto rounded-xl bg-slate-900 p-3 text-[11px] text-teal-200">{bundlePreview}</pre>
          )}
        </div>

        <div className="mb-card">
          <h2 className="text-sm font-bold">Optional ABHA Linking Preview (Sandbox Only)</h2>
          <p className="mt-1 text-xs text-slate-500">Mode: <strong>{meta?.abdm_status?.mode || "mock"}</strong> • Official Government Connection: <strong>No</strong></p>
          <form onSubmit={simulateAbha} className="mt-4 space-y-3">
            <input required className="mb-input" placeholder="Enter sample ABHA address (sandbox preview)" value={abhaInput} onChange={(e) => setAbhaInput(e.target.value)} />
            <button type="submit" className="mb-btn-secondary w-full text-xs">Preview ABHA Link Workflow</button>
          </form>
          {abhaResult && (
            <div className="mt-4 rounded-xl bg-slate-50 p-3 text-xs dark:bg-slate-800">
              <div className="font-bold">Simulated Transaction: {abhaResult.transaction_id}</div>
              <div className="mt-1 text-slate-600 dark:text-slate-300">{abhaResult.message}</div>
            </div>
          )}

          <form onSubmit={importBundle} className="mt-6 space-y-2 border-t border-slate-100 pt-4 dark:border-slate-800">
            <div className="text-xs font-bold">Import HL7 FHIR R4 Bundle (Non-Destructive)</div>
            <textarea
              required
              rows={4}
              className="mb-input font-mono text-[11px]"
              placeholder='{"resourceType":"Bundle","type":"collection","entry":[...]}'
              value={importJson}
              onChange={(e) => setImportJson(e.target.value)}
            />
            <button type="submit" className="mb-btn-primary w-full text-xs">Validate &amp; Import FHIR Bundle</button>
          </form>
        </div>
      </div>
    </AppShell>
  );
}
