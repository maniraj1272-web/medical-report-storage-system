# MediBridge — Testing Guide

## Automated Backend, Security & 19-Step Acceptance Tests
Location: [test_medibridge_e2e.py](file:///C:/Users/india/.gemini/antigravity/scratch/medibridge/tests/backend/test_medibridge_e2e.py)

Covers:
- Registration, login, `platform_admin` self-registration block (403), verification workflow.
- Deny-by-default authorization: doctor denied before consent, unrelated patient denied (IDOR/BOLA), platform admin denied clinical PHI access.
- Private document upload validation: fake PDF magic bytes & EICAR malware signature blocked.
- PDF OCR extraction, uncertain field review & approval, timeline appearance.
- Cross-hospital laboratory comparison (Hospital A & Hospital B HbA1c series).
- Source-linked AI Health Passport generation & safety disclaimer verification.
- Multilingual RAG Assistant (Telugu) with source citations & prompt-injection defense.
- Consent request → approve (scoped categories & duration) → doctor scoped view → audit log → revoke → HTTP 403 → expired grant HTTP 403.
- Emergency QR generation, PNG image rendering, limited-field scan, revocation (404).
- HL7 FHIR R4 Bundle export & schema validation.
- TOTP MFA setup, enable, missing-code rejection (401), valid-code login (200).

## Manual Demo Flow
Seed the dev DB via `python services/api/scripts/seed_dev_data.py`, start FastAPI (`uvicorn app.main:app --port 8000`) and Next.js (`npm run dev`), then log in using any one-click synthetic role button on `/auth`.
