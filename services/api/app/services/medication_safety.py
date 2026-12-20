from __future__ import annotations

from collections import defaultdict
from typing import Any

from app.models.clinical import Allergy, MedicationItem

# CLEARLY LABELED SYNTHETIC DEVELOPMENT DATASET — NOT FOR CLINICAL DECISION MAKING.
# Production deployments must integrate a licensed, clinically maintained drug knowledge base.
SYNTHETIC_INTERACTION_RULES = [
    {
        "pair": ("aspirin", "ibuprofen"),
        "severity": "moderate",
        "description": "Synthetic dev rule: concurrent NSAIDs may increase GI irritation risk and affect antiplatelet activity. Review with clinician/pharmacist.",
    },
    {
        "pair": ("metformin", "contrast dye"),
        "severity": "moderate",
        "description": "Synthetic dev rule: contrast imaging procedures often require medication review regarding renal function.",
    },
    {
        "pair": ("warfarin", "aspirin"),
        "severity": "high",
        "description": "Synthetic dev rule: potential additive bleeding risk flagged for clinician review.",
    },
    {
        "pair": ("amlodipine", "simvastatin"),
        "severity": "moderate",
        "description": "Synthetic dev rule: potential statin exposure interaction flagged for pharmacist review.",
    },
]

SYNTHETIC_ALLERGY_CLASS_MAP = {
    "penicillin": ["amoxicillin", "ampicillin", "piperacillin"],
    "sulfa": ["sulfamethoxazole", "trimethoprim-sulfamethoxazole"],
    "nsaid": ["ibuprofen", "aspirin", "diclofenac", "naproxen"],
    "aspirin": ["aspirin"],
}


def run_medication_reconciliation(
    medications: list[MedicationItem],
    allergies: list[Allergy],
) -> dict[str, Any]:
    active_meds = [m for m in medications if m.status == "active"]
    alerts: list[dict[str, Any]] = []

    # 1. Duplicate active ingredients / cross-hospital duplicate prescriptions
    by_ingredient: dict[str, list[MedicationItem]] = defaultdict(list)
    for m in active_meds:
        key = (m.active_ingredient or m.medicine_name).strip().lower()
        by_ingredient[key].append(m)

    for ingredient, items in by_ingredient.items():
        if len(items) > 1:
            hospitals = sorted({i.hospital_name or "Unspecified" for i in items})
            alerts.append(
                {
                    "alert_type": "duplicate_active_ingredient",
                    "severity": "warning",
                    "title": f"Duplicate active ingredient detected: {ingredient.title()}",
                    "description": (
                        f"Found {len(items)} active entries containing '{ingredient}' across: {', '.join(hospitals)}. "
                        "Present for healthcare professional reconciliation."
                    ),
                    "medication_ids": [i.id for i in items],
                    "requires_clinician_review": True,
                }
            )

    # 2. Allergy conflicts
    for allergy in allergies:
        alg_low = allergy.substance.strip().lower()
        related = SYNTHETIC_ALLERGY_CLASS_MAP.get(alg_low, [alg_low])
        for m in active_meds:
            med_text = f"{m.medicine_name} {m.active_ingredient or ''}".lower()
            if any(token in med_text for token in related):
                alerts.append(
                    {
                        "alert_type": "allergy_conflict",
                        "severity": "high",
                        "title": f"Potential allergy conflict: {m.medicine_name} vs {allergy.substance}",
                        "description": (
                            f"Patient has a documented allergy to '{allergy.substance}' ({allergy.severity}). "
                            "Flagged strictly for qualified clinician review — do not alter therapy without medical advice."
                        ),
                        "medication_ids": [m.id],
                        "requires_clinician_review": True,
                    }
                )

    # 3. Synthetic drug-drug interactions
    ingredient_keys = {
        (m.active_ingredient or m.medicine_name).strip().lower(): m
        for m in active_meds
    }
    for rule in SYNTHETIC_INTERACTION_RULES:
        a, b = rule["pair"]
        ma = next((m for k, m in ingredient_keys.items() if a in k), None)
        mb = next((m for k, m in ingredient_keys.items() if b in k), None)
        if ma and mb and ma.id != mb.id:
            alerts.append(
                {
                    "alert_type": "drug_interaction",
                    "severity": rule["severity"],
                    "title": f"Potential interaction: {ma.medicine_name} + {mb.medicine_name}",
                    "description": rule["description"],
                    "medication_ids": [ma.id, mb.id],
                    "requires_clinician_review": True,
                }
            )

    # 4. Unconfirmed medications needing reconciliation
    unconfirmed = [m for m in active_meds if not m.patient_confirmed]
    if unconfirmed:
        alerts.append(
            {
                "alert_type": "reconciliation_needed",
                "severity": "info",
                "title": f"{len(unconfirmed)} active medication(s) awaiting patient confirmation",
                "description": "Please confirm whether these recorded prescriptions are currently being used.",
                "medication_ids": [m.id for m in unconfirmed],
                "requires_clinician_review": False,
            }
        )

    return {
        "dataset_notice": "SYNTHETIC_DEV_DATASET: Not a clinically validated drug interaction engine. All alerts require review by a qualified doctor or pharmacist.",
        "active_medication_count": len(active_meds),
        "alert_count": len(alerts),
        "alerts": alerts,
    }
