from __future__ import annotations

import os
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

TMP_DIR = tempfile.mkdtemp(prefix="medibridge_prod_")
os.environ["DATABASE_URL"] = f"sqlite:///{Path(TMP_DIR, 'prod_test.db').as_posix()}"
os.environ["LOCAL_STORAGE_DIR"] = str(Path(TMP_DIR, "enc_storage"))
os.environ["ENCRYPT_STORED_FILES"] = "true"
os.environ["FIELD_ENCRYPTION_KEY"] = Fernet.generate_key().decode("utf-8")
os.environ["DEMO_MODE"] = "true"
os.environ["RATE_LIMIT_REQUESTS_PER_MINUTE"] = "500"

API_ROOT = Path(__file__).resolve().parents[2] / "services" / "api"
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from app.core.config import Settings, get_settings
from app.core.database import SessionLocal, init_db
from app.core.security import generate_opaque_token, hash_token, utcnow
from app.core.storage import ENCRYPTED_ENVELOPE_MAGIC, LocalPrivateStorage, scan_for_malware
from app.main import app
from app.models.identity import OneTimeActionToken, User

init_db()
client = TestClient(app)


def test_encrypted_storage_at_rest():
    st = LocalPrivateStorage(str(Path(TMP_DIR, "enc_storage")))
    raw_pdf = b"%PDF-1.4 Sensitive Patient Report Content"
    st.put_object("patients/p1/test.pdf", raw_pdf, "application/pdf")

    on_disk = (Path(TMP_DIR, "enc_storage") / "patients/p1/test.pdf").read_bytes()
    assert on_disk.startswith(ENCRYPTED_ENVELOPE_MAGIC)
    assert b"%PDF-1.4" not in on_disk
    assert b"Sensitive Patient" not in on_disk

    decrypted = st.get_object("patients/p1/test.pdf")
    assert decrypted == raw_pdf


def test_security_headers_and_request_id():
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.headers.get("x-request-id")
    assert "default-src 'self'" in r.headers.get("content-security-policy", "")
    assert r.headers.get("x-content-type-options") == "nosniff"
    assert r.headers.get("x-frame-options") == "DENY"


def test_production_startup_guardrails():
    bad = Settings(
        APP_ENV="production",
        DEMO_MODE=True,
        DATABASE_URL="sqlite:///./bad.db",
        JWT_SECRET_KEY="short",
        JWT_REFRESH_SECRET_KEY="short",
        FIELD_ENCRYPTION_KEY="CHANGE_ME",
        ALLOWED_ORIGINS="*",
    )
    try:
        bad.validate_production_readiness()
        raise AssertionError("Expected production guardrail to fail on insecure defaults")
    except RuntimeError as exc:
        msg = str(exc)
        assert "DEMO_MODE" in msg
        assert "PostgreSQL" in msg
        assert "FIELD_ENCRYPTION_KEY" in msg
        assert "wildcard" in msg

    good = Settings(
        APP_ENV="production",
        DEMO_MODE=False,
        DATABASE_URL="postgresql+psycopg://mb:strong@postgres:5432/mb",
        JWT_SECRET_KEY="A" * 48,
        JWT_REFRESH_SECRET_KEY="B" * 48,
        FIELD_ENCRYPTION_KEY=Fernet.generate_key().decode("utf-8"),
        ALLOWED_ORIGINS="https://app.example.com",
    )
    good.validate_production_readiness()


def test_clamav_fail_closed_when_required():
    settings = get_settings()
    orig_host, orig_port, orig_req = settings.CLAMAV_HOST, settings.CLAMAV_PORT, settings.REQUIRE_CLAMAV
    try:
        settings.CLAMAV_HOST = "127.0.0.1"
        settings.CLAMAV_PORT = 19999  # unreachable
        settings.REQUIRE_CLAMAV = True
        status, detail = scan_for_malware(b"%PDF-1.4 sample")
        assert status == "infected" and "Fail-closed" in detail
    finally:
        settings.CLAMAV_HOST, settings.CLAMAV_PORT, settings.REQUIRE_CLAMAV = orig_host, orig_port, orig_req


def test_real_single_use_password_reset_and_email_verify():
    pw1 = "OldStrongPass@2026!"
    pw2 = "NewStrongPass@2027!"
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "reset.user@demo.medibridge.in", "password": pw1, "full_name": "Reset User"},
    )
    assert reg.status_code == 201
    old_access = reg.json()["access_token"]
    uid = reg.json()["user"]["id"]

    # Insert known raw reset token hashed in DB (simulating email receipt)
    db = SessionLocal()
    raw_reset = generate_opaque_token(24)
    raw_verify = generate_opaque_token(24)
    db.add(OneTimeActionToken(user_id=uid, purpose="password_reset", token_hash=hash_token(raw_reset), expires_at=utcnow() + timedelta(minutes=30)))
    db.add(OneTimeActionToken(user_id=uid, purpose="email_verify", token_hash=hash_token(raw_verify), expires_at=utcnow() + timedelta(hours=24)))
    db.commit()
    db.close()

    # Email verify token works once, fails on reuse
    assert client.post(f"/api/v1/auth/verify-email/confirm?token={raw_verify}").status_code == 200
    assert client.post(f"/api/v1/auth/verify-email/confirm?token={raw_verify}").status_code == 400

    # Password reset works once, revokes old session, fails old password, works new password, rejects reuse
    res = client.post("/api/v1/auth/password-recovery/confirm", json={"token": raw_reset, "new_password": pw2})
    assert res.status_code == 200
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {old_access}"}).status_code == 401
    assert client.post("/api/v1/auth/login", json={"email": "reset.user@demo.medibridge.in", "password": pw1}).status_code == 401
    assert client.post("/api/v1/auth/login", json={"email": "reset.user@demo.medibridge.in", "password": pw2}).status_code == 200
    assert client.post("/api/v1/auth/password-recovery/confirm", json={"token": raw_reset, "new_password": pw1}).status_code == 400

    db = SessionLocal()
    u = db.query(User).filter(User.id == uid).first()
    assert u.email_verified is True
    db.close()


if __name__ == "__main__":
    test_encrypted_storage_at_rest()
    test_security_headers_and_request_id()
    test_production_startup_guardrails()
    test_clamav_fail_closed_when_required()
    test_real_single_use_password_reset_and_email_verify()
    print("=== ALL PRODUCTION HARDENING TESTS PASSED ===")
