# Privacy Design (DPDP Act 2023 Awareness)

> **Disclaimer:** Technical design choices here are informed by privacy-by-design principles and awareness of India's **Digital Personal Data Protection Act, 2023 (DPDP Act)** and **EHR Standards for India**. Formal legal compliance requires review by qualified legal counsel.

- **Data Minimization:** Emergency QR exposes only patient-selected fields; notifications avoid sensitive diagnoses on lock screens.
- **Purpose & Duration Limitation:** Consent grants require explicit `purpose`, `allowed_categories` / `allowed_record_ids`, and automatic `expires_at` enforcement.
- **Right to Withdraw Consent:** One-click revocation immediately blocks future backend access (`HTTP 403`).
- **Guardian Authorization for Minors:** Family Vault flags minor profiles (`is_minor=true`) and tracks explicit `guardian_user_id`.
- **Retention & Integrity:** Medical records retain provenance, version history, and audit trails rather than destructive hard-deletes where clinical retention applies.
- **Zero Real Data in Dev:** All seeded data and tests use strictly synthetic patient profiles.
