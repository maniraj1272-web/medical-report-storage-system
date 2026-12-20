# MediBridge — Implementation Plan

**Tagline:** One Patient. One Identity. One Connected Health History.

> [!IMPORTANT]
> MediBridge is built as a modular, production-oriented healthcare ecosystem foundation using **synthetic data only** in development. All ABDM/ABHA, drug-interaction, malware-scanning, and external AI integrations clearly distinguish mock/sandbox adapters from real certified services. Technical implementation alone does not constitute legal compliance, clinical validation, or regulatory certification.

## Phased Execution Roadmap

### Phase 1: Foundation (Current)
- Initialize monorepo layout (`apps/web`, `apps/mobile`, `services/api`, `services/ai`, `services/worker`, `packages/*`, `infrastructure/*`, `database/`, `tests/`, `docs/`, `scripts/`).
- Design normalized SQLAlchemy 2.0 database schema covering 35+ tables with UUID primary keys, foreign keys, indexes, constraints, provenance, and verification statuses.
- Provide Alembic migrations and PostgreSQL-ready DDL plus SQLite zero-Docker fallback.
- Implement FastAPI modular backend with Argon2id hashing, JWT access/refresh rotation, MFA (TOTP), session/device management, login history, RBAC, patient-level authorization, tenant isolation, rate limiting, and audit logging.
- Build synthetic seed script creating realistic Indian healthcare demo data (Apollo-style / Yashoda-style fictional hospitals: *Deccan Care Hospital*, *Godavari Multi-Specialty Hospital*, *Kaveri Diagnostics*, fictional doctors, patients, lab reports, prescriptions, conditions, allergies, consent grants, recovery plans, insurance policies, and expenses).

### Phase 2: Core Healthcare Records & Portals
- Private encrypted object storage abstraction (S3/MinIO + local private filesystem fallback — never exposing public URLs).
- Universal medical document upload (PDF, JPG, JPEG, PNG), MIME/magic-byte validation, SHA-256 duplicate detection, malware scan hook, version history, and secure authorized download streaming.
- Patient-controlled consent management (request, selective scope/categories/record IDs, time-limited expiry, purpose, approve/reject/revoke, automatic expiry enforcement on every backend endpoint).
- Medical timeline across hospitals, doctors, visits, labs, prescriptions, surgeries, immunizations, and discharges.
- Dedicated portals for all 7 roles: Patient, Doctor, Hospital Admin, Diagnostic Lab Staff, Authorized Caregiver, Pharmacist, and Platform Admin.

### Phase 3: Intelligent Healthcare
- Asynchronous document processing pipeline (`services/worker` + `services/ai`): validation → scan → store → PDF/OCR text extraction → classification → structured medical extraction → uncertainty flagging → human review queue → timeline commit.
- Source-linked **AI Health Passport** (printable/exportable, clinician-reviewable, provenance-backed, never diagnoses or prescribes).
- Conversational **AI Healthcare Assistant** with patient-isolated RAG, prompt-injection defense, source citations, conversation history, and English/Hindi/Telugu support.
- Lab report comparison & health trend analytics (unit normalization, reference ranges, side-by-side comparison, patient-entered vs lab-verified tags).
- Prescription safety & medication reconciliation engine (synthetic clearly-labeled dataset; alerts for clinician review only).
- Medical record conflict detection engine & review queue.

### Phase 4: Connected Healthcare
- Emergency Medical QR Card (patient-approved minimal profile, revocable token, rate limiting, emergency audit log, printable wallet card, authenticated emergency break-glass access).
- Family Health Vault (separate linked profiles for parents/children/dependents, minor guardian authorization, delegated consent, revocation).
- Post-discharge recovery plans (AI-proposed or clinician-entered tasks requiring confirmation, checklist, symptom diary, progress tracking).
- Smart medical appointment preparation package.
- HL7 FHIR R4 import/export module (Patient, Practitioner, Organization, Encounter, Observation, DiagnosticReport, Condition, MedicationRequest, AllergyIntolerance, Immunization, DocumentReference, Consent, Provenance, AuditEvent, Bundle).
- ABDM / ABHA mock/sandbox adapter (clearly labeled; never fabricates real ABHA IDs or claims government certification).
- Healthcare expense & insurance claim organizer.
- Centralized notification system (in-app, email console adapter, push architecture) without exposing PHI on lock screens.

### Phase 5: Security, Quality, Mobile & DevOps
- Next.js 15 + React + TypeScript + Tailwind CSS + Lucide + Recharts + TanStack Query web application with light/dark mode, large-text & high-contrast accessibility modes, and English/Hindi/Telugu UI dictionaries.
- React Native + Expo Router mobile app with SecureStore, emergency offline profile, camera upload integration, and multilingual support.
- Dockerfiles, `docker-compose.yml` (`postgres`, `redis`, `minio`, `api`, `worker`, `web`, `nginx`, `prometheus`, `grafana`), GitHub Actions CI workflow, backup/restore scripts.
- Comprehensive automated Pytest suite (auth, RBAC, IDOR/BOLA, tenant isolation, consent expiry, uploads, OCR pipeline, AI source citations & isolation, FHIR validation, security regressions, end-to-end 19-step acceptance workflow).
- Browser E2E verification via Playwright and screenshot capture.

### Phase 6: Advanced Integrations (Future Production Readiness)
- Production ABDM NHA onboarding, HFR/HPR live lookup, encrypted Fidelius key exchange.
- Licensed clinical drug-interaction knowledge base (e.g., CIMS/MediSpan/DrugBank).
- Real ClamAV daemon integration and enterprise KMS/HSM encryption.
- Legal DPDP Act 2023 compliance review, clinical safety validation (SaMD assessment), and independent penetration testing.
