from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.rate_limit import rate_limiter
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    decrypt_field,
    encrypt_field,
    generate_medical_id,
    generate_opaque_token,
    generate_totp_secret,
    get_totp_uri,
    hash_password,
    hash_token,
    utcnow,
    validate_password_strength,
    verify_password,
    verify_totp_code,
)
from app.models.governance import NotificationPreference
from app.models.identity import (
    Caregiver,
    Doctor,
    Hospital,
    HospitalStaff,
    Laboratory,
    LoginHistory,
    OneTimeActionToken,
    Patient,
    PatientIdentifier,
    Pharmacist,
    User,
    UserRole,
    UserSession,
)
from app.services.audit import log_audit, log_security_event, notify_user
from app.services.email_service import send_email
from app.services.dependencies import get_client_ip, get_current_session_id, get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: str = Field(..., min_length=2, max_length=200)
    phone: Optional[str] = None
    role: UserRole = UserRole.PATIENT
    preferred_language: str = "en"
    # Optional role-specific fields
    gender: Optional[str] = None
    date_of_birth: Optional[str] = None
    blood_group: Optional[str] = None
    registration_number: Optional[str] = None
    specialization: Optional[str] = None
    organization_name: Optional[str] = None
    city: Optional[str] = "Hyderabad"
    state: Optional[str] = "Telangana"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    totp_code: Optional[str] = None
    device_name: Optional[str] = "Web Browser"


class RefreshRequest(BaseModel):
    refresh_token: str


class MfaVerifyRequest(BaseModel):
    code: str


class PasswordResetRequest(BaseModel):
    email: EmailStr


class LanguageUpdateRequest(BaseModel):
    preferred_language: str


def serialize_user(db: Session, user: User) -> dict:
    patient_id = None
    medical_id = None
    doctor_id = None
    hospital_id = None
    laboratory_id = None

    if user.role == UserRole.PATIENT:
        p = db.query(Patient).filter(Patient.user_id == user.id).first()
        if p:
            patient_id = p.id
            medical_id = p.medical_id
    elif user.role == UserRole.DOCTOR:
        d = db.query(Doctor).filter(Doctor.user_id == user.id).first()
        if d:
            doctor_id = d.id
            hospital_id = d.hospital_id
    elif user.role == UserRole.HOSPITAL_ADMIN:
        hs = db.query(HospitalStaff).filter(HospitalStaff.user_id == user.id).first()
        if hs:
            hospital_id = hs.hospital_id
    elif user.role == UserRole.LAB_STAFF:
        lab = db.query(Laboratory).filter(Laboratory.admin_user_id == user.id).first()
        if lab:
            laboratory_id = lab.id

    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "phone": user.phone,
        "role": user.role.value,
        "is_active": user.is_active,
        "is_verified": user.is_verified,
        "email_verified": user.email_verified,
        "phone_verified": user.phone_verified,
        "mfa_enabled": user.mfa_enabled,
        "preferred_language": user.preferred_language,
        "patient_id": patient_id,
        "medical_id": medical_id,
        "doctor_id": doctor_id,
        "hospital_id": hospital_id,
        "laboratory_id": laboratory_id,
        "created_at": user.created_at.isoformat(),
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    ip = get_client_ip(request)
    rate_limiter.check(f"register:{ip}", max_requests=20, window_seconds=60)

    # Disallow self-registering as platform_admin
    if payload.role == UserRole.PLATFORM_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Platform administrator accounts cannot be self-registered.",
        )

    ok, err = validate_password_strength(payload.password)
    if not ok:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err)

    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")

    user = User(
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        phone=payload.phone,
        role=payload.role,
        is_active=True,
        is_verified=(payload.role == UserRole.PATIENT),
        email_verified=False,
        preferred_language=payload.preferred_language if payload.preferred_language in ("en", "hi", "te") else "en",
    )
    db.add(user)
    db.flush()

    db.add(NotificationPreference(user_id=user.id))

    if payload.role == UserRole.PATIENT:
        med_id = generate_medical_id()
        while db.query(Patient).filter(Patient.medical_id == med_id).first():
            med_id = generate_medical_id()

        dob = None
        if payload.date_of_birth:
            try:
                dob = datetime.fromisoformat(payload.date_of_birth).date()
            except ValueError:
                dob = None

        patient = Patient(
            user_id=user.id,
            medical_id=med_id,
            full_name=user.full_name,
            phone=user.phone,
            gender=payload.gender,
            date_of_birth=dob,
            blood_group=payload.blood_group,
            city=payload.city,
            state=payload.state,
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
                issuer="MediBridge",
            )
        )
    elif payload.role == UserRole.DOCTOR:
        reg_no = payload.registration_number or f"DEV-DOC-{user.id[:8].upper()}"
        doc = Doctor(
            user_id=user.id,
            registration_number=reg_no,
            specialization=payload.specialization or "General Medicine",
            verification_status="pending",
        )
        db.add(doc)
    elif payload.role == UserRole.HOSPITAL_ADMIN:
        reg_no = payload.registration_number or f"DEV-HOSP-{user.id[:8].upper()}"
        hosp = Hospital(
            name=payload.organization_name or f"{user.full_name} Hospital",
            registration_number=reg_no,
            city=payload.city or "Hyderabad",
            state=payload.state or "Telangana",
            email=user.email,
            phone=user.phone,
            departments=["General Medicine", "Cardiology", "Diagnostics"],
            verification_status="pending",
        )
        db.add(hosp)
        db.flush()
        db.add(HospitalStaff(hospital_id=hosp.id, user_id=user.id, staff_role="admin"))
    elif payload.role == UserRole.LAB_STAFF:
        acc_no = payload.registration_number or f"DEV-LAB-{user.id[:8].upper()}"
        lab = Laboratory(
            name=payload.organization_name or f"{user.full_name} Diagnostics",
            accreditation_number=acc_no,
            city=payload.city or "Hyderabad",
            state=payload.state or "Telangana",
            email=user.email,
            phone=user.phone,
            admin_user_id=user.id,
            verification_status="pending",
        )
        db.add(lab)
    elif payload.role == UserRole.CAREGIVER:
        db.add(Caregiver(user_id=user.id))
    elif payload.role == UserRole.PHARMACIST:
        lic = payload.registration_number or f"DEV-PHARM-{user.id[:8].upper()}"
        db.add(
            Pharmacist(
                user_id=user.id,
                license_number=lic,
                pharmacy_name=payload.organization_name or "MediBridge Partner Pharmacy (Dev)",
                verification_status="pending",
            )
        )

    log_audit(
        db,
        actor=user,
        action="auth.register",
        resource_type="user",
        resource_id=user.id,
        auth_basis="self",
        ip_address=ip,
        details={"role": user.role.value},
    )
    notify_user(
        db,
        user_id=user.id,
        title="Welcome to MediBridge",
        message="Your account has been created. Complete verification settings in your security panel.",
        category="security",
    )

    session_expires = utcnow() + timedelta(days=get_settings().REFRESH_TOKEN_EXPIRE_DAYS)
    session = UserSession(
        user_id=user.id,
        refresh_token_hash="pending",
        device_name="Initial Registration",
        user_agent=request.headers.get("User-Agent", "")[:490],
        ip_address=ip,
        expires_at=session_expires,
    )
    db.add(session)
    db.flush()

    access_token, _ = create_access_token(user.id, user.role.value, session.id)
    refresh_token, refresh_exp = create_refresh_token(user.id, session.id)
    session.refresh_token_hash = hash_token(refresh_token)
    session.expires_at = refresh_exp
    db.commit()

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": get_settings().ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        "user": serialize_user(db, user),
        "verification_notice": (
            "Development workflow: email/OTP verification tokens are logged server-side. "
            "Healthcare professionals and facilities start in 'pending' verification status."
        ),
    }


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    settings = get_settings()
    ip = get_client_ip(request)
    ua = request.headers.get("User-Agent", "")[:490]
    rate_limiter.check(f"login:{ip}", max_requests=40, window_seconds=60)

    email = payload.email.lower()
    user = db.query(User).filter(User.email == email).first()

    if not user:
        db.add(LoginHistory(email_attempted=email, success=False, failure_reason="invalid_credentials", ip_address=ip, user_agent=ua))
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    if user.locked_until:
        locked = user.locked_until if user.locked_until.tzinfo else user.locked_until.replace(tzinfo=timezone.utc)
        if locked > utcnow():
            db.add(LoginHistory(user_id=user.id, email_attempted=email, success=False, failure_reason="account_locked", ip_address=ip, user_agent=ua))
            db.commit()
            raise HTTPException(status_code=status.HTTP_423_LOCKED, detail="Account temporarily locked due to repeated failed attempts.")

    if not verify_password(payload.password, user.password_hash):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= settings.MAX_FAILED_LOGIN_ATTEMPTS:
            user.locked_until = utcnow() + timedelta(minutes=settings.LOGIN_LOCKOUT_MINUTES)
            log_security_event(
                db,
                event_type="repeated_failed_logins",
                severity="high",
                user_id=user.id,
                summary=f"Account locked after {user.failed_login_attempts} failed login attempts.",
                ip_address=ip,
            )
        db.add(LoginHistory(user_id=user.id, email_attempted=email, success=False, failure_reason="invalid_password", ip_address=ip, user_agent=ua))
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    if user.mfa_enabled:
        secret = decrypt_field(user.mfa_secret_encrypted)
        if not payload.totp_code or not verify_totp_code(secret or "", payload.totp_code):
            db.add(LoginHistory(user_id=user.id, email_attempted=email, success=False, failure_reason="mfa_required_or_invalid", ip_address=ip, user_agent=ua))
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="MFA_REQUIRED: Valid 6-digit authenticator code required.",
            )

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is deactivated.")

    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = utcnow()

    session = UserSession(
        user_id=user.id,
        refresh_token_hash="pending",
        device_name=payload.device_name or "Web Browser",
        user_agent=ua,
        ip_address=ip,
        expires_at=utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(session)
    db.flush()

    access_token, _ = create_access_token(user.id, user.role.value, session.id)
    refresh_token, refresh_exp = create_refresh_token(user.id, session.id)
    session.refresh_token_hash = hash_token(refresh_token)
    session.expires_at = refresh_exp

    db.add(LoginHistory(user_id=user.id, email_attempted=email, success=True, ip_address=ip, user_agent=ua))
    log_audit(db, actor=user, action="auth.login", resource_type="session", resource_id=session.id, auth_basis="self", ip_address=ip)
    db.commit()

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        "user": serialize_user(db, user),
    }


@router.post("/refresh")
def refresh_tokens(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        decoded = decode_refresh_token(payload.refresh_token)
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token.")

    session_id = decoded.get("sid")
    user_id = decoded.get("sub")
    session = (
        db.query(UserSession)
        .filter(UserSession.id == session_id, UserSession.user_id == user_id, UserSession.is_revoked.is_(False))
        .first()
    )
    if not session or session.refresh_token_hash != hash_token(payload.refresh_token):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token revoked or rotated.")

    user = db.query(User).filter(User.id == user_id, User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account unavailable.")

    access_token, _ = create_access_token(user.id, user.role.value, session.id)
    new_refresh, new_exp = create_refresh_token(user.id, session.id)
    session.refresh_token_hash = hash_token(new_refresh)
    session.expires_at = new_exp
    session.last_active_at = utcnow()
    db.commit()

    return {
        "access_token": access_token,
        "refresh_token": new_refresh,
        "token_type": "bearer",
        "expires_in": get_settings().ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        "user": serialize_user(db, user),
    }


@router.post("/logout")
def logout(
    session_id: str = Depends(get_current_session_id),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = db.query(UserSession).filter(UserSession.id == session_id, UserSession.user_id == user.id).first()
    if session:
        session.is_revoked = True
    log_audit(db, actor=user, action="auth.logout", resource_type="session", resource_id=session_id, auth_basis="self")
    db.commit()
    return {"message": "Logged out securely."}


@router.get("/me")
def get_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return serialize_user(db, user)


@router.patch("/me/language")
def update_language(payload: LanguageUpdateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.preferred_language not in ("en", "hi", "te"):
        raise HTTPException(status_code=400, detail="Unsupported language. Choose en, hi, or te.")
    user.preferred_language = payload.preferred_language
    db.commit()
    return {"preferred_language": user.preferred_language}


@router.get("/sessions")
def list_sessions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sessions = (
        db.query(UserSession)
        .filter(UserSession.user_id == user.id)
        .order_by(UserSession.created_at.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "id": s.id,
            "device_name": s.device_name,
            "ip_address": s.ip_address,
            "is_revoked": s.is_revoked,
            "created_at": s.created_at.isoformat(),
            "last_active_at": s.last_active_at.isoformat(),
        }
        for s in sessions
    ]


@router.delete("/sessions/{session_id}")
def revoke_session(session_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    session = db.query(UserSession).filter(UserSession.id == session_id, UserSession.user_id == user.id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    session.is_revoked = True
    log_audit(db, actor=user, action="auth.session_revoked", resource_type="session", resource_id=session_id, auth_basis="self")
    db.commit()
    return {"message": "Session revoked."}


@router.get("/login-history")
def get_login_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(LoginHistory)
        .filter(LoginHistory.user_id == user.id)
        .order_by(LoginHistory.created_at.desc())
        .limit(25)
        .all()
    )
    return [
        {
            "id": r.id,
            "success": r.success,
            "failure_reason": r.failure_reason,
            "ip_address": r.ip_address,
            "user_agent": r.user_agent,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/mfa/setup")
def mfa_setup(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    secret = generate_totp_secret()
    user.mfa_secret_encrypted = encrypt_field(secret)
    db.commit()
    return {
        "secret": secret,
        "provisioning_uri": get_totp_uri(secret, user.email),
        "message": "Scan with an authenticator app and call /auth/mfa/enable with the 6-digit code.",
    }


@router.post("/mfa/enable")
def mfa_enable(payload: MfaVerifyRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    secret = decrypt_field(user.mfa_secret_encrypted)
    if not secret or not verify_totp_code(secret, payload.code):
        raise HTTPException(status_code=400, detail="Invalid authenticator verification code.")
    user.mfa_enabled = True
    log_audit(db, actor=user, action="auth.mfa_enabled", resource_type="user", resource_id=user.id, auth_basis="self")
    db.commit()
    return {"mfa_enabled": True}


@router.post("/password-recovery/request")
def request_password_recovery(payload: PasswordResetRequest, db: Session = Depends(get_db)):
    # Always return a generic response to prevent email enumeration
    user = db.query(User).filter(User.email == payload.email.lower(), User.is_active.is_(True)).first()
    if user:
        raw_token = generate_opaque_token(32)
        db.add(
            OneTimeActionToken(
                user_id=user.id,
                purpose="password_reset",
                token_hash=hash_token(raw_token),
                expires_at=utcnow() + timedelta(minutes=30),
            )
        )
        log_audit(db, actor=user, action="auth.password_reset_requested", resource_type="user", resource_id=user.id, auth_basis="self")
        db.commit()
        send_email(
            to_address=user.email,
            subject="Medical Report Storage System — Password Recovery",
            body_text=f"Use this single-use token within 30 minutes to reset your password:\n\n{raw_token}\n\nIf you did not request this, ignore this message.",
        )
    return {
        "message": "If an account exists for that email, recovery instructions have been sent.",
        "mode": get_settings().NOTIFICATION_EMAIL_MODE,
    }


@router.post("/verify-email/simulate")
def simulate_email_verify(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not get_settings().DEMO_MODE:
        raise HTTPException(status_code=403, detail="Simulation endpoint disabled outside demo mode.")
    user.email_verified = True
    db.commit()
    return {"email_verified": True, "notice": "Simulated verification in development mode."}


@router.post("/mfa/disable")
def mfa_disable(payload: MfaVerifyRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    secret = decrypt_field(user.mfa_secret_encrypted)
    if not user.mfa_enabled or not secret or not verify_totp_code(secret, payload.code):
        raise HTTPException(status_code=400, detail="Valid authenticator code required to disable MFA.")
    user.mfa_enabled = False
    user.mfa_secret_encrypted = None
    log_audit(db, actor=user, action="auth.mfa_disabled", resource_type="user", resource_id=user.id, auth_basis="self")
    db.commit()
    return {"mfa_enabled": False}


class PhoneOtpConfirmPayload(BaseModel):
    otp_code: str = Field(..., min_length=4, max_length=8)


@router.post("/verify-phone/request")
def request_phone_otp(user: User = Depends(get_current_user)):
    """Phone OTP architecture hook (SMS gateway not configured in local dev)."""
    if not get_settings().DEMO_MODE:
        return {"sent": False, "notice": "Configure SMS gateway provider for production OTP delivery."}
    return {
        "sent": True,
        "mode": "development_mock_sms",
        "demo_hint": "Use code 123456 in demo mode only (no real SMS sent).",
    }


@router.post("/verify-phone/confirm")
def confirm_phone_otp(payload: PhoneOtpConfirmPayload, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not get_settings().DEMO_MODE:
        raise HTTPException(status_code=403, detail="Simulated OTP disabled outside demo mode.")
    if payload.otp_code != "123456":
        raise HTTPException(status_code=400, detail="Invalid OTP code.")
    user.phone_verified = True
    log_audit(db, actor=user, action="auth.phone_verified_mock", resource_type="user", resource_id=user.id, auth_basis="self")
    db.commit()
    return {"phone_verified": True, "mode": "development_mock_sms"}


class PasswordRecoveryConfirmPayload(BaseModel):
    token: str
    new_password: str


@router.post("/password-recovery/confirm")
def confirm_password_recovery(payload: PasswordRecoveryConfirmPayload, db: Session = Depends(get_db)):
    ok, err = validate_password_strength(payload.new_password)
    if not ok:
        raise HTTPException(status_code=400, detail=err)

    tok_hash = hash_token(payload.token.strip())
    rec = (
        db.query(OneTimeActionToken)
        .filter(OneTimeActionToken.token_hash == tok_hash, OneTimeActionToken.purpose == "password_reset")
        .first()
    )
    if not rec or rec.used_at is not None:
        raise HTTPException(status_code=400, detail="Invalid or already-used recovery token.")
    exp = rec.expires_at if rec.expires_at.tzinfo else rec.expires_at.replace(tzinfo=timezone.utc)
    if exp <= utcnow():
        raise HTTPException(status_code=400, detail="Recovery token has expired.")

    user = db.query(User).filter(User.id == rec.user_id, User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(status_code=400, detail="Account unavailable.")

    user.password_hash = hash_password(payload.new_password)
    user.failed_login_attempts = 0
    user.locked_until = None
    rec.used_at = utcnow()
    # Revoke all existing sessions on password reset
    db.query(UserSession).filter(UserSession.user_id == user.id).update({"is_revoked": True})
    log_audit(db, actor=user, action="auth.password_reset_completed", resource_type="user", resource_id=user.id, auth_basis="reset_token")
    db.commit()
    return {"reset": True, "message": "Password updated and all prior sessions revoked."}


@router.post("/verify-email/request")
def request_email_verification(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    raw_token = generate_opaque_token(32)
    db.add(
        OneTimeActionToken(
            user_id=user.id,
            purpose="email_verify",
            token_hash=hash_token(raw_token),
            expires_at=utcnow() + timedelta(hours=24),
        )
    )
    db.commit()
    send_email(
        to_address=user.email,
        subject="Medical Report Storage System — Verify Your Email",
        body_text=f"Use this single-use verification token within 24 hours:\n\n{raw_token}",
    )
    return {"sent": True, "mode": get_settings().NOTIFICATION_EMAIL_MODE}


@router.post("/verify-email/confirm")
def confirm_email_verification(token: str, db: Session = Depends(get_db)):
    rec = (
        db.query(OneTimeActionToken)
        .filter(OneTimeActionToken.token_hash == hash_token(token.strip()), OneTimeActionToken.purpose == "email_verify")
        .first()
    )
    if not rec or rec.used_at is not None:
        raise HTTPException(status_code=400, detail="Invalid or already-used verification token.")
    exp = rec.expires_at if rec.expires_at.tzinfo else rec.expires_at.replace(tzinfo=timezone.utc)
    if exp <= utcnow():
        raise HTTPException(status_code=400, detail="Verification token expired.")
    user = db.query(User).filter(User.id == rec.user_id).first()
    if user:
        user.email_verified = True
        rec.used_at = utcnow()
        log_audit(db, actor=user, action="auth.email_verified", resource_type="user", resource_id=user.id, auth_basis="verify_token")
        db.commit()
    return {"email_verified": True}
