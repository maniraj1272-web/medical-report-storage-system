"""
Medical Report Storage System — Streamlit Edition
Connects directly to the SQLAlchemy 2.0 backend models, security, OCR, AI, FHIR,
medication safety, and private storage modules. Ready for Streamlit Community Cloud.
"""
from __future__ import annotations

import io
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import altair as alt
import pandas as pd
import qrcode
import streamlit as st

REPO_ROOT = Path(__file__).resolve().parent
API_ROOT = REPO_ROOT / "services" / "api"
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from app.core.database import SessionLocal, init_db
from app.core.security import (
    generate_medical_id,
    generate_opaque_token,
    hash_password,
    hash_token,
    validate_password_strength,
    verify_password,
)
from app.core.storage import (
    ALLOWED_MIME_TYPES,
    build_storage_key,
    get_storage,
    scan_for_malware,
    validate_file_upload,
)
from app.integrations.abdm.adapter import abdm_adapter
from app.integrations.fhir.mapper import export_patient_fhir_bundle
from app.models.clinical import (
    Allergy,
    Condition,
    Encounter,
    Immunization,
    LaboratoryResult,
    MedicalDocument,
    MedicationItem,
    OcrExtractionJob,
    PatientObservation,
    Procedure,
)
from app.models.governance import (
    AISourceReference,
    AISummary,
    AuditLog,
    ConsentGrant,
    ConsentRequest,
    EmergencyAccessToken,
    RecoveryPlan,
    RecoveryTask,
)
from app.models.identity import (
    Doctor,
    FamilyLink,
    Hospital,
    Laboratory,
    Patient,
    User,
    UserRole,
    VerificationStatus,
)
from app.services.audit import log_audit, notify_user
from app.services.authorization import expire_stale_consents, require_patient_access
from app.services.conflict_engine import scan_patient_conflicts
from app.services.medication_safety import run_medication_reconciliation
from app.services.ocr_ai import (
    answer_patient_question,
    extract_structured_medical_info,
    extract_text_from_document,
    generate_health_passport_payload,
    normalize_lab_unit,
)
from app.services.pdf_export import generate_health_passport_pdf

# ------------------------------------------------------------------------------
# Page Config & Styling
# ------------------------------------------------------------------------------
st.set_page_config(
    page_title="Medical Report Storage System",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      /* Hide default Streamlit footer/chrome for a sleek SaaS product look */
      #MainMenu { visibility: hidden; }
      footer { visibility: hidden; }
      header[data-testid="stHeader"] {
        background: rgba(255, 255, 255, 0.85);
        backdrop-filter: blur(8px);
        border-bottom: 1px solid #e2e8f0;
      }

      /* Global page canvas & typography */
      .stApp {
        background:
          radial-gradient(circle at 95% 2%, rgba(20, 184, 166, 0.08), transparent 32%),
          radial-gradient(circle at 5% 8%, rgba(59, 130, 246, 0.06), transparent 30%),
          #f8fafc;
        font-family: "Segoe UI Variable", "Inter", system-ui, -apple-system, sans-serif;
        color: #0f172a;
      }
      section[data-testid="stSidebar"] {
        background: #ffffff;
        border-right: 1px solid #e2e8f0;
      }
      section[data-testid="stSidebar"] .stRadio > div[role="radiogroup"] > label {
        border-radius: 12px;
        padding: 8px 12px;
        margin-bottom: 3px;
        transition: all 0.15s ease;
        border: 1px solid transparent;
      }
      section[data-testid="stSidebar"] .stRadio > div[role="radiogroup"] > label:hover {
        background: #f1f5f9;
      }
      section[data-testid="stSidebar"] .stRadio > div[role="radiogroup"] > label:has(input:checked) {
        background: linear-gradient(90deg, #f0fdfa, #f8fafc);
        border-color: #99f6e4;
        color: #0f766e;
        font-weight: 600;
      }

      /* Top announcement banner */
      .demo-banner {
        background: linear-gradient(90deg, #134e4a, #0f766e, #1e3a8a);
        color: #f0fdfa;
        padding: 9px 16px;
        border-radius: 12px;
        font-size: 12px;
        font-weight: 600;
        text-align: center;
        margin-bottom: 18px;
        box-shadow: 0 2px 10px -2px rgba(15, 118, 110, 0.25);
      }

      /* Hero & identity cards */
      .hero-card {
        background: linear-gradient(135deg, #0f766e 0%, #0d9488 48%, #1d4ed8 100%);
        color: #ffffff;
        padding: 26px 28px;
        border-radius: 22px;
        margin-bottom: 22px;
        box-shadow: 0 18px 34px -18px rgba(15, 118, 110, 0.55);
      }
      .pill {
        display: inline-block;
        background: rgba(255, 255, 255, 0.18);
        border: 1px solid rgba(255, 255, 255, 0.25);
        color: #ffffff;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 11px;
        font-weight: 600;
        margin-right: 8px;
      }

      /* Elevated SaaS KPI cards */
      div[data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 18px;
        padding: 16px 18px;
        box-shadow: 0 2px 12px -2px rgba(15, 23, 42, 0.05);
        transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease;
      }
      div[data-testid="stMetric"]:hover {
        transform: translateY(-2px);
        border-color: #5eead4;
        box-shadow: 0 10px 24px -10px rgba(15, 118, 110, 0.18);
      }
      div[data-testid="stMetric"] label {
        font-size: 12px !important;
        color: #64748b !important;
        font-weight: 600 !important;
      }
      div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        font-size: 28px !important;
        font-weight: 800 !important;
        color: #0f172a !important;
        font-variant-numeric: tabular-nums;
      }

      /* Cards, forms, expanders */
      div[data-testid="stVerticalBlockBorderWrapper"] {
        background: #ffffff;
        border: 1px solid #e2e8f0 !important;
        border-radius: 18px !important;
        box-shadow: 0 2px 12px -2px rgba(15, 23, 42, 0.05);
      }
      .stForm {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 20px;
        padding: 20px;
        box-shadow: 0 4px 18px -6px rgba(15, 23, 42, 0.08);
      }

      /* Rounded brand buttons */
      .stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
        border-radius: 12px !important;
        font-weight: 600 !important;
        padding: 8px 16px !important;
        transition: all 0.15s ease !important;
      }
      .stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {
        background: linear-gradient(180deg, #14b8a6, #0d9488) !important;
        border: none !important;
        box-shadow: 0 4px 12px -2px rgba(13, 148, 136, 0.35) !important;
      }
      .stButton > button[kind="primary"]:hover, .stFormSubmitButton > button[kind="primary"]:hover {
        background: linear-gradient(180deg, #0d9488, #0f766e) !important;
        transform: translateY(-1px);
      }

      /* Landing brand header */
      .mb-auth-brand {
        display: flex;
        align-items: center;
        gap: 12px;
        margin-bottom: 10px;
      }
      .mb-logo {
        width: 44px;
        height: 44px;
        border-radius: 14px;
        background: linear-gradient(135deg, #14b8a6, #2563eb);
        color: #fff;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 22px;
        box-shadow: 0 6px 16px -4px rgba(13, 148, 136, 0.4);
      }
      .mb-feature-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 16px;
        padding: 14px 16px;
        box-shadow: 0 2px 10px -3px rgba(15, 23, 42, 0.05);
        margin-bottom: 10px;
      }
      .badge-ok { background:#dcfce7; color:#166534; padding:2px 8px; border-radius:99px; font-size:11px; font-weight:600; }
      .badge-warn { background:#fef3c7; color:#92400e; padding:2px 8px; border-radius:99px; font-size:11px; font-weight:600; }
      .badge-err { background:#ffe4e6; color:#9f1239; padding:2px 8px; border-radius:99px; font-size:11px; font-weight:600; }
    </style>
    """,
    unsafe_allow_html=True,
)


# ------------------------------------------------------------------------------
# One-Time DB Init + Synthetic Seed (for clean Streamlit Cloud deploys)
# ------------------------------------------------------------------------------
@st.cache_resource
def bootstrap_database() -> bool:
    init_db()
    db = SessionLocal()
    try:
        if not db.query(User).filter(User.email == "ananya.rao@demo.medibridge.in").first():
            sys.path.insert(0, str(API_ROOT / "scripts"))
            from seed_dev_data import seed

            seed()
    finally:
        db.close()
    return True


bootstrap_database()


def get_current_user(db) -> User | None:
    uid = st.session_state.get("user_id")
    if not uid:
        return None
    return db.query(User).filter(User.id == uid, User.is_active.is_(True)).first()


def get_patient_for_user(db, user: User) -> Patient | None:
    return db.query(Patient).filter(Patient.user_id == user.id).first()


def login_user(db, email: str, password: str) -> tuple[User | None, str | None]:
    u = db.query(User).filter(User.email == email.strip().lower()).first()
    if not u or not verify_password(password, u.password_hash):
        return None, "Invalid email or password."
    st.session_state["user_id"] = u.id
    st.session_state["user_role"] = u.role.value
    st.session_state["user_name"] = u.full_name
    log_audit(db, actor=u, action="streamlit.login", resource_type="session", auth_basis="self")
    db.commit()
    return u, None


# ------------------------------------------------------------------------------
# Language Dictionary (EN / HI / TE)
# ------------------------------------------------------------------------------
ST_I18N = {
    "en": {
        "app_name": "Medical Report Storage System",
        "banner": "Synthetic Demo Environment — Medical Report Storage System. Never upload real patient medical data to a public demo instance.",
        "sign_out": "Sign out",
        "navigate": "Navigate",
        "lang_label": "Language / भाषा / భాష",
        "welcome": "Welcome",
        "docs": "Stored Documents",
        "meds": "Active Medications",
        "allergies": "Known Allergies",
        "pending": "Pending Consent Requests",
        "recent_labs": "Recent Laboratory Results",
        "audit_log": "Recent Record Access Audit Activity",
        "Dashboard": "Dashboard",
        "Medical Records & OCR": "Medical Records & OCR",
        "Medical Timeline": "Medical Timeline",
        "Lab Analytics": "Lab Analytics",
        "AI Health Passport": "AI Health Passport",
        "AI Assistant (EN/HI/TE)": "AI Assistant (EN/HI/TE)",
        "Medications & Safety": "Medications & Safety",
        "Consent Center": "Consent Center",
        "Emergency QR Card": "Emergency QR Card",
        "Family Health Vault": "Family Health Vault",
        "Recovery Plan": "Recovery Plan",
        "HL7 FHIR R4 / ABDM": "HL7 FHIR R4 / ABDM",
        "Doctor Portal": "Doctor Portal",
        "Hospital Portal": "Hospital Portal",
        "Lab Portal": "Lab Portal",
        "Pharmacist Portal": "Pharmacist Portal",
        "Platform Admin Portal": "Platform Admin Portal",
    },
    "hi": {
        "app_name": "मेडिकल रिपोर्ट स्टोरेज सिस्टम",
        "banner": "सिंथेटिक डेमो वातावरण — कृपया वास्तविक रोगी डेटा अपलोड न करें।",
        "sign_out": "साइन आउट",
        "navigate": "मेनू",
        "lang_label": "Language / भाषा / భాష",
        "welcome": "स्वागत है",
        "docs": "सहेजे गए दस्तावेज़",
        "meds": "सक्रिय दवाइयां",
        "allergies": "ज्ञात एलर्जी",
        "pending": "लंबित सहमति अनुरोध",
        "recent_labs": "हालिया लैब परिणाम",
        "audit_log": "हालिया रिकॉर्ड एक्सेस ऑडिट",
        "Dashboard": "डैशबोर्ड",
        "Medical Records & OCR": "मेडिकल रिकॉर्ड और OCR",
        "Medical Timeline": "मेडिकल टाइमलाइन",
        "Lab Analytics": "लैब विश्लेषण",
        "AI Health Passport": "AI हेल्थ पासपोर्ट",
        "AI Assistant (EN/HI/TE)": "AI स्वास्थ्य सहायक",
        "Medications & Safety": "दवाइयां और सुरक्षा",
        "Consent Center": "सहमति केंद्र",
        "Emergency QR Card": "आपातकालीन QR कार्ड",
        "Family Health Vault": "परिवार स्वास्थ्य वॉल्ट",
        "Recovery Plan": "रिकवरी योजना",
        "HL7 FHIR R4 / ABDM": "HL7 FHIR R4 / ABDM",
        "Doctor Portal": "डॉक्टर पोर्टल",
        "Hospital Portal": "अस्पताल पोर्टल",
        "Lab Portal": "लैब पोर्टल",
        "Pharmacist Portal": "फार्मेसी पोर्टल",
        "Platform Admin Portal": "प्लेटफॉर्म एडमिन पोर्टल",
    },
    "te": {
        "app_name": "మెడికల్ రిపోర్ట్ స్టోరేజ్ సిస్టమ్",
        "banner": "సింథటిక్ డెమో వాతావరణం — దయచేసి నిజమైన రోగి డేటాను అప్‌లోడ్ చేయవద్దు.",
        "sign_out": "సైన్ అవుట్",
        "navigate": "మెనూ",
        "lang_label": "Language / भाषा / భాష",
        "welcome": "స్వాగతం",
        "docs": "నిల్వ చేసిన పత్రాలు",
        "meds": "ప్రస్తుత మందులు",
        "allergies": "తెలిసిన అలెర్జీలు",
        "pending": "పెండింగ్ సమ్మతి అభ్యర్థనలు",
        "recent_labs": "ఇటీవలి ల్యాబ్ ఫలితాలు",
        "audit_log": "ఇటీవలి యాక్సెస్ ఆడిట్ లాగ్",
        "Dashboard": "డ్యాష్‌బోర్డ్",
        "Medical Records & OCR": "వైద్య రికార్డులు & OCR",
        "Medical Timeline": "వైద్య టైమ్‌లైన్",
        "Lab Analytics": "ల్యాబ్ విశ్లేషణ",
        "AI Health Passport": "AI హెల్త్ పాస్‌పోర్ట్",
        "AI Assistant (EN/HI/TE)": "AI ఆరోగ్య సహాయకుడు",
        "Medications & Safety": "మందులు & భద్రత",
        "Consent Center": "సమ్మతి కేంద్రం",
        "Emergency QR Card": "అత్యవసర QR కార్డ్",
        "Family Health Vault": "కుటుంబ ఆరోగ్య వాల్ట్",
        "Recovery Plan": "రికవరీ ప్లాన్",
        "HL7 FHIR R4 / ABDM": "HL7 FHIR R4 / ABDM",
        "Doctor Portal": "డాక్టర్ పోర్టల్",
        "Hospital Portal": "ఆసుపత్రి పోర్టల్",
        "Lab Portal": "ల్యాబ్ పోర్టల్",
        "Pharmacist Portal": "ఫార్మసీ పోర్టల్",
        "Platform Admin Portal": "ప్లాట్‌ఫాం అడ్మిన్ పోర్టల్",
    },
}

lang = st.session_state.get("ui_lang", "en")
tr = ST_I18N.get(lang, ST_I18N["en"])

# ------------------------------------------------------------------------------
# Header Banner
# ------------------------------------------------------------------------------
st.markdown(
    f'<div class="demo-banner">{tr["banner"]}</div>',
    unsafe_allow_html=True,
)

DEMO_ACCOUNTS = {
    "Patient (Ananya Rao)": "ananya.rao@demo.medibridge.in",
    "Doctor (Dr. Arjun Mehta)": "dr.arjun.mehta@demo.medibridge.in",
    "Hospital Admin (Deccan Care)": "admin.deccan@demo.medibridge.in",
    "Lab Staff (Kaveri Diagnostics)": "lab.kaveri@demo.medibridge.in",
    "Caregiver (Ravi Rao)": "ravi.rao@demo.medibridge.in",
    "Pharmacist (Sita Lakshmi)": "pharma.sita@demo.medibridge.in",
    "Platform Admin": "sysadmin@demo.medibridge.in",
}

db = SessionLocal()
try:
    user = get_current_user(db)

    # --------------------------------------------------------------------------
    # Unauthenticated Landing / Sign In / Register
    # --------------------------------------------------------------------------
    if not user:
        st.markdown(
            f"""
            <div class="hero-card">
              <div class="mb-auth-brand">
                <div class="mb-logo">✚</div>
                <div>
                  <div style="font-size:24px;font-weight:800;letter-spacing:-0.02em;">{tr["app_name"]}</div>
                  <div style="font-size:13px;opacity:0.9;">One Patient. One Identity. One Connected Health History.</div>
                </div>
              </div>
              <div style="margin-top:10px;">
                <span class="pill">HL7 FHIR R4</span>
                <span class="pill">Private Encrypted Storage</span>
                <span class="pill">Source-Linked AI Passport</span>
                <span class="pill">EN / हिंदी / తెలుగు</span>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        lang_top = st.selectbox(
            tr["lang_label"],
            ["en", "hi", "te"],
            index=["en", "hi", "te"].index(lang),
            format_func=lambda x: {"en": "English (EN)", "hi": "हिंदी (HI)", "te": "తెలుగు (TE)"}[x],
            key="login_lang_picker",
        )
        if lang_top != lang:
            st.session_state["ui_lang"] = lang_top
            st.rerun()

        col_l, col_r = st.columns([3, 2], gap="large")
        with col_l:
            tab_login, tab_reg = st.tabs(["Sign in", "Create Account"])
            with tab_login:
                with st.form("login_form"):
                    email = st.text_input("Email address", placeholder="ananya.rao@demo.medibridge.in")
                    password = st.text_input("Password", type="password")
                    submitted = st.form_submit_button("Sign in securely", type="primary", use_container_width=True)
                    if submitted:
                        u, err = login_user(db, email, password)
                        if err:
                            st.error(err)
                        else:
                            st.rerun()

            with tab_reg:
                with st.form("reg_form"):
                    r_name = st.text_input("Full name")
                    r_email = st.text_input("Email")
                    r_pw = st.text_input("Password (10+ chars, upper/lower/digit/symbol)", type="password")
                    r_bg = st.selectbox("Blood group (self-reported)", ["B+", "O+", "A+", "AB+", "O-", "A-", "B-", "AB-"])
                    if st.form_submit_button("Create Patient Account", type="primary", use_container_width=True):
                        ok, perr = validate_password_strength(r_pw)
                        if not ok:
                            st.error(perr)
                        elif db.query(User).filter(User.email == r_email.strip().lower()).first():
                            st.error("Email already registered.")
                        else:
                            nu = User(
                                email=r_email.strip().lower(),
                                password_hash=hash_password(r_pw),
                                full_name=r_name.strip(),
                                role=UserRole.PATIENT,
                                is_verified=True,
                            )
                            db.add(nu)
                            db.flush()
                            db.add(
                                Patient(
                                    user_id=nu.id,
                                    medical_id=generate_medical_id(),
                                    full_name=nu.full_name,
                                    blood_group=r_bg,
                                )
                            )
                            db.commit()
                            st.session_state["user_id"] = nu.id
                            st.success("Account created!")
                            st.rerun()

        with col_r:
            st.subheader("One-Click Synthetic Demo Roles")
            st.caption("Password for all demo accounts: `MediBridge@2026!`")
            for label, demo_email in DEMO_ACCOUNTS.items():
                if st.button(label, use_container_width=True):
                    login_user(db, demo_email, "MediBridge@2026!")
                    st.rerun()
        st.stop()

    # --------------------------------------------------------------------------
    # Authenticated Sidebar Navigation
    # --------------------------------------------------------------------------
    lang_choice = st.sidebar.selectbox(
        tr["lang_label"],
        ["en", "hi", "te"],
        index=["en", "hi", "te"].index(lang),
        format_func=lambda x: {"en": "English", "hi": "हिंदी", "te": "తెలుగు"}[x],
    )
    if lang_choice != lang:
        st.session_state["ui_lang"] = lang_choice
        st.rerun()

    st.sidebar.markdown(
        f"""
        <div class="mb-auth-brand">
          <div class="mb-logo" style="width:36px;height:36px;font-size:17px;border-radius:10px;">✚</div>
          <div>
            <div style="font-size:13px;font-weight:800;color:#0f172a;line-height:1.2;">{tr['app_name']}</div>
            <div style="font-size:10px;font-weight:700;color:#0d9488;text-transform:uppercase;letter-spacing:.05em;">{user.role.value.replace('_', ' ')}</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.sidebar.caption(f"**{user.full_name}**")

    if user.role in (UserRole.PATIENT, UserRole.CAREGIVER):
        nav_options = [
            "Dashboard",
            "Medical Records & OCR",
            "Medical Timeline",
            "Lab Analytics",
            "AI Health Passport",
            "AI Assistant (EN/HI/TE)",
            "Medications & Safety",
            "Consent Center",
            "Emergency QR Card",
            "Family Health Vault",
            "Recovery Plan",
            "HL7 FHIR R4 / ABDM",
        ]
    elif user.role == UserRole.DOCTOR:
        nav_options = ["Doctor Portal", "Consent Center", "HL7 FHIR R4 / ABDM"]
    elif user.role == UserRole.HOSPITAL_ADMIN:
        nav_options = ["Hospital Portal", "Consent Center"]
    elif user.role == UserRole.LAB_STAFF:
        nav_options = ["Lab Portal"]
    elif user.role == UserRole.PHARMACIST:
        nav_options = ["Pharmacist Portal", "Consent Center"]
    else:
        nav_options = ["Platform Admin Portal"]

    page = st.sidebar.radio(tr["navigate"], nav_options, format_func=lambda opt: tr.get(opt, opt))

    if st.sidebar.button(tr["sign_out"], use_container_width=True):
        st.session_state.clear()
        st.rerun()

    patient = get_patient_for_user(db, user)
    if user.role == UserRole.CAREGIVER and not patient:
        lk = db.query(FamilyLink).filter(FamilyLink.caregiver_user_id == user.id, FamilyLink.status == "active").first()
        if lk:
            patient = db.query(Patient).filter(Patient.id == lk.patient_id).first()

    # --------------------------------------------------------------------------
    # PATIENT / CAREGIVER VIEWS
    # --------------------------------------------------------------------------
    if page == "Dashboard" and patient:
        expire_stale_consents(db)
        docs = db.query(MedicalDocument).filter(MedicalDocument.patient_id == patient.id, MedicalDocument.is_archived.is_(False)).all()
        meds = db.query(MedicationItem).filter(MedicationItem.patient_id == patient.id, MedicationItem.status == "active").all()
        allergies = db.query(Allergy).filter(Allergy.patient_id == patient.id).all()
        pending = db.query(ConsentRequest).filter(ConsentRequest.patient_id == patient.id, ConsentRequest.status == "pending").count()
        labs = db.query(LaboratoryResult).filter(LaboratoryResult.patient_id == patient.id).order_by(LaboratoryResult.measured_at.desc()).limit(8).all()
        audits = db.query(AuditLog).filter(AuditLog.patient_id == patient.id).order_by(AuditLog.created_at.desc()).limit(6).all()

        st.markdown(
            f"""<div class="hero-card">
              <div style="margin-bottom:8px;">
                <span class="pill">{patient.medical_id}</span>
                <span class="pill">{patient.blood_group or '—'} ({patient.blood_group_status.value})</span>
              </div>
              <h2 style="margin:4px 0 4px 0;color:#fff;font-weight:800;">{tr['welcome']}, {patient.full_name}</h2>
              <div style="font-size:13px;opacity:.92;">Emergency Contact: {patient.emergency_contact_name or '—'} {patient.emergency_contact_phone or ''}</div>
            </div>""",
            unsafe_allow_html=True,
        )

        c1, c2, c3, c4 = st.columns(4)
        c1.metric(tr["docs"], len(docs))
        c2.metric(tr["meds"], len(meds))
        c3.metric(tr["allergies"], len(allergies))
        c4.metric(tr["pending"], pending)

        left, right = st.columns([2, 1])
        with left:
            st.subheader(tr["recent_labs"])
            if labs:
                st.dataframe(
                    pd.DataFrame(
                        [
                            {
                                "Test": l.test_name,
                                "Value": f"{l.value_numeric} {l.unit or ''}",
                                "Reference": l.reference_range_text or "—",
                                "Hospital / Lab": l.source_hospital or "—",
                                "Date": l.measured_at.date().isoformat(),
                                "Status": l.verification_status.value,
                            }
                            for l in labs
                        ]
                    ),
                    use_container_width=True,
                    hide_index=True,
                )
        with right:
            st.subheader(tr["meds"])
            for m in meds:
                st.info(f"**{m.medicine_name} {m.dosage or ''}** — {m.frequency or ''} ({m.hospital_name or 'Recorded'})")
            if allergies:
                st.error("Allergies: " + ", ".join(a.substance for a in allergies))

        st.subheader(tr["audit_log"])
        if audits:
            st.dataframe(
                pd.DataFrame(
                    [
                        {"Time": a.created_at.strftime("%Y-%m-%d %H:%M"), "Actor": a.actor_name, "Role": a.actor_role, "Action": a.action, "Basis": a.auth_basis, "Outcome": a.outcome}
                        for a in audits
                    ]
                ),
                use_container_width=True,
                hide_index=True,
            )

    elif page == "Medical Records & OCR" and patient:
        st.header("Universal Medical Record Vault & OCR")
        with st.expander("Upload New Medical Record (PDF, JPG, PNG)", expanded=False):
            with st.form("upload_form"):
                up_file = st.file_uploader("Choose medical document", type=["pdf", "jpg", "jpeg", "png"])
                u_title = st.text_input("Document Title")
                u_cat = st.selectbox("Category", ["blood_test", "lab_report", "prescription", "discharge_summary", "mri_report", "ct_scan", "xray_report", "vaccination", "medical_bill", "insurance"])
                u_hosp = st.text_input("Hospital / Lab Name (optional)")
                u_date = st.date_input("Document Date", value=date.today())
                if st.form_submit_button("Validate, Scan & Run OCR", type="primary"):
                    if not up_file:
                        st.error("Please choose a file.")
                    else:
                        raw = up_file.read()
                        safe_name, mime, sha = validate_file_upload(up_file.name, up_file.type, raw)
                        scan_s, scan_d = scan_for_malware(raw)
                        if scan_s == "infected":
                            st.error(f"Blocked by security scan: {scan_d}")
                        else:
                            ext = ALLOWED_MIME_TYPES.get(mime, ".bin")
                            skey = build_storage_key(patient.id, ext)
                            get_storage().put_object(skey, raw, mime)
                            text, eng = extract_text_from_document(raw, mime)
                            extracted = extract_structured_medical_info(text, u_cat)
                            md = MedicalDocument(
                                patient_id=patient.id,
                                uploaded_by_user_id=user.id,
                                title=u_title or safe_name,
                                category=u_cat,
                                hospital_name=u_hosp or extracted.get("hospital_name"),
                                doctor_name=extracted.get("doctor_name"),
                                document_date=u_date,
                                original_filename=safe_name,
                                storage_key=skey,
                                mime_type=mime,
                                file_size_bytes=len(raw),
                                sha256_hash=sha,
                                malware_scan_status=scan_s,
                                ocr_status="review_required",
                                extracted_text=text,
                                extracted_data=extracted,
                                prompt_injection_flagged=extracted.get("prompt_injection_flagged", False),
                                extracted_summary=f"Extracted {len(extracted['lab_results'])} lab value(s) and {len(extracted['medications'])} medication(s).",
                                verification_status=VerificationStatus.PATIENT_REPORTED,
                            )
                            db.add(md)
                            db.commit()
                            st.success(f"Stored privately ({eng})! OCR summary: {md.extracted_summary}")
                            st.json(extracted)

        docs = db.query(MedicalDocument).filter(MedicalDocument.patient_id == patient.id, MedicalDocument.is_archived.is_(False)).order_by(MedicalDocument.created_at.desc()).all()
        for d in docs:
            with st.container(border=True):
                c1, c2 = st.columns([4, 1])
                with c1:
                    st.markdown(f"**{d.title}**  \n`{d.category}` • {d.hospital_name or 'Unspecified'} • {d.document_date or 'Date N/A'} • `{d.verification_status.value}` • v{d.version_number}")
                    if d.extracted_summary:
                        st.caption(d.extracted_summary)
                with c2:
                    try:
                        blob = get_storage().get_object(d.storage_key)
                        st.download_button("Download", blob, file_name=d.original_filename, mime=d.mime_type, key=f"dl_{d.id}")
                    except FileNotFoundError:
                        st.caption("Missing blob")

    elif page == "Medical Timeline" and patient:
        st.header("Chronological Medical Timeline")
        docs = db.query(MedicalDocument).filter(MedicalDocument.patient_id == patient.id, MedicalDocument.is_archived.is_(False)).all()
        encs = db.query(Encounter).filter(Encounter.patient_id == patient.id).all()
        rows = []
        for d in docs:
            rows.append({"Date": str(d.document_date or d.created_at.date()), "Type": d.category, "Title": d.title, "Hospital": d.hospital_name or "—", "Status": d.verification_status.value})
        for e in encs:
            rows.append({"Date": str(e.started_at.date()), "Type": e.encounter_type, "Title": e.chief_complaint or "Visit", "Hospital": e.hospital_name or "—", "Status": e.verification_status.value})
        rows.sort(key=lambda r: r["Date"], reverse=True)
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    elif page == "Lab Analytics" and patient:
        st.header("Laboratory Report Comparison & Trends")
        st.info("Values are plotted alongside reference ranges. Changes are not automatically interpreted as improvement or deterioration.")
        labs = db.query(LaboratoryResult).filter(LaboratoryResult.patient_id == patient.id).order_by(LaboratoryResult.measured_at.asc()).all()
        if not labs:
            st.warning("No lab values yet.")
        else:
            df = pd.DataFrame(
                [
                    {
                        "Test": l.test_name,
                        "Date": l.measured_at.date().isoformat(),
                        "Value": l.normalized_value if l.normalized_value is not None else l.value_numeric,
                        "Unit": l.normalized_unit or l.unit,
                        "Reference": l.reference_range_text or "—",
                        "Hospital": l.source_hospital or "—",
                        "Status": l.verification_status.value,
                    }
                    for l in labs
                ]
            )
            chosen = st.selectbox("Select Biomarker", sorted(df["Test"].unique()))
            sub = df[df["Test"] == chosen]
            chart = (
                alt.Chart(sub)
                .mark_line(point=True, color="#0d9488", strokeWidth=3)
                .encode(x="Date:O", y=alt.Y("Value:Q", scale=alt.Scale(zero=False)), tooltip=["Date", "Value", "Unit", "Hospital", "Reference"])
                .properties(height=320)
            )
            st.altair_chart(chart, use_container_width=True)
            st.dataframe(sub, use_container_width=True, hide_index=True)

    elif page == "AI Health Passport" and patient:
        st.header("Source-Linked AI Health Passport")
        if st.button("Regenerate Passport from Authorized Records", type="primary"):
            docs = db.query(MedicalDocument).filter(MedicalDocument.patient_id == patient.id).all()
            content, refs, prov = generate_health_passport_payload(
                patient=patient,
                documents=docs,
                conditions=db.query(Condition).filter(Condition.patient_id == patient.id).all(),
                allergies=db.query(Allergy).filter(Allergy.patient_id == patient.id).all(),
                medications=db.query(MedicationItem).filter(MedicationItem.patient_id == patient.id).all(),
                labs=db.query(LaboratoryResult).filter(LaboratoryResult.patient_id == patient.id).all(),
                procedures=db.query(Procedure).filter(Procedure.patient_id == patient.id).all(),
            )
            s = AISummary(patient_id=patient.id, generated_for_user_id=user.id, provider_used=prov, content=content)
            db.add(s)
            db.flush()
            for r in refs:
                db.add(AISourceReference(ai_summary_id=s.id, document_id=r.get("document_id"), section_name=r["section_name"], statement=r["statement"], excerpt=r.get("excerpt"), verification_status=r.get("verification_status", "ai_extracted")))
            db.commit()
            st.success("Passport regenerated!")

        latest = db.query(AISummary).filter(AISummary.patient_id == patient.id).order_by(AISummary.created_at.desc()).first()
        if latest:
            refs = db.query(AISourceReference).filter(AISourceReference.ai_summary_id == latest.id).all()
            content = latest.content or {}
            st.warning(content.get("safety_disclaimer", ""))
            pdf_bytes = generate_health_passport_pdf(
                content,
                [{"section_name": r.section_name, "statement": r.statement, "verification_status": r.verification_status} for r in refs],
                latest.verification_status,
            )
            st.download_button("Download Printable PDF", pdf_bytes, file_name=f"health_passport_{patient.medical_id}.pdf", mime="application/pdf")
            c1, c2 = st.columns(2)
            with c1:
                st.subheader("Conditions")
                for c in content.get("documented_conditions", []):
                    st.write(f"- **{c['name']}** ({c['status']}) — *Source: {c['source_title']}*")
                st.subheader("Current Medications")
                for m in content.get("current_medications", []):
                    st.write(f"- **{m['medicine_name']} {m.get('dosage','')}** — *Source: {m['source_title']}*")
            with c2:
                st.subheader("Allergies")
                for a in content.get("known_allergies", []):
                    st.error(f"**{a['substance']}** ({a['severity']}) — *Source: {a['source_title']}*")
                st.subheader(f"Source Citations ({len(refs)})")
                for r in refs[:8]:
                    st.caption(f"• [{r.section_name}] {r.statement}")

    elif page == "AI Assistant (EN/HI/TE)" and patient:
        st.header("Multilingual AI Healthcare Assistant")
        st.caption("Patient-isolated mock RAG • Source-cited • Prompt-injection protected • English, Hindi & Telugu")
        q = st.text_input("Ask about your records", placeholder="Compare my previous and recent blood test results")
        if st.button("Ask Assistant", type="primary") and q.strip():
            ans, cites, prov = answer_patient_question(
                question=q,
                language=lang,
                documents=db.query(MedicalDocument).filter(MedicalDocument.patient_id == patient.id).all(),
                medications=db.query(MedicationItem).filter(MedicationItem.patient_id == patient.id).all(),
                labs=db.query(LaboratoryResult).filter(LaboratoryResult.patient_id == patient.id).all(),
                allergies=db.query(Allergy).filter(Allergy.patient_id == patient.id).all(),
            )
            st.markdown(ans)
            if cites:
                st.subheader("Source Citations")
                for c in cites:
                    st.caption(f"• **{c['document_title']}** ({c.get('hospital_name','—')}, {c.get('document_date','—')})")

    elif page == "Medications & Safety" and patient:
        st.header("Prescription Safety & Medication Reconciliation")
        meds = db.query(MedicationItem).filter(MedicationItem.patient_id == patient.id).all()
        allergies = db.query(Allergy).filter(Allergy.patient_id == patient.id).all()
        safety = run_medication_reconciliation(meds, allergies)
        st.warning(safety["dataset_notice"])
        for al in safety["alerts"]:
            st.error(f"**{al['title']}**  \n{al['description']}")
        st.subheader("Recorded Medications")
        for m in meds:
            st.write(f"- **{m.medicine_name} {m.dosage or ''}** ({m.frequency or ''}) — `{m.hospital_name or 'Recorded'}` • Confirmed: `{m.patient_confirmed}`")

    elif page == "Consent Center":
        st.header("Patient-Controlled Consent Center")
        expire_stale_consents(db)
        if patient and user.role == UserRole.PATIENT:
            reqs = db.query(ConsentRequest).filter(ConsentRequest.patient_id == patient.id).order_by(ConsentRequest.created_at.desc()).all()
            grants = db.query(ConsentGrant).filter(ConsentGrant.patient_id == patient.id).order_by(ConsentGrant.created_at.desc()).all()
            st.subheader("Pending / Historical Requests")
            for r in reqs:
                with st.container(border=True):
                    st.write(f"**{r.requester_name}** ({r.requester_role}) — {r.purpose} | Status: `{r.status}` | Categories: `{r.requested_categories}`")
                    if r.status == "pending":
                        b1, b2 = st.columns(2)
                        if b1.button("Approve (72h)", key=f"ap_{r.id}"):
                            now = datetime.now(timezone.utc)
                            r.status = "approved"
                            r.decided_at = now
                            db.add(ConsentGrant(consent_request_id=r.id, patient_id=patient.id, grantee_user_id=r.requester_user_id, grantee_name=r.requester_name, grantee_role=r.requester_role, purpose=r.purpose, allowed_categories=r.requested_categories, starts_at=now, expires_at=now + timedelta(hours=72), status="active"))
                            db.commit()
                            st.rerun()
                        if b2.button("Reject", key=f"rj_{r.id}"):
                            r.status = "rejected"
                            db.commit()
                            st.rerun()
            st.subheader("Active & Historical Grants")
            for g in grants:
                with st.container(border=True):
                    st.write(f"**{g.grantee_name}** — `{g.status}` | Expires: `{g.expires_at}` | Scopes: `{g.allowed_categories}`")
                    if g.status == "active" and st.button("Revoke Immediately", key=f"rv_{g.id}"):
                        g.status = "revoked"
                        g.revoked_at = datetime.now(timezone.utc)
                        db.commit()
                        st.rerun()
        else:
            with st.form("req_consent"):
                mid = st.text_input("Patient Medical ID", value="MB-ANNY-2026")
                purp = st.text_input("Purpose", value="Clinical consultation review")
                cats = st.multiselect("Categories", ["blood_test", "lab_report", "prescription", "discharge_summary"], default=["blood_test"])
                if st.form_submit_button("Send Consent Request", type="primary"):
                    pat = db.query(Patient).filter(Patient.medical_id == mid.strip().upper()).first()
                    if not pat:
                        st.error("Patient not found.")
                    else:
                        db.add(ConsentRequest(patient_id=pat.id, requester_user_id=user.id, requester_name=user.full_name, requester_role=user.role.value, purpose=purp, requested_categories=cats, requested_duration_hours=72))
                        db.commit()
                        st.success("Consent request sent!")

    elif page == "Emergency QR Card" and patient:
        st.header("Emergency Medical QR Card")
        st.caption("Exposes ONLY minimal patient-approved emergency fields — never your full medical history.")
        allergies = [a.substance for a in db.query(Allergy).filter(Allergy.patient_id == patient.id).all()]
        conds = [c.name for c in db.query(Condition).filter(Condition.patient_id == patient.id, Condition.status == "active").all()]
        c1, c2 = st.columns([2, 1])
        with c1:
            st.error(f"### {patient.full_name}  \n**Medical ID:** `{patient.medical_id}`  \n**Blood Group:** `{patient.blood_group}`  \n**Allergies:** {', '.join(allergies) or 'None'}  \n**Conditions:** {', '.join(conds) or 'None'}  \n**Emergency Contact:** {patient.emergency_contact_name or '—'} ({patient.emergency_contact_phone or '—'})")
        with c2:
            active_tok = db.query(EmergencyAccessToken).filter(EmergencyAccessToken.patient_id == patient.id, EmergencyAccessToken.is_active.is_(True)).first()
            preview_str = active_tok.token_preview if active_tok else "NONE"
            img = qrcode.make(f"medibridge://emergency/{preview_str}")
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            st.image(buf.getvalue(), caption=f"QR Ref: {preview_str}", width=200)
            if st.button("Rotate QR Token"):
                if active_tok:
                    active_tok.is_active = False
                nt = generate_opaque_token(24)
                db.add(EmergencyAccessToken(patient_id=patient.id, token_hash=hash_token(nt), token_preview=f"EM-{nt[:6].upper()}", is_active=True))
                db.commit()
                st.rerun()

    elif page == "Family Health Vault":
        st.header("Family Health Vault")
        links = db.query(FamilyLink).filter(FamilyLink.caregiver_user_id == user.id, FamilyLink.status == "active").all()
        for lk in links:
            fp = db.query(Patient).filter(Patient.id == lk.patient_id).first()
            if fp:
                st.info(f"**{fp.full_name}** ({lk.relation}) — Medical ID: `{fp.medical_id}` • Blood: `{fp.blood_group or '—'}` • Minor Guardian: `{lk.is_guardian}`")

    elif page == "Recovery Plan" and patient:
        st.header("Post-Discharge Recovery Plan")
        for pl in db.query(RecoveryPlan).filter(RecoveryPlan.patient_id == patient.id).all():
            tasks = db.query(RecoveryTask).filter(RecoveryTask.plan_id == pl.id).all()
            done = sum(1 for t in tasks if t.is_completed)
            st.subheader(pl.title)
            st.progress(done / len(tasks) if tasks else 0.0)
            for tk in tasks:
                val = st.checkbox(f"{tk.title} ({tk.origin})", value=tk.is_completed, key=f"rt_{tk.id}")
                if val != tk.is_completed:
                    tk.is_completed = val
                    db.commit()
                    st.rerun()

    elif page == "HL7 FHIR R4 / ABDM" and patient:
        st.header("HL7 FHIR R4 & ABDM Sandbox Adapter")
        st.warning(abdm_adapter.get_status()["notice"])
        bundle = export_patient_fhir_bundle(
            patient=patient,
            documents=db.query(MedicalDocument).filter(MedicalDocument.patient_id == patient.id).all(),
            conditions=db.query(Condition).filter(Condition.patient_id == patient.id).all(),
            allergies=db.query(Allergy).filter(Allergy.patient_id == patient.id).all(),
            medications=db.query(MedicationItem).filter(MedicationItem.patient_id == patient.id).all(),
            labs=db.query(LaboratoryResult).filter(LaboratoryResult.patient_id == patient.id).all(),
            immunizations=db.query(Immunization).filter(Immunization.patient_id == patient.id).all(),
            encounters=db.query(Encounter).filter(Encounter.patient_id == patient.id).all(),
            consents=db.query(ConsentGrant).filter(ConsentGrant.patient_id == patient.id).all(),
            audits=db.query(AuditLog).filter(AuditLog.patient_id == patient.id).limit(20).all(),
            hospitals=db.query(Hospital).limit(10).all(),
            doctors=db.query(Doctor).limit(10).all(),
        )
        st.metric("Exported FHIR R4 Resources", bundle["total"])
        st.download_button("Download FHIR R4 Bundle JSON", json.dumps(bundle, indent=2), file_name=f"fhir_bundle_{patient.medical_id}.json", mime="application/json")

    # --------------------------------------------------------------------------
    # ROLE PORTALS
    # --------------------------------------------------------------------------
    elif page == "Doctor Portal":
        st.header("Doctor Portal — Consent-Gated Patient Access")
        expire_stale_consents(db)
        grants = db.query(ConsentGrant).filter(ConsentGrant.grantee_user_id == user.id, ConsentGrant.status == "active").all()
        if not grants:
            st.info("No active patient consent grants yet. Request access from Consent Center.")
        for g in grants:
            pat = db.query(Patient).filter(Patient.id == g.patient_id).first()
            if pat:
                with st.expander(f"{pat.full_name} ({pat.medical_id}) — Scope: {g.allowed_categories}"):
                    docs = db.query(MedicalDocument).filter(MedicalDocument.patient_id == pat.id).all()
                    allowed = [d for d in docs if not g.allowed_categories or d.category in g.allowed_categories]
                    for d in allowed:
                        st.write(f"- **{d.title}** (`{d.category}`, {d.hospital_name})")

    elif page == "Hospital Portal":
        st.header("Hospital Management Portal (Tenant-Isolated)")
        for h in db.query(Hospital).limit(1):
            st.metric("Hospital", h.name)
            st.write("Departments:", ", ".join(h.departments or []))

    elif page == "Lab Portal":
        st.header("Diagnostic Laboratory Portal")
        labs = db.query(Laboratory).all()
        for lb in labs:
            st.info(f"**{lb.name}** — Accreditation: `{lb.accreditation_number}` • Status: `{lb.verification_status}`")

    elif page == "Pharmacist Portal":
        st.header("Pharmacist Reconciliation Portal")
        st.warning("Synthetic drug-interaction dataset only. Request patient consent before viewing prescriptions.")

    elif page == "Platform Admin Portal":
        st.header("Platform Admin Portal (Least Privilege)")
        st.info("Platform administrators manage verification and system health WITHOUT unrestricted access to patient clinical records.")
        c1, c2, c3 = st.columns(3)
        c1.metric("Users", db.query(User).count())
        c2.metric("Patients", db.query(Patient).count())
        c3.metric("Hospitals", db.query(Hospital).count())
        st.subheader("Pending Doctor Verifications")
        for dr in db.query(Doctor).filter(Doctor.verification_status == "pending").all():
            with st.container(border=True):
                st.write(f"Doctor Reg: `{dr.registration_number}` — {dr.specialization}")
                if st.button("Approve Verification", key=f"vd_{dr.id}"):
                    dr.verification_status = "verified"
                    db.commit()
                    st.rerun()
finally:
    db.close()
