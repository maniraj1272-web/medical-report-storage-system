from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.clinical import MedicalDocument
from app.models.governance import ConsentGrant
from app.models.identity import FamilyLink, HospitalStaff, Laboratory, Patient, User, UserRole
from app.services.audit import log_audit, log_security_event


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def expire_stale_consents(db: Session) -> int:
    now = datetime.now(timezone.utc)
    active = db.query(ConsentGrant).filter(ConsentGrant.status == "active").all()
    count = 0
    for grant in active:
        if _as_utc(grant.expires_at) <= now:
            grant.status = "expired"
            count += 1
    if count:
        db.flush()
    return count


@dataclass
class AccessDecision:
    allowed: bool
    basis: str
    allowed_categories: Optional[set[str]] = None  # None means all categories
    allowed_record_ids: Optional[set[str]] = None
    grant_id: Optional[str] = None


def evaluate_patient_access(
    db: Session,
    user: User,
    patient_id: str,
    *,
    required_category: Optional[str] = None,
    document_id: Optional[str] = None,
) -> AccessDecision:
    """Central deny-by-default patient record authorization engine."""
    expire_stale_consents(db)

    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        return AccessDecision(allowed=False, basis="patient_not_found")

    # 1. Patient owns their own record
    if patient.user_id and patient.user_id == user.id:
        return AccessDecision(allowed=True, basis="self", allowed_categories=None)

    # 2. Guardian of a minor patient
    if patient.is_minor and patient.guardian_user_id == user.id:
        return AccessDecision(allowed=True, basis="guardian", allowed_categories=None)

    # 3. Active caregiver delegation link
    if user.role == UserRole.CAREGIVER:
        link = (
            db.query(FamilyLink)
            .filter(
                FamilyLink.caregiver_user_id == user.id,
                FamilyLink.patient_id == patient_id,
                FamilyLink.status == "active",
            )
            .first()
        )
        if link:
            return AccessDecision(allowed=True, basis="caregiver_link", allowed_categories=None)

    # 4. Active, time-valid, non-revoked ConsentGrant (applies to doctors, hospitals, labs, pharmacists, caregivers)
    now = datetime.now(timezone.utc)
    grants = (
        db.query(ConsentGrant)
        .filter(
            ConsentGrant.patient_id == patient_id,
            ConsentGrant.grantee_user_id == user.id,
            ConsentGrant.status == "active",
        )
        .all()
    )

    merged_cats: set[str] = set()
    merged_doc_ids: set[str] = set()
    full_access = False
    matched_grant_id: Optional[str] = None

    for g in grants:
        if _as_utc(g.starts_at) <= now < _as_utc(g.expires_at):
            cats = set(g.allowed_categories or [])
            rec_ids = set(g.allowed_record_ids or [])
            if "*" in cats or (not cats and not rec_ids):
                full_access = True
                matched_grant_id = g.id
            else:
                merged_cats.update(cats)
                merged_doc_ids.update(rec_ids)
                matched_grant_id = g.id

    if matched_grant_id:
        if full_access:
            return AccessDecision(allowed=True, basis="consent_grant", allowed_categories=None, grant_id=matched_grant_id)
        if document_id and document_id in merged_doc_ids:
            return AccessDecision(
                allowed=True,
                basis="consent_grant",
                allowed_categories=merged_cats,
                allowed_record_ids=merged_doc_ids,
                grant_id=matched_grant_id,
            )
        if required_category and required_category in merged_cats:
            return AccessDecision(
                allowed=True,
                basis="consent_grant",
                allowed_categories=merged_cats,
                allowed_record_ids=merged_doc_ids,
                grant_id=matched_grant_id,
            )
        if not required_category and not document_id:
            return AccessDecision(
                allowed=True,
                basis="consent_grant",
                allowed_categories=merged_cats,
                allowed_record_ids=merged_doc_ids,
                grant_id=matched_grant_id,
            )

    # Platform admins intentionally do NOT get automatic clinical PHI access.
    return AccessDecision(allowed=False, basis="denied")


def require_patient_access(
    db: Session,
    user: User,
    patient_id: str,
    *,
    action: str,
    resource_type: str = "patient_record",
    resource_id: Optional[str] = None,
    required_category: Optional[str] = None,
    document_id: Optional[str] = None,
    purpose: str = "Record access",
    ip_address: Optional[str] = None,
    audit_allowed: bool = True,
) -> AccessDecision:
    decision = evaluate_patient_access(
        db,
        user,
        patient_id,
        required_category=required_category,
        document_id=document_id,
    )
    if not decision.allowed:
        log_audit(
            db,
            actor=user,
            patient_id=patient_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id or document_id,
            purpose=purpose,
            auth_basis="denied",
            outcome="denied",
            ip_address=ip_address,
        )
        log_security_event(
            db,
            event_type="unauthorized_patient_access_attempt",
            severity="high",
            user_id=user.id,
            patient_id=patient_id,
            summary=f"Denied {action} by role={user.role.value} on patient={patient_id[:8]}...",
            ip_address=ip_address,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: valid patient authorization or active consent grant is required.",
        )

    if audit_allowed:
        log_audit(
            db,
            actor=user,
            patient_id=patient_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id or document_id,
            purpose=purpose,
            auth_basis=decision.basis,
            outcome="allowed",
            ip_address=ip_address,
        )
    return decision


def filter_documents_by_decision(
    docs: list[MedicalDocument],
    decision: AccessDecision,
) -> list[MedicalDocument]:
    if decision.allowed_categories is None:
        return docs
    allowed_cats = decision.allowed_categories or set()
    allowed_ids = decision.allowed_record_ids or set()
    return [
        d for d in docs
        if d.category in allowed_cats or d.id in allowed_ids
    ]


def get_user_hospital_id(db: Session, user: User) -> Optional[str]:
    staff = (
        db.query(HospitalStaff)
        .filter(HospitalStaff.user_id == user.id, HospitalStaff.is_active.is_(True))
        .first()
    )
    if staff:
        return staff.hospital_id
    if user.doctor_profile:
        return user.doctor_profile.hospital_id
    return None


def get_user_laboratory_id(db: Session, user: User) -> Optional[str]:
    lab = db.query(Laboratory).filter(Laboratory.admin_user_id == user.id).first()
    return lab.id if lab else None
