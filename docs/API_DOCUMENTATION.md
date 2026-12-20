# MediBridge — REST API Documentation

Interactive OpenAPI documentation is served at `/api/docs` (Swagger UI) and `/api/redoc` when the FastAPI backend is running.

## Endpoint Groups (`/api/v1`)
- **System:** `GET /health`, `GET /metrics` (Prometheus)
- **Authentication (`/auth`):** `POST /register`, `POST /login`, `POST /refresh`, `POST /logout`, `GET /me`, `PATCH /me/language`, `GET /sessions`, `DELETE /sessions/{id}`, `GET /login-history`, `POST /mfa/setup`, `POST /mfa/enable`, `POST /password-recovery/request`, `POST /verify-email/simulate`
- **Patients & Family Vault (`/patients`):** `GET /me/dashboard`, `GET/POST /me/observations`, `GET/POST /family`, `POST /family/{id}/revoke`, `GET/POST /appointments`, `GET /appointments/{id}/prep-package`, `GET/POST /expenses`, `GET /expenses/pdf`, `POST /insurance`, `GET /security/activity`, `GET /notifications`, `POST /notifications/{id}/read`, `PUT /notifications/preferences`, `GET /abdm/status`, `POST /abdm/link-preview`
- **Medical Records & OCR (`/records`):** `GET /documents`, `POST /documents/upload`, `GET /documents/{id}`, `GET /documents/{id}/download`, `POST /documents/{id}/versions`, `POST /documents/{id}/archive`, `POST /ocr/{job_id}/approve`, `GET /timeline`, `GET /labs/analytics`, `GET /medications`, `POST /medications/{id}/confirm`, `POST /medications/{id}/adherence`, `GET /conflicts`, `PATCH /conflicts/{id}`, `GET /recovery`, `POST /recovery/tasks/{id}/toggle`, `POST /recovery/symptoms`, `POST /prescriptions`
- **Consent Management (`/consents`):** `GET /`, `POST /requests`, `POST /requests/{id}/decide`, `POST /grants/{id}/revoke`
- **Emergency QR (`/emergency`):** `GET /profile`, `PUT /settings`, `POST /qr/generate`, `POST /qr/revoke`, `GET /qr/image/{token}`, `GET /scan/{token}`, `POST /break-glass`
- **AI Health Passport & Assistant (`/ai`):** `POST /health-passport/generate`, `GET /health-passport/latest`, `GET /health-passport/{id}/pdf`, `POST /health-passport/{id}/clinician-review`, `POST /assistant/chat`, `GET /assistant/conversations`, `GET /assistant/conversations/{id}`
- **Role Portals, FHIR & Public:** `GET /doctor/dashboard`, `POST /doctor/encounters`, `GET /hospital/dashboard`, `GET /lab/dashboard`, `POST /lab/results/publish`, `GET /pharmacist/dashboard`, `GET /admin/dashboard`, `POST /admin/verify/{type}/{id}`, `POST /admin/feature-flags/{id}/toggle`, `GET /fhir/resources`, `GET /fhir/export`, `POST /fhir/validate`, `POST /fhir/import`, `POST /public/contact`
