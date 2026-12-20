import Link from "next/link";

export default function TermsDraftPage() {
  return (
    <main className="mx-auto max-w-3xl px-4 py-12 text-slate-800 dark:text-slate-100">
      <Link href="/" className="text-sm font-semibold text-teal-600 hover:underline">← Back to Medical Report Storage System</Link>
      <h1 className="mt-4 text-3xl font-bold">Terms of Service (Draft)</h1>
      <p className="mt-2 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
        DRAFT DOCUMENT: Requires formal legal counsel review prior to commercial launch.
      </p>
      <section className="mt-6 space-y-4 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
        <p><strong>1. Demonstration Scope:</strong> This build is intended for synthetic demonstration and engineering development only. Do not upload real Protected Health Information (PHI).</p>
        <p><strong>2. No Medical Advice:</strong> AI Health Passports, OCR extractions, lab charts, and synthetic medication reconciliation alerts do not constitute medical diagnosis, prescriptions, or clinical advice. Always consult qualified healthcare professionals.</p>
        <p><strong>3. No Government Certification Claim:</strong> ABDM/ABHA modules run in mock/sandbox mode only and do not represent official NHA certification.</p>
      </section>
    </main>
  );
}
