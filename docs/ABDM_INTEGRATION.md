# ABDM & ABHA Integration Architecture

> [!CAUTION]
> **Development Notice:** MediBridge is **NOT** officially certified by India's National Health Authority (NHA), **NOT** connected to live ABDM production servers, and **NEVER** generates fake ABHA numbers. The current implementation uses a clearly labeled **mock/sandbox adapter** (`ABDM_MODE=mock`).

## Implemented Modular Boundaries
- `services/api/app/integrations/abdm/adapter.py`: Clean interface isolating ABHA linking previews, HFR/HPR lookup stubs, and sandbox status reporting.
- `services/api/app/integrations/fhir/mapper.py`: HL7 FHIR R4 `Bundle` exporter & validator covering all 15 requested resource types (`Patient`, `Practitioner`, `Organization`, `Encounter`, `Observation`, `DiagnosticReport`, `Condition`, `MedicationRequest`, `AllergyIntolerance`, `Immunization`, `DocumentReference`, `Consent`, `Provenance`, `AuditEvent`, `Bundle`).

## Prerequisites for Real Production ABDM Integration
1. Register entity on the official NHA ABDM Sandbox Portal.
2. Implement Milestone 1 (ABHA creation/linking), Milestone 2 (HIP), and Milestone 3 (HIU) certification tests.
3. Implement Fidelius (ECDH Curve25519) end-to-end encrypted data transfer.
4. Pass NHA-empanelled security audit and WASA certification.
5. Legal review of consent artifact retention and DPDP Act 2023 obligations.
