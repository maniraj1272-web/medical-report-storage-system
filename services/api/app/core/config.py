from __future__ import annotations

import os
import secrets
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).resolve().parents[3] / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Medical Report Storage System"
    APP_ENV: str = "development"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    DEMO_MODE: bool = True

    ALLOWED_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000,http://localhost:8081"

    # Security keys (ephemeral random fallback only in dev/test; prod MUST set env vars)
    JWT_SECRET_KEY: str = ""
    JWT_REFRESH_SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    FIELD_ENCRYPTION_KEY: str = ""
    ENCRYPT_STORED_FILES: bool = False
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 180
    EMERGENCY_QR_RATE_LIMIT_PER_MINUTE: int = 12
    MAX_FAILED_LOGIN_ATTEMPTS: int = 5
    LOGIN_LOCKOUT_MINUTES: int = 15

    # Malware scanning (ClamAV daemon in production)
    CLAMAV_HOST: str = ""
    CLAMAV_PORT: int = 3310
    REQUIRE_CLAMAV: bool = False

    # Database
    DATABASE_URL: str = f"sqlite:///{(Path(__file__).resolve().parents[2] / 'medibridge_dev.db').as_posix()}"

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def normalize_database_url(cls, v: str) -> str:
        if isinstance(v, str):
            if v.startswith("postgres://"):
                return "postgresql+psycopg://" + v[len("postgres://") :]
            if v.startswith("postgresql://"):
                return "postgresql+psycopg://" + v[len("postgresql://") :]
        return v

    # Redis & Celery
    REDIS_URL: str = ""
    CELERY_BROKER_URL: str = ""
    CELERY_RESULT_BACKEND: str = ""
    ENABLE_IN_PROCESS_WORKER_FALLBACK: bool = True

    # Private Object Storage
    STORAGE_BACKEND: str = "local"  # local | s3
    S3_ENDPOINT_URL: str = ""
    S3_ACCESS_KEY: str = ""
    S3_SECRET_KEY: str = ""
    S3_BUCKET_NAME: str = "medibridge-private-records"
    S3_REGION: str = "ap-south-1"
    LOCAL_STORAGE_DIR: str = str(Path(__file__).resolve().parents[2] / "private_storage")
    MAX_UPLOAD_SIZE_MB: int = 25

    # AI & OCR
    AI_PROVIDER: str = "mock"  # mock | gemini | openai | local
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    LOCAL_LLM_BASE_URL: str = "http://localhost:11434"
    LOCAL_LLM_MODEL: str = "llama3.2"
    OCR_ENGINE: str = "auto"
    ALLOW_EXTERNAL_AI_FOR_PHI: bool = False

    # ABDM / ABHA Sandbox
    ABDM_MODE: str = "mock"  # mock | sandbox
    ABDM_BASE_URL: str = "https://dev.abdm.gov.in"
    ABDM_CLIENT_ID: str = ""
    ABDM_CLIENT_SECRET: str = ""
    ABDM_X_CM_ID: str = "sbx"

    # Notifications
    NOTIFICATION_EMAIL_MODE: str = "console"
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = "no-reply@medibridge.local"

    @field_validator("JWT_SECRET_KEY", mode="before")
    @classmethod
    def ensure_jwt_secret(cls, v: str) -> str:
        if v and not v.startswith("CHANGE_ME"):
            return v
        if os.getenv("APP_ENV") == "production":
            raise ValueError("JWT_SECRET_KEY must be set in production")
        return os.getenv("MEDIBRIDGE_DEV_JWT_SECRET") or "dev-ephemeral-" + secrets.token_urlsafe(32)

    @field_validator("JWT_REFRESH_SECRET_KEY", mode="before")
    @classmethod
    def ensure_refresh_secret(cls, v: str) -> str:
        if v and not v.startswith("CHANGE_ME"):
            return v
        if os.getenv("APP_ENV") == "production":
            raise ValueError("JWT_REFRESH_SECRET_KEY must be set in production")
        return os.getenv("MEDIBRIDGE_DEV_REFRESH_SECRET") or "dev-refresh-" + secrets.token_urlsafe(32)

    @property
    def allowed_origins_list(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    @property
    def max_upload_size_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @property
    def is_sqlite(self) -> bool:
        return self.DATABASE_URL.startswith("sqlite")

    def validate_production_readiness(self) -> None:
        """Fail fast at startup when APP_ENV=production if insecure defaults remain."""
        if self.APP_ENV.lower() != "production":
            return
        errors: list[str] = []
        if self.DEMO_MODE:
            errors.append("DEMO_MODE must be false in production.")
        if self.is_sqlite:
            errors.append("DATABASE_URL must use PostgreSQL (not SQLite) in production.")
        if len(self.JWT_SECRET_KEY) < 32 or "CHANGE_ME" in self.JWT_SECRET_KEY:
            errors.append("JWT_SECRET_KEY must be a strong secret (>=32 chars) in production.")
        if len(self.JWT_REFRESH_SECRET_KEY) < 32 or "CHANGE_ME" in self.JWT_REFRESH_SECRET_KEY:
            errors.append("JWT_REFRESH_SECRET_KEY must be a strong secret (>=32 chars) in production.")
        if self.JWT_SECRET_KEY == self.JWT_REFRESH_SECRET_KEY:
            errors.append("JWT_SECRET_KEY and JWT_REFRESH_SECRET_KEY must be distinct.")
        if not self.FIELD_ENCRYPTION_KEY or "CHANGE_ME" in self.FIELD_ENCRYPTION_KEY:
            errors.append("FIELD_ENCRYPTION_KEY must be set to a valid Fernet key in production.")
        if "*" in self.allowed_origins_list:
            errors.append("ALLOWED_ORIGINS must not contain wildcard '*' in production.")
        if self.ALLOW_EXTERNAL_AI_FOR_PHI and self.AI_PROVIDER not in ("mock", "local"):
            if not (self.GEMINI_API_KEY or self.OPENAI_API_KEY):
                errors.append("External AI provider key missing while ALLOW_EXTERNAL_AI_FOR_PHI=true.")
        if errors:
            raise RuntimeError("Production configuration guardrail failed: " + " | ".join(errors))


@lru_cache
def get_settings() -> Settings:
    return Settings()
