"use client";

import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckSquare, Square } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useApp } from "@/components/providers";
import { apiFetch } from "@/lib/api";

export default function RecoveryPage() {
  const { t, showToast } = useApp();
  const qc = useQueryClient();
  const [symptom, setSymptom] = useState("");
  const [severity, setSeverity] = useState(3);
  const [notes, setNotes] = useState("");

  const { data, isLoading } = useQuery({
    queryKey: ["recovery"],
    queryFn: () => apiFetch<any>("/records/recovery"),
  });

  const toggleTask = async (id: string) => {
    await apiFetch(`/records/recovery/tasks/${id}/toggle`, { method: "POST" });
    qc.invalidateQueries({ queryKey: ["recovery"] });
  };

  const logSymptom = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/records/recovery/symptoms", {
        method: "POST",
        body: JSON.stringify({ symptom, severity: Number(severity), notes }),
      });
      setSymptom("");
      setNotes("");
      showToast("Symptom diary entry recorded.", "success");
      qc.invalidateQueries({ queryKey: ["recovery"] });
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  return (
    <AppShell title={t("recovery")}>
      {isLoading ? (
        <div className="h-48 animate-pulse rounded-2xl bg-slate-200 dark:bg-slate-800" />
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="space-y-4 lg:col-span-2">
            {(data?.plans || []).map((p: any) => (
              <div key={p.id} className="mb-card">
                <div className="flex items-center justify-between">
                  <div>
                    <h2 className="text-base font-bold">{p.title}</h2>
                    <div className="text-xs text-slate-500">{p.hospital_name} • Discharged {p.discharge_date || "—"}</div>
                  </div>
                  <span className="text-lg font-extrabold text-teal-600">{p.progress_percent}%</span>
                </div>
                <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                  <div className="h-full rounded-full bg-teal-600 transition-all" style={{ width: `${p.progress_percent}%` }} />
                </div>
                <div className="mt-4 space-y-2">
                  {p.tasks.map((tk: any) => (
                    <button
                      key={tk.id}
                      onClick={() => toggleTask(tk.id)}
                      className="flex w-full items-start gap-3 rounded-xl border border-slate-100 p-3 text-left text-sm transition hover:bg-slate-50 dark:border-slate-800 dark:hover:bg-slate-800/50"
                    >
                      {tk.is_completed ? <CheckSquare className="mt-0.5 h-4 w-4 text-teal-600 shrink-0" /> : <Square className="mt-0.5 h-4 w-4 text-slate-400 shrink-0" />}
                      <div className="flex-1">
                        <div className={`font-medium ${tk.is_completed ? "line-through text-slate-400" : ""}`}>{tk.title}</div>
                        <div className="text-xs text-slate-500">{tk.task_type.replace("_", " ")} • Origin: {tk.origin.replace("_", " ")}</div>
                      </div>
                    </button>
                  ))}
                </div>
              </div>
            ))}
          </div>

          <div className="space-y-4">
            <form onSubmit={logSymptom} className="mb-card space-y-3">
              <h3 className="text-sm font-bold">Symptom Diary</h3>
              <input required className="mb-input" placeholder="Symptom (e.g. Fatigue)" value={symptom} onChange={(e) => setSymptom(e.target.value)} />
              <div>
                <label className="text-xs text-slate-500">Severity: {severity}/10</label>
                <input type="range" min={1} max={10} value={severity} onChange={(e) => setSeverity(Number(e.target.value))} className="w-full accent-teal-600" />
              </div>
              <textarea rows={2} className="mb-input" placeholder="Notes..." value={notes} onChange={(e) => setNotes(e.target.value)} />
              <button type="submit" className="mb-btn-primary w-full text-xs">Log Symptom</button>
            </form>

            <div className="mb-card space-y-2">
              <h3 className="text-sm font-bold">Recent Entries</h3>
              {(data?.symptoms || []).map((s: any) => (
                <div key={s.id} className="rounded-xl bg-slate-50 p-2.5 text-xs dark:bg-slate-800/60">
                  <div className="flex justify-between font-semibold">
                    <span>{s.symptom}</span>
                    <span>{s.severity}/10</span>
                  </div>
                  {s.notes && <div className="text-slate-500">{s.notes}</div>}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
