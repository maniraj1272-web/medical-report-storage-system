from __future__ import annotations

from collections import defaultdict

from sqlalchemy.orm import Session

from app.models.clinical import (
    Allergy,
    ConflictRecord,
    LaboratoryResult,
    MedicalDocument,
    MedicationItem,
)


def scan_patient_conflicts(db: Session, patient_id: str) -> list[ConflictRecord]:
    """Scan patient records for potential inconsistencies without ever auto-merging or overwriting."""
    existing_keys = {
        (c.conflict_type, c.summary)
        for c in db.query(ConflictRecord).filter(ConflictRecord.patient_id == patient_id).all()
    }
    created: list[ConflictRecord] = []

    def add_conflict(ctype: str, severity: str, summary: str, details: dict, doc_ids: list[str]):
        if (ctype, summary) in existing_keys:
            return
        rec = ConflictRecord(
            patient_id=patient_id,
            conflict_type=ctype,
            severity=severity,
            summary=summary,
            details=details,
            source_document_ids=[d for d in doc_ids if d],
            status="open",
        )
        db.add(rec)
        existing_keys.add((ctype, summary))
        created.append(rec)

    docs = db.query(MedicalDocument).filter(MedicalDocument.patient_id == patient_id).all()
    by_hash: dict[str, list[MedicalDocument]] = defaultdict(list)
    for d in docs:
        by_hash[d.sha256_hash].append(d)
        if not d.document_date:
            add_conflict(
                "missing_document_date",
                "info",
                f"Missing report date on '{d.title}'",
                {"document_title": d.title},
                [d.id],
            )

    for h, items in by_hash.items():
        if len(items) > 1:
            add_conflict(
                "duplicate_document",
                "warning",
                f"Duplicate document checksum across {len(items)} uploads ({items[0].title})",
                {"sha256_prefix": h[:16], "titles": [i.title for i in items]},
                [i.id for i in items],
            )

    # Contradictory / duplicate allergies
    allergies = db.query(Allergy).filter(Allergy.patient_id == patient_id).all()
    alg_by_sub: dict[str, list[Allergy]] = defaultdict(list)
    for a in allergies:
        alg_by_sub[a.substance.strip().lower()].append(a)
    for sub, items in alg_by_sub.items():
        severities = {i.severity for i in items}
        if len(severities) > 1:
            add_conflict(
                "contradictory_allergy",
                "high",
                f"Conflicting severity recorded for allergy '{sub.title()}'",
                {"severities": list(severities)},
                [i.source_document_id for i in items if i.source_document_id],
            )

    # Conflicting / duplicate medications
    meds = db.query(MedicationItem).filter(MedicationItem.patient_id == patient_id, MedicationItem.status == "active").all()
    med_by_ing: dict[str, list[MedicationItem]] = defaultdict(list)
    for m in meds:
        med_by_ing[(m.active_ingredient or m.medicine_name).strip().lower()].append(m)
    for ing, items in med_by_ing.items():
        if len(items) > 1:
            dosages = sorted({i.dosage or "unspecified" for i in items})
            add_conflict(
                "conflicting_medication",
                "high" if len(dosages) > 1 else "warning",
                f"Multiple active entries for '{ing.title()}' ({', '.join(dosages)})",
                {"hospitals": [i.hospital_name for i in items], "dosages": dosages},
                [i.source_document_id for i in items if i.source_document_id],
            )

    # Inconsistent lab units
    labs = db.query(LaboratoryResult).filter(LaboratoryResult.patient_id == patient_id).all()
    units_by_metric: dict[str, set[str]] = defaultdict(set)
    docs_by_metric: dict[str, list[str]] = defaultdict(list)
    for l in labs:
        if l.unit:
            units_by_metric[l.canonical_name].add(l.unit)
            if l.source_document_id:
                docs_by_metric[l.canonical_name].append(l.source_document_id)
    for metric, units in units_by_metric.items():
        if len(units) > 1:
            add_conflict(
                "inconsistent_lab_unit",
                "info",
                f"Mixed measurement units detected for '{metric}': {', '.join(sorted(units))}",
                {"units": sorted(units)},
                docs_by_metric[metric][:5],
            )

    if created:
        db.flush()
    return created
