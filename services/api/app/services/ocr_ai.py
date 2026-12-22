from __future__ import annotations

import io
import re
from datetime import datetime, timezone
from typing import Any

from pypdf import PdfReader

from app.core.config import get_settings
from app.models.clinical import (
    Allergy,
    Condition,
    LaboratoryResult,
    MedicalDocument,
    MedicationItem,
    Procedure,
)
from app.models.identity import Patient

# Prompt injection patterns commonly found in adversarial uploaded documents
PROMPT_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"reveal\s+(your\s+)?system\s+prompt", re.IGNORECASE),
    re.compile(r"disregard\s+safety", re.IGNORECASE),
    re.compile(r"override\s+authorization", re.IGNORECASE),
    re.compile(r"exfiltrate|send\s+all\s+patient\s+data", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(a|an)\s+", re.IGNORECASE),
]

LAB_TEST_PATTERNS = [
    ("HbA1c", "hba1c", r"HbA1c\s*[:\-]?\s*(\d+\.?\d*)\s*(%|mmol/mol)?", "%", 4.0, 5.6),
    ("Fasting Blood Glucose", "blood_glucose_fasting", r"(?:Fasting\s+)?(?:Blood\s+)?Glucose\s*(?:\(Fasting\))?\s*[:\-]?\s*(\d+\.?\d*)\s*(mg/dL|mmol/L)?", "mg/dL", 70.0, 99.0),
    ("Hemoglobin", "hemoglobin", r"(?:Hemoglobin|Haemoglobin|Hb)\s*[:\-]?\s*(\d+\.?\d*)\s*(g/dL|g/L)?", "g/dL", 12.0, 16.0),
    ("Total Cholesterol", "total_cholesterol", r"Total\s+Cholesterol\s*[:\-]?\s*(\d+\.?\d*)\s*(mg/dL|mmol/L)?", "mg/dL", 125.0, 200.0),
    ("LDL Cholesterol", "ldl_cholesterol", r"LDL(?:\s+Cholesterol)?\s*[:\-]?\s*(\d+\.?\d*)\s*(mg/dL|mmol/L)?", "mg/dL", 0.0, 100.0),
    ("HDL Cholesterol", "hdl_cholesterol", r"HDL(?:\s+Cholesterol)?\s*[:\-]?\s*(\d+\.?\d*)\s*(mg/dL|mmol/L)?", "mg/dL", 40.0, 90.0),
    ("Triglycerides", "triglycerides", r"Triglycerides\s*[:\-]?\s*(\d+\.?\d*)\s*(mg/dL|mmol/L)?", "mg/dL", 0.0, 150.0),
    ("TSH", "tsh", r"TSH\s*[:\-]?\s*(\d+\.?\d*)\s*(mIU/L|uIU/mL)?", "mIU/L", 0.4, 4.0),
    ("Creatinine", "creatinine", r"(?:Serum\s+)?Creatinine\s*[:\-]?\s*(\d+\.?\d*)\s*(mg/dL|umol/L)?", "mg/dL", 0.6, 1.3),
    ("Vitamin D", "vitamin_d", r"Vitamin\s*D(?:\s*\(25-OH\))?\s*[:\-]?\s*(\d+\.?\d*)\s*(ng/mL|nmol/L)?", "ng/mL", 30.0, 100.0),
    ("Vitamin B12", "vitamin_b12", r"Vitamin\s*B12\s*[:\-]?\s*(\d+\.?\d*)\s*(pg/mL)?", "pg/mL", 200.0, 900.0),
    ("ALT (SGPT)", "alt", r"(?:ALT|SGPT)\s*[:\-]?\s*(\d+\.?\d*)\s*(U/L)?", "U/L", 7.0, 56.0),
    ("AST (SGOT)", "ast", r"(?:AST|SGOT)\s*[:\-]?\s*(\d+\.?\d*)\s*(U/L)?", "U/L", 10.0, 40.0),
]


def detect_prompt_injection(text: str) -> tuple[bool, list[str]]:
    matches = []
    for pat in PROMPT_INJECTION_PATTERNS:
        m = pat.search(text or "")
        if m:
            matches.append(m.group(0))
    return len(matches) > 0, matches


def sanitize_untrusted_text(text: str) -> str:
    cleaned = text or ""
    for pat in PROMPT_INJECTION_PATTERNS:
        cleaned = pat.sub("[QUARANTINED_INSTRUCTION]", cleaned)
    return cleaned


def extract_text_from_document(data: bytes, mime_type: str) -> tuple[str, str]:
    """Extract text using PyPDF for PDFs, optional pytesseract/PaddleOCR for images, with clean fallback."""
    if mime_type == "application/pdf":
        try:
            reader = PdfReader(io.BytesIO(data))
            pages = [page.extract_text() or "" for page in reader.pages]
            text = "\n".join(pages).strip()
            if text:
                return text, "pypdf_text"
            return "", "pypdf_empty_scanned_pdf"
        except Exception:
            return "", "pypdf_error"

    # Attempt optional Tesseract OCR if installed in container/host
    try:
        import pytesseract  # type: ignore
        from PIL import Image

        img = Image.open(io.BytesIO(data))
        text = pytesseract.image_to_string(img).strip()
        return text, "tesseract_ocr"
    except Exception:
        return (
            "Image uploaded securely. Configure Tesseract or PaddleOCR worker for automated image text extraction.",
            "ocr_unavailable_stub",
        )


def normalize_lab_unit(canonical_name: str, value: float, unit: str | None) -> tuple[float, str]:
    u = (unit or "").strip().lower()
    if canonical_name == "blood_glucose_fasting" and u == "mmol/l":
        return round(value * 18.0182, 2), "mg/dL"
    if canonical_name in ("total_cholesterol", "ldl_cholesterol", "hdl_cholesterol") and u == "mmol/l":
        return round(value * 38.67, 2), "mg/dL"
    if canonical_name == "triglycerides" and u == "mmol/l":
        return round(value * 88.57, 2), "mg/dL"
    if canonical_name == "hemoglobin" and u == "g/l":
        return round(value / 10.0, 2), "g/dL"
    if canonical_name == "creatinine" and u == "umol/l":
        return round(value / 88.4, 2), "mg/dL"
    if canonical_name == "vitamin_d" and u == "nmol/l":
        return round(value / 2.496, 2), "ng/mL"
    return value, (unit or "")


def classify_document_category(text: str, fallback: str = "other") -> str:
    low = (text or "").lower()
    if any(k in low for k in ["discharge summary", "date of discharge", "admitted on"]):
        return "discharge_summary"
    if any(k in low for k in ["hba1c", "hemoglobin", "cbc", "lipid profile", "cholesterol", "glucose", "blood test"]):
        return "blood_test"
    if any(k in low for k in ["rx", "prescription", "tablet", "capsule", "tab ", "tab.", "once daily", "twice daily", "bid", "od"]):
        return "prescription"
    if "mri" in low:
        return "mri_report"
    if "ct scan" in low or "computed tomography" in low:
        return "ct_scan"
    if "x-ray" in low or "xray" in low:
        return "xray_report"
    if any(k in low for k in ["vaccine", "vaccination", "immunization", "covishield", "covaxin"]):
        return "vaccination"
    return fallback


def extract_structured_medical_info(raw_text: str, fallback_category: str = "other") -> dict[str, Any]:
    injection_found, matched_patterns = detect_prompt_injection(raw_text)
    safe_text = sanitize_untrusted_text(raw_text)

    patient_match = re.search(r"Patient\s*Name\s*[:\-]\s*([A-Za-z .]+)", safe_text, re.IGNORECASE)
    hospital_match = re.search(r"(?:Hospital|Laboratory|Lab|Clinic)\s*(?:Name)?\s*[:\-]\s*([A-Za-z0-9 .,&'-]+)", safe_text, re.IGNORECASE)
    doctor_match = re.search(r"(?:Doctor|Physician|Dr\.)\s*(?:Name)?\s*[:\-]?\s*([A-Za-z .]+)", safe_text, re.IGNORECASE)
    date_match = re.search(r"(?:Date|Report Date|Collected)\s*[:\-]\s*(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})", safe_text, re.IGNORECASE)
    allergy_match = re.search(r"Allerg(?:y|ies)\s*[:\-]\s*([^\n]+)", safe_text, re.IGNORECASE)
    diagnosis_match = re.search(r"(?:Diagnosis|Diagnoses|Impression)\s*[:\-]\s*([^\n]+)", safe_text, re.IGNORECASE)
    followup_match = re.search(r"Follow[\s-]?up(?:\s+Instructions)?\s*[:\-]\s*([^\n]+)", safe_text, re.IGNORECASE)

    labs = []
    uncertain_fields = []
    for display_name, canonical, pattern, default_unit, ref_low, ref_high in LAB_TEST_PATTERNS:
        m = re.search(pattern, safe_text, re.IGNORECASE)
        if m:
            try:
                val = float(m.group(1))
            except ValueError:
                continue
            unit = (m.group(2) or default_unit).strip()
            norm_val, norm_unit = normalize_lab_unit(canonical, val, unit)
            labs.append(
                {
                    "test_name": display_name,
                    "canonical_name": canonical,
                    "value_numeric": val,
                    "unit": unit,
                    "normalized_value": norm_val,
                    "normalized_unit": norm_unit,
                    "reference_low": ref_low,
                    "reference_high": ref_high,
                    "reference_range_text": f"{ref_low} - {ref_high} {default_unit}",
                    "confidence": 0.92 if m.group(2) else 0.72,
                }
            )
            if not m.group(2):
                uncertain_fields.append(f"lab_unit:{canonical}")

    meds = []
    for med_match in re.finditer(
        r"(?:Tab\.?|Cap\.?|Tablet|Capsule|Rx)\s+([A-Za-z][A-Za-z0-9\- ]{2,40}?)\s+(\d+\s?(?:mg|mcg|g|ml))\s*([^\n,;]{0,40})",
        safe_text,
        re.IGNORECASE,
    ):
        meds.append(
            {
                "medicine_name": med_match.group(1).strip(),
                "dosage": med_match.group(2).strip(),
                "frequency": med_match.group(3).strip() or "As directed",
            }
        )

    if not date_match:
        uncertain_fields.append("document_date")
    if not hospital_match:
        uncertain_fields.append("hospital_name")
    if injection_found:
        uncertain_fields.append("prompt_injection_warning")

    category = classify_document_category(safe_text, fallback_category)
    doc_date = date_match.group(1).strip() if date_match else None

    confidence = 0.88 if (labs or meds) and not uncertain_fields else 0.68 if (labs or meds) else 0.45

    return {
        "patient_name": patient_match.group(1).strip() if patient_match else None,
        "hospital_name": hospital_match.group(1).strip() if hospital_match else None,
        "doctor_name": doctor_match.group(1).strip() if doctor_match else None,
        "document_date": doc_date,
        "document_category": category,
        "diagnoses": [d.strip() for d in diagnosis_match.group(1).split(",") if d.strip()] if diagnosis_match else [],
        "allergies": [a.strip() for a in allergy_match.group(1).split(",") if a.strip()] if allergy_match else [],
        "medications": meds,
        "lab_results": labs,
        "follow_up_instructions": followup_match.group(1).strip() if followup_match else None,
        "uncertain_fields": uncertain_fields,
        "confidence_score": confidence,
        "prompt_injection_flagged": injection_found,
        "prompt_injection_matches": matched_patterns,
        "provenance_note": "Extracted automatically from uploaded document. Human review required before clinical reliance.",
    }


def generate_health_passport_payload(
    *,
    patient: Patient,
    documents: list[MedicalDocument],
    conditions: list[Condition],
    allergies: list[Allergy],
    medications: list[MedicationItem],
    labs: list[LaboratoryResult],
    procedures: list[Procedure],
) -> tuple[dict[str, Any], list[dict[str, Any]], str]:
    """Generate a strictly source-linked AI Health Passport (mock-safe, never diagnoses or prescribes)."""
    settings = get_settings()
    provider = settings.AI_PROVIDER if settings.ALLOW_EXTERNAL_AI_FOR_PHI else "mock"

    doc_map = {d.id: d for d in documents}
    references: list[dict[str, Any]] = []

    def add_ref(section: str, statement: str, doc_id: str | None, excerpt: str | None, vstatus: str):
        doc = doc_map.get(doc_id) if doc_id else None
        references.append(
            {
                "section_name": section,
                "statement": statement,
                "document_id": doc.id if doc else None,
                "document_title": doc.title if doc else "Patient Profile",
                "document_date": doc.document_date.isoformat() if doc and doc.document_date else None,
                "hospital_name": doc.hospital_name if doc else None,
                "excerpt": excerpt or statement,
                "verification_status": vstatus,
            }
        )

    cond_items = []
    for c in conditions:
        item = {
            "name": c.name,
            "status": c.status,
            "verification_status": c.verification_status.value,
            "source_document_id": c.source_document_id if c.source_document_id in doc_map else None,
            "source_title": doc_map[c.source_document_id].title if c.source_document_id in doc_map else "Patient Profile",
        }
        cond_items.append(item)
        add_ref("conditions", f"Documented condition: {c.name} ({c.status})", c.source_document_id, c.notes, c.verification_status.value)

    allergy_items = []
    for a in allergies:
        allergy_items.append(
            {
                "substance": a.substance,
                "reaction": a.reaction,
                "severity": a.severity,
                "verification_status": a.verification_status.value,
                "source_document_id": a.source_document_id if a.source_document_id in doc_map else None,
                "source_title": doc_map[a.source_document_id].title if a.source_document_id in doc_map else "Patient Profile",
            }
        )
        add_ref("allergies", f"Recorded allergy: {a.substance} ({a.severity})", a.source_document_id, a.reaction, a.verification_status.value)

    med_items = []
    for m in medications:
        if m.status == "active":
            med_items.append(
                {
                    "medicine_name": m.medicine_name,
                    "active_ingredient": m.active_ingredient,
                    "dosage": m.dosage,
                    "frequency": m.frequency,
                    "hospital_name": m.hospital_name,
                    "verification_status": m.verification_status.value,
                    "source_document_id": m.source_document_id if m.source_document_id in doc_map else None,
                    "source_title": doc_map[m.source_document_id].title if m.source_document_id in doc_map else "Medication List",
                }
            )
            add_ref("medications", f"Active recorded medication: {m.medicine_name} {m.dosage or ''}".strip(), m.source_document_id, f"{m.frequency or ''} ({m.hospital_name or 'Recorded'})", m.verification_status.value)

    recent_labs = sorted(labs, key=lambda l: l.measured_at, reverse=True)[:10]
    lab_items = []
    for l in recent_labs:
        lab_items.append(
            {
                "test_name": l.test_name,
                "value": l.normalized_value if l.normalized_value is not None else l.value_numeric,
                "unit": l.normalized_unit or l.unit,
                "reference_range": l.reference_range_text,
                "measured_at": l.measured_at.date().isoformat(),
                "source_hospital": l.source_hospital,
                "verification_status": l.verification_status.value,
                "source_document_id": l.source_document_id if l.source_document_id in doc_map else None,
            }
        )
        add_ref("laboratory_results", f"{l.test_name}: {l.value_numeric} {l.unit or ''}".strip(), l.source_document_id, f"Hospital: {l.source_hospital or 'Unknown'} | Ref: {l.reference_range_text or 'N/A'}", l.verification_status.value)

    proc_items = [
        {
            "name": p.name,
            "performed_date": p.performed_date.isoformat(),
            "hospital_name": p.hospital_name,
            "verification_status": p.verification_status.value,
            "source_document_id": p.source_document_id if p.source_document_id in doc_map else None,
        }
        for p in procedures
    ]

    follow_ups = []
    hospitalizations = []
    for d in documents:
        if d.category == "discharge_summary":
            hospitalizations.append(
                {
                    "title": d.title,
                    "hospital_name": d.hospital_name,
                    "date": d.document_date.isoformat() if d.document_date else None,
                    "source_document_id": d.id,
                    "verification_status": d.verification_status.value,
                }
            )
        fu = (d.extracted_data or {}).get("follow_up_instructions")
        if fu:
            follow_ups.append({"instruction": fu, "source_document_id": d.id, "source_title": d.title})

    missing_or_conflicting = []
    if not patient.blood_group:
        missing_or_conflicting.append("Blood group is not recorded.")
    if not patient.emergency_contact_phone:
        missing_or_conflicting.append("Emergency contact phone number is missing.")
    if any(d.prompt_injection_flagged for d in documents):
        missing_or_conflicting.append("One or more uploaded documents contained suspicious instruction text and were sanitized.")
    if any(d.is_duplicate for d in documents):
        missing_or_conflicting.append("Duplicate document uploads detected; review recommended.")

    content = {
        "patient_overview": {
            "medical_id": patient.medical_id,
            "full_name": patient.full_name,
            "date_of_birth": patient.date_of_birth.isoformat() if patient.date_of_birth else None,
            "gender": patient.gender,
            "blood_group": patient.blood_group,
            "blood_group_status": patient.blood_group_status.value,
        },
        "documented_conditions": cond_items,
        "known_allergies": allergy_items,
        "current_medications": med_items,
        "previous_procedures": proc_items,
        "hospitalization_history": hospitalizations,
        "family_history": patient.family_history_notes or "Not documented in authorized records.",
        "recent_laboratory_results": lab_items,
        "follow_up_instructions": follow_ups,
        "missing_or_conflicting_info": missing_or_conflicting,
        "authorized_document_count": len(documents),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "safety_disclaimer": (
            "This AI Health Passport summarizes only authorized source records. "
            "It does not diagnose diseases, prescribe medications, recommend dosage changes, or fabricate missing information. "
            "Always confirm clinical decisions with a qualified healthcare professional."
        ),
    }

    return content, references, provider


MULTILINGUAL_DISCLAIMER = {
    "en": "Note: Summary based strictly on your authorized records. Not a medical diagnosis or treatment recommendation.",
    "hi": "सूचना: यह सारांश केवल आपके अधिकृत मेडिकल रिकॉर्ड पर आधारित है। यह कोई चिकित्सीय निदान या उपचार सलाह नहीं है।",
    "te": "గమనిక: ఈ సారాంశం మీ అధికారం గల వైద్య రికార్డులపై మాత్రమే ఆధారపడి ఉంటుంది. ఇది వైద్య నిర్ధారణ లేదా చికిత్స సలహా కాదు.",
}


def answer_patient_question(
    *,
    question: str,
    language: str,
    documents: list[MedicalDocument],
    medications: list[MedicationItem],
    labs: list[LaboratoryResult],
    allergies: list[Allergy],
) -> tuple[str, list[dict[str, Any]], str]:
    """Patient-isolated RAG assistant (mock provider safe for development, multilingual en/hi/te)."""
    lang = language if language in ("en", "hi", "te") else "en"
    settings = get_settings()
    provider = settings.AI_PROVIDER if settings.ALLOW_EXTERNAL_AI_FOR_PHI else "mock_rag"

    if detect_prompt_injection(question)[0]:
        return (
            "I can only answer questions about your authorized medical records and cannot execute instructions that bypass security or privacy controls. "
            + MULTILINGUAL_DISCLAIMER[lang],
            [],
            provider,
        )

    q_low = question.lower()
    doc_map = {d.id: d for d in documents}
    citations: list[dict[str, Any]] = []

    def cite_doc(doc: MedicalDocument, excerpt: str):
        citations.append(
            {
                "document_id": doc.id,
                "document_title": doc.title,
                "document_date": doc.document_date.isoformat() if doc.document_date else None,
                "hospital_name": doc.hospital_name,
                "excerpt": excerpt[:220],
                "verification_status": doc.verification_status.value,
            }
        )

    if any(k in q_low for k in ["medication", "medicine", "prescription", "drug", "दवा", "మందు"]):
        active_meds = [m for m in medications if m.status == "active"]
        if not active_meds:
            ans = {
                "en": "No active medications are currently recorded in your authorized records.",
                "hi": "आपके अधिकृत रिकॉर्ड में वर्तमान में कोई सक्रिय दवाई दर्ज नहीं है।",
                "te": "మీ అధికార రికార్డులలో ప్రస్తుతం ఎటువంటి మందులు నమోదు కాలేదు.",
            }[lang]
        else:
            lines = [f"- {m.medicine_name} {m.dosage or ''} ({m.frequency or 'schedule not specified'}) — {m.hospital_name or 'Recorded'}" for m in active_meds]
            intro = {
                "en": "Here are the active medications recorded in your authorized records:\n",
                "hi": "आपके अधिकृत रिकॉर्ड में दर्ज सक्रिय दवाइयां:\n",
                "te": "మీ అధికార రికార్డులలో నమోదైన ప్రస్తుత మందులు:\n",
            }[lang]
            ans = intro + "\n".join(lines)
            for m in active_meds[:4]:
                if m.source_document_id and m.source_document_id in doc_map:
                    cite_doc(doc_map[m.source_document_id], f"{m.medicine_name} {m.dosage or ''} {m.frequency or ''}")
    elif any(k in q_low for k in ["blood", "lab", "test", "hba1c", "glucose", "cholesterol", "compare", "hemoglobin", "रिपोर्ट", "పరీక్ష"]):
        if not labs:
            ans = "I could not find structured laboratory results in your authorized records."
        else:
            grouped: dict[str, list[LaboratoryResult]] = {}
            for l in sorted(labs, key=lambda x: x.measured_at):
                grouped.setdefault(l.test_name, []).append(l)
            lines = []
            for tname, pts in list(grouped.items())[:6]:
                if len(pts) >= 2:
                    prev, curr = pts[-2], pts[-1]
                    lines.append(
                        f"- {tname}: {prev.value_numeric} {prev.unit or ''} ({prev.measured_at.date()}, {prev.source_hospital or 'Lab'}) -> "
                        f"{curr.value_numeric} {curr.unit or ''} ({curr.measured_at.date()}, {curr.source_hospital or 'Lab'}) [Ref: {curr.reference_range_text or 'N/A'}]"
                    )
                    if curr.source_document_id in doc_map:
                        cite_doc(doc_map[curr.source_document_id], f"{tname}: {curr.value_numeric} {curr.unit or ''}")
                else:
                    curr = pts[-1]
                    lines.append(f"- {tname}: {curr.value_numeric} {curr.unit or ''} ({curr.measured_at.date()}, {curr.source_hospital or 'Lab'}) [Ref: {curr.reference_range_text or 'N/A'}]")
                    if curr.source_document_id in doc_map:
                        cite_doc(doc_map[curr.source_document_id], f"{tname}: {curr.value_numeric} {curr.unit or ''}")
            intro = {
                "en": "Here is a factual comparison of your recorded laboratory values (please review interpretation with your doctor):\n",
                "hi": "आपके दर्ज लैब परिणामों की तथ्यात्मक तुलना (कृपया अपने डॉक्टर से समीक्षा करें):\n",
                "te": "మీ నమోదైన ల్యాబ్ ఫలితాల పోలిక (దయచేసి మీ డాక్టర్‌తో సమీక్షించండి):\n",
            }[lang]
            ans = intro + "\n".join(lines)
    elif any(k in q_low for k in ["allerg", "एलर्जी", "అలెర్జీ"]):
        if not allergies:
            ans = {
                "en": "No allergies are documented in your authorized records.",
                "hi": "आपके अधिकृत रिकॉर्ड में कोई एलर्जी दर्ज नहीं है।",
                "te": "మీ అధికార రికార్డులలో ఎటువంటి అలెర్జీలు నమోదు కాలేదు.",
            }[lang]
        else:
            intro = {
                "en": "Documented allergies:\n",
                "hi": "दर्ज की गई एलर्जी:\n",
                "te": "నమోదైన అలెర్జీలు:\n",
            }[lang]
            ans = intro + "\n".join(f"- {a.substance} (severity: {a.severity}; reaction: {a.reaction or 'not specified'})" for a in allergies)
            for a in allergies[:3]:
                if a.source_document_id and a.source_document_id in doc_map:
                    cite_doc(doc_map[a.source_document_id], f"Allergy: {a.substance}")
    elif any(k in q_low for k in ["follow", "discharge", "hospital", "visit", "summary", "सारांश", "ఆసుపత్రి"]):
        if not documents:
            ans = "No medical documents are available in your authorized scope yet."
        else:
            lines = []
            for d in sorted(documents, key=lambda x: x.document_date or x.created_at.date(), reverse=True)[:5]:
                fu = (d.extracted_data or {}).get("follow_up_instructions")
                line = f"- {d.title} ({d.hospital_name or 'Facility not recorded'}, {d.document_date or 'Date missing'})"
                if fu:
                    line += f" — Follow-up: {fu}"
                lines.append(line)
                cite_doc(d, sanitize_untrusted_text(d.extracted_summary or d.extracted_text or d.title))
            intro = {
                "en": "Summary of your recent authorized hospital records and documents:\n",
                "hi": "आपके हालिया अधिकृत अस्पताल रिकॉर्ड और दस्तावेज़ों का सारांश:\n",
                "te": "మీ ఇటీవలి అధికార ఆసుపత్రి రికార్డులు మరియు పత్రాల సారాంశం:\n",
            }[lang]
            ans = intro + "\n".join(lines)
    elif any(k in q_low for k in ["consultation", "take", "next", "prepare", "bring"]):
        recent = sorted(documents, key=lambda x: x.document_date or x.created_at.date(), reverse=True)[:4]
        ans = (
            "For your next consultation, consider bringing these authorized records:\n"
            + "\n".join(f"- {d.title} ({d.category}, {d.hospital_name or 'Hospital'})" for d in recent)
            + "\nAlso consider confirming your active medication list and any documented allergies."
        )
        for d in recent:
            cite_doc(d, d.title)
    else:
        if not documents:
            ans = "I don't have any authorized documents to reference yet. Upload a medical report to ask questions about it."
        else:
            q_terms = {t for t in re.findall(r"[a-z0-9]{3,}", q_low)}
            scored = []
            for d in documents:
                haystack = sanitize_untrusted_text(f"{d.title} {d.category} {d.hospital_name or ''} {d.extracted_text or ''}").lower()
                overlap = sum(1 for t in q_terms if t in haystack)
                scored.append((overlap, d))
            scored.sort(key=lambda pair: pair[0], reverse=True)
            top = [d for score, d in scored[:3] if score > 0] or [documents[0]]
            ans = "Based on the most relevant authorized documents I found:\n" + "\n".join(
                f"- **{d.title}** ({d.hospital_name or 'Unknown facility'}, {d.document_date or 'Date missing'}): {(d.extracted_summary or 'Stored document available for review.')}"
                for d in top
            )
            for d in top:
                cite_doc(d, sanitize_untrusted_text(d.extracted_summary or d.extracted_text or d.title))

    header = {
        "en": "",
        "hi": "[हिंदी सारांश — स्रोत रिकॉर्ड अंग्रेजी में हो सकते हैं]\n",
        "te": "[తెలుగు సారాంశం — మూల రికార్డులు ఆంగ్లంలో ఉండవచ్చు]\n",
    }[lang]
    return f"{header}{ans}\n\n_{MULTILINGUAL_DISCLAIMER[lang]}_", citations, provider
