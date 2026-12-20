export type UserRole =
  | "patient"
  | "doctor"
  | "hospital_admin"
  | "lab_staff"
  | "caregiver"
  | "pharmacist"
  | "platform_admin";

export type VerificationStatus =
  | "patient_reported"
  | "ai_extracted"
  | "pending_review"
  | "clinician_verified"
  | "lab_verified"
  | "rejected";

export type DocumentCategory =
  | "prescription"
  | "blood_test"
  | "lab_report"
  | "mri_report"
  | "ct_scan"
  | "xray_report"
  | "discharge_summary"
  | "vaccination"
  | "surgery_record"
  | "consultation"
  | "diagnostic_report"
  | "medical_bill"
  | "insurance"
  | "other";

export type SupportedLocale = "en" | "hi" | "te";

export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  phone?: string | null;
  role: UserRole;
  is_active: boolean;
  is_verified: boolean;
  mfa_enabled: boolean;
  preferred_language: SupportedLocale;
  hospital_id?: string | null;
  laboratory_id?: string | null;
  patient_id?: string | null;
  doctor_id?: string | null;
  medical_id?: string | null;
  created_at: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: "bearer";
  expires_in: number;
  user: UserProfile;
}

export interface MedicalDocument {
  id: string;
  patient_id: string;
  uploaded_by_user_id: string;
  title: string;
  category: DocumentCategory;
  hospital_name?: string | null;
  doctor_name?: string | null;
  document_date?: string | null;
  original_filename: string;
  mime_type: string;
  file_size_bytes: number;
  sha256_hash: string;
  version_number: number;
  is_duplicate: boolean;
  verification_status: VerificationStatus;
  ocr_status: string;
  malware_scan_status: string;
  extracted_summary?: string | null;
  tags: string[];
  created_at: string;
  updated_at: string;
}

export interface LabResultPoint {
  id: string;
  test_name: string;
  canonical_name: string;
  value_numeric?: number | null;
  value_text?: string | null;
  unit?: string | null;
  normalized_value?: number | null;
  normalized_unit?: string | null;
  reference_low?: number | null;
  reference_high?: number | null;
  reference_range_text?: string | null;
  measured_at: string;
  source_hospital?: string | null;
  source_document_id?: string | null;
  verification_status: VerificationStatus;
  is_patient_entered: boolean;
}

export interface TimelineEvent {
  id: string;
  event_type: string;
  title: string;
  description?: string | null;
  event_date: string;
  hospital_name?: string | null;
  doctor_name?: string | null;
  condition_name?: string | null;
  verification_status: VerificationStatus;
  document_id?: string | null;
  source_label: string;
}

export interface ConsentGrant {
  id: string;
  patient_id: string;
  grantee_user_id: string;
  grantee_name: string;
  grantee_role: UserRole;
  purpose: string;
  allowed_categories: DocumentCategory[];
  allowed_record_ids: string[];
  starts_at: string;
  expires_at: string;
  status: "pending" | "active" | "rejected" | "revoked" | "expired";
  created_at: string;
}

export interface AISourceCitation {
  document_id: string;
  document_title: string;
  document_date?: string | null;
  hospital_name?: string | null;
  excerpt: string;
  verification_status: VerificationStatus;
}

export interface EmergencyProfileSummary {
  medical_id: string;
  patient_name: string;
  blood_group?: string | null;
  blood_group_status: VerificationStatus;
  allergies: string[];
  conditions: string[];
  medications: string[];
  emergency_contact_name?: string | null;
  emergency_contact_phone?: string | null;
  qr_token: string;
  updated_at: string;
}
