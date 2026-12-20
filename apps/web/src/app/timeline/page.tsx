"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Building2, Calendar, Stethoscope } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useApp } from "@/components/providers";
import { apiFetch, formatVerificationLabel, verificationBadgeClass } from "@/lib/api";

export default function TimelinePage() {
  const { t } = useApp();
  const [hospital, setHospital] = useState("");
  const [eventType, setEventType] = useState("");

  const { data: events = [], isLoading } = useQuery({
    queryKey: ["timeline", hospital, eventType],
    queryFn: () => {
      const p = new URLSearchParams();
      if (hospital) p.set("hospital", hospital);
      if (eventType) p.set("event_type", eventType);
      return apiFetch<any[]>(`/records/timeline?${p.toString()}`);
    },
  });

  return (
    <AppShell title={t("timeline")}>
      <div className="mb-card mb-6 flex flex-wrap gap-3">
        <input className="mb-input max-w-xs" placeholder="Filter by hospital..." value={hospital} onChange={(e) => setHospital(e.target.value)} />
        <select className="mb-input max-w-xs" value={eventType} onChange={(e) => setEventType(e.target.value)}>
          <option value="">All Event Types</option>
          <option value="blood_test">Blood Test</option>
          <option value="lab_report">Lab Report</option>
          <option value="prescription">Prescription</option>
          <option value="consultation">Consultation</option>
          <option value="admission">Hospital Admission</option>
          <option value="discharge_summary">Discharge Summary</option>
          <option value="surgery_record">Surgery / Procedure</option>
          <option value="vaccination">Vaccination</option>
        </select>
      </div>

      {isLoading ? (
        <div className="h-48 animate-pulse rounded-2xl bg-slate-200 dark:bg-slate-800" />
      ) : (
        <div className="relative ml-3 space-y-6 border-l-2 border-teal-200 pl-6 dark:border-teal-900">
          {events.map((ev) => (
            <div key={ev.id} className="relative">
              <div className="absolute -left-[33px] top-4 h-3.5 w-3.5 rounded-full border-2 border-white bg-teal-600 shadow dark:border-slate-950" />
              <div className="mb-card">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="mb-badge bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                      {ev.event_type.replace("_", " ")}
                    </span>
                    <span className={`mb-badge ${verificationBadgeClass(ev.verification_status)}`}>
                      {formatVerificationLabel(ev.verification_status)}
                    </span>
                  </div>
                  <span className="inline-flex items-center gap-1 text-xs font-medium text-slate-500">
                    <Calendar className="h-3.5 w-3.5" /> {ev.event_date}
                  </span>
                </div>
                <h3 className="mt-2 text-base font-bold">{ev.title}</h3>
                {ev.description && <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{ev.description}</p>}
                <div className="mt-3 flex flex-wrap gap-4 text-xs text-slate-500">
                  {ev.hospital_name && (
                    <span className="inline-flex items-center gap-1"><Building2 className="h-3.5 w-3.5" /> {ev.hospital_name}</span>
                  )}
                  {ev.doctor_name && (
                    <span className="inline-flex items-center gap-1"><Stethoscope className="h-3.5 w-3.5" /> {ev.doctor_name}</span>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </AppShell>
  );
}
