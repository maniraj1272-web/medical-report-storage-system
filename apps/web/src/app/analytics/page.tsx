"use client";

import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceArea,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AppShell } from "@/components/layout/AppShell";
import { useApp } from "@/components/providers";
import { apiFetch, formatVerificationLabel, verificationBadgeClass } from "@/lib/api";

export default function AnalyticsPage() {
  const { t, showToast, user } = useApp();
  const qc = useQueryClient();
  const [selectedMetric, setSelectedMetric] = useState<string>("");
  const [obsForm, setObsForm] = useState({ metric_name: "blood_pressure_systolic", value_numeric: "", unit: "mmHg", notes: "" });

  const { data: obsList = [] } = useQuery({
    queryKey: ["observations"],
    queryFn: () => apiFetch<any[]>("/patients/me/observations"),
    enabled: user?.role === "patient",
  });

  const logObservation = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/patients/me/observations", {
        method: "POST",
        body: JSON.stringify({ ...obsForm, value_numeric: Number(obsForm.value_numeric) }),
      });
      setObsForm({ ...obsForm, value_numeric: "", notes: "" });
      showToast("Patient-entered measurement saved.", "success");
      qc.invalidateQueries({ queryKey: ["observations"] });
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const { data, isLoading } = useQuery({
    queryKey: ["lab-analytics"],
    queryFn: () => apiFetch<any>("/records/labs/analytics"),
  });

  const metrics: any[] = data?.metrics || [];
  const active = metrics.find((m) => m.canonical_name === selectedMetric) || metrics[0];

  return (
    <AppShell title={t("analytics")}>
      <div className="mb-4 rounded-xl border border-sky-200 bg-sky-50/70 px-4 py-3 text-xs text-sky-900 dark:border-sky-900 dark:bg-sky-950/40 dark:text-sky-200">
        {data?.interpretation_notice || "Laboratory values are displayed side-by-side with lab-specific reference ranges. Changes are not automatically interpreted as improvement or deterioration."}
      </div>

      {isLoading ? (
        <div className="h-64 animate-pulse rounded-2xl bg-slate-200 dark:bg-slate-800" />
      ) : metrics.length === 0 ? (
        <div className="mb-card text-center text-sm text-slate-500">Upload and confirm lab reports to unlock historical comparison charts.</div>
      ) : (
        <div className="space-y-6">
          <div className="flex flex-wrap gap-2">
            {metrics.map((m) => (
              <button
                key={m.canonical_name}
                onClick={() => setSelectedMetric(m.canonical_name)}
                className={`rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
                  active?.canonical_name === m.canonical_name
                    ? "bg-teal-600 text-white"
                    : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300"
                }`}
              >
                {m.test_name}
              </button>
            ))}
          </div>

          {active && (
            <>
              <div className="mb-card">
                <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="text-lg font-bold">{active.test_name} ({active.unit})</h2>
                    <p className="text-xs text-slate-500">Laboratory Reference Range: {active.reference_range_text || "Not specified"}</p>
                  </div>
                </div>
                <div className="h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={active.points} margin={{ top: 10, right: 24, left: 0, bottom: 5 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                      <YAxis domain={["auto", "auto"]} tick={{ fontSize: 12 }} />
                      <Tooltip />
                      {active.reference_low != null && active.reference_high != null && (
                        <ReferenceArea y1={active.reference_low} y2={active.reference_high} fill="#ccfbf1" fillOpacity={0.35} />
                      )}
                      <Line type="monotone" dataKey="value" stroke="#0d9488" strokeWidth={3} dot={{ r: 5 }} activeDot={{ r: 7 }} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="mb-card overflow-x-auto">
                <h3 className="mb-3 text-sm font-bold">Side-by-Side Measurement Comparison</h3>
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-slate-100 text-xs text-slate-500 dark:border-slate-800">
                    <tr>
                      <th className="py-2 pr-3">Date</th>
                      <th className="py-2 pr-3">Value</th>
                      <th className="py-2 pr-3">Reference Range</th>
                      <th className="py-2 pr-3">Source Hospital / Lab</th>
                      <th className="py-2">Origin / Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {active.points.map((pt: any) => (
                      <tr key={pt.id}>
                        <td className="py-2.5 pr-3">{pt.date}</td>
                        <td className="py-2.5 pr-3 font-bold">{pt.value} {active.unit}</td>
                        <td className="py-2.5 pr-3 text-xs text-slate-500">{pt.reference_range_text || "—"}</td>
                        <td className="py-2.5 pr-3 text-xs">{pt.source_hospital || "Unknown"}</td>
                        <td className="py-2.5">
                          <span className={`mb-badge ${verificationBadgeClass(pt.verification_status)}`}>
                            {pt.is_patient_entered ? "Patient Entered" : formatVerificationLabel(pt.verification_status)}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </div>
      )}

      {user?.role === "patient" && (
        <div className="mt-6 grid gap-6 lg:grid-cols-2">
          <form onSubmit={logObservation} className="mb-card space-y-3">
            <h3 className="text-sm font-bold">Log Self-Entered Health Measurement</h3>
            <p className="text-xs text-slate-500">Patient-entered readings are clearly labeled separately from lab-verified results.</p>
            <div className="grid gap-3 sm:grid-cols-3">
              <select
                className="mb-input text-xs"
                value={obsForm.metric_name}
                onChange={(e) => {
                  const val = e.target.value;
                  const unitMap: Record<string, string> = { blood_pressure_systolic: "mmHg", heart_rate: "bpm", weight: "kg", blood_glucose: "mg/dL" };
                  setObsForm({ ...obsForm, metric_name: val, unit: unitMap[val] || "" });
                }}
              >
                <option value="blood_pressure_systolic">Blood Pressure (Systolic)</option>
                <option value="heart_rate">Heart Rate</option>
                <option value="weight">Weight</option>
                <option value="blood_glucose">Blood Glucose</option>
              </select>
              <input required type="number" step="0.1" className="mb-input text-xs" placeholder="Value" value={obsForm.value_numeric} onChange={(e) => setObsForm({ ...obsForm, value_numeric: e.target.value })} />
              <input required className="mb-input text-xs" placeholder="Unit" value={obsForm.unit} onChange={(e) => setObsForm({ ...obsForm, unit: e.target.value })} />
            </div>
            <input className="mb-input text-xs" placeholder="Optional note (e.g. Fasting morning reading)" value={obsForm.notes} onChange={(e) => setObsForm({ ...obsForm, notes: e.target.value })} />
            <button type="submit" className="mb-btn-primary text-xs">Save Measurement</button>
          </form>

          <div className="mb-card">
            <h3 className="mb-3 text-sm font-bold">Recent Patient-Entered Readings</h3>
            <div className="space-y-2 text-xs">
              {obsList.slice(0, 6).map((o) => (
                <div key={o.id} className="flex items-center justify-between rounded-xl bg-slate-50 p-2.5 dark:bg-slate-800/60">
                  <div>
                    <span className="font-semibold">{o.metric_name.replace(/_/g, " ")}</span>
                    <span className="ml-2 text-slate-500">{new Date(o.recorded_at).toLocaleDateString()}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="font-bold">{o.value} {o.unit}</span>
                    <span className="mb-badge bg-sky-50 text-sky-700 border border-sky-200">Patient Entered</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
