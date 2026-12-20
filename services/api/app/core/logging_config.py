from __future__ import annotations

import hashlib
import logging
import re
from typing import Any

from pythonjsonlogger import jsonlogger

SENSITIVE_KEY_PATTERN = re.compile(
    r"(password|passwd|secret|token|authorization|cookie|api_key|totp|otp|abha_number|refresh_token)",
    re.IGNORECASE,
)


class RedactingJsonFormatter(jsonlogger.JsonFormatter):
    def process_log_record(self, log_record: dict[str, Any]) -> dict[str, Any]:
        for key in list(log_record.keys()):
            if SENSITIVE_KEY_PATTERN.search(key):
                log_record[key] = "[REDACTED]"
            elif isinstance(log_record[key], str):
                # Redact Bearer tokens if accidentally logged in message strings
                log_record[key] = re.sub(
                    r"Bearer\s+[A-Za-z0-9\-_\.]+",
                    "Bearer [REDACTED]",
                    log_record[key],
                )
        return super().process_log_record(log_record)


def configure_logging() -> None:
    root = logging.getLogger()
    if root.handlers:
        return
    handler = logging.StreamHandler()
    formatter = RedactingJsonFormatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    handler.setFormatter(formatter)
    root.addHandler(handler)
    root.setLevel(logging.INFO)


def hash_ip_for_analytics(ip: str | None) -> str:
    if not ip:
        return "unknown"
    return hashlib.sha256(ip.encode("utf-8")).hexdigest()[:16]
