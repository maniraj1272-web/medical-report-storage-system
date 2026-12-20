from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, Response, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.storage import (
    ALLOWED_MIME_TYPES,
    build_storage_key,
    get_storage,
    scan_for_malware,
    validate_file_upload,
)
from app.models.clinical import (
    Allergy,
    Condition,
    ConflictRecord,
    DocumentVersion,
    Encounter,
    Immunization,
    LaboratoryResult,
    MedicalDocument,
    MedicalRecord,
    MedicationAdherenceLog,
    MedicationItem,
    OcrExtractionJob,
    Prescription,
    Procedure,
)
from app.models.governance import RecoveryPlan, RecoveryTask, SymptomDiaryEntry
from app.models.identity import Patient, User, UserRole, VerificationStatus
from app.services.audit import log_audit, notify_user
from app.services.authorization import (
    filter_documents_by_decision,
    get_user_hospital_id,
    get_user_laboratory_id,
    require_patient_access,
)
from app.services.conflict_engine import scan_patient_conflicts
from app.services.dependencies import get_client_ip, get_current_user
from app.services.medication_safety import run_medication_reconciliation
from app.services.ocr_ai import (
    extract_structured_medical_info,
    extract_text_from_document,
    normalize_lab_unit,
)

router = APIRouter(prefix="/records", tags=["Medical Records & OCR"])


def _resolve_patient_id(db: Session, user: User, requested_patient_id: Optional[str]) -> str:
    if requested_patient_id:
        return requested_patient_id
    patient = db.query(Patient).filter(Patient.user_id == user.id).first()
    if not patient:
        raise HTTPException(status_code=400, detail="patient_id is required for non-patient accounts.")
    return patient.id


def _serialize_doc(d: MedicalDocument) -> dict:
    return {
        "id": d.id,
        "patient_id": d.patient_id,
        "title": d.title,
        "category": d.category,
        "hospital_name": d.hospital_name,
        "doctor_name": d.doctor_name,
        "document_date": d.document_date.isoformat() if d.document_date else None,
        "original_filename": d.original_filename,
        "mime_type": d.mime_type,
        "file_size_bytes": d.file_size_bytes,
        "sha256_hash": d.sha256_hash,
        "version_number": d.version_number,
        "is_duplicate": d.is_duplicate,
        "malware_scan_status": d.malware_scan_status,
        "ocr_status": d.ocr_status,
        "prompt_injection_flagged": d.prompt_injection_flagged,
        "verification_status": d.verification_status.value,
        "extracted_summary": d.extracted_summary,
        "extracted_data": d.extracted_data,
        "tags": d.tags or [],
        "created_at": d.created_at.isoformat(),
        "updated_at": d.updated_at.isoformat(),
    }


@router.get("/documents")
def list_documents(
    request: Request,
    patient_id: Optional[str] = None,
    category: Optional[str] = None,
    q: Optional[str] = None,
    hospital: Optional[str] = None,
    verification_status: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pid = _resolve_patient_id(db, user, patient_id)
    decision = require_patient_access(
        db,
        user,
        pid,
        action="records.list_documents",
        resource_type="medical_document",
        ip_address=get_client_ip(request),
    )

    query = db.query(MedicalDocument).filter(MedicalDocument.patient_id == pid, MedicalDocument.is_archived.is_(False))
    if category:
        query = query.filter(MedicalDocument.category == category)
    if hospital:
        query = query.filter(MedicalDocument.hospital_name.ilike(f"%{hospital}%"))
    if verification_status:
        query = query.filter(MedicalDocument.verification_status == verification_status)
    docs = query.order_by(MedicalDocument.document_date.desc().nullslast(), MedicalDocument.created_at.desc()).all()
    docs = filter_documents_by_decision(docs, decision)

    if q:
        ql = q.strip().lower()
        docs = [
            d for d in docs
            if ql in (d.title or "").lower()
            or ql in (d.hospital_name or "").lower()
            or ql in (d.doctor_name or "").lower()
            or ql in (d.category or "").lower()
            or ql in (d.extracted_text or "").lower()
        ]
    db.commit()
    return [_serialize_doc(d) for d in docs]


@router.post("/documents/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    title: str = Form(...),
    category: str = Form("lab_report"),
    hospital_name: Optional[str] = Form(None),
    doctor_name: Optional[str] = Form(None),
    document_date: Optional[str] = Form(None),
    patient_id: Optional[str] = Form(None),
    tags: Optional[str] = Form(""),
    run_ocr: bool = Form(True),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pid = _resolve_patient_id(db, user, patient_id)
    require_patient_access(
        db,
        user,
        pid,
        action="records.upload_document",
        resource_type="medical_document",
        required_category=category,
        ip_address=get_client_ip(request),
    )

    data = await file.read()
    safe_name, detected_mime, sha256_hash = validate_file_upload(file.filename or "document.pdf", file.content_type, data)
    scan_status, scan_detail = scan_for_malware(data)
    if scan_status == "infected":
        log_audit(db, actor=user, patient_id=pid, action="records.malware_blocked", resource_type="medical_document", outcome="denied", ip_address=get_client_ip(request))
        db.commit()
        raise HTTPException(status_code=400, detail=f"Upload blocked by security scan: {scan_detail}")

    dup = (
        db.query(MedicalDocument)
        .filter(MedicalDocument.patient_id == pid, MedicalDocument.sha256_hash == sha256_hash)
        .first()
    )

    ext = ALLOWED_MIME_TYPES.get(detected_mime, Path(safe_name).suffix.lower() or ".bin")
    storage_key = build_storage_key(pid, ext)
    get_storage().put_object(storage_key, data, detected_mime)

    parsed_date = None
    if document_date:
        try:
            parsed_date = date.fromisoformat(document_date)
        except ValueError:
            parsed_date = None

    initial_status = (
        VerificationStatus.LAB_VERIFIED
        if user.role == UserRole.LAB_STAFF
        else VerificationStatus.CLINICIAN_VERIFIED
        if user.role == UserRole.DOCTOR
        else VerificationStatus.PATIENT_REPORTED
    )

    doc = MedicalDocument(
        patient_id=pid,
        hospital_id=get_user_hospital_id(db, user),
        laboratory_id=get_user_laboratory_id(db, user),
        uploaded_by_user_id=user.id,
        title=title.strip(),
        category=category,
        hospital_name=hospital_name,
        doctor_name=doctor_name,
        document_date=parsed_date,
        original_filename=safe_name,
        storage_key=storage_key,
        mime_type=detected_mime,
        file_size_bytes=len(data),
        sha256_hash=sha256_hash,
        version_number=1,
        is_duplicate=dup is not None,
        duplicate_of_id=dup.id if dup else None,
        malware_scan_status=scan_status,
        malware_scan_detail=scan_detail,
        ocr_status="processing" if run_ocr else "pending",
        verification_status=initial_status,
        tags=[t.strip() for t in (tags or "").split(",") if t.strip()],
    )
    db.add(doc)
    db.flush()

    db.add(
        DocumentVersion(
            document_id=doc.id,
            version_number=1,
            storage_key=storage_key,
            sha256_hash=sha256_hash,
            file_size_bytes=len(data),
            uploaded_by_user_id=user.id,
            change_note="Initial upload",
        )
    )

    rec = MedicalRecord(
        patient_id=pid,
        hospital_id=doc.hospital_id,
        author_user_id=user.id,
        record_type=category,
        title=doc.title,
        summary=f"Uploaded document ({safe_name})",
        record_date=datetime.combine(parsed_date, datetime.min.time(), tzinfo=timezone.utc) if parsed_date else datetime.now(timezone.utc),
        provenance_source=user.role.value,
        verification_status=initial_status,
    )
    db.add(rec)
    db.flush()
    doc.medical_record_id = rec.id

    ocr_job_data = None
    if run_ocr:
        raw_text, engine_used = extract_text_from_document(data, detected_mime)
        payload = extract_structured_medical_info(raw_text, category)
        doc.extracted_text = raw_text
        doc.extracted_data = payload
        doc.prompt_injection_flagged = payload.get("prompt_injection_flagged", False)
        if not doc.hospital_name and payload.get("hospital_name"):
            doc.hospital_name = payload["hospital_name"]
        if not doc.doctor_name and payload.get("doctor_name"):
            doc.doctor_name = payload["doctor_name"]
        doc.ocr_status = "review_required"
        lab_count = len(payload.get("lab_results", []))
        med_count = len(payload.get("medications", []))
        doc.extracted_summary = (
            f"OCR extracted {lab_count} lab value(s) and {med_count} medication mention(s). Review required to confirm."
        )
        job = OcrExtractionJob(
            document_id=doc.id,
            patient_id=pid,
            status="review_required",
            ocr_engine_used=engine_used,
            raw_text=raw_text,
            extracted_payload=payload,
            uncertain_fields=payload.get("uncertain_fields", []),
            confidence_score=payload.get("confidence_score", 0.0),
        )
        db.add(job)
        db.flush()
        ocr_job_data = {
            "id": job.id,
            "status": job.status,
            "engine_used": engine_used,
            "confidence_score": job.confidence_score,
            "uncertain_fields": job.uncertain_fields,
            "extracted_payload": payload,
        }

    scan_patient_conflicts(db, pid)

    patient = db.query(Patient).filter(Patient.id == pid).first()
    if patient and patient.user_id and patient.user_id != user.id:
        notify_user(
            db,
            user_id=patient.user_id,
            title="New Medical Document Added",
            message=f"A new {category.replace('_', ' ')} document was added to your health history.",
            category="record",
            action_url="/records",
        )

    db.commit()
    return {"document": _serialize_doc(doc), "ocr_job": ocr_job_data}


@router.get("/documents/{document_id}")
def get_document(document_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = db.query(MedicalDocument).filter(MedicalDocument.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    require_patient_access(
        db,
        user,
        doc.patient_id,
        action="records.view_document",
        resource_type="medical_document",
        resource_id=doc.id,
        required_category=doc.category,
        document_id=doc.id,
        ip_address=get_client_ip(request),
    )
    versions = db.query(DocumentVersion).filter(DocumentVersion.document_id == doc.id).order_by(DocumentVersion.version_number.desc()).all()
    jobs = db.query(OcrExtractionJob).filter(OcrExtractionJob.document_id == doc.id).order_by(OcrExtractionJob.created_at.desc()).all()
    db.commit()
    return {
        "document": _serialize_doc(doc),
        "versions": [
            {
                "id": v.id,
                "version_number": v.version_number,
                "sha256_hash": v.sha256_hash,
                "file_size_bytes": v.file_size_bytes,
                "change_note": v.change_note,
                "created_at": v.created_at.isoformat(),
            }
            for v in versions
        ],
        "ocr_jobs": [
            {
                "id": j.id,
                "status": j.status,
                "engine_used": j.ocr_engine_used,
                "confidence_score": j.confidence_score,
                "uncertain_fields": j.uncertain_fields,
                "extracted_payload": j.extracted_payload,
                "reviewed_at": j.reviewed_at.isoformat() if j.reviewed_at else None,
            }
            for j in jobs
        ],
    }


@router.get("/documents/{document_id}/download")
def download_document(document_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = db.query(MedicalDocument).filter(MedicalDocument.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    require_patient_access(
        db,
        user,
        doc.patient_id,
        action="records.download_document",
        resource_type="medical_document",
        resource_id=doc.id,
        required_category=doc.category,
        document_id=doc.id,
        ip_address=get_client_ip(request),
    )
    try:
        data = get_storage().get_object(doc.storage_key)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Stored file not found in private storage.")
    db.commit()
    return Response(
        content=data,
        media_type=doc.mime_type,
        headers={
            "Content-Disposition": f'attachment; filename="{doc.original_filename}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )


@router.post("/documents/{document_id}/versions", status_code=status.HTTP_201_CREATED)
async def upload_document_version(
    document_id: str,
    request: Request,
    file: UploadFile = File(...),
    change_note: str = Form("Updated version"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(MedicalDocument).filter(MedicalDocument.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    require_patient_access(
        db,
        user,
        doc.patient_id,
        action="records.upload_document_version",
        resource_type="medical_document",
        resource_id=doc.id,
        required_category=doc.category,
        document_id=doc.id,
        ip_address=get_client_ip(request),
    )
    data = await file.read()
    safe_name, detected_mime, sha256_hash = validate_file_upload(file.filename or "update.pdf", file.content_type, data)
    scan_status, scan_detail = scan_for_malware(data)
    if scan_status == "infected":
        raise HTTPException(status_code=400, detail=f"Upload blocked by security scan: {scan_detail}")

    ext = ALLOWED_MIME_TYPES.get(detected_mime, Path(safe_name).suffix.lower() or ".bin")
    new_key = build_storage_key(doc.patient_id, ext)
    get_storage().put_object(new_key, data, detected_mime)

    next_ver = (doc.version_number or 1) + 1
    doc.version_number = next_ver
    doc.storage_key = new_key
    doc.original_filename = safe_name
    doc.mime_type = detected_mime
    doc.file_size_bytes = len(data)
    doc.sha256_hash = sha256_hash
    doc.malware_scan_status = scan_status
    doc.malware_scan_detail = scan_detail

    ver = DocumentVersion(
        document_id=doc.id,
        version_number=next_ver,
        storage_key=new_key,
        sha256_hash=sha256_hash,
        file_size_bytes=len(data),
        uploaded_by_user_id=user.id,
        change_note=change_note[:250],
    )
    db.add(ver)
    db.commit()
    return {"document_id": doc.id, "version_number": next_ver, "sha256_hash": sha256_hash}


@router.post("/documents/{document_id}/archive")
def archive_document(
    document_id: str,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Soft-archive a document while retaining provenance & audit history for clinical retention."""
    doc = db.query(MedicalDocument).filter(MedicalDocument.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    require_patient_access(
        db,
        user,
        doc.patient_id,
        action="records.archive_document",
        resource_type="medical_document",
        resource_id=doc.id,
        ip_address=get_client_ip(request),
    )
    doc.is_archived = True
    db.commit()
    return {"id": doc.id, "is_archived": True, "retention_note": "Archived non-destructively; original remains retained in audit trail."}


@router.get("/documents/{document_id}/preview")
def preview_document_inline(document_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Authorized inline preview stream for PDF/JPG/PNG (never exposes a public URL)."""
    doc = db.query(MedicalDocument).filter(MedicalDocument.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    require_patient_access(
        db,
        user,
        doc.patient_id,
        action="records.preview_document",
        resource_type="medical_document",
        resource_id=doc.id,
        required_category=doc.category,
        document_id=doc.id,
        ip_address=get_client_ip(request),
    )
    try:
        data = get_storage().get_object(doc.storage_key)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Stored file not found in private storage.")
    db.commit()
    return Response(
        content=data,
        media_type=doc.mime_type,
        headers={
            "Content-Disposition": f'inline; filename="{doc.original_filename}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )


@router.post("/documents/{document_id}/reprocess-ocr")
def reprocess_document_ocr(document_id: str, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = db.query(MedicalDocument).filter(MedicalDocument.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    require_patient_access(
        db,
        user,
        doc.patient_id,
        action="records.reprocess_ocr",
        resource_type="medical_document",
        resource_id=doc.id,
        ip_address=get_client_ip(request),
    )
    data = get_storage().get_object(doc.storage_key)
    raw_text, engine_used = extract_text_from_document(data, doc.mime_type)
    payload = extract_structured_medical_info(raw_text, doc.category)
    doc.extracted_text = raw_text
    doc.extracted_data = payload
    doc.prompt_injection_flagged = payload.get("prompt_injection_flagged", False)
    doc.ocr_status = "review_required"

    job = OcrExtractionJob(
        document_id=doc.id,
        patient_id=doc.patient_id,
        status="review_required",
        ocr_engine_used=engine_used,
        raw_text=raw_text,
        extracted_payload=payload,
        uncertain_fields=payload.get("uncertain_fields", []),
        confidence_score=payload.get("confidence_score", 0.0),
    )
    db.add(job)
    db.commit()
    return {
        "id": job.id,
        "status": job.status,
        "engine_used": engine_used,
        "confidence_score": job.confidence_score,
        "uncertain_fields": job.uncertain_fields,
        "extracted_payload": payload,
    }


class ApproveOcrPayload(BaseModel):
    hospital_name: Optional[str] = None
    doctor_name: Optional[str] = None
    document_date: Optional[str] = None
    lab_results: list[dict] = Field(default_factory=list)
    medications: list[dict] = Field(default_factory=list)
    allergies: list[str] = Field(default_factory=list)
    diagnoses: list[str] = Field(default_factory=list)


@router.post("/ocr/{job_id}/approve")
def approve_ocr_extraction(
    job_id: str,
    payload: ApproveOcrPayload,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.query(OcrExtractionJob).filter(OcrExtractionJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="OCR job not found.")
    doc = db.query(MedicalDocument).filter(MedicalDocument.id == job.document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    require_patient_access(
        db,
        user,
        doc.patient_id,
        action="records.approve_ocr",
        resource_type="ocr_job",
        resource_id=job.id,
        ip_address=get_client_ip(request),
    )

    vstatus = VerificationStatus.CLINICIAN_VERIFIED if user.role == UserRole.DOCTOR else VerificationStatus.PATIENT_REPORTED
    if payload.hospital_name:
        doc.hospital_name = payload.hospital_name
    if payload.doctor_name:
        doc.doctor_name = payload.doctor_name
    if payload.document_date:
        try:
            doc.document_date = date.fromisoformat(payload.document_date)
        except ValueError:
            pass

    measured_dt = datetime.combine(doc.document_date, datetime.min.time(), tzinfo=timezone.utc) if doc.document_date else datetime.now(timezone.utc)

    saved_labs = 0
    for lr in payload.lab_results:
        val = lr.get("value_numeric")
        if val is None:
            continue
        unit = lr.get("unit") or ""
        canonical = lr.get("canonical_name") or lr.get("test_name", "lab_test").lower().replace(" ", "_")
        norm_val, norm_unit = normalize_lab_unit(canonical, float(val), unit)
        db.add(
            LaboratoryResult(
                patient_id=doc.patient_id,
                source_document_id=doc.id,
                test_name=lr.get("test_name", canonical),
                canonical_name=canonical,
                value_numeric=float(val),
                unit=unit,
                normalized_value=norm_val,
                normalized_unit=norm_unit,
                reference_low=lr.get("reference_low"),
                reference_high=lr.get("reference_high"),
                reference_range_text=lr.get("reference_range_text"),
                source_hospital=doc.hospital_name,
                measured_at=measured_dt,
                is_patient_entered=False,
                verification_status=vstatus,
            )
        )
        saved_labs += 1

    saved_meds = 0
    for med in payload.medications:
        mname = med.get("medicine_name")
        if not mname:
            continue
        db.add(
            MedicationItem(
                patient_id=doc.patient_id,
                medicine_name=mname,
                active_ingredient=med.get("active_ingredient") or mname.split()[0],
                dosage=med.get("dosage"),
                frequency=med.get("frequency"),
                hospital_name=doc.hospital_name,
                source_document_id=doc.id,
                status="active",
                patient_confirmed=(user.role == UserRole.PATIENT),
                verification_status=vstatus,
            )
        )
        saved_meds += 1

    for alg in payload.allergies:
        if alg.strip():
            db.add(Allergy(patient_id=doc.patient_id, substance=alg.strip(), source_document_id=doc.id, verification_status=vstatus))

    for diag in payload.diagnoses:
        if diag.strip():
            db.add(Condition(patient_id=doc.patient_id, name=diag.strip(), source_document_id=doc.id, verification_status=vstatus))

    job.status = "approved"
    job.reviewed_by_user_id = user.id
    job.reviewed_at = datetime.now(timezone.utc)
    doc.ocr_status = "completed"
    doc.verification_status = vstatus
    scan_patient_conflicts(db, doc.patient_id)
    db.commit()
    return {"status": "approved", "saved_labs": saved_labs, "saved_medications": saved_meds}


@router.get("/timeline")
def get_medical_timeline(
    request: Request,
    patient_id: Optional[str] = None,
    hospital: Optional[str] = None,
    doctor: Optional[str] = None,
    event_type: Optional[str] = None,
    verification_status: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pid = _resolve_patient_id(db, user, patient_id)
    decision = require_patient_access(db, user, pid, action="records.view_timeline", resource_type="timeline", ip_address=get_client_ip(request))

    events: list[dict] = []

    docs = filter_documents_by_decision(
        db.query(MedicalDocument).filter(MedicalDocument.patient_id == pid, MedicalDocument.is_archived.is_(False)).all(),
        decision,
    )
    for d in docs:
        dt = d.document_date.isoformat() if d.document_date else d.created_at.date().isoformat()
        events.append(
            {
                "id": f"doc-{d.id}",
                "event_type": d.category,
                "title": d.title,
                "description": d.extracted_summary or f"{d.original_filename} ({d.ocr_status})",
                "event_date": dt,
                "hospital_name": d.hospital_name,
                "doctor_name": d.doctor_name,
                "verification_status": d.verification_status.value,
                "document_id": d.id,
                "source_label": d.hospital_name or "Patient Upload",
            }
        )

    for enc in db.query(Encounter).filter(Encounter.patient_id == pid).all():
        events.append(
            {
                "id": f"enc-{enc.id}",
                "event_type": enc.encounter_type,
                "title": f"{enc.encounter_type.replace('_', ' ').title()}: {enc.chief_complaint or 'Visit'}",
                "description": enc.notes,
                "event_date": enc.started_at.date().isoformat(),
                "hospital_name": enc.hospital_name,
                "doctor_name": enc.doctor_name,
                "verification_status": enc.verification_status.value,
                "document_id": None,
                "source_label": enc.hospital_name or "Clinic Visit",
            }
        )

    for p in db.query(Procedure).filter(Procedure.patient_id == pid).all():
        events.append(
            {
                "id": f"proc-{p.id}",
                "event_type": "surgery_record",
                "title": p.name,
                "description": p.outcome_notes,
                "event_date": p.performed_date.isoformat(),
                "hospital_name": p.hospital_name,
                "doctor_name": p.surgeon_name,
                "verification_status": p.verification_status.value,
                "document_id": p.source_document_id,
                "source_label": p.hospital_name or "Procedure Record",
            }
        )

    for imm in db.query(Immunization).filter(Immunization.patient_id == pid).all():
        events.append(
            {
                "id": f"imm-{imm.id}",
                "event_type": "vaccination",
                "title": f"Vaccination: {imm.vaccine_name}",
                "description": f"Dose {imm.dose_number or '1'}",
                "event_date": imm.administered_date.isoformat(),
                "hospital_name": imm.facility_name,
                "doctor_name": None,
                "verification_status": imm.verification_status.value,
                "document_id": imm.source_document_id,
                "source_label": imm.facility_name or "Immunization Record",
            }
        )

    # Filter
    def keep(ev: dict) -> bool:
        if hospital and hospital.lower() not in (ev.get("hospital_name") or "").lower():
            return False
        if doctor and doctor.lower() not in (ev.get("doctor_name") or "").lower():
            return False
        if event_type and ev.get("event_type") != event_type:
            return False
        if verification_status and ev.get("verification_status") != verification_status:
            return False
        if from_date and ev["event_date"] < from_date:
            return False
        if to_date and ev["event_date"] > to_date:
            return False
        return True

    filtered = sorted([e for e in events if keep(e)], key=lambda x: x["event_date"], reverse=True)
    db.commit()
    return filtered


@router.get("/labs/analytics")
def get_lab_analytics(
    request: Request,
    patient_id: Optional[str] = None,
    metric: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pid = _resolve_patient_id(db, user, patient_id)
    require_patient_access(db, user, pid, action="records.view_lab_analytics", resource_type="lab_result", ip_address=get_client_ip(request))

    q = db.query(LaboratoryResult).filter(LaboratoryResult.patient_id == pid)
    if metric:
        q = q.filter(LaboratoryResult.canonical_name == metric)
    rows = q.order_by(LaboratoryResult.measured_at.asc()).all()

    series: dict[str, dict] = {}
    for r in rows:
        bucket = series.setdefault(
            r.canonical_name,
            {
                "canonical_name": r.canonical_name,
                "test_name": r.test_name,
                "unit": r.normalized_unit or r.unit or "",
                "reference_low": r.reference_low,
                "reference_high": r.reference_high,
                "reference_range_text": r.reference_range_text,
                "points": [],
            },
        )
        bucket["points"].append(
            {
                "id": r.id,
                "date": r.measured_at.date().isoformat(),
                "value": r.normalized_value if r.normalized_value is not None else r.value_numeric,
                "raw_value": r.value_numeric,
                "raw_unit": r.unit,
                "normalized_unit": r.normalized_unit,
                "reference_range_text": r.reference_range_text,
                "source_hospital": r.source_hospital,
                "source_document_id": r.source_document_id,
                "is_patient_entered": r.is_patient_entered,
                "verification_status": r.verification_status.value,
            }
        )
    db.commit()
    return {
        "metrics": list(series.values()),
        "interpretation_notice": "Values are shown side-by-side with laboratory-specific reference ranges. Changes are not automatically interpreted as improvement or deterioration.",
    }


@router.get("/medications")
def get_medications_and_safety(
    request: Request,
    patient_id: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pid = _resolve_patient_id(db, user, patient_id)
    require_patient_access(db, user, pid, action="records.view_medications", resource_type="medication", ip_address=get_client_ip(request))
    meds = db.query(MedicationItem).filter(MedicationItem.patient_id == pid).order_by(MedicationItem.created_at.desc()).all()
    allergies = db.query(Allergy).filter(Allergy.patient_id == pid).all()
    safety = run_medication_reconciliation(meds, allergies)
    db.commit()
    return {
        "medications": [
            {
                "id": m.id,
                "medicine_name": m.medicine_name,
                "active_ingredient": m.active_ingredient,
                "dosage": m.dosage,
                "frequency": m.frequency,
                "route": m.route,
                "schedule_times": m.schedule_times,
                "status": m.status,
                "patient_confirmed": m.patient_confirmed,
                "hospital_name": m.hospital_name,
                "refill_date": m.refill_date.isoformat() if m.refill_date else None,
                "source_document_id": m.source_document_id,
                "verification_status": m.verification_status.value,
            }
            for m in meds
        ],
        "reconciliation": safety,
    }


@router.post("/medications/{medication_id}/confirm")
def confirm_medication(medication_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    med = db.query(MedicationItem).filter(MedicationItem.id == medication_id).first()
    if not med:
        raise HTTPException(status_code=404, detail="Medication not found.")
    require_patient_access(db, user, med.patient_id, action="records.confirm_medication", resource_type="medication", resource_id=med.id)
    med.patient_confirmed = True
    db.commit()
    return {"id": med.id, "patient_confirmed": True}


class AdherencePayload(BaseModel):
    scheduled_time: str = "08:00"
    status: str = "taken"  # taken | missed | skipped


@router.post("/medications/{medication_id}/adherence")
def log_medication_adherence(medication_id: str, payload: AdherencePayload, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    med = db.query(MedicationItem).filter(MedicationItem.id == medication_id).first()
    if not med:
        raise HTTPException(status_code=404, detail="Medication not found.")
    require_patient_access(db, user, med.patient_id, action="records.log_adherence", resource_type="medication", resource_id=med.id)
    entry = MedicationAdherenceLog(medication_id=med.id, patient_id=med.patient_id, scheduled_time=payload.scheduled_time, status=payload.status)
    db.add(entry)
    db.commit()
    return {"id": entry.id, "status": entry.status}


@router.get("/conflicts")
def list_conflicts(patient_id: Optional[str] = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    pid = _resolve_patient_id(db, user, patient_id)
    require_patient_access(db, user, pid, action="records.view_conflicts", resource_type="conflict_record")
    scan_patient_conflicts(db, pid)
    items = db.query(ConflictRecord).filter(ConflictRecord.patient_id == pid).order_by(ConflictRecord.created_at.desc()).all()
    db.commit()
    return [
        {
            "id": c.id,
            "conflict_type": c.conflict_type,
            "severity": c.severity,
            "summary": c.summary,
            "details": c.details,
            "source_document_ids": c.source_document_ids,
            "status": c.status,
            "created_at": c.created_at.isoformat(),
        }
        for c in items
    ]


class ConflictDecisionPayload(BaseModel):
    status: str  # reviewed | dismissed | resolved


@router.patch("/conflicts/{conflict_id}")
def resolve_conflict(conflict_id: str, payload: ConflictDecisionPayload, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = db.query(ConflictRecord).filter(ConflictRecord.id == conflict_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Conflict record not found.")
    require_patient_access(db, user, c.patient_id, action="records.resolve_conflict", resource_type="conflict_record", resource_id=c.id)
    if payload.status not in ("reviewed", "dismissed", "resolved"):
        raise HTTPException(status_code=400, detail="Invalid conflict status.")
    c.status = payload.status
    c.reviewed_by_user_id = user.id
    c.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    return {"id": c.id, "status": c.status}


@router.get("/recovery")
def list_recovery_plans(patient_id: Optional[str] = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    pid = _resolve_patient_id(db, user, patient_id)
    require_patient_access(db, user, pid, action="records.view_recovery", resource_type="recovery_plan")
    plans = db.query(RecoveryPlan).filter(RecoveryPlan.patient_id == pid).order_by(RecoveryPlan.created_at.desc()).all()
    result = []
    for p in plans:
        tasks = db.query(RecoveryTask).filter(RecoveryTask.plan_id == p.id).all()
        done = sum(1 for t in tasks if t.is_completed)
        result.append(
            {
                "id": p.id,
                "title": p.title,
                "hospital_name": p.hospital_name,
                "discharge_date": p.discharge_date.isoformat() if p.discharge_date else None,
                "status": p.status,
                "confirmed_by_user": p.confirmed_by_user,
                "clinician_approved": p.clinician_approved,
                "progress_percent": int((done / len(tasks)) * 100) if tasks else 0,
                "tasks": [
                    {
                        "id": t.id,
                        "task_type": t.task_type,
                        "title": t.title,
                        "instructions": t.instructions,
                        "due_date": t.due_date.isoformat() if t.due_date else None,
                        "is_completed": t.is_completed,
                        "origin": t.origin,
                    }
                    for t in tasks
                ],
            }
        )
    symptoms = db.query(SymptomDiaryEntry).filter(SymptomDiaryEntry.patient_id == pid).order_by(SymptomDiaryEntry.recorded_at.desc()).limit(15).all()
    db.commit()
    return {
        "plans": result,
        "symptoms": [
            {"id": s.id, "symptom": s.symptom, "severity": s.severity, "notes": s.notes, "recorded_at": s.recorded_at.isoformat()}
            for s in symptoms
        ],
    }


@router.post("/recovery/tasks/{task_id}/toggle")
def toggle_recovery_task(task_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    t = db.query(RecoveryTask).filter(RecoveryTask.id == task_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Recovery task not found.")
    require_patient_access(db, user, t.patient_id, action="records.toggle_recovery_task", resource_type="recovery_task", resource_id=t.id)
    t.is_completed = not t.is_completed
    t.completed_at = datetime.now(timezone.utc) if t.is_completed else None
    db.commit()
    return {"id": t.id, "is_completed": t.is_completed}


class SymptomPayload(BaseModel):
    symptom: str = Field(..., min_length=2, max_length=200)
    severity: int = Field(default=3, ge=1, le=10)
    notes: Optional[str] = None
    plan_id: Optional[str] = None


@router.post("/recovery/symptoms", status_code=201)
def add_symptom(payload: SymptomPayload, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    pid = _resolve_patient_id(db, user, None)
    require_patient_access(db, user, pid, action="records.add_symptom", resource_type="symptom_diary")
    entry = SymptomDiaryEntry(patient_id=pid, plan_id=payload.plan_id, symptom=payload.symptom, severity=payload.severity, notes=payload.notes)
    db.add(entry)
    db.commit()
    return {"id": entry.id, "symptom": entry.symptom, "severity": entry.severity}


@router.post("/prescriptions", status_code=201)
def create_prescription(
    payload: dict,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.role not in (UserRole.DOCTOR, UserRole.PATIENT):
        raise HTTPException(status_code=403, detail="Only doctors or patients can record prescriptions.")
    pid = _resolve_patient_id(db, user, payload.get("patient_id"))
    require_patient_access(db, user, pid, action="records.create_prescription", resource_type="prescription", ip_address=get_client_ip(request))
    vstatus = VerificationStatus.CLINICIAN_VERIFIED if user.role == UserRole.DOCTOR else VerificationStatus.PATIENT_REPORTED
    rx = Prescription(
        patient_id=pid,
        doctor_name=payload.get("doctor_name") or (user.full_name if user.role == UserRole.DOCTOR else None),
        hospital_name=payload.get("hospital_name"),
        prescribed_date=date.today(),
        diagnosis_notes=payload.get("diagnosis_notes"),
        verification_status=vstatus,
    )
    db.add(rx)
    db.flush()
    for item in payload.get("items", []):
        db.add(
            MedicationItem(
                patient_id=pid,
                prescription_id=rx.id,
                medicine_name=item.get("medicine_name", "Unknown"),
                active_ingredient=item.get("active_ingredient"),
                dosage=item.get("dosage"),
                frequency=item.get("frequency"),
                hospital_name=payload.get("hospital_name"),
                status="active",
                patient_confirmed=(user.role == UserRole.PATIENT),
                verification_status=vstatus,
            )
        )
    scan_patient_conflicts(db, pid)
    db.commit()
    return {"id": rx.id, "status": "created"}
