"use client";

import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Archive, CheckCircle2, Download, Eye, FileText, GitBranch, RefreshCw, Search, ShieldAlert, UploadCloud, X } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useApp } from "@/components/providers";
import { apiFetch, API_BASE, formatVerificationLabel, getStoredToken, verificationBadgeClass } from "@/lib/api";

export default function RecordsPage() {
  const { showToast, t } = useApp();
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [uploading, setUploading] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [uploadCat, setUploadCat] = useState("blood_test");
  const [hospital, setHospital] = useState("");
  const [docDate, setDocDate] = useState("");
  const [pendingOcr, setPendingOcr] = useState<any | null>(null);
  const [versionDocId, setVersionDocId] = useState<string | null>(null);
  const [versionFile, setVersionFile] = useState<File | null>(null);
  const [versionNote, setVersionNote] = useState("");
  const [previewUrl, setPreviewUrl] = useState<{ url: string; mime: string; title: string } | null>(null);

  const { data: docs = [], isLoading } = useQuery({
    queryKey: ["documents", search, category],
    queryFn: () => {
      const p = new URLSearchParams();
      if (search) p.set("q", search);
      if (category) p.set("category", category);
      return apiFetch<any[]>(`/records/documents?${p.toString()}`);
    },
  });

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      showToast("Please select a PDF, JPG, or PNG file.", "error");
      return;
    }
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("title", title || file.name);
      fd.append("category", uploadCat);
      if (hospital) fd.append("hospital_name", hospital);
      if (docDate) fd.append("document_date", docDate);
      fd.append("run_ocr", "true");

      const res = await apiFetch<any>("/records/documents/upload", { method: "POST", body: fd });
      showToast("Document encrypted & stored privately. OCR extraction ready for review.", "success");
      setFile(null);
      setTitle("");
      setHospital("");
      setDocDate("");
      if (res.ocr_job) setPendingOcr(res.ocr_job);
      qc.invalidateQueries({ queryKey: ["documents"] });
      qc.invalidateQueries({ queryKey: ["patient-dashboard"] });
    } catch (err: any) {
      showToast(err.message || "Upload failed", "error");
    } finally {
      setUploading(false);
    }
  };

  const approveOcr = async () => {
    if (!pendingOcr) return;
    try {
      const res = await apiFetch<any>(`/records/ocr/${pendingOcr.id}/approve`, {
        method: "POST",
        body: JSON.stringify(pendingOcr.extracted_payload),
      });
      showToast(`Confirmed! Saved ${res.saved_labs} lab value(s) and ${res.saved_medications} medication(s).`, "success");
      setPendingOcr(null);
      qc.invalidateQueries({ queryKey: ["documents"] });
      qc.invalidateQueries({ queryKey: ["lab-analytics"] });
    } catch (err: any) {
      showToast(err.message || "Could not approve OCR", "error");
    }
  };

  const secureDownload = async (doc: any) => {
    try {
      const res = await fetch(`${API_BASE}/records/documents/${doc.id}/download`, {
        headers: { Authorization: `Bearer ${getStoredToken()}` },
      });
      if (!res.ok) throw new Error("Download denied or unavailable");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = doc.original_filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const uploadNewVersion = async (docId: string) => {
    if (!versionFile) {
      showToast("Choose a file for the new version.", "error");
      return;
    }
    try {
      const fd = new FormData();
      fd.append("file", versionFile);
      fd.append("change_note", versionNote || "Revised document uploaded");
      await apiFetch(`/records/documents/${docId}/versions`, { method: "POST", body: fd });
      showToast("New document version saved. Previous version preserved in history.", "success");
      setVersionDocId(null);
      setVersionFile(null);
      setVersionNote("");
      qc.invalidateQueries({ queryKey: ["documents"] });
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const archiveDoc = async (docId: string) => {
    try {
      await apiFetch(`/records/documents/${docId}/archive`, { method: "POST" });
      showToast("Document archived non-destructively (audit trail preserved).", "info");
      qc.invalidateQueries({ queryKey: ["documents"] });
      qc.invalidateQueries({ queryKey: ["patient-dashboard"] });
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const openPreview = async (doc: any) => {
    try {
      const res = await fetch(`${API_BASE}/records/documents/${doc.id}/preview`, {
        headers: { Authorization: `Bearer ${getStoredToken()}` },
      });
      if (!res.ok) throw new Error("Preview unauthorized or unavailable");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      setPreviewUrl({ url, mime: doc.mime_type, title: doc.title });
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const closePreview = () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl.url);
    setPreviewUrl(null);
  };

  const reprocessOcr = async (docId: string) => {
    try {
      const job = await apiFetch<any>(`/records/documents/${docId}/reprocess-ocr`, { method: "POST" });
      setPendingOcr(job);
      showToast("OCR re-run complete — review extracted fields.", "info");
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  return (
    <AppShell title={t("records")}>
      <div className="grid gap-6 lg:grid-cols-3">
        {/* Upload panel */}
        <form onSubmit={handleUpload} className="mb-card space-y-3 lg:col-span-1 h-fit">
          <div className="flex items-center gap-2 text-sm font-bold">
            <UploadCloud className="h-4 w-4 text-teal-600" /> {t("uploadRecord")}
          </div>
          <p className="text-xs text-slate-500">PDF, JPG, JPEG, or PNG (max 25 MB). Stored in private object storage with SHA-256 deduplication and OCR extraction.</p>
          <input
            type="file"
            accept=".pdf,.jpg,.jpeg,.png"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
            className="block w-full rounded-xl border border-dashed border-slate-300 bg-slate-50 p-3 text-xs dark:border-slate-700 dark:bg-slate-800"
          />
          <input required className="mb-input" placeholder="Document title" value={title} onChange={(e) => setTitle(e.target.value)} />
          <select className="mb-input" value={uploadCat} onChange={(e) => setUploadCat(e.target.value)}>
            <option value="blood_test">Blood Test Report</option>
            <option value="lab_report">Laboratory Report</option>
            <option value="prescription">Prescription</option>
            <option value="discharge_summary">Discharge Summary</option>
            <option value="mri_report">MRI Report</option>
            <option value="ct_scan">CT Scan Report</option>
            <option value="xray_report">X-Ray Report</option>
            <option value="vaccination">Vaccination Certificate</option>
            <option value="surgery_record">Surgery Record</option>
            <option value="consultation">Consultation Record</option>
            <option value="medical_bill">Medical Bill</option>
            <option value="insurance">Insurance Document</option>
          </select>
          <input className="mb-input" placeholder="Hospital / Lab name (optional)" value={hospital} onChange={(e) => setHospital(e.target.value)} />
          <input type="date" className="mb-input" value={docDate} onChange={(e) => setDocDate(e.target.value)} />
          <button disabled={uploading} type="submit" className="mb-btn-primary w-full">
            {uploading ? "Scanning & Processing OCR..." : "Upload & Run OCR"}
          </button>
        </form>

        {/* Document Vault */}
        <div className="space-y-4 lg:col-span-2">
          <div className="mb-card flex flex-wrap gap-3">
            <div className="relative flex-1 min-w-[200px]">
              <Search className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
              <input
                className="mb-input pl-9"
                placeholder="Search title, hospital, doctor, or OCR text..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>
            <select className="mb-input w-48" value={category} onChange={(e) => setCategory(e.target.value)}>
              <option value="">All Categories</option>
              <option value="blood_test">Blood Test</option>
              <option value="lab_report">Lab Report</option>
              <option value="prescription">Prescription</option>
              <option value="discharge_summary">Discharge Summary</option>
              <option value="vaccination">Vaccination</option>
            </select>
          </div>

          {pendingOcr && (
            <div className="mb-card border-amber-300 bg-amber-50/70 dark:border-amber-800 dark:bg-amber-950/30">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold text-amber-900 dark:text-amber-200">
                  OCR Extraction Review Required (Confidence: {Math.round((pendingOcr.confidence_score || 0) * 100)}%)
                </h3>
                <button onClick={() => setPendingOcr(null)} className="text-xs text-slate-500">Dismiss</button>
              </div>
              <p className="mt-1 text-xs text-amber-800 dark:text-amber-300">
                Engine: {pendingOcr.engine_used} • Uncertain fields: {(pendingOcr.uncertain_fields || []).join(", ") || "None"}
              </p>
              <pre className="mt-3 max-h-48 overflow-auto rounded-xl bg-white p-3 text-xs text-slate-700 dark:bg-slate-900 dark:text-slate-200">
                {JSON.stringify(pendingOcr.extracted_payload, null, 2)}
              </pre>
              <div className="mt-3 flex gap-2">
                <button onClick={approveOcr} className="mb-btn-primary py-2 text-xs">
                  <CheckCircle2 className="h-4 w-4" /> Confirm &amp; Save to Timeline
                </button>
              </div>
            </div>
          )}

          {isLoading ? (
            <div className="h-40 animate-pulse rounded-2xl bg-slate-200 dark:bg-slate-800" />
          ) : docs.length === 0 ? (
            <div className="mb-card text-center text-sm text-slate-500">No authorized documents match your search.</div>
          ) : (
            <div className="space-y-3">
              {docs.map((d) => (
                <div key={d.id} className="mb-card flex flex-wrap items-start justify-between gap-4">
                  <div className="flex gap-3 min-w-0">
                    <div className="rounded-xl bg-teal-50 p-2.5 text-teal-600 h-fit dark:bg-teal-950/60 dark:text-teal-300">
                      <FileText className="h-5 w-5" />
                    </div>
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <h3 className="font-bold text-slate-900 dark:text-white">{d.title}</h3>
                        <span className={`mb-badge ${verificationBadgeClass(d.verification_status)}`}>
                          {formatVerificationLabel(d.verification_status)}
                        </span>
                        {d.is_duplicate && (
                          <span className="mb-badge border border-amber-200 bg-amber-50 text-amber-700">Duplicate Hash</span>
                        )}
                        {d.prompt_injection_flagged && (
                          <span className="mb-badge border border-rose-200 bg-rose-50 text-rose-700">
                            <ShieldAlert className="h-3 w-3" /> Sanitized
                          </span>
                        )}
                      </div>
                      <div className="mt-1 text-xs text-slate-500">
                        {d.category.replace("_", " ")} • {d.hospital_name || "Facility unspecified"} • {d.doctor_name || "Doctor unspecified"} • {d.document_date || "Date missing"}
                      </div>
                      {d.extracted_summary && <p className="mt-1.5 text-xs text-slate-600 dark:text-slate-300">{d.extracted_summary}</p>}
                    </div>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-[11px] font-medium text-slate-400">v{d.version_number}</span>
                    <button onClick={() => openPreview(d)} className="mb-btn-secondary py-1.5 text-xs" title="Secure inline preview">
                      <Eye className="h-3.5 w-3.5" /> Preview
                    </button>
                    <button onClick={() => reprocessOcr(d.id)} className="mb-btn-secondary py-1.5 text-xs" title="Re-run OCR extraction">
                      <RefreshCw className="h-3.5 w-3.5" /> OCR
                    </button>
                    <button onClick={() => secureDownload(d)} className="mb-btn-secondary py-1.5 text-xs">
                      <Download className="h-3.5 w-3.5" /> Download
                    </button>
                    <button onClick={() => setVersionDocId(versionDocId === d.id ? null : d.id)} className="mb-btn-secondary py-1.5 text-xs" title="Upload new version">
                      <GitBranch className="h-3.5 w-3.5" /> New Version
                    </button>
                    <button onClick={() => archiveDoc(d.id)} className="rounded-xl border border-slate-200 p-2 text-slate-400 hover:bg-slate-100 hover:text-rose-600 dark:border-slate-700" title="Archive (retention-safe)" aria-label="Archive document">
                      <Archive className="h-3.5 w-3.5" />
                    </button>
                  </div>
                  {versionDocId === d.id && (
                    <div className="w-full rounded-xl border border-slate-200 bg-slate-50 p-3 dark:border-slate-700 dark:bg-slate-800/60">
                      <div className="flex flex-wrap gap-2">
                        <input type="file" accept=".pdf,.jpg,.jpeg,.png" onChange={(e) => setVersionFile(e.target.files?.[0] || null)} className="text-xs" />
                        <input className="mb-input flex-1 min-w-[180px] py-1.5 text-xs" placeholder="Change note (e.g. Corrected lab stamp)" value={versionNote} onChange={(e) => setVersionNote(e.target.value)} />
                        <button onClick={() => uploadNewVersion(d.id)} className="mb-btn-primary py-1.5 text-xs">Save v{d.version_number + 1}</button>
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {previewUrl && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 p-4" role="dialog" aria-label="Document Preview">
          <div className="flex h-[85vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl bg-white shadow-2xl dark:bg-slate-900">
            <div className="flex items-center justify-between border-b border-slate-200 px-5 py-3 dark:border-slate-800">
              <div className="truncate text-sm font-bold">{previewUrl.title} (Authenticated Private Stream)</div>
              <button onClick={closePreview} className="rounded-lg p-1.5 hover:bg-slate-100 dark:hover:bg-slate-800" aria-label="Close preview">
                <X className="h-5 w-5" />
              </button>
            </div>
            <div className="flex-1 bg-slate-100 dark:bg-slate-950">
              {previewUrl.mime === "application/pdf" ? (
                <iframe src={previewUrl.url} title={previewUrl.title} className="h-full w-full" />
              ) : (
                <img src={previewUrl.url} alt={previewUrl.title} className="mx-auto h-full max-h-full object-contain p-4" />
              )}
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
