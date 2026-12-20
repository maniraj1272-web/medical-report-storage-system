from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.governance import ConsentGrant, ConsentRequest
from app.models.identity import Patient, User, UserRole
from app.services.audit import log_audit, notify_user
from app.services.authorization import expire_stale_consents, get_user_hospital_id
from app.services.dependencies import get_client_ip, get_current_user

router = APIRouter(prefix="/consents", tags=["Consent Management"])


class CreateConsentRequestPayload(BaseModel):
    patient_medical_id: Optional[str] = None
    patient_id: Optional[str] = None
    purpose: str = Field(..., min_length=3, max_length=300)
    requested_categories: list[str] = Field(default_factory=lambda: ["blood_test", "lab_report", "prescription"])
    requested_record_ids: list[str] = Field(default_factory=list)
    requested_duration_hours: int = Field(default=24, ge=1, le=24 * 365)


class DecideConsentRequestPayload(BaseModel):
    decision: str  # approve | reject
    allowed_categories: Optional[list[str]] = None
    allowed_record_ids: Optional[list[str]] = None
    duration_hours: Optional[int] = Field(default=None, ge=1, le=24 * 365)
    decision_note: Optional[str] = None


class RevokeConsentPayload(BaseModel):
    reason: Optional[str] = "Revoked by patient"


@router.get("")
def list_consents(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    expire_stale_consents(db)
    db.commit()

    if user.role == UserRole.PATIENT:
        patient = db.query(Patient).filter(Patient.user_id == user.id).first()
        if not patient:
            return {"requests": [], "grants": []}
        reqs = db.query(ConsentRequest).filter(ConsentRequest.patient_id == patient.id).order_by(ConsentRequest.created_at.desc()).all()
        grants = db.query(ConsentGrant).filter(ConsentGrant.patient_id == patient.id).order_by(ConsentGrant.created_at.desc()).all()
    else:
        reqs = db.query(ConsentRequest).filter(ConsentRequest.requester_user_id == user.id).order_by(ConsentRequest.created_at.desc()).all()
        grants = db.query(ConsentGrant).filter(ConsentGrant.grantee_user_id == user.id).order_by(ConsentGrant.created_at.desc()).all()

    return {
        "requests": [
            {
                "id": r.id,
                "patient_id": r.patient_id,
                "requester_user_id": r.requester_user_id,
                "requester_name": r.requester_name,
                "requester_role": r.requester_role,
                "purpose": r.purpose,
                "requested_categories": r.requested_categories,
                "requested_record_ids": r.requested_record_ids,
                "requested_duration_hours": r.requested_duration_hours,
                "status": r.status,
                "decision_note": r.decision_note,
                "created_at": r.created_at.isoformat(),
                "decided_at": r.decided_at.isoformat() if r.decided_at else None,
            }
            for r in reqs
        ],
        "grants": [
            {
                "id": g.id,
                "patient_id": g.patient_id,
                "grantee_user_id": g.grantee_user_id,
                "grantee_name": g.grantee_name,
                "grantee_role": g.grantee_role,
                "purpose": g.purpose,
                "allowed_categories": g.allowed_categories,
                "allowed_record_ids": g.allowed_record_ids,
                "starts_at": g.starts_at.isoformat(),
                "expires_at": g.expires_at.isoformat(),
                "status": g.status,
                "revoked_at": g.revoked_at.isoformat() if g.revoked_at else None,
                "revocation_reason": g.revocation_reason,
                "created_at": g.created_at.isoformat(),
            }
            for g in grants
        ],
    }


@router.post("/requests", status_code=status.HTTP_201_CREATED)
def create_consent_request(
    payload: CreateConsentRequestPayload,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.role not in (UserRole.DOCTOR, UserRole.HOSPITAL_ADMIN, UserRole.LAB_STAFF, UserRole.PHARMACIST, UserRole.CAREGIVER):
        raise HTTPException(status_code=403, detail="Only healthcare providers or caregivers can request patient record access.")

    patient = None
    if payload.patient_id:
        patient = db.query(Patient).filter(Patient.id == payload.patient_id).first()
    elif payload.patient_medical_id:
        patient = db.query(Patient).filter(Patient.medical_id == payload.patient_medical_id.strip().upper()).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found for provided identifier.")

    req_obj = ConsentRequest(
        patient_id=patient.id,
        requester_user_id=user.id,
        requester_name=user.full_name,
        requester_role=user.role.value,
        hospital_id=get_user_hospital_id(db, user),
        purpose=payload.purpose.strip(),
        requested_categories=payload.requested_categories,
        requested_record_ids=payload.requested_record_ids,
        requested_duration_hours=payload.requested_duration_hours,
        status="pending",
    )
    db.add(req_obj)
    db.flush()

    log_audit(
        db,
        actor=user,
        patient_id=patient.id,
        action="consent.requested",
        resource_type="consent_request",
        resource_id=req_obj.id,
        purpose=payload.purpose,
        auth_basis="request_only",
        ip_address=get_client_ip(request),
    )

    if patient.user_id:
        notify_user(
            db,
            user_id=patient.user_id,
            title="New Record Access Request",
            message=f"{user.full_name} ({user.role.value}) requested time-limited access to selected records.",
            category="consent",
            action_url="/consents",
        )
    db.commit()
    return {"id": req_obj.id, "status": req_obj.status, "patient_id": patient.id}


@router.post("/requests/{request_id}/decide")
def decide_consent_request(
    request_id: str,
    payload: DecideConsentRequestPayload,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req_obj = db.query(ConsentRequest).filter(ConsentRequest.id == request_id).first()
    if not req_obj:
        raise HTTPException(status_code=404, detail="Consent request not found.")

    patient = db.query(Patient).filter(Patient.id == req_obj.patient_id).first()
    if not patient or (patient.user_id != user.id and patient.guardian_user_id != user.id):
        raise HTTPException(status_code=403, detail="Only the patient or authorized guardian can decide this consent request.")

    if req_obj.status != "pending":
        raise HTTPException(status_code=400, detail=f"Consent request is already {req_obj.status}.")

    now = datetime.now(timezone.utc)
    req_obj.decided_at = now
    req_obj.decision_note = payload.decision_note

    if payload.decision == "reject":
        req_obj.status = "rejected"
        log_audit(db, actor=user, patient_id=patient.id, action="consent.rejected", resource_type="consent_request", resource_id=req_obj.id, auth_basis="self", ip_address=get_client_ip(request))
        notify_user(db, user_id=req_obj.requester_user_id, title="Access Request Declined", message="A patient declined your record access request.", category="consent")
        db.commit()
        return {"request_status": "rejected", "grant_id": None}

    if payload.decision != "approve":
        raise HTTPException(status_code=400, detail="decision must be 'approve' or 'reject'.")

    req_obj.status = "approved"
    duration_hours = payload.duration_hours or req_obj.requested_duration_hours or 24
    cats = payload.allowed_categories if payload.allowed_categories is not None else req_obj.requested_categories
    rec_ids = payload.allowed_record_ids if payload.allowed_record_ids is not None else req_obj.requested_record_ids

    grant = ConsentGrant(
        consent_request_id=req_obj.id,
        patient_id=patient.id,
        grantee_user_id=req_obj.requester_user_id,
        grantee_name=req_obj.requester_name,
        grantee_role=req_obj.requester_role,
        purpose=req_obj.purpose,
        allowed_categories=cats,
        allowed_record_ids=rec_ids,
        starts_at=now,
        expires_at=now + timedelta(hours=duration_hours),
        status="active",
    )
    db.add(grant)
    db.flush()

    log_audit(
        db,
        actor=user,
        patient_id=patient.id,
        action="consent.granted",
        resource_type="consent_grant",
        resource_id=grant.id,
        purpose=grant.purpose,
        auth_basis="self",
        ip_address=get_client_ip(request),
        details={"duration_hours": duration_hours, "allowed_categories": cats},
    )
    notify_user(
        db,
        user_id=req_obj.requester_user_id,
        title="Record Access Approved",
        message=f"Time-limited access granted for {duration_hours} hours.",
        category="consent",
    )
    db.commit()
    return {
        "request_status": "approved",
        "grant_id": grant.id,
        "expires_at": grant.expires_at.isoformat(),
        "allowed_categories": grant.allowed_categories,
    }


@router.post("/grants/{grant_id}/revoke")
def revoke_consent_grant(
    grant_id: str,
    payload: RevokeConsentPayload,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    grant = db.query(ConsentGrant).filter(ConsentGrant.id == grant_id).first()
    if not grant:
        raise HTTPException(status_code=404, detail="Consent grant not found.")

    patient = db.query(Patient).filter(Patient.id == grant.patient_id).first()
    if not patient or (patient.user_id != user.id and patient.guardian_user_id != user.id):
        raise HTTPException(status_code=403, detail="Only the patient or guardian can revoke this grant.")

    grant.status = "revoked"
    grant.revoked_at = datetime.now(timezone.utc)
    grant.revocation_reason = payload.reason

    log_audit(
        db,
        actor=user,
        patient_id=patient.id,
        action="consent.revoked",
        resource_type="consent_grant",
        resource_id=grant.id,
        purpose=grant.purpose,
        auth_basis="self",
        ip_address=get_client_ip(request),
    )
    notify_user(
        db,
        user_id=grant.grantee_user_id,
        title="Record Access Revoked",
        message="A patient revoked your access permission to their records.",
        category="consent",
    )
    db.commit()
    return {"grant_id": grant.id, "status": "revoked"}
