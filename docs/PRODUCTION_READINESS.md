# Medical Report Storage System — Production Readiness Checklist

> [!IMPORTANT]
> This checklist distinguishes **technical controls engineered and verified in this codebase** from **external operational, legal, clinical, and regulatory requirements** that cannot be completed solely in code.

## Engineered & Verified in Codebase
- [x] **Fail-fast production startup guardrails** (`config.py`): refuses to boot in `APP_ENV=production` if `DEMO_MODE=true`, SQLite is used, secrets are weak/default/identical, `FIELD_ENCRYPTION_KEY` is missing, or `ALLOWED_ORIGINS` contains `*`.
- [x] **At-rest envelope encryption for stored medical files** (`storage.py`): Fernet (`MBENC1:` envelope) + S3 `ServerSideEncryption=AES256` when `ENCRYPT_STORED_FILES=true` or `APP_ENV=production`.
- [x] **Real ClamAV daemon integration** (`storage.py`): TCP `zINSTREAM` protocol, **fail-closed** when `REQUIRE_CLAMAV=true` or `APP_ENV=production`.
- [x] **Real single-use expiring tokens** (`OneTimeActionToken`): hashed DB storage for password recovery (revokes all sessions on reset) and email verification, paired with real STARTTLS **SMTP email adapter** (`email_service.py`).
- [x] **Security response headers**: `X-Request-ID`, `Content-Security-Policy`, `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`.
- [x] **Production Docker Compose overlay** (`docker-compose.prod.yml`): live `clamav` service, `alembic upgrade head` on boot, 4 Uvicorn workers, Celery Beat hourly consent expiry, TLS Nginx (`nginx.prod.conf`), internal-only API/Web/MinIO ports.
- [x] **Cryptographic `.env.production` generator** (`scripts/generate_prod_env.py`).
- [x] **Automated test suites**: unit, backup/restore (52/52 tables), tenant isolation, caregiver delegation, security regressions, 19-step acceptance workflow, and production hardening suite.

## Deployment Commands (on your Docker host)
```bash
# 1. Generate unique production secrets (never commit .env.production)
python scripts/generate_prod_env.py
# 2. Edit .env.production: set ALLOWED_ORIGINS and SMTP_* credentials
# 3. Place valid TLS certs at ./infrastructure/nginx/certs/{fullchain.pem,privkey.pem}
# 4. Launch hardened production stack
docker compose -f docker-compose.yml -f docker-compose.prod.yml --env-file .env.production up -d --build
```

## External Requirements Before Real Patient Data (Cannot Be Automated by Code)
- [ ] **Cloud infrastructure & TLS domain:** Provision managed PostgreSQL (encrypted at rest, automated PITR backups), private S3 bucket (with KMS SSE + versioning + public access blocked), Redis TLS, and valid TLS certificates.
- [ ] **Secrets management:** Migrate `.env.production` into AWS Secrets Manager / Vault / GCP Secret Manager with automated key rotation.
- [ ] **Transactional SMS OTP gateway:** Connect an Indian DLT-registered SMS provider (replacing the dev mock OTP endpoint).
- [ ] **Legal & privacy compliance (India):** Formal review under the **DPDP Act, 2023**, finalization of draft `/privacy` & `/terms`, appointed Grievance Officer / DPO, and signed DPAs with every sub-processor.
- [ ] **Clinical safety & regulatory:** SaMD / CDSCO applicability review for AI summaries, clinical validation, and replacement of `SYNTHETIC_DEV_DATASET` with a **licensed drug-interaction database**.
- [ ] **ABDM onboarding (optional):** Official NHA Sandbox/Production Milestone 1–3 certification, Fidelius ECDH encryption, and WASA audit before connecting live ABHA IDs.
- [ ] **Independent security audit:** Third-party penetration testing (OWASP ASVS / API Top 10 / MASVS), container image scanning (Trivy), and dependency SCA in CI.
- [ ] **24/7 Operations:** Alerting rules (Prometheus Alertmanager/PagerDuty), offsite encrypted backup restore drills, and incident response tabletop exercises.
