from __future__ import annotations

import io
from datetime import datetime, timezone

import qrcode
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.rate_limit import rate_limiter
from app.core.security import generate_opaque_token, hash_token
from app.models.clinical import Allergy, Condition, MedicationItem
from app.models.governance import EmergencyAccessLog, EmergencyAccessToken
from app.models.identity import Patient, User, UserRole
from app.services.audit import log_audit, log_security_event, notify_user
from app.services.dependencies import get_client_ip, get_current_user

router = APIRouter(prefix="/emergency", tags=["Emergency QR Profile"])


class EmergencySettingsUpdate(BaseModel):
    show_blood_group: bool = True
    show_allergies: bool = True
    show_conditions: bool = True
    show_medications: bool = True
    show_emergency_contact: bool = True


class BreakGlassPayload(BaseModel):
    patient_medical_id: str
    justification: str = Field(..., min_length=15, max_length=500)


def _get_or_create_patient(db: Session, user: User) -> Patient:
    p = db.query(Patient).filter(Patient.user_id == user.id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Patient profile not found for this account.")
    return p


def _build_limited_profile(db: Session, patient: Patient) -> dict:
    prefs = patient.emergency_share_settings or {}
    allergies = (
        [a.substance for a in db.query(Allergy).filter(Allergy.patient_id == patient.id).all()]
        if prefs.get("show_allergies", True)
        else []
    )
    conditions = (
        [c.name for c in db.query(Condition).filter(Condition.patient_id == patient.id, Condition.status == "active").all()]
        if prefs.get("show_conditions", True)
        else []
    )
    meds = (
        [
            f"{m.medicine_name} {m.dosage or ''}".strip()
            for m in db.query(MedicationItem).filter(MedicationItem.patient_id == patient.id, MedicationItem.status == "active").all()
        ]
        if prefs.get("show_medications", True)
        else []
    )
    return {
        "medical_id": patient.medical_id,
        "patient_name": patient.full_name,
        "blood_group": patient.blood_group if prefs.get("show_blood_group", True) else None,
        "blood_group_status": patient.blood_group_status.value,
        "allergies": allergies,
        "conditions": conditions,
        "medications": meds,
        "emergency_contact_name": patient.emergency_contact_name if prefs.get("show_emergency_contact", True) else None,
        "emergency_contact_phone": patient.emergency_contact_phone if prefs.get("show_emergency_contact", True) else None,
        "limited_emergency_notice": "Minimal patient-approved emergency profile only. Full medical history is NEVER exposed via QR code.",
        "updated_at": patient.updated_at.isoformat(),
    }


@router.get("/profile")
def get_my_emergency_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    patient = _get_or_create_patient(db, user)
    active_token = (
        db.query(EmergencyAccessToken)
        .filter(EmergencyAccessToken.patient_id == patient.id, EmergencyAccessToken.is_active.is_(True))
        .order_by(EmergencyAccessToken.created_at.desc())
        .first()
    )
    logs = (
        db.query(EmergencyAccessLog)
        .filter(EmergencyAccessLog.patient_id == patient.id)
        .order_by(EmergencyAccessLog.created_at.desc())
        .limit(15)
        .all()
    )
    return {
        "profile": _build_limited_profile(db, patient),
        "settings": patient.emergency_share_settings,
        "active_qr": {
            "id": active_token.id,
            "preview": active_token.token_preview,
            "created_at": active_token.created_at.isoformat(),
        }
        if active_token
        else None,
        "recent_emergency_accesses": [
            {
                "id": l.id,
                "access_type": l.access_type,
                "justification": l.justification,
                "ip_address": l.ip_address,
                "created_at": l.created_at.isoformat(),
            }
            for l in logs
        ],
    }


@router.put("/settings")
def update_emergency_settings(
    payload: EmergencySettingsUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = _get_or_create_patient(db, user)
    patient.emergency_share_settings = payload.model_dump()
    log_audit(db, actor=user, patient_id=patient.id, action="emergency.settings_updated", resource_type="patient", resource_id=patient.id, auth_basis="self")
    db.commit()
    return {"settings": patient.emergency_share_settings, "profile": _build_limited_profile(db, patient)}


@router.post("/qr/generate")
def generate_emergency_qr(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    patient = _get_or_create_patient(db, user)
    # Revoke previous active QR identifiers on rotation
    old_tokens = (
        db.query(EmergencyAccessToken)
        .filter(EmergencyAccessToken.patient_id == patient.id, EmergencyAccessToken.is_active.is_(True))
        .all()
    )
    for t in old_tokens:
        t.is_active = False
        t.revoked_at = datetime.now(timezone.utc)

    raw_token = generate_opaque_token(24)
    token_obj = EmergencyAccessToken(
        patient_id=patient.id,
        token_hash=hash_token(raw_token),
        token_preview=f"EM-{raw_token[:6].upper()}",
        is_active=True,
    )
    db.add(token_obj)
    log_audit(db, actor=user, patient_id=patient.id, action="emergency.qr_generated", resource_type="emergency_token", resource_id=token_obj.id, auth_basis="self")
    db.commit()
    return {
        "qr_token": raw_token,
        "preview": token_obj.token_preview,
        "scan_endpoint": f"/api/v1/emergency/scan/{raw_token}",
        "notice": "Store this QR safely. You can revoke or rotate it anytime.",
    }


@router.post("/qr/revoke")
def revoke_emergency_qr(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    patient = _get_or_create_patient(db, user)
    tokens = (
        db.query(EmergencyAccessToken)
        .filter(EmergencyAccessToken.patient_id == patient.id, EmergencyAccessToken.is_active.is_(True))
        .all()
    )
    for t in tokens:
        t.is_active = False
        t.revoked_at = datetime.now(timezone.utc)
    log_audit(db, actor=user, patient_id=patient.id, action="emergency.qr_revoked", resource_type="patient", resource_id=patient.id, auth_basis="self")
    db.commit()
    return {"revoked_count": len(tokens)}


@router.get("/qr/image/{qr_token}")
def get_qr_image(qr_token: str, db: Session = Depends(get_db)):
    token_obj = (
        db.query(EmergencyAccessToken)
        .filter(EmergencyAccessToken.token_hash == hash_token(qr_token), EmergencyAccessToken.is_active.is_(True))
        .first()
    )
    if not token_obj:
        raise HTTPException(status_code=404, detail="Active QR token not found.")

    img = qrcode.make(f"medibridge://emergency/{qr_token}")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return Response(content=buf.getvalue(), media_type="image/png", headers={"Cache-Control": "no-store"})


@router.get("/scan/{qr_token}")
def scan_emergency_qr(qr_token: str, request: Request, db: Session = Depends(get_db)):
    ip = get_client_ip(request)
    rate_limiter.check(
        f"emergency_qr:{ip}",
        max_requests=get_settings().EMERGENCY_QR_RATE_LIMIT_PER_MINUTE,
        window_seconds=60,
    )

    token_obj = (
        db.query(EmergencyAccessToken)
        .filter(EmergencyAccessToken.token_hash == hash_token(qr_token))
        .first()
    )
    if not token_obj or not token_obj.is_active:
        raise HTTPException(status_code=404, detail="Emergency QR card is invalid or has been revoked.")

    patient = db.query(Patient).filter(Patient.id == token_obj.patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient record unavailable.")

    db.add(
        EmergencyAccessLog(
            patient_id=patient.id,
            access_type="qr_scan",
            justification="Public limited emergency card scan",
            ip_address=ip,
            user_agent=request.headers.get("User-Agent", "")[:490],
        )
    )
    log_audit(
        db,
        patient_id=patient.id,
        action="emergency.qr_scanned",
        resource_type="emergency_profile",
        resource_id=token_obj.id,
        auth_basis="emergency_qr_limited",
        ip_address=ip,
    )
    if patient.user_id:
        notify_user(
            db,
            user_id=patient.user_id,
            title="Emergency Card Scanned",
            message="Your limited emergency QR profile was accessed. Review your access log.",
            category="security",
            action_url="/security",
        )
    db.commit()
    return _build_limited_profile(db, patient)


@router.post("/break-glass")
def emergency_break_glass(
    payload: BreakGlassPayload,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.role not in (UserRole.DOCTOR, UserRole.HOSPITAL_ADMIN):
        raise HTTPException(status_code=403, detail="Only authorized medical professionals can invoke emergency break-glass access.")

    patient = db.query(Patient).filter(Patient.medical_id == payload.patient_medical_id.strip().upper()).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    ip = get_client_ip(request)
    db.add(
        EmergencyAccessLog(
            patient_id=patient.id,
            accessor_user_id=user.id,
            access_type="break_glass",
            justification=payload.justification,
            ip_address=ip,
            user_agent=request.headers.get("User-Agent", "")[:490],
        )
    )
    log_audit(
        db,
        actor=user,
        patient_id=patient.id,
        action="emergency.break_glass",
        resource_type="emergency_profile",
        resource_id=patient.id,
        purpose=payload.justification,
        auth_basis="break_glass",
        ip_address=ip,
    )
    log_security_event(
        db,
        event_type="emergency_break_glass_access",
        severity="high",
        user_id=user.id,
        patient_id=patient.id,
        summary=f"Break-glass emergency access invoked by {user.role.value} for patient {patient.medical_id}.",
        ip_address=ip,
    )
    if patient.user_id:
        notify_user(
            db,
            user_id=patient.user_id,
            title="Emergency Break-Glass Access Alert",
            message=f"{user.full_name} invoked emergency access to your limited emergency profile.",
            category="security",
            action_url="/security",
        )
    db.commit()
    return _build_limited_profile(db, patient)
