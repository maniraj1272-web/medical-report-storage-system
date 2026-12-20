# Medical Report Storage System

**One Patient. One Identity. One Connected Health History.**

Medical Report Storage System is a modular, security-first, production-oriented Unified Healthcare Record Management System designed to help patients securely store, understand, manage, and share their complete medical history across hospitals, clinics, diagnostic laboratories, pharmacies, and authorized caregivers — tailored for India's evolving digital health ecosystem (HL7 FHIR R4 & ABDM-ready architecture).

> [!WARNING]
> **Demonstration & Regulatory Notice**
> - All seeded accounts, hospitals, doctors, laboratory results, prescriptions, and drug-interaction datasets are **100% synthetic**. Never use real patient data in development.
> - **ABDM / ABHA** integration operates through a clearly labeled **mock/sandbox adapter** (`ABDM_MODE=mock`). MediBridge does **not** generate real ABHA numbers and does **not** claim official NHA certification or government connectivity.
> - **AI features** use a safe mock provider by default (`AI_PROVIDER=mock`), always cite source documents, and never autonomously diagnose, prescribe, or modify medication dosages.
> - Technical safeguards implemented here do **not** alone constitute legal compliance (DPDP Act 2023), clinical validation, or regulatory certification. Professional legal review, clinical validation, and independent security audits are required before production healthcare deployment.

## Architecture Overview

```text
medibridge/
├── apps/
│   ├── web/                # Next.js 15 + React + TypeScript + Tailwind + Recharts + TanStack Query
│   └── mobile/             # React Native + Expo Router + SecureStore + Offline Emergency Card
├── services/
│   ├── api/                # FastAPI modular backend (SQLAlchemy 2.0, Pydantic v2, Alembic, RBAC, Consent)
│   ├── ai/                 # AI service (Mock/Gemini/OpenAI/Local, OCR pipeline, RAG, Prompt-injection guard)
│   └── worker/             # Celery background worker (OCR, extraction, notifications, conflict checks)
├── packages/
│   ├── api-client/         # Typed HTTP API client shared by Web & Mobile
│   ├── shared-types/       # Shared TypeScript interfaces & enums
│   └── validation/         # Shared client-side validation schemas & helpers
├── infrastructure/
│   ├── docker/             # Dockerfiles for API, Worker, Web
│   ├── nginx/              # Reverse proxy config with security headers & TLS template
│   └── monitoring/         # Prometheus & Grafana provisioning
├── database/               # PostgreSQL DDL reference & synthetic seed documentation
├── tests/                  # Pytest backend, security/authorization, and Playwright E2E tests
├── docs/                   # Architecture, Threat Model, ABDM, AI Safety, Privacy, Deployment, User Guide
├── scripts/                # Seed, backup, restore, and local startup helpers
├── docker-compose.yml      # Full local stack (Postgres, Redis, MinIO, API, Worker, Web, Nginx, Monitoring)
└── .env.example            # Environment variable template (no committed secrets)
```

## Quick Start (Docker Compose)

```bash
cp .env.example .env
# Update secrets in .env before non-local use
docker compose up --build
```

Services started:
- Web Application: `http://localhost:3000`
- FastAPI Backend & OpenAPI Docs: `http://localhost:8000/api/docs`
- MinIO Console (private object storage): `http://localhost:9001`
- Prometheus: `http://localhost:9090`
- Grafana: `http://localhost:3001`

## Quick Start (Zero-Docker Local Development)

1. **Backend API (SQLite + Local Private Storage + In-Process Worker fallback):**
   ```bash
   cd services/api
   pip install -r requirements.txt
   python -m scripts.seed_dev_data
   uvicorn app.main:app --reload --port 8000
   ```
2. **Web Application:**
   ```bash
   cd apps/web
   npm install
   npm run dev
   ```
3. **Mobile Application (Expo):**
   ```bash
   cd apps/mobile
   npm install
   npx expo start
   ```

## Synthetic Demo Accounts

| Role | Email | Password | Notes |
| --- | --- | --- | --- |
| Patient | `ananya.rao@demo.medibridge.in` | `MediBridge@2026!` | Complete history across 2 fictional hospitals + labs |
| Doctor | `dr.arjun.mehta@demo.medibridge.in` | `MediBridge@2026!` | Verified Cardiologist at Deccan Care Hospital |
| Hospital Admin | `admin.deccan@demo.medibridge.in` | `MediBridge@2026!` | Tenant-isolated to Deccan Care Hospital |
| Lab Staff | `lab.kaveri@demo.medibridge.in` | `MediBridge@2026!` | Kaveri Diagnostics Portal |
| Caregiver | `ravi.rao@demo.medibridge.in` | `MediBridge@2026!` | Authorized caregiver for family profiles |
| Pharmacist | `pharma.sita@demo.medibridge.in` | `MediBridge@2026!` | Prescription safety & reconciliation view |
| Platform Admin | `sysadmin@demo.medibridge.in` | `MediBridge@2026!` | Least-privilege ops & verification (no unrestricted PHI) |

## Documentation

- [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md)
- [PROJECT_STATUS.md](PROJECT_STATUS.md)
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- [docs/DATABASE_SCHEMA.md](docs/DATABASE_SCHEMA.md)
- [docs/API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md)
- [SECURITY.md](SECURITY.md)
- [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md)
- [docs/PRIVACY_DESIGN.md](docs/PRIVACY_DESIGN.md)
- [docs/ABDM_INTEGRATION.md](docs/ABDM_INTEGRATION.md)
- [docs/AI_SAFETY.md](docs/AI_SAFETY.md)
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)
- [docs/TESTING.md](docs/TESTING.md)
- [docs/USER_GUIDE.md](docs/USER_GUIDE.md)
- [CONTRIBUTING.md](CONTRIBUTING.md)
