"""
Seed MediBridge development database with 100% synthetic Indian healthcare data.
Never use real patient data here.
"""
from __future__ import annotations

import io
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

API_ROOT = Path(__file__).resolve().parents[1]
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from app.core.database import SessionLocal, init_db
from app.core.security import encrypt_field, generate_medical_id, hash_password, hash_token
from app.core.storage import build_storage_key, get_storage
from app.models.clinical import (
    Allergy,
    Appointment,
    Condition,
    DocumentVersion,
    Encounter,
    Immunization,
    LaboratoryResult,
    MedicalDocument,
    MedicationItem,
    OcrExtractionJob,
    PatientObservation,
    Prescription,
    Procedure,
)
from app.models.governance import (
    AISourceReference,
    AISummary,
    ConsentGrant,
    ConsentRequest,
    EmergencyAccessToken,
    FeatureFlag,
    InsurancePolicy,
    IntegrationConfig,
    MedicalExpense,
    Notification,
    NotificationPreference,
    RecoveryPlan,
    RecoveryTask,
    SymptomDiaryEntry,
)
from app.models.identity import (
    Caregiver,
    Doctor,
    FamilyLink,
    Hospital,
    HospitalStaff,
    Laboratory,
    Patient,
    PatientIdentifier,
    Pharmacist,
    User,
    UserRole,
    VerificationStatus,
)
from app.services.conflict_engine import scan_patient_conflicts
from app.services.ocr_ai import extract_structured_medical_info, generate_health_passport_payload


def make_pdf(lines: list[str]) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    y = 750
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, y, "SYNTHETIC DEMO MEDICAL RECORD — NOT REAL PATIENT DATA")
    y -= 28
    c.setFont("Helvetica", 11)
    for line in lines:
        c.drawString(50, y, line)
        y -= 18
    c.save()
    return buf.getvalue()


def seed() -> None:
    init_db()
    db = SessionLocal()
    try:
        if db.query(User).filter(User.email == "ananya.rao@demo.medibridge.in").first():
            print("Database already seeded. Skipping.")
            return

        demo_pw = hash_password("MediBridge@2026!")

        # Hospitals (fictional)
        h_deccan = Hospital(
            name="Deccan Care Hospital",
            registration_number="SYNTH-TS-HOSP-1001",
            hfr_id="SANDBOX-HFR-DEMO-01",
            city="Hyderabad",
            state="Telangana",
            address="Plot 12, Jubilee Hills (Synthetic Address)",
            departments=["Cardiology", "Endocrinology", "Internal Medicine", "Emergency"],
            verification_status="verified",
        )
        h_godavari = Hospital(
            name="Godavari Multi-Specialty Hospital",
            registration_number="SYNTH-AP-HOSP-2002",
            hfr_id="SANDBOX-HFR-DEMO-02",
            city="Visakhapatnam",
            state="Andhra Pradesh",
            address="Beach Road Sector 4 (Synthetic Address)",
            departments=["General Medicine", "Orthopedics", "Diagnostics"],
            verification_status="verified",
        )
        db.add_all([h_deccan, h_godavari])
        db.flush()

        # Users for all 7 roles
        u_patient = User(email="ananya.rao@demo.medibridge.in", password_hash=demo_pw, full_name="Ananya Rao", phone="+91-9000000001", role=UserRole.PATIENT, is_verified=True, email_verified=True)
        u_doctor = User(email="dr.arjun.mehta@demo.medibridge.in", password_hash=demo_pw, full_name="Dr. Arjun Mehta", phone="+91-9000000002", role=UserRole.DOCTOR, is_verified=True, email_verified=True)
        u_doctor2 = User(email="dr.kavitha.nair@demo.medibridge.in", password_hash=demo_pw, full_name="Dr. Kavitha Nair", phone="+91-9000000008", role=UserRole.DOCTOR, is_verified=True, email_verified=True)
        u_hosp_admin = User(email="admin.deccan@demo.medibridge.in", password_hash=demo_pw, full_name="Vikram Reddy", phone="+91-9000000003", role=UserRole.HOSPITAL_ADMIN, is_verified=True, email_verified=True)
        u_lab = User(email="lab.kaveri@demo.medibridge.in", password_hash=demo_pw, full_name="Priya Sharma (Kaveri Lab)", phone="+91-9000000004", role=UserRole.LAB_STAFF, is_verified=True, email_verified=True)
        u_caregiver = User(email="ravi.rao@demo.medibridge.in", password_hash=demo_pw, full_name="Ravi Rao", phone="+91-9000000005", role=UserRole.CAREGIVER, is_verified=True, email_verified=True)
        u_pharmacist = User(email="pharma.sita@demo.medibridge.in", password_hash=demo_pw, full_name="Sita Lakshmi", phone="+91-9000000006", role=UserRole.PHARMACIST, is_verified=True, email_verified=True)
        u_admin = User(email="sysadmin@demo.medibridge.in", password_hash=demo_pw, full_name="MediBridge Platform Admin", phone="+91-9000000007", role=UserRole.PLATFORM_ADMIN, is_verified=True, email_verified=True)

        db.add_all([u_patient, u_doctor, u_doctor2, u_hosp_admin, u_lab, u_caregiver, u_pharmacist, u_admin])
        db.flush()

        for u in [u_patient, u_doctor, u_doctor2, u_hosp_admin, u_lab, u_caregiver, u_pharmacist, u_admin]:
            db.add(NotificationPreference(user_id=u.id))

        dr_arjun = Doctor(user_id=u_doctor.id, hospital_id=h_deccan.id, registration_number="SYNTH-NMC-44210", specialization="Cardiology & Internal Medicine", qualifications="MBBS, MD, DM", experience_years=14, verification_status="verified")
        dr_kavitha = Doctor(user_id=u_doctor2.id, hospital_id=h_godavari.id, registration_number="SYNTH-NMC-55109", specialization="Endocrinology", qualifications="MBBS, MD", experience_years=9, verification_status="pending")
        db.add_all([dr_arjun, dr_kavitha])
        db.add(HospitalStaff(hospital_id=h_deccan.id, user_id=u_hosp_admin.id, staff_role="admin", department="Administration"))
        lab_kaveri = Laboratory(name="Kaveri Diagnostics", accreditation_number="SYNTH-NABL-7712", city="Hyderabad", state="Telangana", email="lab.kaveri@demo.medibridge.in", admin_user_id=u_lab.id, verification_status="verified")
        db.add(lab_kaveri)
        db.add(Caregiver(user_id=u_caregiver.id, relationship_notes="Spouse / Family Caregiver"))
        db.add(Pharmacist(user_id=u_pharmacist.id, license_number="SYNTH-PH-9012", pharmacy_name="Narmada Care Pharmacy (Synthetic)", verification_status="verified"))
        db.flush()

        # Primary Patient: Ananya Rao
        med_id = "MB-ANNY-2026"
        patient = Patient(
            user_id=u_patient.id,
            medical_id=med_id,
            full_name="Ananya Rao",
            date_of_birth=date(1990, 5, 14),
            gender="Female",
            blood_group="B+",
            blood_group_status=VerificationStatus.LAB_VERIFIED,
            phone="+91-9000000001",
            city="Hyderabad",
            state="Telangana",
            emergency_contact_name="Ravi Rao",
            emergency_contact_phone="+91-9000000005",
            emergency_contact_relation="Spouse",
            family_history_notes="Father: Type 2 Diabetes (synthetic demo note). Mother: Hypertension.",
        )
        db.add(patient)
        db.flush()

        db.add(
            PatientIdentifier(
                patient_id=patient.id,
                system="internal_medical_id",
                value_encrypted=encrypt_field(med_id) or med_id,
                value_masked=med_id,
                value_hash=hash_token(med_id),
                is_verified=True,
            )
        )

        # Family Vault Profiles (linked to Ananya and Caregiver Ravi)
        p_father = Patient(user_id=None, medical_id=generate_medical_id(), full_name="Venkatesh Rao (Father)", date_of_birth=date(1958, 11, 3), gender="Male", blood_group="O+", blood_group_status=VerificationStatus.PATIENT_REPORTED, city="Hyderabad", state="Telangana", emergency_contact_name="Ananya Rao", emergency_contact_phone="+91-9000000001")
        p_child = Patient(user_id=None, medical_id=generate_medical_id(), full_name="Aarav Rao (Child)", date_of_birth=date(2019, 8, 22), gender="Male", blood_group="B+", blood_group_status=VerificationStatus.PATIENT_REPORTED, is_minor=True, guardian_user_id=u_patient.id, city="Hyderabad", state="Telangana", emergency_contact_name="Ananya Rao", emergency_contact_phone="+91-9000000001")
        db.add_all([p_father, p_child])
        db.flush()
        db.add_all([
            FamilyLink(caregiver_user_id=u_patient.id, patient_id=p_father.id, relation="parent", status="active"),
            FamilyLink(caregiver_user_id=u_patient.id, patient_id=p_child.id, relation="child", is_guardian=True, status="active"),
            FamilyLink(caregiver_user_id=u_caregiver.id, patient_id=patient.id, relation="spouse", status="active"),
        ])

        # Synthetic PDF Documents stored privately
        storage = get_storage()
        doc_specs = [
            (
                "HbA1c & Lipid Profile — Deccan Care Hospital",
                "blood_test",
                "Deccan Care Hospital",
                "Dr. Arjun Mehta",
                date(2026, 6, 12),
                VerificationStatus.CLINICIAN_VERIFIED,
                [
                    "Patient Name: Ananya Rao",
                    "Hospital Name: Deccan Care Hospital",
                    "Doctor: Dr. Arjun Mehta",
                    "Report Date: 2026-06-12",
                    "HbA1c: 6.4 %",
                    "Fasting Blood Glucose: 128 mg/dL",
                    "Hemoglobin: 12.6 g/dL",
                    "Total Cholesterol: 208 mg/dL",
                    "LDL Cholesterol: 132 mg/dL",
                    "HDL Cholesterol: 48 mg/dL",
                    "Triglycerides: 162 mg/dL",
                    "TSH: 2.8 mIU/L",
                    "Creatinine: 0.85 mg/dL",
                    "Vitamin D: 24 ng/mL",
                    "Follow-up Instructions: Repeat HbA1c and Lipid Panel in 3 months.",
                ],
            ),
            (
                "Follow-up Metabolic Panel — Kaveri Diagnostics",
                "lab_report",
                "Kaveri Diagnostics",
                "Dr. Kavitha Nair",
                date(2026, 10, 18),
                VerificationStatus.LAB_VERIFIED,
                [
                    "Patient Name: Ananya Rao",
                    "Laboratory Name: Kaveri Diagnostics",
                    "Doctor: Dr. Kavitha Nair",
                    "Report Date: 2026-10-18",
                    "HbA1c: 5.9 %",
                    "Fasting Blood Glucose: 108 mg/dL",
                    "Hemoglobin: 13.1 g/dL",
                    "Total Cholesterol: 186 mg/dL",
                    "LDL Cholesterol: 109 mg/dL",
                    "HDL Cholesterol: 53 mg/dL",
                    "Triglycerides: 138 mg/dL",
                    "TSH: 2.3 mIU/L",
                    "Creatinine: 0.82 mg/dL",
                    "Vitamin D: 36 ng/mL",
                    "Follow-up Instructions: Continue routine monitoring with attending physician.",
                ],
            ),
            (
                "Discharge Summary — Godavari Multi-Specialty Hospital",
                "discharge_summary",
                "Godavari Multi-Specialty Hospital",
                "Dr. Kavitha Nair",
                date(2026, 8, 25),
                VerificationStatus.CLINICIAN_VERIFIED,
                [
                    "Patient Name: Ananya Rao",
                    "Hospital Name: Godavari Multi-Specialty Hospital",
                    "Doctor: Dr. Kavitha Nair",
                    "Date: 2026-08-25",
                    "Diagnosis: Mild Dehydration, Hypertension monitoring",
                    "Allergies: Penicillin",
                    "Tab Metformin 500mg once daily after dinner",
                    "Tab Telmisartan 40mg once daily morning",
                    "Follow-up Instructions: Hydrate adequately, log blood pressure weekly, follow up in 2 weeks.",
                ],
            ),
            (
                "Outpatient Prescription — Deccan Care Hospital",
                "prescription",
                "Deccan Care Hospital",
                "Dr. Arjun Mehta",
                date(2026, 11, 4),
                VerificationStatus.CLINICIAN_VERIFIED,
                [
                    "Patient Name: Ananya Rao",
                    "Hospital Name: Deccan Care Hospital",
                    "Doctor: Dr. Arjun Mehta",
                    "Date: 2026-11-04",
                    "Tab Metformin 500mg twice daily after meals",
                    "Tab Cholecalciferol 60000 IU weekly for 4 weeks",
                    "Tab Aspirin 75mg once daily",
                    "Follow-up Instructions: Bring Kaveri Diagnostics report to next cardiology consultation.",
                ],
            ),
        ]

        created_docs: list[MedicalDocument] = []
        for title, cat, hosp_name, doc_name, d_date, vstatus, lines in doc_specs:
            pdf_bytes = make_pdf(lines)
            raw_text = "\n".join(lines)
            extracted = extract_structured_medical_info(raw_text, cat)
            skey = build_storage_key(patient.id, ".pdf")
            storage.put_object(skey, pdf_bytes, "application/pdf")
            md = MedicalDocument(
                patient_id=patient.id,
                hospital_id=h_deccan.id if "Deccan" in hosp_name else h_godavari.id if "Godavari" in hosp_name else None,
                laboratory_id=lab_kaveri.id if "Kaveri" in hosp_name else None,
                uploaded_by_user_id=u_patient.id,
                title=title,
                category=cat,
                hospital_name=hosp_name,
                doctor_name=doc_name,
                document_date=d_date,
                original_filename=f"{cat}_{d_date.isoformat()}.pdf",
                storage_key=skey,
                mime_type="application/pdf",
                file_size_bytes=len(pdf_bytes),
                sha256_hash=hash_token(pdf_bytes.decode("latin-1")),
                malware_scan_status="clean",
                ocr_status="completed",
                extracted_text=raw_text,
                extracted_data=extracted,
                extracted_summary=f"Extracted {len(extracted['lab_results'])} lab values and {len(extracted['medications'])} medications from {hosp_name}.",
                verification_status=vstatus,
                tags=[cat, hosp_name.split()[0].lower()],
            )
            db.add(md)
            db.flush()
            db.add(DocumentVersion(document_id=md.id, version_number=1, storage_key=skey, sha256_hash=md.sha256_hash, file_size_bytes=len(pdf_bytes), uploaded_by_user_id=u_patient.id, change_note="Initial synthetic seed"))
            db.add(OcrExtractionJob(document_id=md.id, patient_id=patient.id, status="approved", ocr_engine_used="pypdf_text", raw_text=raw_text, extracted_payload=extracted, uncertain_fields=[], confidence_score=0.92, reviewed_by_user_id=u_patient.id, reviewed_at=datetime.now(timezone.utc)))
            created_docs.append(md)

        # Historical Lab Results (3 time points across hospitals for rich comparison charts)
        lab_seed = [
            ("HbA1c", "hba1c", "%", 4.0, 5.6, "4.0 - 5.6 %", [(date(2026, 2, 10), 6.8, "Deccan Care Hospital"), (date(2026, 6, 12), 6.4, "Deccan Care Hospital"), (date(2026, 10, 18), 5.9, "Kaveri Diagnostics")]),
            ("Fasting Blood Glucose", "blood_glucose_fasting", "mg/dL", 70.0, 99.0, "70 - 99 mg/dL", [(date(2026, 2, 10), 142.0, "Deccan Care Hospital"), (date(2026, 6, 12), 128.0, "Deccan Care Hospital"), (date(2026, 10, 18), 108.0, "Kaveri Diagnostics")]),
            ("Hemoglobin", "hemoglobin", "g/dL", 12.0, 16.0, "12.0 - 16.0 g/dL", [(date(2026, 2, 10), 12.1, "Deccan Care Hospital"), (date(2026, 6, 12), 12.6, "Deccan Care Hospital"), (date(2026, 10, 18), 13.1, "Kaveri Diagnostics")]),
            ("Total Cholesterol", "total_cholesterol", "mg/dL", 125.0, 200.0, "125 - 200 mg/dL", [(date(2026, 2, 10), 224.0, "Deccan Care Hospital"), (date(2026, 6, 12), 208.0, "Deccan Care Hospital"), (date(2026, 10, 18), 186.0, "Kaveri Diagnostics")]),
            ("LDL Cholesterol", "ldl_cholesterol", "mg/dL", 0.0, 100.0, "< 100 mg/dL", [(date(2026, 2, 10), 146.0, "Deccan Care Hospital"), (date(2026, 6, 12), 132.0, "Deccan Care Hospital"), (date(2026, 10, 18), 109.0, "Kaveri Diagnostics")]),
            ("HDL Cholesterol", "hdl_cholesterol", "mg/dL", 40.0, 90.0, "40 - 90 mg/dL", [(date(2026, 2, 10), 44.0, "Deccan Care Hospital"), (date(2026, 6, 12), 48.0, "Deccan Care Hospital"), (date(2026, 10, 18), 53.0, "Kaveri Diagnostics")]),
            ("Triglycerides", "triglycerides", "mg/dL", 0.0, 150.0, "< 150 mg/dL", [(date(2026, 2, 10), 184.0, "Deccan Care Hospital"), (date(2026, 6, 12), 162.0, "Deccan Care Hospital"), (date(2026, 10, 18), 138.0, "Kaveri Diagnostics")]),
            ("TSH", "tsh", "mIU/L", 0.4, 4.0, "0.4 - 4.0 mIU/L", [(date(2026, 6, 12), 2.8, "Deccan Care Hospital"), (date(2026, 10, 18), 2.3, "Kaveri Diagnostics")]),
            ("Vitamin D", "vitamin_d", "ng/mL", 30.0, 100.0, "30 - 100 ng/mL", [(date(2026, 6, 12), 24.0, "Deccan Care Hospital"), (date(2026, 10, 18), 36.0, "Kaveri Diagnostics")]),
        ]
        all_labs = []
        for tname, cname, unit, rl, rh, rtxt, pts in lab_seed:
            for d_dt, val, hosp_lbl in pts:
                src_doc = created_docs[1].id if "Kaveri" in hosp_lbl else created_docs[0].id
                lr = LaboratoryResult(
                    patient_id=patient.id,
                    source_document_id=src_doc,
                    test_name=tname,
                    canonical_name=cname,
                    value_numeric=val,
                    unit=unit,
                    normalized_value=val,
                    normalized_unit=unit,
                    reference_low=rl,
                    reference_high=rh,
                    reference_range_text=rtxt,
                    source_hospital=hosp_lbl,
                    measured_at=datetime.combine(d_dt, datetime.min.time(), tzinfo=timezone.utc),
                    verification_status=VerificationStatus.LAB_VERIFIED if "Kaveri" in hosp_lbl else VerificationStatus.CLINICIAN_VERIFIED,
                )
                db.add(lr)
                all_labs.append(lr)

        # Conditions, Allergies, Medications (with deliberate cross-hospital duplicate for reconciliation demo)
        c1 = Condition(patient_id=patient.id, name="Prediabetes / Glucose Monitoring", icd10_code="R73.03", status="monitoring", onset_date=date(2026, 2, 10), source_document_id=created_docs[0].id, verification_status=VerificationStatus.CLINICIAN_VERIFIED)
        c2 = Condition(patient_id=patient.id, name="Mild Essential Hypertension", icd10_code="I10", status="active", onset_date=date(2026, 8, 25), source_document_id=created_docs[2].id, verification_status=VerificationStatus.CLINICIAN_VERIFIED)
        db.add_all([c1, c2])

        a1 = Allergy(patient_id=patient.id, substance="Penicillin", reaction="Skin rash / urticaria", severity="severe", source_document_id=created_docs[2].id, verification_status=VerificationStatus.CLINICIAN_VERIFIED)
        db.add(a1)

        m1 = MedicationItem(patient_id=patient.id, medicine_name="Metformin", active_ingredient="metformin", dosage="500mg", frequency="Twice daily after meals", schedule_times=["08:00", "20:00"], status="active", patient_confirmed=True, hospital_name="Deccan Care Hospital", source_document_id=created_docs[3].id, verification_status=VerificationStatus.CLINICIAN_VERIFIED)
        m2 = MedicationItem(patient_id=patient.id, medicine_name="Metformin ER", active_ingredient="metformin", dosage="500mg", frequency="Once daily after dinner", schedule_times=["20:30"], status="active", patient_confirmed=False, hospital_name="Godavari Multi-Specialty Hospital", source_document_id=created_docs[2].id, verification_status=VerificationStatus.CLINICIAN_VERIFIED)
        m3 = MedicationItem(patient_id=patient.id, medicine_name="Telmisartan", active_ingredient="telmisartan", dosage="40mg", frequency="Once daily morning", schedule_times=["07:30"], status="active", patient_confirmed=True, hospital_name="Godavari Multi-Specialty Hospital", source_document_id=created_docs[2].id, verification_status=VerificationStatus.CLINICIAN_VERIFIED)
        m4 = MedicationItem(patient_id=patient.id, medicine_name="Aspirin", active_ingredient="aspirin", dosage="75mg", frequency="Once daily", schedule_times=["08:00"], status="active", patient_confirmed=True, hospital_name="Deccan Care Hospital", source_document_id=created_docs[3].id, verification_status=VerificationStatus.CLINICIAN_VERIFIED)
        db.add_all([m1, m2, m3, m4])

        # Encounters, Procedures, Immunizations, Observations, Appointments
        db.add_all([
            Encounter(patient_id=patient.id, hospital_id=h_deccan.id, doctor_id=dr_arjun.id, hospital_name="Deccan Care Hospital", doctor_name="Dr. Arjun Mehta", encounter_type="consultation", chief_complaint="Quarterly cardiovascular & metabolic check", started_at=datetime(2026, 11, 4, 10, 30, tzinfo=timezone.utc)),
            Encounter(patient_id=patient.id, hospital_id=h_godavari.id, doctor_id=dr_kavitha.id, hospital_name="Godavari Multi-Specialty Hospital", doctor_name="Dr. Kavitha Nair", encounter_type="admission", chief_complaint="Observation for mild dehydration", started_at=datetime(2026, 8, 23, 15, 0, tzinfo=timezone.utc), ended_at=datetime(2026, 8, 25, 11, 0, tzinfo=timezone.utc)),
        ])
        p1 = Procedure(patient_id=patient.id, name="Appendectomy (Laparoscopic)", performed_date=date(2016, 4, 19), hospital_name="Deccan Care Hospital", surgeon_name="Dr. S. Kulkarni", outcome_notes="Uncomplicated recovery.", verification_status=VerificationStatus.PATIENT_REPORTED)
        db.add(p1)
        db.add_all([
            Immunization(patient_id=patient.id, vaccine_name="COVID-19 Booster (Synthetic Record)", dose_number="Booster", administered_date=date(2023, 1, 15), facility_name="Deccan Care Hospital", verification_status=VerificationStatus.CLINICIAN_VERIFIED),
            Immunization(patient_id=patient.id, vaccine_name="Influenza Annual Vaccine", dose_number="2026 Season", administered_date=date(2026, 9, 10), facility_name="Kaveri Diagnostics", verification_status=VerificationStatus.PATIENT_REPORTED),
        ])
        db.add_all([
            PatientObservation(patient_id=patient.id, metric_name="blood_pressure_systolic", value_numeric=124.0, unit="mmHg", recorded_at=datetime(2026, 12, 18, 7, 30, tzinfo=timezone.utc)),
            PatientObservation(patient_id=patient.id, metric_name="heart_rate", value_numeric=72.0, unit="bpm", recorded_at=datetime(2026, 12, 18, 7, 30, tzinfo=timezone.utc)),
            PatientObservation(patient_id=patient.id, metric_name="weight", value_numeric=61.4, unit="kg", recorded_at=datetime(2026, 12, 15, 8, 0, tzinfo=timezone.utc)),
        ])
        db.add(
            Appointment(
                patient_id=patient.id,
                doctor_id=dr_arjun.id,
                hospital_id=h_deccan.id,
                doctor_name="Dr. Arjun Mehta",
                hospital_name="Deccan Care Hospital",
                department="Cardiology",
                scheduled_at=datetime.now(timezone.utc) + timedelta(days=6),
                reason="Review HbA1c trend and reconcile duplicate Metformin entries",
                patient_questions=["Should I keep only one Metformin prescription?", "When should I repeat my Lipid Panel?"],
                symptoms_notes="No chest pain; mild occasional fatigue.",
            )
        )

        # Post-discharge recovery plan
        rplan = RecoveryPlan(patient_id=patient.id, title="Post-Discharge Recovery — Hydration & BP Monitoring", source_document_id=created_docs[2].id, hospital_name="Godavari Multi-Specialty Hospital", discharge_date=date(2026, 8, 25), status="active", confirmed_by_user=True, clinician_approved=True)
        db.add(rplan)
        db.flush()
        db.add_all([
            RecoveryTask(plan_id=rplan.id, patient_id=patient.id, task_type="checklist", title="Log morning blood pressure daily", instructions="Record reading after 5 minutes seated rest.", is_completed=True, origin="clinician"),
            RecoveryTask(plan_id=rplan.id, patient_id=patient.id, task_type="medication", title="Review duplicate Metformin entries with doctor", instructions="Carry prescriptions from both hospitals.", is_completed=False, origin="ai_proposed"),
            RecoveryTask(plan_id=rplan.id, patient_id=patient.id, task_type="lab_test", title="Repeat HbA1c and Lipid Profile", due_date=date(2027, 1, 18), is_completed=False, origin="clinician"),
            RecoveryTask(plan_id=rplan.id, patient_id=patient.id, task_type="follow_up", title="Attend cardiology review appointment", due_date=(datetime.now(timezone.utc) + timedelta(days=6)).date(), is_completed=False, origin="clinician"),
        ])
        db.add(SymptomDiaryEntry(patient_id=patient.id, plan_id=rplan.id, symptom="Mild afternoon fatigue", severity=3, notes="Improved after hydration."))

        # Insurance & Expenses
        db.add(InsurancePolicy(patient_id=patient.id, provider_name="Suraksha Health Demo Insurance", policy_number_masked="****-****-4829", policy_type="Family Floater", sum_insured_inr=1000000.0, valid_until=date(2027, 3, 31)))
        db.add_all([
            MedicalExpense(patient_id=patient.id, category="diagnostic", provider_name="Kaveri Diagnostics", description="Comprehensive Metabolic & Lipid Panel", amount_inr=2450.0, expense_date=date(2026, 10, 18), claim_status="not_claimed"),
            MedicalExpense(patient_id=patient.id, category="hospital", provider_name="Godavari Multi-Specialty Hospital", description="Day-care Observation & Discharge", amount_inr=14800.0, expense_date=date(2026, 8, 25), claim_status="draft_checklist"),
            MedicalExpense(patient_id=patient.id, category="medication", provider_name="Narmada Care Pharmacy", description="Quarterly Prescription Refill", amount_inr=1920.0, expense_date=date(2026, 11, 5), claim_status="not_claimed"),
            MedicalExpense(patient_id=patient.id, category="consultation", provider_name="Deccan Care Hospital", description="Cardiology Consultation", amount_inr=1200.0, expense_date=date(2026, 11, 4), claim_status="not_claimed"),
        ])

        # Consents: 1 active grant for Dr. Arjun Mehta, 1 pending request from Dr. Kavitha Nair
        now = datetime.now(timezone.utc)
        db.add(
            ConsentGrant(
                patient_id=patient.id,
                grantee_user_id=u_doctor.id,
                grantee_name=u_doctor.full_name,
                grantee_role=UserRole.DOCTOR.value,
                purpose="Ongoing cardiology follow-up & medication reconciliation",
                allowed_categories=["blood_test", "lab_report", "prescription", "discharge_summary"],
                allowed_record_ids=[],
                starts_at=now - timedelta(days=2),
                expires_at=now + timedelta(days=28),
                status="active",
            )
        )
        db.add(
            ConsentRequest(
                patient_id=patient.id,
                requester_user_id=u_doctor2.id,
                requester_name=u_doctor2.full_name,
                requester_role=UserRole.DOCTOR.value,
                hospital_id=h_godavari.id,
                purpose="Post-discharge endocrinology review",
                requested_categories=["lab_report", "discharge_summary"],
                requested_duration_hours=72,
                status="pending",
            )
        )

        # Emergency QR Token
        demo_qr = "DEMO_ANANYA_EMERGENCY_QR_2026"
        db.add(EmergencyAccessToken(patient_id=patient.id, token_hash=hash_token(demo_qr), token_preview="EM-ANANYA", is_active=True))

        # Feature flags & Integrations
        db.add_all([
            FeatureFlag(key="ai_health_passport", description="Enable source-linked AI Health Passport generation", enabled=True),
            FeatureFlag(key="abdm_sandbox_adapter", description="Enable clearly labeled ABDM/ABHA sandbox adapter", enabled=True),
            FeatureFlag(key="multilingual_assistant", description="Enable English, Hindi, and Telugu assistant output", enabled=True),
            IntegrationConfig(name="ABDM / ABHA Sandbox Adapter", mode="mock", is_enabled=True, status="simulated_only"),
            IntegrationConfig(name="OCR Pipeline (PyPDF + Tesseract Hook)", mode="local", is_enabled=True, status="healthy"),
            IntegrationConfig(name="AI Provider (Mock Safe RAG)", mode="mock", is_enabled=True, status="healthy"),
            IntegrationConfig(name="Medication Safety Dataset", mode="synthetic_dev", is_enabled=True, status="non_clinical_demo"),
        ])

        # Notifications
        db.add_all([
            Notification(user_id=u_patient.id, category="consent", title="Pending Access Request", message="Dr. Kavitha Nair requested 72-hour access to selected lab & discharge records.", action_url="/consents"),
            Notification(user_id=u_patient.id, category="record", title="Verified Lab Results Available", message="Kaveri Diagnostics published new verified laboratory results.", action_url="/analytics"),
            Notification(user_id=u_patient.id, category="medication", title="Medication Reconciliation Notice", message="Potential duplicate active ingredient detected across prescriptions. Review with your doctor.", action_url="/medications"),
        ])

        # Generate initial source-linked AI Health Passport
        db.flush()
        passport_content, refs, provider = generate_health_passport_payload(
            patient=patient,
            documents=created_docs,
            conditions=[c1, c2],
            allergies=[a1],
            medications=[m1, m2, m3, m4],
            labs=all_labs,
            procedures=[p1],
        )
        summary = AISummary(patient_id=patient.id, generated_for_user_id=u_patient.id, summary_type="health_passport", provider_used=provider, content=passport_content, verification_status="ai_generated_unreviewed")
        db.add(summary)
        db.flush()
        for r in refs:
            db.add(AISourceReference(ai_summary_id=summary.id, document_id=r.get("document_id"), section_name=r["section_name"], statement=r["statement"], excerpt=r.get("excerpt"), verification_status=r.get("verification_status", "ai_extracted")))

        scan_patient_conflicts(db, patient.id)
        db.commit()
        print("MediBridge synthetic demo database seeded successfully!")
        print("Demo Emergency QR Token:", demo_qr)
    finally:
        db.close()


if __name__ == "__main__":
    seed()
