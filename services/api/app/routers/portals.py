from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.integrations.abdm.adapter import abdm_adapter
from app.integrations.fhir.mapper import (
    SUPPORTED_FHIR_RESOURCES,
    export_patient_fhir_bundle,
    validate_fhir_bundle,
)
from app.models.clinical import (
    Allergy,
    Condition,
    Encounter,
    Immunization,
    LaboratoryResult,
    MedicalDocument,
    MedicationItem,
)
from app.models.governance import (
    AuditLog,
    ConsentGrant,
    FeatureFlag,
    IntegrationConfig,
    SecurityEvent,
    SupportRequest,
)
from app.models.identity import (
    Doctor,
    Hospital,
    HospitalStaff,
    Laboratory,
    Patient,
    User,
    UserRole,
    VerificationStatus,
)
from app.services.audit import log_audit, notify_user
from app.services.authorization import (
    expire_stale_consents,
    filter_documents_by_decision,
    get_user_hospital_id,
    get_user_laboratory_id,
    require_patient_access,
)
from app.services.dependencies import get_client_ip, get_current_user, require_roles

router = APIRouter(tags=["Role Portals, FHIR & Admin"])


# ------------------------------------------------------------------------------
# Doctor Portal
# ------------------------------------------------------------------------------
@router.get("/doctor/dashboard")
def doctor_dashboard(user: User = Depends(require_roles(UserRole.DOCTOR)), db: Session = Depends(get_db)):
    expire_stale_consents(db)
    grants = (
        db.query(ConsentGrant)
        .filter(ConsentGrant.grantee_user_id == user.id, ConsentGrant.status == "active")
        .order_by(ConsentGrant.expires_at.asc())
        .all()
    )
    authorized_patients = []
    seen = set()
    for g in grants:
        if g.patient_id in seen:
            continue
        p = db.query(Patient).filter(Patient.id == g.patient_id).first()
        if p:
            seen.add(p.id)
            authorized_patients.append(
                {
                    "patient_id": p.id,
                    "medical_id": p.medical_id,
                    "full_name": p.full_name,
                    "gender": p.gender,
                    "blood_group": p.blood_group,
                    "allowed_categories": g.allowed_categories,
                    "purpose": g.purpose,
                    "expires_at": g.expires_at.isoformat(),
                    "grant_id": g.id,
                }
            )
    dr = db.query(Doctor).filter(Doctor.user_id == user.id).first()
    db.commit()
    return {
        "doctor": {
            "id": dr.id if dr else None,
            "full_name": user.full_name,
            "registration_number": dr.registration_number if dr else None,
            "specialization": dr.specialization if dr else None,
            "verification_status": dr.verification_status if dr else "pending",
        },
        "authorized_patients": authorized_patients,
        "active_grants_count": len(grants),
    }


@router.post("/doctor/encounters", status_code=201)
def doctor_create_encounter(
    payload: dict,
    request: Request,
    user: User = Depends(require_roles(UserRole.DOCTOR)),
    db: Session = Depends(get_db),
):
    pid = payload.get("patient_id")
    if not pid:
        raise HTTPException(status_code=400, detail="patient_id is required.")
    require_patient_access(db, user, pid, action="doctor.create_encounter", resource_type="encounter", ip_address=get_client_ip(request))
    dr = db.query(Doctor).filter(Doctor.user_id == user.id).first()
    hosp = db.query(Hospital).filter(Hospital.id == dr.hospital_id).first() if dr and dr.hospital_id else None
    enc = Encounter(
        patient_id=pid,
        hospital_id=hosp.id if hosp else None,
        doctor_id=dr.id if dr else None,
        hospital_name=payload.get("hospital_name") or (hosp.name if hosp else "Clinic"),
        doctor_name=user.full_name,
        encounter_type=payload.get("encounter_type", "consultation"),
        chief_complaint=payload.get("chief_complaint"),
        notes=payload.get("notes"),
        verification_status=VerificationStatus.CLINICIAN_VERIFIED,
    )
    db.add(enc)
    db.commit()
    return {"id": enc.id, "encounter_type": enc.encounter_type}


# ------------------------------------------------------------------------------
# Hospital Admin Portal (strict tenant isolation)
# ------------------------------------------------------------------------------
@router.get("/hospital/dashboard")
def hospital_dashboard(user: User = Depends(require_roles(UserRole.HOSPITAL_ADMIN)), db: Session = Depends(get_db)):
    hospital_id = get_user_hospital_id(db, user)
    if not hospital_id:
        raise HTTPException(status_code=404, detail="No hospital linked to this account.")
    hosp = db.query(Hospital).filter(Hospital.id == hospital_id).first()
    staff = db.query(HospitalStaff).filter(HospitalStaff.hospital_id == hospital_id).all()
    doctors = db.query(Doctor).filter(Doctor.hospital_id == hospital_id).all()
    doc_ids = {d.user_id for d in doctors}
    doctor_users = db.query(User).filter(User.id.in_(doc_ids)).all() if doc_ids else []
    du_map = {u.id: u for u in doctor_users}
    enc_count = db.query(Encounter).filter(Encounter.hospital_id == hospital_id).count()
    docs_count = db.query(MedicalDocument).filter(MedicalDocument.hospital_id == hospital_id).count()
    audits = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(25).all()
    return {
        "hospital": {
            "id": hosp.id,
            "name": hosp.name,
            "registration_number": hosp.registration_number,
            "city": hosp.city,
            "state": hosp.state,
            "departments": hosp.departments,
            "verification_status": hosp.verification_status,
        },
        "tenant_metrics": {
            "staff_count": len(staff),
            "doctors_count": len(doctors),
            "encounters_count": enc_count,
            "documents_uploaded": docs_count,
        },
        "doctors": [
            {
                "id": d.id,
                "full_name": du_map[d.user_id].full_name if d.user_id in du_map else "Doctor",
                "specialization": d.specialization,
                "registration_number": d.registration_number,
                "verification_status": d.verification_status,
            }
            for d in doctors
        ],
        "recent_audit_events": [
            {"id": a.id, "actor_name": a.actor_name, "action": a.action, "outcome": a.outcome, "created_at": a.created_at.isoformat()}
            for a in audits[:10]
            if a.actor_user_id in doc_ids or a.actor_user_id == user.id
        ],
        "abdm_hfr_stub": abdm_adapter.lookup_hfr_facility_stub(hosp.name),
    }


class HospitalDepartmentPayload(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)


@router.post("/hospital/departments", status_code=201)
def hospital_add_department(
    payload: HospitalDepartmentPayload,
    user: User = Depends(require_roles(UserRole.HOSPITAL_ADMIN)),
    db: Session = Depends(get_db),
):
    hospital_id = get_user_hospital_id(db, user)
    if not hospital_id:
        raise HTTPException(status_code=404, detail="No hospital linked to this account.")
    hosp = db.query(Hospital).filter(Hospital.id == hospital_id).first()
    deps = list(hosp.departments or [])
    if payload.name.strip() not in deps:
        deps.append(payload.name.strip())
        hosp.departments = deps
        log_audit(db, actor=user, action="hospital.department_added", resource_type="hospital", resource_id=hosp.id, auth_basis="tenant_admin", details={"department": payload.name.strip()})
        db.commit()
    return {"hospital_id": hosp.id, "departments": hosp.departments}


@router.get("/hospital/doctors/{doctor_id}")
def hospital_get_doctor_strict_tenant(
    doctor_id: str,
    user: User = Depends(require_roles(UserRole.HOSPITAL_ADMIN)),
    db: Session = Depends(get_db),
):
    """Enforce strict hospital tenant isolation: block reading another hospital's doctor."""
    hospital_id = get_user_hospital_id(db, user)
    doc = db.query(Doctor).filter(Doctor.id == doctor_id).first()
    if not doc or doc.hospital_id != hospital_id:
        raise HTTPException(status_code=403, detail="Cross-tenant hospital access denied.")
    return {"id": doc.id, "specialization": doc.specialization, "registration_number": doc.registration_number, "verification_status": doc.verification_status}


# ------------------------------------------------------------------------------
# Diagnostic Laboratory Portal
# ------------------------------------------------------------------------------
@router.get("/lab/dashboard")
def lab_dashboard(user: User = Depends(require_roles(UserRole.LAB_STAFF)), db: Session = Depends(get_db)):
    lab_id = get_user_laboratory_id(db, user)
    lab = db.query(Laboratory).filter(Laboratory.id == lab_id).first() if lab_id else None
    reports = (
        db.query(MedicalDocument)
        .filter(MedicalDocument.laboratory_id == lab_id)
        .order_by(MedicalDocument.created_at.desc())
        .limit(20)
        .all()
        if lab_id
        else []
    )
    return {
        "laboratory": {
            "id": lab.id if lab else None,
            "name": lab.name if lab else "Unassigned Lab",
            "accreditation_number": lab.accreditation_number if lab else None,
            "city": lab.city if lab else None,
            "verification_status": lab.verification_status if lab else "pending",
        },
        "published_reports": [
            {
                "id": r.id,
                "title": r.title,
                "patient_id": r.patient_id,
                "category": r.category,
                "verification_status": r.verification_status.value,
                "created_at": r.created_at.isoformat(),
            }
            for r in reports
        ],
    }


class PublishLabResultPayload(BaseModel):
    patient_medical_id: str
    test_name: str
    canonical_name: str
    value_numeric: float
    unit: str
    reference_low: Optional[float] = None
    reference_high: Optional[float] = None
    reference_range_text: Optional[str] = None


@router.post("/lab/results/publish", status_code=201)
def publish_verified_lab_result(
    payload: PublishLabResultPayload,
    request: Request,
    user: User = Depends(require_roles(UserRole.LAB_STAFF)),
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.medical_id == payload.patient_medical_id.strip().upper()).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient medical ID not found.")
    lab_id = get_user_laboratory_id(db, user)
    lab = db.query(Laboratory).filter(Laboratory.id == lab_id).first() if lab_id else None

    lr = LaboratoryResult(
        patient_id=patient.id,
        laboratory_id=lab_id,
        test_name=payload.test_name,
        canonical_name=payload.canonical_name,
        value_numeric=payload.value_numeric,
        unit=payload.unit,
        normalized_value=payload.value_numeric,
        normalized_unit=payload.unit,
        reference_low=payload.reference_low,
        reference_high=payload.reference_high,
        reference_range_text=payload.reference_range_text,
        source_hospital=lab.name if lab else "Diagnostic Lab",
        measured_at=datetime.now(timezone.utc),
        verification_status=VerificationStatus.LAB_VERIFIED,
    )
    db.add(lr)
    log_audit(db, actor=user, patient_id=patient.id, action="lab.result_published", resource_type="lab_result", auth_basis="lab_submission", ip_address=get_client_ip(request))
    if patient.user_id:
        notify_user(
            db,
            user_id=patient.user_id,
            title="New Verified Lab Result",
            message=f"{lab.name if lab else 'A diagnostic laboratory'} published a new verified report to your timeline.",
            category="record",
            action_url="/analytics",
        )
    db.commit()
    return {"id": lr.id, "verification_status": lr.verification_status.value}


# ------------------------------------------------------------------------------
# Pharmacist Portal
# ------------------------------------------------------------------------------
@router.get("/pharmacist/dashboard")
def pharmacist_dashboard(user: User = Depends(require_roles(UserRole.PHARMACIST)), db: Session = Depends(get_db)):
    expire_stale_consents(db)
    grants = db.query(ConsentGrant).filter(ConsentGrant.grantee_user_id == user.id, ConsentGrant.status == "active").all()
    db.commit()
    return {
        "pharmacist": {"full_name": user.full_name, "email": user.email, "verification_status": "verified" if user.is_verified else "pending"},
        "active_patient_consents": [
            {"grant_id": g.id, "patient_id": g.patient_id, "purpose": g.purpose, "expires_at": g.expires_at.isoformat()}
            for g in grants
        ],
        "dataset_notice": "Medication interaction checks use a clearly labeled synthetic development dataset.",
    }


# ------------------------------------------------------------------------------
# Platform Admin Portal (Least privilege — NO unrestricted PHI access)
# ------------------------------------------------------------------------------
@router.get("/admin/dashboard")
def admin_dashboard(user: User = Depends(require_roles(UserRole.PLATFORM_ADMIN)), db: Session = Depends(get_db)):
    pending_doctors = db.query(Doctor).filter(Doctor.verification_status == "pending").all()
    pending_hospitals = db.query(Hospital).filter(Hospital.verification_status == "pending").all()
    pending_labs = db.query(Laboratory).filter(Laboratory.verification_status == "pending").all()
    sec_events = db.query(SecurityEvent).order_by(SecurityEvent.created_at.desc()).limit(25).all()
    flags = db.query(FeatureFlag).all()
    integrations = db.query(IntegrationConfig).all()
    support_reqs = db.query(SupportRequest).order_by(SupportRequest.created_at.desc()).limit(15).all()
    audits = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(25).all()

    return {
        "metrics": {
            "total_users": db.query(User).count(),
            "total_patients": db.query(Patient).count(),
            "total_doctors": db.query(Doctor).count(),
            "total_hospitals": db.query(Hospital).count(),
            "total_labs": db.query(Laboratory).count(),
            "total_documents_metadata_only": db.query(MedicalDocument).count(),
            "open_security_events": db.query(SecurityEvent).filter(SecurityEvent.resolved.is_(False)).count(),
        },
        "least_privilege_notice": "Platform administrators manage verification, operations, and security events without unrestricted access to patient clinical records.",
        "verification_queue": {
            "doctors": [{"id": d.id, "registration_number": d.registration_number, "specialization": d.specialization, "status": d.verification_status} for d in pending_doctors],
            "hospitals": [{"id": h.id, "name": h.name, "registration_number": h.registration_number, "city": h.city, "status": h.verification_status} for h in pending_hospitals],
            "labs": [{"id": l.id, "name": l.name, "accreditation_number": l.accreditation_number, "status": l.verification_status} for l in pending_labs],
        },
        "security_events": [
            {"id": e.id, "event_type": e.event_type, "severity": e.severity, "summary": e.summary, "resolved": e.resolved, "created_at": e.created_at.isoformat()}
            for e in sec_events
        ],
        "feature_flags": [{"id": f.id, "key": f.key, "description": f.description, "enabled": f.enabled} for f in flags],
        "integrations": [{"id": i.id, "name": i.name, "mode": i.mode, "is_enabled": i.is_enabled, "status": i.status} for i in integrations],
        "support_requests": [{"id": s.id, "name": s.name, "email": s.email, "subject": s.subject, "status": s.status, "created_at": s.created_at.isoformat()} for s in support_reqs],
        "recent_audit_logs": [
            {"id": a.id, "actor_name": a.actor_name, "actor_role": a.actor_role, "action": a.action, "outcome": a.outcome, "auth_basis": a.auth_basis, "created_at": a.created_at.isoformat()}
            for a in audits
        ],
    }


@router.post("/admin/verify/{entity_type}/{entity_id}")
def admin_verify_entity(
    entity_type: str,
    entity_id: str,
    decision: str = "verified",
    user: User = Depends(require_roles(UserRole.PLATFORM_ADMIN)),
    db: Session = Depends(get_db),
):
    if decision not in ("verified", "rejected"):
        raise HTTPException(status_code=400, detail="decision must be 'verified' or 'rejected'.")

    target_user_id = None
    if entity_type == "doctor":
        obj = db.query(Doctor).filter(Doctor.id == entity_id).first()
        if not obj:
            raise HTTPException(status_code=404, detail="Doctor not found.")
        obj.verification_status = decision
        target_user_id = obj.user_id
    elif entity_type == "hospital":
        obj = db.query(Hospital).filter(Hospital.id == entity_id).first()
        if not obj:
            raise HTTPException(status_code=404, detail="Hospital not found.")
        obj.verification_status = decision
    elif entity_type == "lab":
        obj = db.query(Laboratory).filter(Laboratory.id == entity_id).first()
        if not obj:
            raise HTTPException(status_code=404, detail="Laboratory not found.")
        obj.verification_status = decision
        target_user_id = obj.admin_user_id
    else:
        raise HTTPException(status_code=400, detail="Invalid entity_type. Use doctor, hospital, or lab.")

    if target_user_id and decision == "verified":
        u = db.query(User).filter(User.id == target_user_id).first()
        if u:
            u.is_verified = True

    log_audit(db, actor=user, action=f"admin.verify_{entity_type}", resource_type=entity_type, resource_id=entity_id, auth_basis="admin_meta", details={"decision": decision})
    db.commit()
    return {"entity_type": entity_type, "entity_id": entity_id, "verification_status": decision}


@router.post("/admin/feature-flags/{flag_id}/toggle")
def toggle_feature_flag(flag_id: str, user: User = Depends(require_roles(UserRole.PLATFORM_ADMIN)), db: Session = Depends(get_db)):
    flag = db.query(FeatureFlag).filter(FeatureFlag.id == flag_id).first()
    if not flag:
        raise HTTPException(status_code=404, detail="Feature flag not found.")
    flag.enabled = not flag.enabled
    db.commit()
    return {"id": flag.id, "key": flag.key, "enabled": flag.enabled}


# ------------------------------------------------------------------------------
# HL7 FHIR R4 Interoperability
# ------------------------------------------------------------------------------
@router.get("/fhir/resources")
def list_supported_fhir_resources():
    return {"version": "HL7 FHIR R4", "supported_resources": SUPPORTED_FHIR_RESOURCES, "abdm_status": abdm_adapter.get_status()}


@router.get("/fhir/export")
def export_fhir_bundle(
    request: Request,
    patient_id: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pid = patient_id
    if not pid:
        p = db.query(Patient).filter(Patient.user_id == user.id).first()
        if not p:
            raise HTTPException(status_code=400, detail="patient_id required.")
        pid = p.id
    decision = require_patient_access(db, user, pid, action="fhir.export_bundle", resource_type="fhir_bundle", ip_address=get_client_ip(request))
    patient = db.query(Patient).filter(Patient.id == pid).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    docs = filter_documents_by_decision(db.query(MedicalDocument).filter(MedicalDocument.patient_id == pid).all(), decision)
    bundle = export_patient_fhir_bundle(
        patient=patient,
        documents=docs,
        conditions=db.query(Condition).filter(Condition.patient_id == pid).all(),
        allergies=db.query(Allergy).filter(Allergy.patient_id == pid).all(),
        medications=db.query(MedicationItem).filter(MedicationItem.patient_id == pid).all(),
        labs=db.query(LaboratoryResult).filter(LaboratoryResult.patient_id == pid).all(),
        immunizations=db.query(Immunization).filter(Immunization.patient_id == pid).all(),
        encounters=db.query(Encounter).filter(Encounter.patient_id == pid).all(),
        consents=db.query(ConsentGrant).filter(ConsentGrant.patient_id == pid).all(),
        audits=db.query(AuditLog).filter(AuditLog.patient_id == pid).order_by(AuditLog.created_at.desc()).limit(20).all(),
        hospitals=db.query(Hospital).limit(10).all(),
        doctors=db.query(Doctor).limit(10).all(),
    )
    db.commit()
    return bundle


@router.post("/fhir/validate")
def validate_fhir_payload(bundle: dict, user: User = Depends(get_current_user)):
    return validate_fhir_bundle(bundle)


@router.post("/fhir/import", status_code=status.HTTP_201_CREATED)
def import_fhir_bundle(
    bundle: dict,
    request: Request,
    patient_id: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Safely validate and import Observation, Condition, and AllergyIntolerance entries without overwriting existing records."""
    check = validate_fhir_bundle(bundle)
    if not check["valid"]:
        raise HTTPException(status_code=400, detail={"message": "Invalid FHIR R4 Bundle", "errors": check["errors"]})

    pid = patient_id
    if not pid:
        p = db.query(Patient).filter(Patient.user_id == user.id).first()
        if not p:
            raise HTTPException(status_code=400, detail="patient_id required.")
        pid = p.id

    require_patient_access(db, user, pid, action="fhir.import_bundle", resource_type="fhir_bundle", ip_address=get_client_ip(request))
    vstatus = VerificationStatus.CLINICIAN_VERIFIED if user.role == UserRole.DOCTOR else VerificationStatus.PATIENT_REPORTED

    imported = {"observations": 0, "conditions": 0, "allergies": 0}
    for entry in bundle.get("entry", []):
        res = entry.get("resource", {})
        rt = res.get("resourceType")
        if rt == "Observation" and isinstance(res.get("valueQuantity"), dict):
            val = res["valueQuantity"].get("value")
            unit = res["valueQuantity"].get("unit", "")
            text = (res.get("code") or {}).get("text", "Imported Lab Test")
            if val is not None:
                db.add(
                    LaboratoryResult(
                        patient_id=pid,
                        test_name=text,
                        canonical_name=text.lower().replace(" ", "_")[:80],
                        value_numeric=float(val),
                        unit=unit,
                        normalized_value=float(val),
                        normalized_unit=unit,
                        source_hospital="FHIR R4 Import",
                        measured_at=datetime.now(timezone.utc),
                        is_patient_entered=(user.role == UserRole.PATIENT),
                        verification_status=vstatus,
                    )
                )
                imported["observations"] += 1
        elif rt == "Condition":
            cname = (res.get("code") or {}).get("text")
            if cname:
                db.add(Condition(patient_id=pid, name=cname, status="active", verification_status=vstatus))
                imported["conditions"] += 1
        elif rt == "AllergyIntolerance":
            aname = (res.get("code") or {}).get("text")
            if aname:
                sev = "severe" if res.get("criticality") == "high" else "moderate"
                db.add(Allergy(patient_id=pid, substance=aname, severity=sev, verification_status=vstatus))
                imported["allergies"] += 1

    db.commit()
    return {
        "imported": imported,
        "notice": "Imported entries appended non-destructively. Existing clinical records were never overwritten.",
    }


# ------------------------------------------------------------------------------
# Public Contact / Support Endpoint
# ------------------------------------------------------------------------------
class SupportContactPayload(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    email: EmailStr
    subject: str = Field(..., min_length=3, max_length=255)
    message: str = Field(..., min_length=10, max_length=3000)


@router.post("/public/contact", status_code=status.HTTP_201_CREATED)
def submit_contact_form(payload: SupportContactPayload, db: Session = Depends(get_db)):
    req = SupportRequest(name=payload.name, email=payload.email, subject=payload.subject, message=payload.message)
    db.add(req)
    db.commit()
    return {"id": req.id, "message": "Thank you! Your inquiry has been received by the MediBridge demo support queue."}
