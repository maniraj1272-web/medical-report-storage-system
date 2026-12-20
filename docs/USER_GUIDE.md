# MediBridge — User Guide & Contributing

## Patient Quick Tour
1. **Dashboard (`/dashboard`):** View Medical ID, recent visits, active meds, allergies, labs, recovery progress, and access log.
2. **Upload Records (`/records`):** Upload PDFs/JPG/PNGs from any hospital; review & approve OCR-extracted lab values and medicines.
3. **Lab Analytics (`/analytics`):** Compare HbA1c, Glucose, Lipids, Hemoglobin, TSH, and Vitamin D across hospitals with reference ranges.
4. **AI Health Passport (`/passport`):** Generate a source-linked, printable summary (never diagnoses or prescribes).
5. **AI Assistant (`/assistant`):** Ask questions in English, Hindi, or Telugu with document citations.
6. **Consent Center (`/consents`):** Approve/reject time-limited doctor requests and revoke instantly anytime.
7. **Emergency QR (`/emergency`):** Control which minimal fields are visible, rotate/revoke QR token, print wallet card.

## Contributing Rules
- Never commit `.env` files, real patient data, or secrets.
- Always enforce backend authorization via `require_patient_access`.
- Keep mock/sandbox integrations clearly labeled.
