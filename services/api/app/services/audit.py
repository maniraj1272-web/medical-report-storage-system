from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.models.governance import AuditLog, Notification, SecurityEvent
from app.models.identity import User


def log_audit(
    db: Session,
    *,
    action: str,
    resource_type: str,
    actor: Optional[User] = None,
    patient_id: Optional[str] = None,
    resource_id: Optional[str] = None,
    purpose: Optional[str] = None,
    auth_basis: Optional[str] = None,
    outcome: str = "allowed",
    ip_address: Optional[str] = None,
    details: Optional[dict] = None,
) -> AuditLog:
    entry = AuditLog(
        actor_user_id=actor.id if actor else None,
        actor_name=actor.full_name if actor else "System/Public",
        actor_role=actor.role.value if actor else "anonymous",
        patient_id=patient_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        purpose=purpose,
        auth_basis=auth_basis,
        outcome=outcome,
        ip_address=ip_address,
        details=details or {},
    )
    db.add(entry)
    db.flush()
    return entry


def log_security_event(
    db: Session,
    *,
    event_type: str,
    summary: str,
    severity: str = "medium",
    user_id: Optional[str] = None,
    patient_id: Optional[str] = None,
    ip_address: Optional[str] = None,
) -> SecurityEvent:
    ev = SecurityEvent(
        event_type=event_type,
        severity=severity,
        user_id=user_id,
        patient_id=patient_id,
        summary=summary,
        ip_address=ip_address,
    )
    db.add(ev)
    db.flush()
    return ev


def notify_user(
    db: Session,
    *,
    user_id: str,
    title: str,
    message: str,
    category: str = "general",
    action_url: Optional[str] = None,
    channel: str = "in_app",
) -> Notification:
    """Create a PHI-minimized notification (no sensitive diagnoses or lab values)."""
    n = Notification(
        user_id=user_id,
        category=category,
        title=title,
        message=message,
        action_url=action_url,
        channel=channel,
    )
    db.add(n)
    db.flush()
    return n
