# MediBridge System Architecture

```mermaid
flowchart TB
    subgraph Clients["Clients"]
        Web["Next.js Web App (7 Role Portals)"]
        Mobile["Expo React Native App (SecureStore + Offline SOS)"]
    end

    subgraph Edge["Gateway & Security"]
        Nginx["Nginx Reverse Proxy (TLS, Rate Limit, Security Headers)"]
    end

    subgraph Backend["Modular Services"]
        API["FastAPI Backend (Auth, RBAC, Consent, Records, FHIR)"]
        Worker["Celery Worker (Async OCR, Conflict Checks, Expiry)"]
        AI["AI Service (Mock / Gemini / OpenAI / Local + Guard)"]
    end

    subgraph Data["Data & Private Storage"]
        PG[("PostgreSQL + pgvector")]
        Redis[("Redis Cache / Broker")]
        S3[("MinIO / S3 Private Storage")]
    end

    subgraph External["External Adapters (Sandbox / Optional)"]
        ABDM["ABDM / ABHA Sandbox Adapter"]
        ClamAV["ClamAV Scanner Adapter"]
    end

    Web --> Nginx
    Mobile --> Nginx
    Nginx --> API
    API --> PG
    API --> Redis
    API --> S3
    API --> AI
    API --> ABDM
    API --> ClamAV
    Redis --> Worker
    Worker --> PG
    Worker --> S3
```

## Authentication & Consent Flow

```mermaid
sequenceDiagram
    actor Patient
    actor Doctor
    participant API as FastAPI Backend
    participant AuthZ as AuthorizationService
    participant DB as PostgreSQL
    participant Audit as AuditLog

    Doctor->>API: POST /consents/requests (medical_id, purpose, categories, hours)
    API->>DB: Save ConsentRequest (pending)
    API-->>Patient: PHI-minimized notification
    Patient->>API: POST /consents/requests/{id}/decide (approve, duration)
    API->>DB: Create ConsentGrant (active, expires_at)
    Doctor->>API: GET /records/documents?patient_id=...
    API->>AuthZ: Evaluate role + non-expired grant + category scope
    AuthZ-->>API: ALLOW (only approved categories)
    API->>Audit: Record actor, action, auth_basis=consent_grant, outcome=allowed
    Patient->>API: POST /consents/grants/{id}/revoke
    Doctor->>API: GET /records/documents?patient_id=...
    AuthZ-->>API: DENY (HTTP 403) + SecurityEvent logged
```

## OCR & AI Summarization Pipeline

```mermaid
flowchart LR
    U["Upload PDF / JPG / PNG"] --> V["Extension + Magic-Byte Check"]
    V --> M["Malware Scan Adapter"]
    M --> S["Private Object Storage (UUID Key)"]
    S --> O["Text / OCR Extraction"]
    O --> P["Prompt-Injection Sanitizer"]
    P --> E["Structured Extraction (Labs, Meds, Dates)"]
    E --> R["Human Review Queue"]
    R --> T["Medical Timeline & Lab Analytics"]
    T --> HP["Source-Linked AI Health Passport"]
```

## Emergency Medical QR Workflow

```mermaid
flowchart LR
    P["Patient Configures Allowed Fields"] --> G["Generate Opaque Token (Hashed in DB)"]
    G --> Q["Printable / Mobile QR Card"]
    Q --> S["GET /emergency/scan/{token} (Rate Limited)"]
    S --> L["Minimal Profile Only (No Full History)"]
    S --> A["EmergencyAccessLog + Patient Alert"]
```
