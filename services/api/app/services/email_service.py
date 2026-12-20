from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from app.core.config import get_settings

logger = logging.getLogger("medibridge.email")


def send_email(*, to_address: str, subject: str, body_text: str) -> bool:
    """
    Send a PHI-minimized transactional email.
    Uses real STARTTLS SMTP when NOTIFICATION_EMAIL_MODE=smtp and SMTP_HOST is configured;
    otherwise logs safely without leaking tokens in production logs.
    """
    settings = get_settings()
    if settings.NOTIFICATION_EMAIL_MODE.lower() == "smtp" and settings.SMTP_HOST:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = settings.SMTP_FROM
        msg["To"] = to_address
        msg.set_content(body_text)
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
            server.starttls()
            if settings.SMTP_USER and settings.SMTP_PASSWORD:
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
        return True

    logger.info("Email queued via console adapter", extra={"subject": subject, "recipient_domain": to_address.split("@")[-1]})
    return False
