# MediBridge Security Policy & Architecture

> Engineering references: **OWASP ASVS**, **OWASP API Security Top 10**, and **OWASP MASVS**.

## Core Security Controls Implemented

1. **Authentication & Credential Security**
   - Passwords hashed with **Argon2id** (`argon2-cffi`).
   - Short-lived JWT access tokens + rotating refresh tokens with hashed token storage and revocation support.
   - TOTP-based **Multifactor Authentication (MFA)** (`pyotp`) with setup, verification, and backup-code flow.
   - Persistent **user sessions & device tracking** with individual and global session revocation.
   - Complete **login activity history** and brute-force lockout / rate-limiting protection.

2. **Authorization & Broken Object-Level Authorization (BOLA/IDOR) Prevention**
   - **Deny-by-default** RBAC across 7 distinct roles: `patient`, `doctor`, `hospital_admin`, `lab_staff`, `caregiver`, `pharmacist`, `platform_admin`.
   - **Patient-level authorization** enforced on **every backend API endpoint** and document download route via `AuthorizationService`:
     - Doctors, hospitals, labs, caregivers, and pharmacists **never** automatically gain access to all patient records.
     - Access requires either: (a) patient ownership, (b) active, non-expired, non-revoked **ConsentGrant** covering the exact document category / record ID and purpose, (c) active **Caregiver** delegation with scoped permissions, or (d) logged **Emergency break-glass access** with mandatory justification (time-limited + triggers security alert).
     - **Platform administrators** are restricted to metadata, verification, audit, and ops — they do **not** have unrestricted access to clinical document contents.
   - **Strict hospital tenant isolation**: hospital admins and staff may only manage resources scoped to their own `hospital_id`.

3. **Private Medical Document Storage & File Upload Hardening**
   - Files stored in private S3-compatible object storage (MinIO / AWS S3) or private non-served local directory (`private_storage/`) outside web root.
   - Zero public object URLs; downloads stream strictly through authenticated, consent-checked API endpoints with `Content-Disposition: attachment` and `X-Content-Type-Options: nosniff`.
   - Strict allow-list validation: extension **and** MIME/magic-byte inspection (PDF, JPG, JPEG, PNG only), size limit (`MAX_UPLOAD_SIZE_MB`), sanitized server-generated storage keys (UUIDs), path-traversal guards.
   - SHA-256 checksum deduplication and pluggable malware-scanning adapter (ClamAV interface + heuristic signature check for development).

4. **AI Safety & Prompt-Injection Defense**
   - Document text is sanitized and wrapped in untrusted-content delimiters before any prompt construction.
   - Regex & heuristic prompt-injection detectors flag suspicious instructions inside uploaded documents (`ignore previous instructions`, `reveal system prompt`, `exfiltrate`, etc.) and strip/quarantine them from instruction context.
   - Authorization filters execute **before** retrieval (RAG) — documents outside the caller's authorized scope are never fetched or embedded into context.
   - External LLM providers (`gemini`, `openai`) are **blocked** unless `ALLOW_EXTERNAL_AI_FOR_PHI=true` is explicitly configured.

5. **Encryption, Secrets & Transport Hardening**
   - Optional Fernet symmetric field encryption for sensitive identifiers/secrets at rest (`FIELD_ENCRYPTION_KEY`).
   - All secrets sourced from environment variables; `.env` excluded in `.gitignore`.
   - HTTP security headers (`Strict-Transport-Security`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Content-Security-Policy`, `Permissions-Policy`) applied via FastAPI middleware and Nginx.
   - Restricted CORS origins configurable via `ALLOWED_ORIGINS`.

6. **Audit Logging, Redaction & Security Monitoring**
   - Immutable append-only `audit_logs` capturing actor, role, action, target patient, resource type/ID, purpose, authorization source, IP, user-agent, outcome, and timestamp.
   - Structured JSON logging with automatic PII/secret redaction (`password`, `token`, `authorization`, `cookie`, `secret`, `abha_number`).
   - Security event alerting for repeated failed logins, unauthorized access attempts, excessive downloads, emergency break-glass access, and privilege escalation attempts.

7. **Mobile Security**
   - Tokens stored exclusively in `expo-secure-store` (Keychain on iOS / EncryptedSharedPreferences on Android), never `AsyncStorage`.
   - Minimal patient-approved emergency profile only cached for offline access.

## Known Limitations (Pre-Production Checklist)

- Development default uses a heuristic malware-scanner adapter; production must connect a dedicated **ClamAV** daemon or cloud AV scanner.
- Local fallback storage encrypts keys/metadata; production should enable **SSE-KMS** on S3/MinIO with automated key rotation.
- Rate limiting uses Redis in Docker/production and in-process memory in zero-Docker dev mode.
- Professional penetration testing, DPDP Act 2023 legal review, and HIPAA/ISO 27001/27799 gap assessment are required prior to handling real patient data.

## Reporting a Vulnerability

Do not open public issues with sensitive security details or real health data. Report vulnerabilities privately to `security@medibridge.local` with reproduction steps and affected component.
