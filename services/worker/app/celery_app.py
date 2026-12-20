"""MediBridge Celery Background Worker for async OCR, conflict detection, and notifications."""
from __future__ import annotations

import os

from celery import Celery

BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://redis:6379/1")
RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://redis:6379/2")

celery_app = Celery("medibridge_worker", broker=BROKER_URL, backend=RESULT_BACKEND)
celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="Asia/Kolkata",
    enable_utc=True,
    beat_schedule={
        "expire-stale-consents-hourly": {
            "task": "medibridge.expire_stale_consents",
            "schedule": 3600.0,
        },
    },
)


@celery_app.task(name="medibridge.process_document_ocr")
def process_document_ocr(document_id: str) -> dict:
    """Process an uploaded medical document asynchronously via OCR + extraction pipeline."""
    from app.core.database import SessionLocal
    from app.core.storage import get_storage
    from app.models.clinical import MedicalDocument, OcrExtractionJob
    from app.services.ocr_ai import extract_structured_medical_info, extract_text_from_document

    db = SessionLocal()
    try:
        doc = db.query(MedicalDocument).filter(MedicalDocument.id == document_id).first()
        if not doc:
            return {"status": "not_found", "document_id": document_id}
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
        return {"status": "review_required", "document_id": document_id, "job_id": job.id}
    finally:
        db.close()


@celery_app.task(name="medibridge.expire_stale_consents")
def expire_stale_consents_task() -> dict:
    from app.core.database import SessionLocal
    from app.services.authorization import expire_stale_consents

    db = SessionLocal()
    try:
        count = expire_stale_consents(db)
        db.commit()
        return {"expired_count": count}
    finally:
        db.close()
