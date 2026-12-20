# MediBridge — Complete Mermaid Diagrams

## 1. System Architecture
```mermaid
flowchart TB
    Web["Next.js Web (7 Role Portals)"] --> Nginx["Nginx Proxy (TLS, Rate Limit)"]
    Mobile["Expo Mobile (SecureStore + Offline SOS)"] --> Nginx
    Nginx --> API["FastAPI Modular Backend"]
    API --> PG[("PostgreSQL + pgvector (52 tables)")]
    API --> Redis[("Redis Cache & Celery Broker")]
    API --> S3[("MinIO / S3 Private Storage")]
    API --> AI["AI Service (Mock / Gemini / OpenAI / Local)"]
    API --> ABDM["ABDM Sandbox Adapter"]
    Redis --> Worker["Celery Background Worker"]
    Worker --> PG
    Worker --> S3
```

## 2. Database Relationships
```mermaid
erDiagram
    USERS ||--o| PATIENTS : owns
    USERS ||--o| DOCTORS : profile
    HOSPITALS ||--o{ DOCTORS : employs
    PATIENTS ||--o{ MEDICAL_DOCUMENTS : stores
    MEDICAL_DOCUMENTS ||--o{ DOCUMENT_VERSIONS : versions
    MEDICAL_DOCUMENTS ||--o{ OCR_EXTRACTION_JOBS : extracts
    PATIENTS ||--o{ LABORATORY_RESULTS : tracks
    PATIENTS ||--o{ MEDICATION_ITEMS : uses
    PATIENTS ||--o{ CONSENT_GRANTS : controls
    PATIENTS ||--o{ FAMILY_LINKS : delegates
    PATIENTS ||--o{ EMERGENCY_ACCESS_TOKENS : rotates
    PATIENTS ||--o{ AI_SUMMARIES : generates
    AI_SUMMARIES ||--o{ AI_SOURCE_REFERENCES : cites
    PATIENTS ||--o{ AUDIT_LOGS : logs
```

## 3. Authentication & MFA Workflow
```mermaid
sequenceDiagram
    actor User
    participant API as Auth Router
    participant DB as PostgreSQL
    User->>API: POST /auth/login (email, password, optional totp_code)
    API->>DB: Verify Argon2id hash & lockout counter
    alt MFA Enabled
        API->>API: Verify TOTP code via pyotp
    end
    API->>DB: Create UserSession + LoginHistory
    API-->>User: Short-lived Access JWT + Rotating Refresh Token
```

## 4. Consent Lifecycle Workflow
```mermaid
sequenceDiagram
    actor Doctor
    actor Patient
    participant API as Consent & AuthZ Engine
    Doctor->>API: POST /consents/requests (medical_id, categories, hours)
    API-->>Patient: PHI-minimized notification
    Patient->>API: Approve scoped ConsentGrant with expires_at
    Doctor->>API: GET /records/documents (allowed only within scope)
    Patient->>API: POST /consents/grants/{id}/revoke
    Doctor->>API: GET /records/documents -> HTTP 403 Forbidden
```

## 5. Cross-Hospital Medical Record Exchange
```mermaid
flowchart LR
    HospA["Hospital A"] --> Vault["Patient Private Vault"]
    LabK["Kaveri Diagnostics"] --> Vault
    Vault --> Consent["Patient Consent Grant"]
    Consent --> HospB["Hospital B / Specialist"]
    Consent --> FHIR["HL7 FHIR R4 Bundle Export"]
```

## 6. OCR Processing Pipeline
```mermaid
flowchart LR
    Upload["Upload PDF/JPG/PNG"] --> Magic["Magic-Byte & Size Check"]
    Magic --> Scan["Malware Scan Adapter"]
    Scan --> Store["Private Object Storage"]
    Store --> OCR["PyPDF / Tesseract / PaddleOCR"]
    OCR --> Guard["Prompt-Injection Quarantine"]
    Guard --> Review["Human Review Queue"]
    Review --> Timeline["Timeline & Lab Analytics"]
```

## 7. AI Summarization (Source-Linked Health Passport)
```mermaid
flowchart LR
    Req["Passport / Chat Request"] --> AuthZ["Pre-Retrieval AuthZ Filter"]
    AuthZ --> Docs["Authorized Docs, Labs & Meds Only"]
    Docs --> Sanitize["Untrusted Content Sanitizer"]
    Sanitize --> LLM["Mock / Local / Gated External LLM"]
    LLM --> Cite["Source-Cited Output + Safety Disclaimer"]
```

## 8. Emergency Access (QR & Break-Glass)
```mermaid
flowchart LR
    QR["Revocable Emergency QR Token"] --> RL["Rate Limiter (429 on abuse)"]
    RL --> Minimal["Patient-Approved Minimal Profile Only"]
    Minimal --> Log["EmergencyAccessLog + Patient Alert"]
    BG["Authenticated Doctor Break-Glass"] --> Just["Mandatory Justification"]
    Just --> Log
```

## 9. Hospital Tenant Isolation & Integration
```mermaid
flowchart TB
    AdminA["Hospital A Admin"] --> API["FastAPI Tenant Guard"]
    AdminB["Hospital B Admin"] --> API
    API -->|hospital_id == A| DB_A["Hospital A Doctors, Staff & Encounters"]
    API -->|hospital_id == B| DB_B["Hospital B Doctors, Staff & Encounters"]
    API -.->|Cross-tenant request| Deny["HTTP 403 Forbidden"]
```
