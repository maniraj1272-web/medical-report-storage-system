"use client";

import React, { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { CheckCircle2, UserCheck } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useApp } from "@/components/providers";
import { apiFetch } from "@/lib/api";

export default function ProfilePage() {
  const { user, showToast, refreshUser } = useApp();
  const [form, setForm] = useState({
    blood_group: "",
    phone: "",
    city: "",
    state: "",
    emergency_contact_name: "",
    emergency_contact_phone: "",
    emergency_contact_relation: "",
    family_history_notes: "",
  });
  const [otpCode, setOtpCode] = useState("");
  const [otpHint, setOtpHint] = useState("");

  const { data } = useQuery({
    queryKey: ["patient-dashboard"],
    queryFn: () => apiFetch<any>("/patients/me/dashboard"),
    enabled: user?.role === "patient",
  });

  useEffect(() => {
    if (data?.patient) {
      setForm({
        blood_group: data.patient.blood_group || "",
        phone: user?.phone || "",
        city: data.patient.city || "",
        state: data.patient.state || "",
        emergency_contact_name: data.patient.emergency_contact_name || "",
        emergency_contact_phone: data.patient.emergency_contact_phone || "",
        emergency_contact_relation: "",
        family_history_notes: "",
      });
    }
  }, [data, user]);

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/patients/me/profile", { method: "PUT", body: JSON.stringify(form) });
      showToast("Profile updated (changes labeled patient-reported).", "success");
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const verifyEmailDev = async () => {
    await apiFetch("/auth/verify-email/simulate", { method: "POST" });
    showToast("Email marked verified (dev simulation).", "success");
    await refreshUser();
  };

  const requestOtp = async () => {
    const res = await apiFetch<any>("/auth/verify-phone/request", { method: "POST" });
    setOtpHint(res.demo_hint || "OTP sent.");
  };

  const confirmOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/auth/verify-phone/confirm", { method: "POST", body: JSON.stringify({ otp_code: otpCode }) });
      showToast("Phone verified (dev mock SMS).", "success");
      setOtpCode("");
      await refreshUser();
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  return (
    <AppShell title="Profile & Verification">
      <div className="grid gap-6 lg:grid-cols-2">
        {user?.role === "patient" && (
          <form onSubmit={saveProfile} className="mb-card space-y-3">
            <h2 className="flex items-center gap-2 text-sm font-bold"><UserCheck className="h-4 w-4 text-teal-600" /> Patient Health Profile</h2>
            <div className="grid gap-3 sm:grid-cols-2">
              <input className="mb-input" placeholder="Blood group (e.g. B+)" value={form.blood_group} onChange={(e) => setForm({ ...form, blood_group: e.target.value })} />
              <input className="mb-input" placeholder="Phone number" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
              <input className="mb-input" placeholder="City" value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} />
              <input className="mb-input" placeholder="State" value={form.state} onChange={(e) => setForm({ ...form, state: e.target.value })} />
              <input className="mb-input" placeholder="Emergency contact name" value={form.emergency_contact_name} onChange={(e) => setForm({ ...form, emergency_contact_name: e.target.value })} />
              <input className="mb-input" placeholder="Emergency contact phone" value={form.emergency_contact_phone} onChange={(e) => setForm({ ...form, emergency_contact_phone: e.target.value })} />
            </div>
            <textarea rows={3} className="mb-input" placeholder="Documented family history notes (optional)" value={form.family_history_notes} onChange={(e) => setForm({ ...form, family_history_notes: e.target.value })} />
            <button type="submit" className="mb-btn-primary text-xs">Save Profile Changes</button>
          </form>
        )}

        <div className="space-y-4">
          <div className="mb-card">
            <h3 className="text-sm font-bold">Account Verification Status</h3>
            <div className="mt-3 space-y-2 text-xs">
              <div className="flex items-center justify-between rounded-xl bg-slate-50 p-3 dark:bg-slate-800/60">
                <span>Email: <strong>{user?.email}</strong></span>
                {user?.email_verified ? (
                  <span className="inline-flex items-center gap-1 font-semibold text-emerald-600"><CheckCircle2 className="h-3.5 w-3.5" /> Verified</span>
                ) : (
                  <button onClick={verifyEmailDev} className="text-teal-600 font-semibold hover:underline">Simulate verify (dev)</button>
                )}
              </div>
              <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-800/60">
                <div className="flex items-center justify-between">
                  <span>Phone OTP Verification (Dev Mock Adapter)</span>
                  <button onClick={requestOtp} className="text-teal-600 font-semibold hover:underline">Send Demo OTP</button>
                </div>
                {otpHint && <p className="mt-1 text-amber-700">{otpHint}</p>}
                <form onSubmit={confirmOtp} className="mt-2 flex gap-2">
                  <input className="mb-input py-1.5 text-xs" placeholder="Enter OTP (123456)" value={otpCode} onChange={(e) => setOtpCode(e.target.value)} />
                  <button type="submit" className="mb-btn-secondary py-1.5 text-xs">Confirm</button>
                </form>
              </div>
            </div>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
