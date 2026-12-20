from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, new_uuid, utcnow
from app.models.identity import VerificationStatus


class Encounter(Base):
    __tablename__ = "encounters"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True, nullable=False)
    hospital_id: Mapped[Optional[str]] = mapped_column(ForeignKey("hospitals.id", ondelete="SET NULL"), index=True, nullable=True)
    doctor_id: Mapped[Optional[str]] = mapped_column(ForeignKey("doctors.id", ondelete="SET NULL"), nullable=True)
    hospital_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    doctor_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    encounter_type: Mapped[str] = mapped_column(String(60), default="consultation")  # consultation | admission | emergency | discharge | follow_up
    chief_complaint: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    verification_status: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus, native_enum=False), default=VerificationStatus.CLINICIAN_VERIFIED
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class MedicalRecord(Base):
    __tablename__ = "medical_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True, nullable=False)
    encounter_id: Mapped[Optional[str]] = mapped_column(ForeignKey("encounters.id", ondelete="SET NULL"), nullable=True)
    hospital_id: Mapped[Optional[str]] = mapped_column(ForeignKey("hospitals.id", ondelete="SET NULL"), index=True, nullable=True)
    author_user_id: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    record_type: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    record_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    provenance_source: Mapped[str] = mapped_column(String(120), default="patient_upload")
    verification_status: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus, native_enum=False), default=VerificationStatus.PATIENT_REPORTED
    )
    is_retained: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class MedicalDocument(Base):
    __tablename__ = "medical_documents"
    __table_args__ = (Index("ix_meddoc_patient_cat", "patient_id", "category"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True, nullable=False)
    medical_record_id: Mapped[Optional[str]] = mapped_column(ForeignKey("medical_records.id", ondelete="SET NULL"), nullable=True)
    hospital_id: Mapped[Optional[str]] = mapped_column(ForeignKey("hospitals.id", ondelete="SET NULL"), index=True, nullable=True)
    laboratory_id: Mapped[Optional[str]] = mapped_column(ForeignKey("laboratories.id", ondelete="SET NULL"), index=True, nullable=True)
    uploaded_by_user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(60), default="other", index=True)
    hospital_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    doctor_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    document_date: Mapped[Optional[datetime]] = mapped_column(Date, nullable=True, index=True)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False, unique=True)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    version_number: Mapped[int] = mapped_column(Integer, default=1)
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False)
    duplicate_of_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    malware_scan_status: Mapped[str] = mapped_column(String(30), default="clean")
    malware_scan_detail: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    ocr_status: Mapped[str] = mapped_column(String(30), default="pending", index=True)  # pending | processing | review_required | completed | failed
    extracted_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    extracted_data: Mapped[dict] = mapped_column(JSON, default=dict)
    extracted_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    prompt_injection_flagged: Mapped[bool] = mapped_column(Boolean, default=False)
    verification_status: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus, native_enum=False), default=VerificationStatus.PATIENT_REPORTED
    )
    tags: Mapped[list] = mapped_column(JSON, default=list)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class DocumentVersion(Base):
    __tablename__ = "document_versions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    document_id: Mapped[str] = mapped_column(ForeignKey("medical_documents.id", ondelete="CASCADE"), index=True, nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    uploaded_by_user_id: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    change_note: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class OcrExtractionJob(Base):
    __tablename__ = "ocr_extraction_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    document_id: Mapped[str] = mapped_column(ForeignKey("medical_documents.id", ondelete="CASCADE"), index=True, nullable=False)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="queued", index=True)  # queued | processing | review_required | approved | failed
    ocr_engine_used: Mapped[str] = mapped_column(String(80), default="auto")
    raw_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    extracted_payload: Mapped[dict] = mapped_column(JSON, default=dict)
    uncertain_fields: Mapped[list] = mapped_column(JSON, default=list)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0)
    reviewed_by_user_id: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Condition(Base):
    __tablename__ = "conditions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    icd10_code: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="active")  # active | resolved | monitoring
    onset_date: Mapped[Optional[datetime]] = mapped_column(Date, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_document_id: Mapped[Optional[str]] = mapped_column(ForeignKey("medical_documents.id", ondelete="SET NULL"), nullable=True)
    verification_status: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus, native_enum=False), default=VerificationStatus.PATIENT_REPORTED
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Allergy(Base):
    __tablename__ = "allergies"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True, nullable=False)
    substance: Mapped[str] = mapped_column(String(200), nullable=False)
    reaction: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    severity: Mapped[str] = mapped_column(String(30), default="moderate")  # mild | moderate | severe
    source_document_id: Mapped[Optional[str]] = mapped_column(ForeignKey("medical_documents.id", ondelete="SET NULL"), nullable=True)
    verification_status: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus, native_enum=False), default=VerificationStatus.PATIENT_REPORTED
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Prescription(Base):
    __tablename__ = "prescriptions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True, nullable=False)
    doctor_id: Mapped[Optional[str]] = mapped_column(ForeignKey("doctors.id", ondelete="SET NULL"), nullable=True)
    hospital_id: Mapped[Optional[str]] = mapped_column(ForeignKey("hospitals.id", ondelete="SET NULL"), nullable=True)
    doctor_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    hospital_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    prescribed_date: Mapped[datetime] = mapped_column(Date, nullable=False)
    diagnosis_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_document_id: Mapped[Optional[str]] = mapped_column(ForeignKey("medical_documents.id", ondelete="SET NULL"), nullable=True)
    verification_status: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus, native_enum=False), default=VerificationStatus.PATIENT_REPORTED
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class MedicationItem(Base):
    __tablename__ = "medication_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True, nullable=False)
    prescription_id: Mapped[Optional[str]] = mapped_column(ForeignKey("prescriptions.id", ondelete="SET NULL"), nullable=True)
    medicine_name: Mapped[str] = mapped_column(String(200), nullable=False)
    active_ingredient: Mapped[Optional[str]] = mapped_column(String(200), nullable=True, index=True)
    dosage: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    frequency: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    route: Mapped[str] = mapped_column(String(50), default="oral")
    schedule_times: Mapped[list] = mapped_column(JSON, default=lambda: ["08:00"])
    start_date: Mapped[Optional[datetime]] = mapped_column(Date, nullable=True)
    end_date: Mapped[Optional[datetime]] = mapped_column(Date, nullable=True)
    refill_date: Mapped[Optional[datetime]] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="active")  # active | completed | paused | stopped
    patient_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    hospital_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    source_document_id: Mapped[Optional[str]] = mapped_column(ForeignKey("medical_documents.id", ondelete="SET NULL"), nullable=True)
    verification_status: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus, native_enum=False), default=VerificationStatus.PATIENT_REPORTED
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class MedicationAdherenceLog(Base):
    __tablename__ = "medication_adherence_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    medication_id: Mapped[str] = mapped_column(ForeignKey("medication_items.id", ondelete="CASCADE"), index=True, nullable=False)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True, nullable=False)
    scheduled_time: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="taken")  # taken | missed | skipped
    logged_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class LaboratoryTest(Base):
    __tablename__ = "laboratory_tests"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    code: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    canonical_name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    loinc_code: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    standard_unit: Mapped[str] = mapped_column(String(40), nullable=False)
    category: Mapped[str] = mapped_column(String(80), default="biochemistry")


class LaboratoryResult(Base):
    __tablename__ = "laboratory_results"
    __table_args__ = (Index("ix_labres_patient_metric_date", "patient_id", "canonical_name", "measured_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True, nullable=False)
    laboratory_id: Mapped[Optional[str]] = mapped_column(ForeignKey("laboratories.id", ondelete="SET NULL"), nullable=True)
    test_id: Mapped[Optional[str]] = mapped_column(ForeignKey("laboratory_tests.id", ondelete="SET NULL"), nullable=True)
    source_document_id: Mapped[Optional[str]] = mapped_column(ForeignKey("medical_documents.id", ondelete="SET NULL"), nullable=True)
    test_name: Mapped[str] = mapped_column(String(200), nullable=False)
    canonical_name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    value_numeric: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    value_text: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    unit: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    normalized_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    normalized_unit: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    reference_low: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    reference_high: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    reference_range_text: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    source_hospital: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    measured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    is_patient_entered: Mapped[bool] = mapped_column(Boolean, default=False)
    verification_status: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus, native_enum=False), default=VerificationStatus.AI_EXTRACTED
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Immunization(Base):
    __tablename__ = "immunizations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True, nullable=False)
    vaccine_name: Mapped[str] = mapped_column(String(200), nullable=False)
    dose_number: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    administered_date: Mapped[datetime] = mapped_column(Date, nullable=False)
    facility_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    lot_number: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    source_document_id: Mapped[Optional[str]] = mapped_column(ForeignKey("medical_documents.id", ondelete="SET NULL"), nullable=True)
    verification_status: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus, native_enum=False), default=VerificationStatus.PATIENT_REPORTED
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Procedure(Base):
    __tablename__ = "procedures"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    performed_date: Mapped[datetime] = mapped_column(Date, nullable=False)
    hospital_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    surgeon_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    outcome_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_document_id: Mapped[Optional[str]] = mapped_column(ForeignKey("medical_documents.id", ondelete="SET NULL"), nullable=True)
    verification_status: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus, native_enum=False), default=VerificationStatus.PATIENT_REPORTED
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Appointment(Base):
    __tablename__ = "appointments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True, nullable=False)
    doctor_id: Mapped[Optional[str]] = mapped_column(ForeignKey("doctors.id", ondelete="SET NULL"), nullable=True)
    hospital_id: Mapped[Optional[str]] = mapped_column(ForeignKey("hospitals.id", ondelete="SET NULL"), nullable=True)
    doctor_name: Mapped[str] = mapped_column(String(200), nullable=False)
    hospital_name: Mapped[str] = mapped_column(String(255), nullable=False)
    department: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    reason: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    patient_questions: Mapped[list] = mapped_column(JSON, default=list)
    symptoms_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    prep_document_ids: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(40), default="scheduled")  # scheduled | completed | cancelled
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class PatientObservation(Base):
    __tablename__ = "patient_observations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True, nullable=False)
    metric_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)  # weight | blood_pressure_systolic | heart_rate | glucose
    value_numeric: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(40), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    is_patient_entered: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ConflictRecord(Base):
    __tablename__ = "conflict_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True, nullable=False)
    conflict_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(30), default="warning")  # info | warning | high
    summary: Mapped[str] = mapped_column(String(500), nullable=False)
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    source_document_ids: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(30), default="open", index=True)  # open | reviewed | dismissed | resolved
    reviewed_by_user_id: Mapped[Optional[str]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
