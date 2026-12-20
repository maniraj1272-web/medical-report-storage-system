"use client";

import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AppShell } from "@/components/layout/AppShell";
import { useApp } from "@/components/providers";
import { apiFetch, API_BASE, getStoredToken } from "@/lib/api";

export default function ExpensesPage() {
  const { t, showToast } = useApp();
  const qc = useQueryClient();
  const [form, setForm] = useState({ category: "diagnostic", provider_name: "", description: "", amount_inr: "", expense_date: "2026-12-20" });
  const [polForm, setPolForm] = useState({ provider_name: "", policy_number_last4: "", policy_type: "Family Floater", sum_insured_inr: "500000" });

  const exportPdf = async () => {
    try {
      const res = await fetch(`${API_BASE}/patients/expenses/pdf`, {
        headers: { Authorization: `Bearer ${getStoredToken()}` },
      });
      if (!res.ok) throw new Error("PDF export failed");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "medibridge_expenses.pdf";
      a.click();
      URL.revokeObjectURL(url);
      showToast("Expense report PDF downloaded.", "success");
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const addPolicy = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/patients/insurance", {
        method: "POST",
        body: JSON.stringify({ ...polForm, sum_insured_inr: Number(polForm.sum_insured_inr) }),
      });
      showToast("Insurance policy saved.", "success");
      setPolForm({ provider_name: "", policy_number_last4: "", policy_type: "Family Floater", sum_insured_inr: "500000" });
      qc.invalidateQueries({ queryKey: ["expenses"] });
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const { data, isLoading } = useQuery({
    queryKey: ["expenses"],
    queryFn: () => apiFetch<any>("/patients/expenses"),
  });

  const addExpense = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/patients/expenses", {
        method: "POST",
        body: JSON.stringify({ ...form, amount_inr: Number(form.amount_inr) }),
      });
      showToast("Expense logged.", "success");
      setForm({ category: "diagnostic", provider_name: "", description: "", amount_inr: "", expense_date: "2026-12-20" });
      qc.invalidateQueries({ queryKey: ["expenses"] });
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const chartData = Object.entries(data?.by_category || {}).map(([name, amount]) => ({ name, amount }));

  return (
    <AppShell title={t("expenses")}>
      {isLoading ? (
        <div className="h-48 animate-pulse rounded-2xl bg-slate-200 dark:bg-slate-800" />
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="space-y-6 lg:col-span-2">
            <div className="mb-card">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-sm font-bold">Healthcare Spend by Category (INR)</h2>
                <div className="flex items-center gap-3">
                  <span className="text-lg font-extrabold text-teal-600">₹{Number(data?.total_inr || 0).toLocaleString("en-IN")}</span>
                  <button onClick={exportPdf} className="mb-btn-secondary py-1.5 text-xs">Export PDF</button>
                </div>
              </div>
              <div className="mt-4 h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                    <YAxis tick={{ fontSize: 12 }} />
                    <Tooltip />
                    <Bar dataKey="amount" fill="#0d9488" radius={[8, 8, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="mb-card overflow-x-auto">
              <h3 className="mb-3 text-sm font-bold">Expense History</h3>
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-100 text-xs text-slate-500 dark:border-slate-800">
                  <tr>
                    <th className="py-2">Date</th>
                    <th className="py-2">Provider</th>
                    <th className="py-2">Description</th>
                    <th className="py-2 text-right">Amount</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {(data?.expenses || []).map((e: any) => (
                    <tr key={e.id}>
                      <td className="py-2 text-xs">{e.expense_date}</td>
                      <td className="py-2 font-medium">{e.provider_name}</td>
                      <td className="py-2 text-xs text-slate-500">{e.description}</td>
                      <td className="py-2 text-right font-bold">₹{Number(e.amount_inr).toLocaleString("en-IN")}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="space-y-4">
            <form onSubmit={addExpense} className="mb-card space-y-3">
              <h3 className="text-sm font-bold">Add Healthcare Expense</h3>
              <select className="mb-input" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
                <option value="hospital">Hospital</option>
                <option value="diagnostic">Diagnostic</option>
                <option value="medication">Medication</option>
                <option value="consultation">Consultation</option>
              </select>
              <input required className="mb-input" placeholder="Provider name" value={form.provider_name} onChange={(e) => setForm({ ...form, provider_name: e.target.value })} />
              <input required className="mb-input" placeholder="Description" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
              <input required type="number" className="mb-input" placeholder="Amount (INR)" value={form.amount_inr} onChange={(e) => setForm({ ...form, amount_inr: e.target.value })} />
              <input required type="date" className="mb-input" value={form.expense_date} onChange={(e) => setForm({ ...form, expense_date: e.target.value })} />
              <button type="submit" className="mb-btn-primary w-full text-xs">Save Expense</button>
            </form>

            <div className="mb-card space-y-2 text-xs">
              <h3 className="text-sm font-bold">Insurance Policies</h3>
              {(data?.policies || []).map((p: any) => (
                <div key={p.id} className="rounded-xl bg-teal-50/70 p-3 dark:bg-teal-950/30">
                  <div className="font-bold">{p.provider_name}</div>
                  <div>{p.policy_type} • {p.policy_number_masked}</div>
                  <div className="font-semibold text-teal-700 dark:text-teal-300">Sum Insured: ₹{Number(p.sum_insured_inr).toLocaleString("en-IN")}</div>
                </div>
              ))}
              <div className="pt-2 font-bold text-slate-700 dark:text-slate-200">Claim Preparation Checklist</div>
              <ul className="list-disc pl-4 space-y-1 text-slate-500">
                {(data?.claim_checklist || []).map((c: string) => <li key={c}>{c}</li>)}
              </ul>
              <form onSubmit={addPolicy} className="space-y-2 border-t border-slate-100 pt-3 dark:border-slate-800">
                <div className="font-bold text-slate-700 dark:text-slate-200">Add Insurance Policy</div>
                <input required className="mb-input py-1.5 text-xs" placeholder="Insurer name" value={polForm.provider_name} onChange={(e) => setPolForm({ ...polForm, provider_name: e.target.value })} />
                <div className="grid grid-cols-2 gap-2">
                  <input required className="mb-input py-1.5 text-xs" placeholder="Last 4 digits" value={polForm.policy_number_last4} onChange={(e) => setPolForm({ ...polForm, policy_number_last4: e.target.value })} />
                  <input required type="number" className="mb-input py-1.5 text-xs" placeholder="Sum INR" value={polForm.sum_insured_inr} onChange={(e) => setPolForm({ ...polForm, sum_insured_inr: e.target.value })} />
                </div>
                <button type="submit" className="mb-btn-secondary w-full py-1.5 text-xs">Save Policy</button>
              </form>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
