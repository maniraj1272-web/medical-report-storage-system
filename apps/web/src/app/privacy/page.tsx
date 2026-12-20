import Link from "next/link";

export default function PrivacyPolicyDraftPage() {
  return (
    <main className="mx-auto max-w-3xl px-4 py-12 text-slate-800 dark:text-slate-100">
      <Link href="/" className="text-sm font-semibold text-teal-600 hover:underline">← Back to Medical Report Storage System</Link>
      <h1 className="mt-4 text-3xl font-bold">Privacy Policy (Draft)</h1>
      <p className="mt-2 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
        DRAFT DOCUMENT: Requires formal legal review under India&apos;s Digital Personal Data Protection Act, 2023 (DPDP Act) and applicable rules before real patient data is collected.
      </p>
      <section className="mt-6 space-y-4 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
        <p><strong>1. Data Ownership &amp; Purpose Limitation:</strong> Patients retain control over their uploaded records. Access by doctors, hospitals, labs, caregivers, or pharmacists requires explicit, time-limited, category-scoped consent or documented emergency break-glass justification.</p>
        <p><strong>2. Storage &amp; Encryption:</strong> Documents are stored in private object storage with zero public URLs. Access tokens are short-lived and audited on every retrieval.</p>
        <p><strong>3. AI Safety &amp; External Transfer:</strong> By default, AI features operate on a local mock provider (`ALLOW_EXTERNAL_AI_FOR_PHI=false`) so patient records are never sent to external LLM providers without explicit legal safeguards and consent.</p>
        <p><strong>4. Withdrawal &amp; Retention:</strong> Patients can revoke active consent grants and Emergency QR tokens immediately. Clinical records are archived non-destructively to preserve required provenance and audit history.</p>
      </section>
    </main>
  );
}
