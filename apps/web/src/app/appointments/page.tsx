"use client";

import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarCheck, FileCheck2 } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useApp } from "@/components/providers";
import { apiFetch } from "@/lib/api";

export default function AppointmentsPage() {
  const { t, showToast } = useApp();
  const qc = useQueryClient();
  const [prep, setPrep] = useState<any | null>(null);
  const [form, setForm] = useState({ doctor_name: "", hospital_name: "", department: "Cardiology", scheduled_at: "2026-12-28T10:30", reason: "", question: "" });

  const createAppt = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/patients/appointments", {
        method: "POST",
        body: JSON.stringify({
          doctor_name: form.doctor_name,
          hospital_name: form.hospital_name,
          department: form.department,
          scheduled_at: new Date(form.scheduled_at).toISOString(),
          reason: form.reason,
          patient_questions: form.question ? [form.question] : [],
        }),
      });
      setForm({ doctor_name: "", hospital_name: "", department: "Cardiology", scheduled_at: "2026-12-28T10:30", reason: "", question: "" });
      showToast("Appointment scheduled.", "success");
      qc.invalidateQueries({ queryKey: ["appointments"] });
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const { data: appts = [], isLoading } = useQuery({
    queryKey: ["appointments"],
    queryFn: () => apiFetch<any[]>("/patients/appointments"),
  });

  const loadPrep = async (id: string) => {
    const res = await apiFetch<any>(`/patients/appointments/${id}/prep-package`);
    setPrep(res);
  };

  return (
    <AppShell title={t("appointments")}>
      {isLoading ? (
        <div className="h-40 animate-pulse rounded-2xl bg-slate-200 dark:bg-slate-800" />
      ) : (
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="space-y-3">
            <form onSubmit={createAppt} className="mb-card space-y-2.5">
              <h2 className="text-sm font-bold">Schedule Appointment</h2>
              <div className="grid gap-2 sm:grid-cols-2">
                <input required className="mb-input py-1.5 text-xs" placeholder="Doctor name" value={form.doctor_name} onChange={(e) => setForm({ ...form, doctor_name: e.target.value })} />
                <input required className="mb-input py-1.5 text-xs" placeholder="Hospital name" value={form.hospital_name} onChange={(e) => setForm({ ...form, hospital_name: e.target.value })} />
                <input className="mb-input py-1.5 text-xs" placeholder="Department" value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })} />
                <input required type="datetime-local" className="mb-input py-1.5 text-xs" value={form.scheduled_at} onChange={(e) => setForm({ ...form, scheduled_at: e.target.value })} />
              </div>
              <input className="mb-input py-1.5 text-xs" placeholder="Reason for visit" value={form.reason} onChange={(e) => setForm({ ...form, reason: e.target.value })} />
              <input className="mb-input py-1.5 text-xs" placeholder="Question to ask the doctor (optional)" value={form.question} onChange={(e) => setForm({ ...form, question: e.target.value })} />
              <button type="submit" className="mb-btn-primary w-full py-1.5 text-xs">Add Appointment</button>
            </form>
            <h2 className="text-sm font-bold pt-2">Upcoming Consultations</h2>
            {appts.map((a) => (
              <div key={a.id} className="mb-card">
                <div className="flex items-start justify-between">
                  <div>
                    <div className="flex items-center gap-2 font-bold">
                      <CalendarCheck className="h-4 w-4 text-teal-600" /> {a.doctor_name}
                    </div>
                    <div className="text-xs text-slate-500">{a.hospital_name} • {a.department}</div>
                    <div className="mt-1 text-xs font-semibold text-teal-600">{new Date(a.scheduled_at).toLocaleString()}</div>
                  </div>
                  <button onClick={() => loadPrep(a.id)} className="mb-btn-secondary py-1.5 text-xs">
                    <FileCheck2 className="h-3.5 w-3.5" /> Prep Package
                  </button>
                </div>
                {a.reason && <p className="mt-2 text-xs text-slate-600 dark:text-slate-300">Reason: {a.reason}</p>}
              </div>
            ))}
          </div>

          <div className="mb-card">
            <h2 className="text-sm font-bold">Smart Consultation Preparation Package</h2>
            {!prep ? (
              <p className="mt-3 text-xs text-slate-500">Select &quot;Prep Package&quot; on an appointment to organize relevant records, medications, allergies, and questions.</p>
            ) : (
              <div className="mt-4 space-y-4 text-xs">
                <div>
                  <div className="font-bold text-slate-700 dark:text-slate-200">Your Questions for {prep.appointment.doctor_name}</div>
                  <ul className="mt-1 list-disc pl-4 space-y-1">
                    {(prep.appointment.patient_questions || []).map((q: string, i: number) => <li key={i}>{q}</li>)}
                  </ul>
                </div>
                <div>
                  <div className="font-bold text-slate-700 dark:text-slate-200">Recommended Records to Share</div>
                  <ul className="mt-1 space-y-1">
                    {prep.recommended_records.map((r: any) => <li key={r.id} className="rounded-lg bg-slate-50 px-2.5 py-1.5 dark:bg-slate-800">{r.title} ({r.hospital_name})</li>)}
                  </ul>
                </div>
                <div>
                  <div className="font-bold text-slate-700 dark:text-slate-200">Active Medications</div>
                  <ul className="mt-1 space-y-1">
                    {prep.active_medications.map((m: any, i: number) => <li key={i}>• {m.name} {m.dosage} — {m.frequency}</li>)}
                  </ul>
                </div>
                <div>
                  <div className="font-bold text-rose-600">Documented Allergies</div>
                  <div className="mt-1">{prep.allergies.map((al: any) => `${al.substance} (${al.severity})`).join(", ") || "None"}</div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </AppShell>
  );
}
