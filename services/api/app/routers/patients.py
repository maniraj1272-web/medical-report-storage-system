from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import generate_medical_id
from app.integrations.abdm.adapter import abdm_adapter
from app.services.pdf_export import generate_expenses_pdf
from app.models.clinical import (
    Allergy,
    Appointment,
    Condition,
    Encounter,
    LaboratoryResult,
    MedicalDocument,
    MedicationItem,
    PatientObservation,
)
from app.models.governance import (
    AISummary,
    AuditLog,
    ConsentGrant,
    ConsentRequest,
    InsurancePolicy,
    MedicalExpense,
    Notification,
    NotificationPreference,
    RecoveryPlan,
    RecoveryTask,
)
from app.models.identity import FamilyLink, Patient, User, UserRole, VerificationStatus
from app.services.audit import log_audit
from app.services.authorization import expire_stale_consents, require_patient_access
from app.services.dependencies import get_client_ip, get_current_user

router = APIRouter(prefix="/patients", tags=["Patients & Family Vault"])


def _get_patient_for_user(db: Session, user: User) -> Patient:
    p = db.query(Patient).filter(Patient.user_id == user.id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Patient profile not found for current user.")
    return p


@router.get("/me/dashboard")
def get_patient_dashboard(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    patient = _get_patient_for_user(db, user)
    expire_stale_consents(db)

    docs = (
        db.query(MedicalDocument)
        .filter(MedicalDocument.patient_id == patient.id, MedicalDocument.is_archived.is_(False))
        .order_by(MedicalDocument.created_at.desc())
        .all()
    )
    meds = db.query(MedicationItem).filter(MedicationItem.patient_id == patient.id, MedicationItem.status == "active").all()
    allergies = db.query(Allergy).filter(Allergy.patient_id == patient.id).all()
    conditions = db.query(Condition).filter(Condition.patient_id == patient.id).all()
    labs = db.query(LaboratoryResult).filter(LaboratoryResult.patient_id == patient.id).order_by(LaboratoryResult.measured_at.desc()).limit(8).all()
    appts = db.query(Appointment).filter(Appointment.patient_id == patient.id, Appointment.status == "scheduled").order_by(Appointment.scheduled_at.asc()).limit(5).all()
    encounters = db.query(Encounter).filter(Encounter.patient_id == patient.id).order_by(Encounter.started_at.desc()).limit(5).all()
    audits = db.query(AuditLog).filter(AuditLog.patient_id == patient.id).order_by(AuditLog.created_at.desc()).limit(8).all()
    pending_consents = db.query(ConsentRequest).filter(ConsentRequest.patient_id == patient.id, ConsentRequest.status == "pending").count()
    active_grants = db.query(ConsentGrant).filter(ConsentGrant.patient_id == patient.id, ConsentGrant.status == "active").count()
    plans = db.query(RecoveryPlan).filter(RecoveryPlan.patient_id == patient.id, RecoveryPlan.status == "active").all()
    recovery_progress = []
    for pl in plans:
        tasks = db.query(RecoveryTask).filter(RecoveryTask.plan_id == pl.id).all()
        done = sum(1 for t in tasks if t.is_completed)
        recovery_progress.append(
            {"id": pl.id, "title": pl.title, "completed": done, "total": len(tasks), "percent": int((done / len(tasks)) * 100) if tasks else 0}
        )
    latest_summary = db.query(AISummary).filter(AISummary.patient_id == patient.id).order_by(AISummary.created_at.desc()).first()
    family_links = db.query(FamilyLink).filter(FamilyLink.caregiver_user_id == user.id, FamilyLink.status == "active").all()
    observations = db.query(PatientObservation).filter(PatientObservation.patient_id == patient.id).order_by(PatientObservation.recorded_at.desc()).limit(6).all()

    db.commit()
    return {
        "patient": {
            "id": patient.id,
            "medical_id": patient.medical_id,
            "full_name": patient.full_name,
            "gender": patient.gender,
            "date_of_birth": patient.date_of_birth.isoformat() if patient.date_of_birth else None,
            "blood_group": patient.blood_group,
            "blood_group_status": patient.blood_group_status.value,
            "city": patient.city,
            "state": patient.state,
            "emergency_contact_name": patient.emergency_contact_name,
            "emergency_contact_phone": patient.emergency_contact_phone,
        },
        "stats": {
            "total_documents": len(docs),
            "active_medications": len(meds),
            "allergies_count": len(allergies),
            "conditions_count": len(conditions),
            "pending_consent_requests": pending_consents,
            "active_consent_grants": active_grants,
            "family_profiles_count": len(family_links),
        },
        "recent_visits": [
            {
                "id": e.id,
                "encounter_type": e.encounter_type,
                "hospital_name": e.hospital_name,
                "doctor_name": e.doctor_name,
                "chief_complaint": e.chief_complaint,
                "started_at": e.started_at.isoformat(),
            }
            for e in encounters
        ],
        "medications": [
            {"id": m.id, "medicine_name": m.medicine_name, "dosage": m.dosage, "frequency": m.frequency, "schedule_times": m.schedule_times, "verification_status": m.verification_status.value}
            for m in meds[:6]
        ],
        "allergies": [
            {"id": a.id, "substance": a.substance, "reaction": a.reaction, "severity": a.severity, "verification_status": a.verification_status.value}
            for a in allergies
        ],
        "conditions": [
            {"id": c.id, "name": c.name, "status": c.status, "verification_status": c.verification_status.value}
            for c in conditions
        ],
        "recent_labs": [
            {
                "id": l.id,
                "test_name": l.test_name,
                "value": l.normalized_value if l.normalized_value is not None else l.value_numeric,
                "unit": l.normalized_unit or l.unit,
                "reference_range_text": l.reference_range_text,
                "measured_at": l.measured_at.date().isoformat(),
                "source_hospital": l.source_hospital,
                "verification_status": l.verification_status.value,
            }
            for l in labs
        ],
        "upcoming_appointments": [
            {"id": a.id, "doctor_name": a.doctor_name, "hospital_name": a.hospital_name, "department": a.department, "scheduled_at": a.scheduled_at.isoformat(), "reason": a.reason}
            for a in appts
        ],
        "recent_observations": [
            {"id": o.id, "metric_name": o.metric_name, "value": o.value_numeric, "unit": o.unit, "recorded_at": o.recorded_at.isoformat(), "is_patient_entered": o.is_patient_entered}
            for o in observations
        ],
        "recovery_progress": recovery_progress,
        "ai_summary_preview": {
            "id": latest_summary.id,
            "created_at": latest_summary.created_at.isoformat(),
            "verification_status": latest_summary.verification_status,
            "provider_used": latest_summary.provider_used,
            "authorized_document_count": (latest_summary.content or {}).get("authorized_document_count", 0),
        }
        if latest_summary
        else None,
        "recent_access_activity": [
            {
                "id": a.id,
                "actor_name": a.actor_name,
                "actor_role": a.actor_role,
                "action": a.action,
                "auth_basis": a.auth_basis,
                "outcome": a.outcome,
                "created_at": a.created_at.isoformat(),
            }
            for a in audits
        ],
        "abdm_status": abdm_adapter.get_status(),
    }


class ObservationPayload(BaseModel):
    metric_name: str
    value_numeric: float
    unit: str
    notes: Optional[str] = None


@router.post("/me/observations", status_code=201)
def add_observation(payload: ObservationPayload, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    patient = _get_patient_for_user(db, user)
    obs = PatientObservation(
        patient_id=patient.id,
        metric_name=payload.metric_name,
        value_numeric=payload.value_numeric,
        unit=payload.unit,
        notes=payload.notes,
        is_patient_entered=True,
    )
    db.add(obs)
    db.commit()
    return {"id": obs.id, "metric_name": obs.metric_name, "value": obs.value_numeric, "unit": obs.unit}


@router.get("/me/observations")
def list_observations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    patient = _get_patient_for_user(db, user)
    rows = db.query(PatientObservation).filter(PatientObservation.patient_id == patient.id).order_by(PatientObservation.recorded_at.desc()).limit(50).all()
    return [
        {"id": o.id, "metric_name": o.metric_name, "value": o.value_numeric, "unit": o.unit, "notes": o.notes, "recorded_at": o.recorded_at.isoformat(), "is_patient_entered": True}
        for o in rows
    ]


@router.get("/family")
def list_family_profiles(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    links = db.query(FamilyLink).filter(FamilyLink.caregiver_user_id == user.id).order_by(FamilyLink.created_at.desc()).all()
    out = []
    for lk in links:
        p = db.query(Patient).filter(Patient.id == lk.patient_id).first()
        if not p:
            continue
        doc_count = db.query(MedicalDocument).filter(MedicalDocument.patient_id == p.id).count()
        med_count = db.query(MedicationItem).filter(MedicationItem.patient_id == p.id, MedicationItem.status == "active").count()
        out.append(
            {
                "link_id": lk.id,
                "patient_id": p.id,
                "medical_id": p.medical_id,
                "full_name": p.full_name,
                "relation": lk.relation,
                "blood_group": p.blood_group,
                "is_minor": p.is_minor,
                "is_guardian": lk.is_guardian,
                "delegated_permissions": lk.delegated_permissions,
                "status": lk.status,
                "documents_count": doc_count,
                "active_medications_count": med_count,
            }
        )
    return out


class CreateFamilyMemberPayload(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=200)
    relation: str
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    blood_group: Optional[str] = None
    is_minor: bool = False
    emergency_contact_phone: Optional[str] = None


@router.post("/family", status_code=201)
def add_family_member(payload: CreateFamilyMemberPayload, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    med_id = generate_medical_id()
    dob = None
    if payload.date_of_birth:
        try:
            dob = date.fromisoformat(payload.date_of_birth)
        except ValueError:
            dob = None
    dep = Patient(
        user_id=None,
        medical_id=med_id,
        full_name=payload.full_name.strip(),
        date_of_birth=dob,
        gender=payload.gender,
        blood_group=payload.blood_group,
        blood_group_status=VerificationStatus.PATIENT_REPORTED,
        is_minor=payload.is_minor,
        guardian_user_id=user.id if payload.is_minor else None,
        emergency_contact_name=user.full_name,
        emergency_contact_phone=payload.emergency_contact_phone or user.phone,
    )
    db.add(dep)
    db.flush()
    link = FamilyLink(
        caregiver_user_id=user.id,
        patient_id=dep.id,
        relation=payload.relation,
        is_guardian=payload.is_minor,
        status="active",
    )
    db.add(link)
    log_audit(db, actor=user, patient_id=dep.id, action="family.profile_created", resource_type="family_link", resource_id=link.id, auth_basis="guardian" if payload.is_minor else "caregiver_link")
    db.commit()
    return {"link_id": link.id, "patient_id": dep.id, "medical_id": dep.medical_id, "full_name": dep.full_name}


@router.post("/family/{link_id}/revoke")
def revoke_family_link(link_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lk = db.query(FamilyLink).filter(FamilyLink.id == link_id, FamilyLink.caregiver_user_id == user.id).first()
    if not lk:
        raise HTTPException(status_code=404, detail="Family link not found.")
    lk.status = "revoked"
    lk.revoked_at = datetime.now(timezone.utc)
    db.commit()
    return {"link_id": lk.id, "status": "revoked"}


@router.get("/appointments")
def list_appointments(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    patient = _get_patient_for_user(db, user)
    appts = db.query(Appointment).filter(Appointment.patient_id == patient.id).order_by(Appointment.scheduled_at.asc()).all()
    return [
        {
            "id": a.id,
            "doctor_name": a.doctor_name,
            "hospital_name": a.hospital_name,
            "department": a.department,
            "scheduled_at": a.scheduled_at.isoformat(),
            "reason": a.reason,
            "patient_questions": a.patient_questions,
            "symptoms_notes": a.symptoms_notes,
            "prep_document_ids": a.prep_document_ids,
            "status": a.status,
        }
        for a in appts
    ]


class AppointmentPayload(BaseModel):
    doctor_name: str
    hospital_name: str
    department: Optional[str] = "General Medicine"
    scheduled_at: str
    reason: Optional[str] = None
    patient_questions: list[str] = Field(default_factory=list)
    symptoms_notes: Optional[str] = None


@router.post("/appointments", status_code=201)
def create_appointment(payload: AppointmentPayload, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    patient = _get_patient_for_user(db, user)
    dt = datetime.fromisoformat(payload.scheduled_at.replace("Z", "+00:00"))
    a = Appointment(
        patient_id=patient.id,
        doctor_name=payload.doctor_name,
        hospital_name=payload.hospital_name,
        department=payload.department,
        scheduled_at=dt,
        reason=payload.reason,
        patient_questions=payload.patient_questions,
        symptoms_notes=payload.symptoms_notes,
    )
    db.add(a)
    db.commit()
    return {"id": a.id, "scheduled_at": a.scheduled_at.isoformat()}


@router.get("/appointments/{appointment_id}/prep-package")
def get_consultation_prep_package(appointment_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    a = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Appointment not found.")
    require_patient_access(db, user, a.patient_id, action="patients.view_prep_package", resource_type="appointment", resource_id=a.id)
    docs = db.query(MedicalDocument).filter(MedicalDocument.patient_id == a.patient_id).order_by(MedicalDocument.created_at.desc()).limit(6).all()
    meds = db.query(MedicationItem).filter(MedicationItem.patient_id == a.patient_id, MedicationItem.status == "active").all()
    allergies = db.query(Allergy).filter(Allergy.patient_id == a.patient_id).all()
    labs = db.query(LaboratoryResult).filter(LaboratoryResult.patient_id == a.patient_id).order_by(LaboratoryResult.measured_at.desc()).limit(6).all()
    db.commit()
    return {
        "appointment": {
            "id": a.id,
            "doctor_name": a.doctor_name,
            "hospital_name": a.hospital_name,
            "scheduled_at": a.scheduled_at.isoformat(),
            "reason": a.reason,
            "symptoms_notes": a.symptoms_notes,
            "patient_questions": a.patient_questions,
        },
        "recommended_records": [{"id": d.id, "title": d.title, "category": d.category, "hospital_name": d.hospital_name} for d in docs],
        "active_medications": [{"name": m.medicine_name, "dosage": m.dosage, "frequency": m.frequency} for m in meds],
        "allergies": [{"substance": al.substance, "severity": al.severity} for al in allergies],
        "recent_labs": [{"test": l.test_name, "value": l.value_numeric, "unit": l.unit, "date": l.measured_at.date().isoformat()} for l in labs],
    }


@router.get("/expenses")
def list_expenses_and_policies(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    patient = _get_patient_for_user(db, user)
    expenses = db.query(MedicalExpense).filter(MedicalExpense.patient_id == patient.id).order_by(MedicalExpense.expense_date.desc()).all()
    policies = db.query(InsurancePolicy).filter(InsurancePolicy.patient_id == patient.id).all()
    by_category: dict[str, float] = {}
    total = 0.0
    for e in expenses:
        by_category[e.category] = round(by_category.get(e.category, 0.0) + e.amount_inr, 2)
        total += e.amount_inr
    return {
        "total_inr": round(total, 2),
        "by_category": by_category,
        "expenses": [
            {
                "id": e.id,
                "category": e.category,
                "provider_name": e.provider_name,
                "description": e.description,
                "amount_inr": e.amount_inr,
                "expense_date": e.expense_date.isoformat(),
                "claim_status": e.claim_status,
            }
            for e in expenses
        ],
        "policies": [
            {
                "id": p.id,
                "provider_name": p.provider_name,
                "policy_number_masked": p.policy_number_masked,
                "policy_type": p.policy_type,
                "sum_insured_inr": p.sum_insured_inr,
                "valid_until": p.valid_until.isoformat() if p.valid_until else None,
            }
            for p in policies
        ],
        "claim_checklist": [
            "Signed hospital discharge summary or consultation notes",
            "Itemized medical bill with provider registration number",
            "Payment receipts and pharmacy invoices",
            "Diagnostic laboratory/imaging reports supporting treatment",
            "Insured ID / Policy copy (never submitted without explicit patient authorization)",
        ],
    }


class ExpensePayload(BaseModel):
    category: str = "hospital"
    provider_name: str
    description: str
    amount_inr: float = Field(..., gt=0)
    expense_date: str


@router.post("/expenses", status_code=201)
def add_expense(payload: ExpensePayload, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    patient = _get_patient_for_user(db, user)
    e = MedicalExpense(
        patient_id=patient.id,
        category=payload.category,
        provider_name=payload.provider_name,
        description=payload.description,
        amount_inr=payload.amount_inr,
        expense_date=date.fromisoformat(payload.expense_date),
    )
    db.add(e)
    db.commit()
    return {"id": e.id, "amount_inr": e.amount_inr}


class InsurancePolicyPayload(BaseModel):
    provider_name: str
    policy_number_last4: str = Field(..., min_length=2, max_length=10)
    policy_type: str = "Family Floater"
    sum_insured_inr: float = Field(..., gt=0)
    valid_until: Optional[str] = None


@router.post("/insurance", status_code=201)
def add_insurance_policy(payload: InsurancePolicyPayload, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    patient = _get_patient_for_user(db, user)
    pol = InsurancePolicy(
        patient_id=patient.id,
        provider_name=payload.provider_name,
        policy_number_masked=f"****-****-{payload.policy_number_last4}",
        policy_type=payload.policy_type,
        sum_insured_inr=payload.sum_insured_inr,
        valid_until=date.fromisoformat(payload.valid_until) if payload.valid_until else None,
    )
    db.add(pol)
    db.commit()
    return {"id": pol.id, "policy_number_masked": pol.policy_number_masked}


@router.get("/expenses/pdf")
def export_expenses_pdf(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    patient = _get_patient_for_user(db, user)
    expenses = db.query(MedicalExpense).filter(MedicalExpense.patient_id == patient.id).order_by(MedicalExpense.expense_date.desc()).all()
    policies = db.query(InsurancePolicy).filter(InsurancePolicy.patient_id == patient.id).all()
    total = sum(e.amount_inr for e in expenses)
    pdf_bytes = generate_expenses_pdf(
        patient.full_name,
        patient.medical_id,
        total,
        [
            {
                "expense_date": e.expense_date.isoformat(),
                "category": e.category,
                "provider_name": e.provider_name,
                "description": e.description,
                "amount_inr": e.amount_inr,
            }
            for e in expenses
        ],
        [
            {
                "provider_name": p.provider_name,
                "policy_type": p.policy_type,
                "policy_number_masked": p.policy_number_masked,
                "sum_insured_inr": p.sum_insured_inr,
            }
            for p in policies
        ],
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="medibridge_expenses_{patient.medical_id}.pdf"',
            "X-Content-Type-Options": "nosniff",
        },
    )


class NotificationPrefPayload(BaseModel):
    in_app_enabled: bool = True
    email_enabled: bool = True
    push_enabled: bool = True
    medication_reminders: bool = True
    appointment_reminders: bool = True
    consent_alerts: bool = True
    security_alerts: bool = True
    hide_sensitive_details: bool = True


@router.put("/notifications/preferences")
def update_notification_preferences(payload: NotificationPrefPayload, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    pref = db.query(NotificationPreference).filter(NotificationPreference.user_id == user.id).first()
    if not pref:
        pref = NotificationPreference(user_id=user.id)
        db.add(pref)
    for k, v in payload.model_dump().items():
        setattr(pref, k, v)
    db.commit()
    return payload.model_dump()


@router.get("/security/activity")
def get_patient_security_dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    patient = _get_patient_for_user(db, user)
    audits = db.query(AuditLog).filter(AuditLog.patient_id == patient.id).order_by(AuditLog.created_at.desc()).limit(50).all()
    grants = db.query(ConsentGrant).filter(ConsentGrant.patient_id == patient.id).order_by(ConsentGrant.created_at.desc()).all()
    return {
        "access_logs": [
            {
                "id": a.id,
                "actor_name": a.actor_name,
                "actor_role": a.actor_role,
                "action": a.action,
                "resource_type": a.resource_type,
                "purpose": a.purpose,
                "auth_basis": a.auth_basis,
                "outcome": a.outcome,
                "ip_address": a.ip_address,
                "created_at": a.created_at.isoformat(),
            }
            for a in audits
        ],
        "active_permissions": [
            {
                "id": g.id,
                "grantee_name": g.grantee_name,
                "grantee_role": g.grantee_role,
                "purpose": g.purpose,
                "allowed_categories": g.allowed_categories,
                "expires_at": g.expires_at.isoformat(),
                "status": g.status,
            }
            for g in grants
        ],
    }


@router.get("/notifications")
def list_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = db.query(Notification).filter(Notification.user_id == user.id).order_by(Notification.created_at.desc()).limit(30).all()
    pref = db.query(NotificationPreference).filter(NotificationPreference.user_id == user.id).first()
    return {
        "notifications": [
            {
                "id": n.id,
                "category": n.category,
                "title": n.title,
                "message": n.message,
                "is_read": n.is_read,
                "action_url": n.action_url,
                "created_at": n.created_at.isoformat(),
            }
            for n in items
        ],
        "preferences": {
            "in_app_enabled": pref.in_app_enabled if pref else True,
            "email_enabled": pref.email_enabled if pref else True,
            "push_enabled": pref.push_enabled if pref else True,
            "hide_sensitive_details": pref.hide_sensitive_details if pref else True,
        },
    }


@router.post("/notifications/{notification_id}/read")
def mark_notification_read(notification_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.query(Notification).filter(Notification.id == notification_id, Notification.user_id == user.id).first()
    if n:
        n.is_read = True
        db.commit()
    return {"ok": True}


class AbhaPreviewPayload(BaseModel):
    identifier: str = Field(..., min_length=4, max_length=40)


@router.post("/abdm/link-preview")
def abdm_link_preview(payload: AbhaPreviewPayload, user: User = Depends(get_current_user)):
    return abdm_adapter.initiate_abha_link_preview(payload.identifier)


@router.get("/abdm/status")
def abdm_status(user: User = Depends(get_current_user)):
    return abdm_adapter.get_status()


class PatientProfileUpdatePayload(BaseModel):
    blood_group: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    phone: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    emergency_contact_relation: Optional[str] = None
    family_history_notes: Optional[str] = None


@router.put("/me/profile")
def update_my_profile(payload: PatientProfileUpdatePayload, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    patient = _get_patient_for_user(db, user)
    if payload.blood_group is not None and payload.blood_group != patient.blood_group:
        patient.blood_group = payload.blood_group
        patient.blood_group_status = VerificationStatus.PATIENT_REPORTED
    for field in ("city", "state", "phone", "emergency_contact_name", "emergency_contact_phone", "emergency_contact_relation", "family_history_notes"):
        val = getattr(payload, field)
        if val is not None:
            setattr(patient, field, val)
    log_audit(db, actor=user, patient_id=patient.id, action="patients.profile_updated", resource_type="patient", resource_id=patient.id, auth_basis="self")
    db.commit()
    return {
        "id": patient.id,
        "medical_id": patient.medical_id,
        "blood_group": patient.blood_group,
        "blood_group_status": patient.blood_group_status.value,
        "emergency_contact_name": patient.emergency_contact_name,
        "emergency_contact_phone": patient.emergency_contact_phone,
        "city": patient.city,
        "state": patient.state,
    }


@router.get("/me/search")
def global_patient_search(q: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Authorized global search across the patient's own documents, medications, labs, and conditions."""
    patient = _get_patient_for_user(db, user)
    ql = (q or "").strip().lower()
    if len(ql) < 2:
        return {"query": q, "documents": [], "medications": [], "labs": [], "conditions": []}

    docs = (
        db.query(MedicalDocument)
        .filter(MedicalDocument.patient_id == patient.id, MedicalDocument.is_archived.is_(False))
        .all()
    )
    matched_docs = [
        {"id": d.id, "title": d.title, "category": d.category, "hospital_name": d.hospital_name, "document_date": d.document_date.isoformat() if d.document_date else None}
        for d in docs
        if ql in (d.title or "").lower()
        or ql in (d.hospital_name or "").lower()
        or ql in (d.doctor_name or "").lower()
        or ql in (d.extracted_text or "").lower()
    ][:10]

    meds = db.query(MedicationItem).filter(MedicationItem.patient_id == patient.id).all()
    matched_meds = [
        {"id": m.id, "medicine_name": m.medicine_name, "dosage": m.dosage, "status": m.status, "hospital_name": m.hospital_name}
        for m in meds
        if ql in (m.medicine_name or "").lower() or ql in (m.active_ingredient or "").lower()
    ][:10]

    labs = db.query(LaboratoryResult).filter(LaboratoryResult.patient_id == patient.id).all()
    matched_labs = [
        {"id": l.id, "test_name": l.test_name, "value": l.value_numeric, "unit": l.unit, "source_hospital": l.source_hospital, "measured_at": l.measured_at.date().isoformat()}
        for l in labs
        if ql in (l.test_name or "").lower() or ql in (l.source_hospital or "").lower()
    ][:10]

    conds = db.query(Condition).filter(Condition.patient_id == patient.id).all()
    matched_conds = [
        {"id": c.id, "name": c.name, "status": c.status}
        for c in conds
        if ql in (c.name or "").lower()
    ][:10]

    return {
        "query": q,
        "documents": matched_docs,
        "medications": matched_meds,
        "labs": matched_labs,
        "conditions": matched_conds,
    }
