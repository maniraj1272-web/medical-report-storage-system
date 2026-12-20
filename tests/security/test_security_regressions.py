from __future__ import annotations

import io
import os
import sys
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

TMP_DIR = tempfile.mkdtemp(prefix="medibridge_sec_")
os.environ["DATABASE_URL"] = f"sqlite:///{Path(TMP_DIR, 'sec.db').as_posix()}"
os.environ["LOCAL_STORAGE_DIR"] = str(Path(TMP_DIR, "storage"))
os.environ["DEMO_MODE"] = "true"
os.environ["RATE_LIMIT_REQUESTS_PER_MINUTE"] = "500"
os.environ["EMERGENCY_QR_RATE_LIMIT_PER_MINUTE"] = "4"

API_ROOT = Path(__file__).resolve().parents[2] / "services" / "api"
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from app.core.database import init_db
from app.core.rate_limit import rate_limiter
from app.core.storage import LocalPrivateStorage
from app.main import app

init_db()
client = TestClient(app)


def make_pdf(text: str) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    c.drawString(50, 750, text)
    c.save()
    return buf.getvalue()


def test_security_regressions():
    pw = "SecStrong@2026!"
    rate_limiter.reset()

    # 1. Reject weak passwords
    weak = client.post(
        "/api/v1/auth/register",
        json={"email": "weak@demo.medibridge.in", "password": "password", "full_name": "Weak User"},
    )
    assert weak.status_code == 400

    # 2. Register patient + login
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "sec.pat@demo.medibridge.in", "password": pw, "full_name": "Sec Patient", "role": "patient"},
    )
    assert reg.status_code == 201
    access1 = reg.json()["access_token"]
    refresh1 = reg.json()["refresh_token"]
    hdr1 = {"Authorization": f"Bearer {access1}"}

    # 3. Refresh token rotation invalidates old refresh token
    ref = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh1})
    assert ref.status_code == 200
    reused = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh1})
    assert reused.status_code == 401

    # 4. Logout / session revocation immediately invalidates access token
    assert client.post("/api/v1/auth/logout", headers=hdr1).status_code == 200
    assert client.get("/api/v1/auth/me", headers=hdr1).status_code == 401

    # 5. Brute-force lockout after 5 failed logins
    for _ in range(5):
        r = client.post("/api/v1/auth/login", json={"email": "sec.pat@demo.medibridge.in", "password": "WrongPassword1!"})
        assert r.status_code == 401
    locked = client.post("/api/v1/auth/login", json={"email": "sec.pat@demo.medibridge.in", "password": pw})
    assert locked.status_code == 423

    # 6. Storage path traversal blocked
    st = LocalPrivateStorage(str(Path(TMP_DIR, "traversal_test")))
    for bad_key in ("../secret.txt", "/etc/passwd", "patients/../../escape.pdf"):
        try:
            st.put_object(bad_key, b"x", "text/plain")
            raise AssertionError(f"Traversal key allowed: {bad_key}")
        except ValueError:
            pass

    # 7. Emergency QR rate limit enforces HTTP 429
    reg2 = client.post(
        "/api/v1/auth/register",
        json={"email": "sec.qr@demo.medibridge.in", "password": pw, "full_name": "QR Patient", "role": "patient", "blood_group": "A+"},
    )
    hdr2 = {"Authorization": f"Bearer {reg2.json()['access_token']}"}
    qr_tok = client.post("/api/v1/emergency/qr/generate", headers=hdr2).json()["qr_token"]
    for _ in range(4):
        assert client.get(f"/api/v1/emergency/scan/{qr_tok}").status_code == 200
    assert client.get(f"/api/v1/emergency/scan/{qr_tok}").status_code == 429

    # 8. Document versioning, archive, Health Passport PDF, Expense PDF, and FHIR import
    pdf1 = make_pdf("Patient Name: QR Patient HbA1c: 6.1 %")
    up = client.post(
        "/api/v1/records/documents/upload",
        headers=hdr2,
        files={"file": ("v1.pdf", pdf1, "application/pdf")},
        data={"title": "Versioned Lab", "category": "blood_test"},
    )
    assert up.status_code == 201
    doc_id = up.json()["document"]["id"]

    pdf2 = make_pdf("Patient Name: QR Patient HbA1c: 5.8 % Revised")
    ver = client.post(
        f"/api/v1/records/documents/{doc_id}/versions",
        headers=hdr2,
        files={"file": ("v2.pdf", pdf2, "application/pdf")},
        data={"change_note": "Lab stamp correction"},
    )
    assert ver.status_code == 201
    assert ver.json()["version_number"] == 2

    # Archive non-destructively -> disappears from active list but record metadata retained
    arch = client.post(f"/api/v1/records/documents/{doc_id}/archive", headers=hdr2)
    assert arch.status_code == 200
    assert client.get("/api/v1/records/documents", headers=hdr2).json() == []

    # Generate & export AI Health Passport PDF
    hp = client.post("/api/v1/ai/health-passport/generate", headers=hdr2)
    assert hp.status_code == 200
    hp_pdf = client.get(f"/api/v1/ai/health-passport/{hp.json()['id']}/pdf", headers=hdr2)
    assert hp_pdf.status_code == 200
    assert hp_pdf.headers["content-type"] == "application/pdf"
    assert hp_pdf.content.startswith(b"%PDF-")

    # Add insurance + expense + PDF export
    assert client.post(
        "/api/v1/patients/insurance",
        headers=hdr2,
        json={"provider_name": "Demo Insurer", "policy_number_last4": "9988", "sum_insured_inr": 500000},
    ).status_code == 201
    assert client.post(
        "/api/v1/patients/expenses",
        headers=hdr2,
        json={"category": "diagnostic", "provider_name": "Kaveri Lab", "description": "Blood Panel", "amount_inr": 1500, "expense_date": "2026-12-20"},
    ).status_code == 201
    exp_pdf = client.get("/api/v1/patients/expenses/pdf", headers=hdr2)
    assert exp_pdf.status_code == 200
    assert exp_pdf.content.startswith(b"%PDF-")

    # FHIR R4 non-destructive import
    sample_bundle = {
        "resourceType": "Bundle",
        "type": "collection",
        "entry": [
            {"resource": {"resourceType": "Observation", "code": {"text": "Hemoglobin"}, "valueQuantity": {"value": 13.4, "unit": "g/dL"}}},
            {"resource": {"resourceType": "Condition", "code": {"text": "Mild Vitamin D Deficiency"}}},
            {"resource": {"resourceType": "AllergyIntolerance", "criticality": "high", "code": {"text": "Sulfa"}}},
        ],
    }
    imp = client.post("/api/v1/fhir/import", headers=hdr2, json=sample_bundle)
    assert imp.status_code == 201
    assert imp.json()["imported"] == {"observations": 1, "conditions": 1, "allergies": 1}

    print("=== ALL SECURITY REGRESSION & NEW FEATURE TESTS PASSED ===")


if __name__ == "__main__":
    test_security_regressions()
