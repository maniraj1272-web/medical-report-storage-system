# MediBridge — Threat Model (STRIDE Summary)

| Threat Category | Attack Vector | Mitigation Implemented |
| --- | --- | --- |
| **Spoofing** | Stolen/forged JWT, credential stuffing | Argon2id hashing, separate access/refresh secrets, token rotation, revoked session check in DB, optional TOTP MFA, lockout after 5 failed logins |
| **Tampering** | Fake file extensions, PDF script payloads, clinical record overwrite | Magic-byte MIME verification, heuristic script/EICAR scan, SHA-256 checksums, version history, conflict queue never auto-overwrites |
| **Repudiation** | Disputed record views or emergency access | Append-only `audit_logs` & `emergency_access_logs` with actor, role, IP, purpose, authorization basis, outcome, and timestamp |
| **Information Disclosure** | IDOR/BOLA, public bucket URLs, admin snooping, lock-screen leaks | Deny-by-default `AuthorizationService` on every route, private object storage (no public URLs), platform admin excluded from unrestricted PHI, PHI-minimized notifications, redacting JSON logger |
| **Denial of Service** | Upload flooding, QR brute forcing | 25 MB upload cap, global sliding-window rate limiter, stricter QR scan rate limit, Nginx `limit_req_zone` |
| **Elevation of Privilege** | Self-registering as `platform_admin`, cross-tenant hospital access | `platform_admin` self-registration returns 403, tenant isolation scoped by `hospital_id`, strict role checks |
| **AI Prompt Injection** | Adversarial text embedded inside uploaded PDFs | Untrusted instruction regex detector & sanitizer (`[QUARANTINED_INSTRUCTION]`), pre-retrieval authorization isolation, no external LLM calls for PHI unless explicitly enabled |

## Pre-Production Security Checklist
- Connect live ClamAV daemon for enterprise malware scanning.
- Replace in-memory dev rate limiter with Redis-backed distributed limiter.
- Enforce TLS 1.3 via ACME/managed ingress and enable KMS envelope encryption on S3/RDS.
- Conduct independent third-party penetration test (OWASP ASVS Level 2/3 & MASVS).
