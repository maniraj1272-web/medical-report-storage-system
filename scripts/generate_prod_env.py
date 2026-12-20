"""
Generate a hardened .env.production file with cryptographically strong secrets.
Never prints secret values to stdout and never commits .env.production to git.
"""
from __future__ import annotations

import secrets
from pathlib import Path

from cryptography.fernet import Fernet


def generate(output_path: Path, domain: str = "https://your-domain.com") -> None:
    if output_path.exists():
        raise FileExistsError(f"{output_path} already exists. Move or delete it manually to regenerate.")

    content = f"""# Medical Report Storage System — Production Environment
# GENERATED LOCALLY — NEVER COMMIT THIS FILE TO VERSION CONTROL.

APP_NAME="Medical Report Storage System"
APP_ENV=production
APP_VERSION=1.0.0
DEBUG=false
DEMO_MODE=false
ALLOWED_ORIGINS={domain}

# Cryptographic secrets (unique per deployment)
JWT_SECRET_KEY={secrets.token_urlsafe(48)}
JWT_REFRESH_SECRET_KEY={secrets.token_urlsafe(48)}
FIELD_ENCRYPTION_KEY={Fernet.generate_key().decode("utf-8")}
ENCRYPT_STORED_FILES=true
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=20
REFRESH_TOKEN_EXPIRE_DAYS=7
RATE_LIMIT_REQUESTS_PER_MINUTE=120
EMERGENCY_QR_RATE_LIMIT_PER_MINUTE=10

# PostgreSQL
POSTGRES_USER=medibridge
POSTGRES_PASSWORD={secrets.token_urlsafe(32)}
POSTGRES_DB=medibridge
DATABASE_URL=postgresql+psycopg://medibridge:REPLACE_WITH_POSTGRES_PASSWORD@postgres:5432/medibridge

# Redis & Celery
REDIS_URL=redis://redis:6379/0
CELERY_BROKER_URL=redis://redis:6379/1
CELERY_RESULT_BACKEND=redis://redis:6379/2
ENABLE_IN_PROCESS_WORKER_FALLBACK=false

# Private S3 / MinIO Object Storage
STORAGE_BACKEND=s3
S3_ENDPOINT_URL=http://minio:9000
S3_ACCESS_KEY=mb_{secrets.token_hex(8)}
S3_SECRET_KEY={secrets.token_urlsafe(32)}
S3_BUCKET_NAME=medibridge-private-records
S3_REGION=ap-south-1

# Live ClamAV Malware Scanning (fail-closed)
CLAMAV_HOST=clamav
CLAMAV_PORT=3310
REQUIRE_CLAMAV=true

# AI & OCR (external LLM blocked until legally approved)
AI_PROVIDER=mock
ALLOW_EXTERNAL_AI_FOR_PHI=false
OCR_ENGINE=tesseract

# ABDM / ABHA (requires official NHA onboarding for production)
ABDM_MODE=mock

# Transactional SMTP Email (fill in provider credentials)
NOTIFICATION_EMAIL_MODE=smtp
SMTP_HOST=
SMTP_PORT=587
SMTP_USER=
SMTP_PASSWORD=
SMTP_FROM=no-reply@your-domain.com

# Grafana
GRAFANA_ADMIN_PASSWORD={secrets.token_urlsafe(24)}
"""
    # Ensure DATABASE_URL matches generated password cleanly
    pw_line = next(line for line in content.splitlines() if line.startswith("POSTGRES_PASSWORD="))
    pw = pw_line.split("=", 1)[1]
    content = content.replace("REPLACE_WITH_POSTGRES_PASSWORD", pw)

    output_path.write_text(content, encoding="utf-8")
    print(f"Created hardened production env file at {output_path} (update ALLOWED_ORIGINS and SMTP_* before launching).")


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    generate(root / ".env.production")
