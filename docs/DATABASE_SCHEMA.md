# MediBridge — Database Schema Reference

MediBridge defines **47 normalized SQLAlchemy 2.0 tables** using UUID string primary keys (`String(36)`) for full compatibility across **PostgreSQL** (`docker-compose.yml`, optional `pgvector`) and zero-Docker **SQLite** development mode.

## Entity Relationship Overview

```mermaid
erDiagram
    USERS ||--o| PATIENTS : owns
    USERS ||--o| DOCTORS : profile
    USERS ||--o{ USER_SESSIONS : has
    USERS ||--o{ LOGIN_HISTORY : tracks
    HOSPITALS ||--o{ DOCTORS : employs
    HOSPITALS ||--o{ HOSPITAL_STAFF : manages
    PATIENTS ||--o{ PATIENT_IDENTIFIERS : links
    PATIENTS ||--o{ MEDICAL_DOCUMENTS : stores
    MEDICAL_DOCUMENTS ||--o{ DOCUMENT_VERSIONS : versions
    MEDICAL_DOCUMENTS ||--o{ OCR_EXTRACTION_JOBS : extracts
    PATIENTS ||--o{ LABORATORY_RESULTS : measures
    PATIENTS ||--o{ MEDICATION_ITEMS : takes
    PATIENTS ||--o{ ALLERGIES : records
    PATIENTS ||--o{ CONDITIONS : tracks
    PATIENTS ||--o{ CONSENT_REQUESTS : receives
    PATIENTS ||--o{ CONSENT_GRANTS : grants
    PATIENTS ||--o{ EMERGENCY_ACCESS_TOKENS : rotates
    PATIENTS ||--o{ AI_SUMMARIES : generates
    AI_SUMMARIES ||--o{ AI_SOURCE_REFERENCES : cites
    PATIENTS ||--o{ RECOVERY_PLANS : follows
    RECOVERY_PLANS ||--o{ RECOVERY_TASKS : contains
    PATIENTS ||--o{ FAMILY_LINKS : delegates
    PATIENTS ||--o{ AUDIT_LOGS : monitors
```

## Table Groups
- **Identity & RBAC (`app/models/identity.py`):** `roles`, `permissions`, `role_permissions`, `users`, `user_sessions`, `login_history`, `hospitals`, `hospital_staff`, `laboratories`, `doctors`, `patients`, `patient_identifiers`, `caregivers`, `family_links`, `pharmacists`.
- **Clinical & Records (`app/models/clinical.py`):** `encounters`, `medical_records`, `medical_documents`, `document_versions`, `ocr_extraction_jobs`, `conditions`, `allergies`, `prescriptions`, `medication_items`, `medication_adherence_logs`, `laboratory_tests`, `laboratory_results`, `immunizations`, `procedures`, `appointments`, `patient_observations`, `conflict_records`.
- **Governance, AI & Operations (`app/models/governance.py`):** `consent_requests`, `consent_grants`, `emergency_access_tokens`, `emergency_access_logs`, `audit_logs`, `notifications`, `notification_preferences`, `ai_summaries`, `ai_source_references`, `ai_conversations`, `ai_messages`, `recovery_plans`, `recovery_tasks`, `symptom_diary_entries`, `insurance_policies`, `medical_expenses`, `security_events`, `integration_configs`, `feature_flags`, `support_requests`.
