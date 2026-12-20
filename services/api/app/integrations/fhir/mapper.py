from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.models.clinical import (
    Allergy,
    Condition,
    Encounter,
    Immunization,
    LaboratoryResult,
    MedicalDocument,
    MedicationItem,
)
from app.models.governance import AuditLog, ConsentGrant
from app.models.identity import Doctor, Hospital, Patient

SUPPORTED_FHIR_RESOURCES = [
    "Patient",
    "Practitioner",
    "Organization",
    "Encounter",
    "Observation",
    "DiagnosticReport",
    "Condition",
    "MedicationRequest",
    "AllergyIntolerance",
    "Immunization",
    "DocumentReference",
    "Consent",
    "Provenance",
    "AuditEvent",
    "Bundle",
]


def export_patient_fhir_bundle(
    *,
    patient: Patient,
    documents: list[MedicalDocument],
    conditions: list[Condition],
    allergies: list[Allergy],
    medications: list[MedicationItem],
    labs: list[LaboratoryResult],
    immunizations: list[Immunization],
    encounters: list[Encounter],
    consents: list[ConsentGrant],
    audits: list[AuditLog],
    hospitals: list[Hospital],
    doctors: list[Doctor],
) -> dict[str, Any]:
    """Export authorized patient records as an HL7 FHIR R4 Bundle (ABDM-aligned structure)."""
    entries: list[dict[str, Any]] = []

    def add(resource: dict[str, Any]):
        entries.append(
            {
                "fullUrl": f"urn:uuid:{resource['id']}",
                "resource": resource,
            }
        )

    add(
        {
            "resourceType": "Patient",
            "id": patient.id,
            "meta": {"profile": ["https://nrces.in/ndhm/fhir/r4/StructureDefinition/Patient"]},
            "identifier": [
                {"system": "https://medibridge.local/medical-id", "value": patient.medical_id}
            ],
            "name": [{"text": patient.full_name}],
            "gender": (patient.gender or "unknown").lower(),
            "birthDate": patient.date_of_birth.isoformat() if patient.date_of_birth else None,
        }
    )

    for h in hospitals:
        add(
            {
                "resourceType": "Organization",
                "id": h.id,
                "name": h.name,
                "identifier": [{"system": "https://medibridge.local/hospital-reg", "value": h.registration_number}],
            }
        )

    for dr in doctors:
        add(
            {
                "resourceType": "Practitioner",
                "id": dr.id,
                "identifier": [{"system": "https://medibridge.local/nmc-reg", "value": dr.registration_number}],
                "name": [{"text": dr.user.full_name if dr.user else "Practitioner"}],
            }
        )

    for enc in encounters:
        add(
            {
                "resourceType": "Encounter",
                "id": enc.id,
                "status": "finished" if enc.ended_at else "in-progress",
                "class": {"code": enc.encounter_type},
                "subject": {"reference": f"Patient/{patient.id}"},
                "period": {"start": enc.started_at.isoformat()},
            }
        )

    for c in conditions:
        add(
            {
                "resourceType": "Condition",
                "id": c.id,
                "clinicalStatus": {"coding": [{"code": c.status}]},
                "code": {"text": c.name},
                "subject": {"reference": f"Patient/{patient.id}"},
            }
        )

    for a in allergies:
        add(
            {
                "resourceType": "AllergyIntolerance",
                "id": a.id,
                "criticality": "high" if a.severity == "severe" else "low",
                "code": {"text": a.substance},
                "patient": {"reference": f"Patient/{patient.id}"},
            }
        )

    for m in medications:
        add(
            {
                "resourceType": "MedicationRequest",
                "id": m.id,
                "status": "active" if m.status == "active" else "completed",
                "intent": "order",
                "medicationCodeableConcept": {"text": f"{m.medicine_name} {m.dosage or ''}".strip()},
                "subject": {"reference": f"Patient/{patient.id}"},
                "dosageInstruction": [{"text": m.frequency or "As directed"}],
            }
        )

    for l in labs:
        add(
            {
                "resourceType": "Observation",
                "id": l.id,
                "status": "final" if l.verification_status.value in ("lab_verified", "clinician_verified") else "preliminary",
                "code": {"text": l.test_name},
                "subject": {"reference": f"Patient/{patient.id}"},
                "effectiveDateTime": l.measured_at.isoformat(),
                "valueQuantity": {"value": l.value_numeric, "unit": l.unit or ""} if l.value_numeric is not None else None,
            }
        )

    for d in documents:
        add(
            {
                "resourceType": "DocumentReference",
                "id": d.id,
                "status": "current",
                "type": {"text": d.category},
                "description": d.title,
                "subject": {"reference": f"Patient/{patient.id}"},
                "date": d.created_at.isoformat(),
            }
        )
        if d.category in ("blood_test", "lab_report", "diagnostic_report"):
            add(
                {
                    "resourceType": "DiagnosticReport",
                    "id": f"dr-{d.id}",
                    "status": "final",
                    "code": {"text": d.title},
                    "subject": {"reference": f"Patient/{patient.id}"},
                    "effectiveDateTime": d.document_date.isoformat() if d.document_date else d.created_at.isoformat(),
                }
            )
        add(
            {
                "resourceType": "Provenance",
                "id": f"prov-{d.id}",
                "target": [{"reference": f"DocumentReference/{d.id}"}],
                "recorded": d.created_at.isoformat(),
                "agent": [{"who": {"display": d.hospital_name or "Patient Upload"}}],
            }
        )

    for imm in immunizations:
        add(
            {
                "resourceType": "Immunization",
                "id": imm.id,
                "status": "completed",
                "vaccineCode": {"text": imm.vaccine_name},
                "patient": {"reference": f"Patient/{patient.id}"},
                "occurrenceDateTime": imm.administered_date.isoformat(),
            }
        )

    for cs in consents:
        add(
            {
                "resourceType": "Consent",
                "id": cs.id,
                "status": "active" if cs.status == "active" else "inactive",
                "patient": {"reference": f"Patient/{patient.id}"},
                "provision": {"period": {"start": cs.starts_at.isoformat(), "end": cs.expires_at.isoformat()}},
            }
        )

    for al in audits[:20]:
        add(
            {
                "resourceType": "AuditEvent",
                "id": al.id,
                "type": {"code": al.action},
                "recorded": al.created_at.isoformat(),
                "outcome": "0" if al.outcome == "allowed" else "8",
                "agent": [{"name": al.actor_name or "Unknown", "requestor": True}],
            }
        )

    return {
        "resourceType": "Bundle",
        "id": f"bundle-{patient.id}",
        "type": "collection",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "meta": {
            "source": "MediBridge FHIR R4 Exporter (Development Sandbox Structure — Not Government Certified)"
        },
        "total": len(entries),
        "entry": entries,
    }


def validate_fhir_bundle(bundle: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(bundle, dict):
        return {"valid": False, "errors": ["Payload must be a JSON object."], "counts": {}}
    if bundle.get("resourceType") != "Bundle":
        errors.append("resourceType must be 'Bundle'.")
    entries = bundle.get("entry")
    if not isinstance(entries, list):
        errors.append("'entry' must be a list.")
        entries = []

    counts: dict[str, int] = {}
    for idx, item in enumerate(entries):
        res = item.get("resource") if isinstance(item, dict) else None
        if not isinstance(res, dict) or "resourceType" not in res:
            errors.append(f"Entry {idx} missing valid 'resource.resourceType'.")
            continue
        rt = res["resourceType"]
        counts[rt] = counts.get(rt, 0) + 1
        if rt not in SUPPORTED_FHIR_RESOURCES:
            errors.append(f"Entry {idx} uses unsupported resourceType '{rt}'.")

    return {"valid": len(errors) == 0, "errors": errors, "counts": counts}
