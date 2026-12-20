from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.clinical import (
    Allergy,
    Condition,
    LaboratoryResult,
    MedicalDocument,
    MedicationItem,
    Procedure,
)
from app.models.governance import AIConversation, AIMessage, AISourceReference, AISummary
from app.models.identity import Doctor, Patient, User, UserRole
from app.services.authorization import filter_documents_by_decision, require_patient_access
from app.services.dependencies import get_client_ip, get_current_user
from app.services.ocr_ai import answer_patient_question, generate_health_passport_payload
from app.services.pdf_export import generate_health_passport_pdf

router = APIRouter(prefix="/ai", tags=["AI Health Passport & Assistant"])


def _resolve_pid(db: Session, user: User, requested: Optional[str]) -> str:
    if requested:
        return requested
    p = db.query(Patient).filter(Patient.user_id == user.id).first()
    if not p:
        raise HTTPException(status_code=400, detail="patient_id required.")
    return p.id


@router.post("/health-passport/generate")
def generate_health_passport(
    request: Request,
    patient_id: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pid = _resolve_pid(db, user, patient_id)
    decision = require_patient_access(
        db,
        user,
        pid,
        action="ai.generate_health_passport",
        resource_type="ai_summary",
        ip_address=get_client_ip(request),
    )
    patient = db.query(Patient).filter(Patient.id == pid).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    docs = filter_documents_by_decision(
        db.query(MedicalDocument).filter(MedicalDocument.patient_id == pid, MedicalDocument.is_archived.is_(False)).all(),
        decision,
    )
    allowed_doc_ids = {d.id for d in docs}
    conditions = db.query(Condition).filter(Condition.patient_id == pid).all()
    allergies = db.query(Allergy).filter(Allergy.patient_id == pid).all()
    medications = db.query(MedicationItem).filter(MedicationItem.patient_id == pid).all()
    labs = [
        l for l in db.query(LaboratoryResult).filter(LaboratoryResult.patient_id == pid).all()
        if decision.allowed_categories is None or l.source_document_id in allowed_doc_ids
    ]
    procedures = db.query(Procedure).filter(Procedure.patient_id == pid).all()

    content, refs, provider = generate_health_passport_payload(
        patient=patient,
        documents=docs,
        conditions=conditions,
        allergies=allergies,
        medications=medications,
        labs=labs,
        procedures=procedures,
    )

    summary = AISummary(
        patient_id=pid,
        generated_for_user_id=user.id,
        summary_type="health_passport",
        provider_used=provider,
        content=content,
        verification_status="ai_generated_unreviewed",
    )
    db.add(summary)
    db.flush()

    for r in refs:
        db.add(
            AISourceReference(
                ai_summary_id=summary.id,
                document_id=r.get("document_id"),
                section_name=r["section_name"],
                statement=r["statement"],
                excerpt=r.get("excerpt"),
                verification_status=r.get("verification_status", "ai_extracted"),
            )
        )
    db.commit()
    return {
        "id": summary.id,
        "provider_used": provider,
        "verification_status": summary.verification_status,
        "created_at": summary.created_at.isoformat(),
        "content": content,
        "source_references": refs,
    }


@router.get("/health-passport/latest")
def get_latest_health_passport(
    request: Request,
    patient_id: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pid = _resolve_pid(db, user, patient_id)
    require_patient_access(db, user, pid, action="ai.view_health_passport", resource_type="ai_summary", ip_address=get_client_ip(request))
    summary = db.query(AISummary).filter(AISummary.patient_id == pid).order_by(AISummary.created_at.desc()).first()
    if not summary:
        return {"passport": None}
    refs = db.query(AISourceReference).filter(AISourceReference.ai_summary_id == summary.id).all()
    db.commit()
    return {
        "passport": {
            "id": summary.id,
            "provider_used": summary.provider_used,
            "verification_status": summary.verification_status,
            "reviewed_at": summary.reviewed_at.isoformat() if summary.reviewed_at else None,
            "created_at": summary.created_at.isoformat(),
            "content": summary.content,
            "source_references": [
                {
                    "id": r.id,
                    "document_id": r.document_id,
                    "section_name": r.section_name,
                    "statement": r.statement,
                    "excerpt": r.excerpt,
                    "verification_status": r.verification_status,
                }
                for r in refs
            ],
        }
    }


@router.get("/health-passport/{summary_id}/pdf")
def download_health_passport_pdf(
    summary_id: str,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    summary = db.query(AISummary).filter(AISummary.id == summary_id).first()
    if not summary:
        raise HTTPException(status_code=404, detail="Health passport not found.")
    require_patient_access(
        db,
        user,
        summary.patient_id,
        action="ai.download_health_passport_pdf",
        resource_type="ai_summary",
        resource_id=summary.id,
        ip_address=get_client_ip(request),
    )
    refs = db.query(AISourceReference).filter(AISourceReference.ai_summary_id == summary.id).all()
    pdf_bytes = generate_health_passport_pdf(
        summary.content or {},
        [{"section_name": r.section_name, "statement": r.statement, "verification_status": r.verification_status} for r in refs],
        summary.verification_status,
    )
    db.commit()
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="medibridge_health_passport_{summary.id[:8]}.pdf"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )


@router.post("/health-passport/{summary_id}/clinician-review")
def clinician_review_passport(summary_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role != UserRole.DOCTOR:
        raise HTTPException(status_code=403, detail="Only verified doctors can mark an AI Health Passport as clinician reviewed.")
    summary = db.query(AISummary).filter(AISummary.id == summary_id).first()
    if not summary:
        raise HTTPException(status_code=404, detail="Health passport not found.")
    require_patient_access(db, user, summary.patient_id, action="ai.review_health_passport", resource_type="ai_summary", resource_id=summary.id)
    doc = db.query(Doctor).filter(Doctor.user_id == user.id).first()
    summary.verification_status = "clinician_reviewed"
    summary.reviewed_by_doctor_id = doc.id if doc else None
    summary.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    return {"id": summary.id, "verification_status": summary.verification_status, "reviewed_at": summary.reviewed_at.isoformat()}


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=1200)
    language: str = "en"
    conversation_id: Optional[str] = None
    patient_id: Optional[str] = None


@router.post("/assistant/chat")
def assistant_chat(
    payload: ChatRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pid = _resolve_pid(db, user, payload.patient_id)
    decision = require_patient_access(
        db,
        user,
        pid,
        action="ai.assistant_query",
        resource_type="ai_conversation",
        ip_address=get_client_ip(request),
    )

    conv = None
    if payload.conversation_id:
        conv = (
            db.query(AIConversation)
            .filter(AIConversation.id == payload.conversation_id, AIConversation.user_id == user.id, AIConversation.patient_id == pid)
            .first()
        )
    if not conv:
        conv = AIConversation(patient_id=pid, user_id=user.id, title=payload.question[:60], language=payload.language)
        db.add(conv)
        db.flush()

    docs = filter_documents_by_decision(
        db.query(MedicalDocument).filter(MedicalDocument.patient_id == pid, MedicalDocument.is_archived.is_(False)).all(),
        decision,
    )
    allowed_doc_ids = {d.id for d in docs}
    meds = db.query(MedicationItem).filter(MedicationItem.patient_id == pid).all()
    labs = [
        l for l in db.query(LaboratoryResult).filter(LaboratoryResult.patient_id == pid).all()
        if decision.allowed_categories is None or l.source_document_id in allowed_doc_ids
    ]
    allergies = db.query(Allergy).filter(Allergy.patient_id == pid).all()

    answer, citations, provider = answer_patient_question(
        question=payload.question,
        language=payload.language,
        documents=docs,
        medications=meds,
        labs=labs,
        allergies=allergies,
    )

    db.add(AIMessage(conversation_id=conv.id, role="user", content=payload.question, provider_used=provider))
    assistant_msg = AIMessage(conversation_id=conv.id, role="assistant", content=answer, citations=citations, provider_used=provider)
    db.add(assistant_msg)
    db.commit()

    return {
        "conversation_id": conv.id,
        "message_id": assistant_msg.id,
        "answer": answer,
        "citations": citations,
        "provider_used": provider,
        "language": payload.language,
    }


@router.get("/assistant/conversations")
def list_conversations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    convs = db.query(AIConversation).filter(AIConversation.user_id == user.id).order_by(AIConversation.updated_at.desc()).limit(20).all()
    return [
        {"id": c.id, "patient_id": c.patient_id, "title": c.title, "language": c.language, "updated_at": c.updated_at.isoformat()}
        for c in convs
    ]


@router.get("/assistant/conversations/{conversation_id}")
def get_conversation_messages(conversation_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = db.query(AIConversation).filter(AIConversation.id == conversation_id, AIConversation.user_id == user.id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    msgs = db.query(AIMessage).filter(AIMessage.conversation_id == conv.id).order_by(AIMessage.created_at.asc()).all()
    return {
        "id": conv.id,
        "title": conv.title,
        "messages": [
            {"id": m.id, "role": m.role, "content": m.content, "citations": m.citations, "created_at": m.created_at.isoformat()}
            for m in msgs
        ],
    }
