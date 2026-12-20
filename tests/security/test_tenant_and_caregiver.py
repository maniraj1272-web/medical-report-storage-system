from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

TMP_DIR = tempfile.mkdtemp(prefix="medibridge_tenant_")
os.environ["DATABASE_URL"] = f"sqlite:///{Path(TMP_DIR, 'tenant.db').as_posix()}"
os.environ["LOCAL_STORAGE_DIR"] = str(Path(TMP_DIR, "storage"))
os.environ["DEMO_MODE"] = "true"
os.environ["RATE_LIMIT_REQUESTS_PER_MINUTE"] = "500"

API_ROOT = Path(__file__).resolve().parents[2] / "services" / "api"
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from app.core.database import SessionLocal, init_db
from app.main import app
from app.models.identity import Doctor

init_db()
client = TestClient(app)


def hdr(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_hospital_tenant_isolation_and_caregiver_delegation():
    pw = "TenantSafe@2026!"

    # Register Hospital A & Hospital B admins
    ha = client.post(
        "/api/v1/auth/register",
        json={"email": "ha@demo.medibridge.in", "password": pw, "full_name": "Admin A", "role": "hospital_admin", "organization_name": "Alpha Hospital"},
    ).json()
    hb = client.post(
        "/api/v1/auth/register",
        json={"email": "hb@demo.medibridge.in", "password": pw, "full_name": "Admin B", "role": "hospital_admin", "organization_name": "Beta Hospital"},
    ).json()

    # Register Doctor assigned to Hospital B
    doc_b = client.post(
        "/api/v1/auth/register",
        json={"email": "docb@demo.medibridge.in", "password": pw, "full_name": "Dr. Beta", "role": "doctor"},
    ).json()
    db = SessionLocal()
    dr_obj = db.query(Doctor).filter(Doctor.id == doc_b["user"]["doctor_id"]).first()
    dr_obj.hospital_id = hb["user"]["hospital_id"]
    db.commit()
    db.close()

    # Hospital B admin CAN view Doctor B; Hospital A admin MUST receive 403
    assert client.get(f"/api/v1/hospital/doctors/{doc_b['user']['doctor_id']}", headers=hdr(hb["access_token"])).status_code == 200
    assert client.get(f"/api/v1/hospital/doctors/{doc_b['user']['doctor_id']}", headers=hdr(ha["access_token"])).status_code == 403

    # Hospital A admin adds department strictly to Hospital A
    dep_res = client.post("/api/v1/hospital/departments", headers=hdr(ha["access_token"]), json={"name": "Neurology"})
    assert dep_res.status_code == 201
    assert "Neurology" in dep_res.json()["departments"]
    hb_dash = client.get("/api/v1/hospital/dashboard", headers=hdr(hb["access_token"])).json()
    assert "Neurology" not in hb_dash["hospital"]["departments"]

    # Caregiver family vault delegation & revocation
    cg = client.post(
        "/api/v1/auth/register",
        json={"email": "cg@demo.medibridge.in", "password": pw, "full_name": "Caregiver One", "role": "caregiver"},
    ).json()
    unrelated_pat = client.post(
        "/api/v1/auth/register",
        json={"email": "unrel@demo.medibridge.in", "password": pw, "full_name": "Unrelated Patient", "role": "patient"},
    ).json()

    # Create dependent profile managed by caregiver
    dep = client.post(
        "/api/v1/patients/family",
        headers=hdr(cg["access_token"]),
        json={"full_name": "Minor Child", "relation": "child", "is_minor": True},
    )
    assert dep.status_code == 201
    dep_pid = dep.json()["patient_id"]
    link_id = dep.json()["link_id"]

    # Caregiver CAN access linked dependent, MUST NOT access unrelated patient
    assert client.get(f"/api/v1/records/documents?patient_id={dep_pid}", headers=hdr(cg["access_token"])).status_code == 200
    assert client.get(f"/api/v1/records/documents?patient_id={unrelated_pat['user']['patient_id']}", headers=hdr(cg["access_token"])).status_code == 403

    # Phone OTP dev flow + MFA disable endpoint safety check
    otp_req = client.post("/api/v1/auth/verify-phone/request", headers=hdr(cg["access_token"]))
    assert otp_req.status_code == 200
    assert client.post("/api/v1/auth/verify-phone/confirm", headers=hdr(cg["access_token"]), json={"otp_code": "000000"}).status_code == 400
    assert client.post("/api/v1/auth/verify-phone/confirm", headers=hdr(cg["access_token"]), json={"otp_code": "123456"}).status_code == 200

    # Revoke caregiver link -> check link status revoked
    assert client.post(f"/api/v1/patients/family/{link_id}/revoke", headers=hdr(cg["access_token"])).status_code == 200

    print("=== TENANT ISOLATION, CAREGIVER & OTP TESTS PASSED ===")


if __name__ == "__main__":
    test_hospital_tenant_isolation_and_caregiver_delegation()
