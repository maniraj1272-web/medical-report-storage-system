"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ShieldCheck, Stethoscope } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useApp } from "@/components/providers";
import { apiFetch, formatVerificationLabel, verificationBadgeClass } from "@/lib/api";

export default function DoctorPortalPage() {
  const { t, showToast } = useApp();
  const [selectedDocs, setSelectedDocs] = useState<any[] | null>(null);
  const [selectedPatientId, setSelectedPatientId] = useState("");
  const [selectedName, setSelectedName] = useState("");
  const [noteComplaint, setNoteComplaint] = useState("");
  const [noteText, setNoteText] = useState("");
  const [rxMedName, setRxMedName] = useState("");
  const [rxDosage, setRxDosage] = useState("");
  const [rxFreq, setRxFreq] = useState("Once daily");
  const [breakGlassId, setBreakGlassId] = useState("");
  const [justification, setJustification] = useState("");
  const [bgProfile, setBgProfile] = useState<any | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: ["doctor-dashboard"],
    queryFn: () => apiFetch<any>("/doctor/dashboard"),
  });

  const viewAuthorizedDocs = async (patientId: string, fullName: string) => {
    try {
      const docs = await apiFetch<any[]>(`/records/documents?patient_id=${patientId}`);
      setSelectedDocs(docs);
      setSelectedPatientId(patientId);
      setSelectedName(fullName);
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const addConsultationNote = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedPatientId) return;
    try {
      await apiFetch("/doctor/encounters", {
        method: "POST",
        body: JSON.stringify({
          patient_id: selectedPatientId,
          encounter_type: "consultation",
          chief_complaint: noteComplaint,
          notes: noteText,
        }),
      });
      setNoteComplaint("");
      setNoteText("");
      showToast("Clinician-verified consultation note saved to patient timeline.", "success");
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const addPrescription = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedPatientId) return;
    try {
      await apiFetch("/records/prescriptions", {
        method: "POST",
        body: JSON.stringify({
          patient_id: selectedPatientId,
          hospital_name: "Deccan Care Hospital",
          diagnosis_notes: noteComplaint || "Follow-up prescription",
          items: [{ medicine_name: rxMedName, active_ingredient: rxMedName.split(" ")[0], dosage: rxDosage, frequency: rxFreq }],
        }),
      });
      setRxMedName("");
      setRxDosage("");
      showToast("Prescription recorded & conflict/reconciliation scan updated.", "success");
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const invokeBreakGlass = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const prof = await apiFetch<any>("/emergency/break-glass", {
        method: "POST",
        body: JSON.stringify({ patient_medical_id: breakGlassId, justification }),
      });
      setBgProfile(prof);
      showToast("Emergency break-glass access logged & patient notified.", "info");
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  return (
    <AppShell title={t("doctorPortal")}>
      {isLoading ? (
        <div className="h-48 animate-pulse rounded-2xl bg-slate-200 dark:bg-slate-800" />
      ) : (
        <div className="space-y-6">
          <div className="mb-card flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="rounded-xl bg-teal-50 p-3 text-teal-600 dark:bg-teal-950/60"><Stethoscope className="h-6 w-6" /></div>
              <div>
                <h2 className="text-lg font-bold">{data?.doctor?.full_name}</h2>
                <p className="text-xs text-slate-500">{data?.doctor?.specialization} • Reg: {data?.doctor?.registration_number}</p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <span className={`mb-badge ${verificationBadgeClass(data?.doctor?.verification_status || "pending")}`}>
                {formatVerificationLabel(data?.doctor?.verification_status || "pending")}
              </span>
              <Link href="/consents" className="mb-btn-primary py-2 text-xs">
                <ShieldCheck className="h-4 w-4" /> Request Patient Access
              </Link>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <div className="mb-card">
              <h3 className="mb-3 text-sm font-bold">Authorized Patients ({data?.authorized_patients?.length || 0})</h3>
              {(data?.authorized_patients || []).length === 0 ? (
                <p className="text-xs text-slate-500">No active consent grants yet. Request patient consent from the Consent Center.</p>
              ) : (
                <div className="space-y-3">
                  {data.authorized_patients.map((p: any) => (
                    <div key={p.patient_id} className="rounded-xl border border-slate-100 p-3.5 text-sm dark:border-slate-800">
                      <div className="flex items-center justify-between">
                        <div>
                          <div className="font-bold">{p.full_name} • {p.medical_id}</div>
                          <div className="text-xs text-slate-500">Blood: {p.blood_group} • Purpose: {p.purpose}</div>
                          <div className="text-[11px] text-teal-600">Scopes: {(p.allowed_categories || []).join(", ")}</div>
                        </div>
                        <button onClick={() => viewAuthorizedDocs(p.patient_id, p.full_name)} className="mb-btn-secondary py-1.5 text-xs">
                          View Authorized Records
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="mb-card">
              <h3 className="mb-3 text-sm font-bold">
                {selectedName ? `Authorized Documents — ${selectedName}` : "Selected Patient Records"}
              </h3>
              {!selectedDocs ? (
                <p className="text-xs text-slate-500">Select an authorized patient to inspect strictly scoped medical records.</p>
              ) : selectedDocs.length === 0 ? (
                <p className="text-xs text-slate-500">No documents inside the approved consent categories.</p>
              ) : (
                <div className="space-y-2 text-xs">
                  {selectedDocs.map((d) => (
                    <div key={d.id} className="rounded-xl bg-slate-50 p-3 dark:bg-slate-800/60">
                      <div className="font-bold">{d.title}</div>
                      <div className="text-slate-500">{d.category} • {d.hospital_name} • {d.document_date}</div>
                      {d.extracted_summary && <div className="mt-1">{d.extracted_summary}</div>}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {selectedPatientId && (
            <div className="grid gap-6 lg:grid-cols-2">
              <form onSubmit={addConsultationNote} className="mb-card space-y-3">
                <h3 className="text-sm font-bold">Add Consultation Note — {selectedName}</h3>
                <input required className="mb-input" placeholder="Chief complaint / visit reason" value={noteComplaint} onChange={(e) => setNoteComplaint(e.target.value)} />
                <textarea required rows={3} className="mb-input" placeholder="Clinical assessment & follow-up instructions..." value={noteText} onChange={(e) => setNoteText(e.target.value)} />
                <button type="submit" className="mb-btn-primary text-xs">Save Verified Consultation Note</button>
              </form>
              <form onSubmit={addPrescription} className="mb-card space-y-3">
                <h3 className="text-sm font-bold">Issue Prescription Record — {selectedName}</h3>
                <input required className="mb-input" placeholder="Medicine name (e.g. Amlodipine)" value={rxMedName} onChange={(e) => setRxMedName(e.target.value)} />
                <div className="grid gap-3 sm:grid-cols-2">
                  <input required className="mb-input" placeholder="Dosage (e.g. 5mg)" value={rxDosage} onChange={(e) => setRxDosage(e.target.value)} />
                  <input required className="mb-input" placeholder="Frequency" value={rxFreq} onChange={(e) => setRxFreq(e.target.value)} />
                </div>
                <button type="submit" className="mb-btn-primary text-xs">Record Verified Prescription</button>
              </form>
            </div>
          )}

          <form onSubmit={invokeBreakGlass} className="mb-card border-rose-200 bg-rose-50/40 space-y-3 dark:border-rose-900 dark:bg-rose-950/20">
            <h3 className="text-sm font-bold text-rose-700 dark:text-rose-300">Emergency Break-Glass Access (Audited &amp; Alerted)</h3>
            <div className="grid gap-3 sm:grid-cols-3">
              <input required className="mb-input" placeholder="Patient Medical ID (e.g. MB-ANNY-2026)" value={breakGlassId} onChange={(e) => setBreakGlassId(e.target.value)} />
              <input required minLength={15} className="mb-input sm:col-span-2" placeholder="Mandatory clinical justification (min 15 chars)" value={justification} onChange={(e) => setJustification(e.target.value)} />
            </div>
            <button type="submit" className="rounded-xl bg-rose-600 px-4 py-2 text-xs font-semibold text-white hover:bg-rose-700">
              Invoke Logged Emergency Access
            </button>
            {bgProfile && (
              <div className="rounded-xl bg-white p-3 text-xs dark:bg-slate-900">
                <strong>{bgProfile.patient_name}</strong> ({bgProfile.blood_group}) • Allergies: {(bgProfile.allergies || []).join(", ") || "None"} • Emergency Contact: {bgProfile.emergency_contact_phone}
              </div>
            )}
          </form>
        </div>
      )}
    </AppShell>
  );
}
