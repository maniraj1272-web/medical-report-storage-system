from __future__ import annotations

import hashlib
import os
import re
import socket
import struct
import uuid
from abc import ABC, abstractmethod
from pathlib import Path

from fastapi import HTTPException, status

from app.core.config import get_settings
from app.core.security import _get_fernet

ENCRYPTED_ENVELOPE_MAGIC = b"MBENC1:"

ALLOWED_MIME_TYPES = {
    "application/pdf": ".pdf",
    "image/jpeg": ".jpg",
    "image/png": ".png",
}

ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}


def sanitize_filename(filename: str) -> str:
    base = os.path.basename(filename or "document.bin")
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return cleaned[:120] or "document.bin"


def detect_magic_mime(data: bytes) -> str | None:
    if data.startswith(b"%PDF-"):
        return "application/pdf"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    return None


def validate_file_upload(filename: str, declared_mime: str | None, data: bytes) -> tuple[str, str, str]:
    settings = get_settings()
    if not data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if len(data) > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF, JPG, JPEG, and PNG files are permitted.",
        )

    detected_mime = detect_magic_mime(data)
    if not detected_mime:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File content does not match a valid PDF, JPEG, or PNG signature.",
        )

    if declared_mime and declared_mime.lower() not in ("application/octet-stream", detected_mime):
        if not (declared_mime.lower() == "image/jpg" and detected_mime == "image/jpeg"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Declared content type does not match actual file signature.",
            )

    sha256_hash = hashlib.sha256(data).hexdigest()
    return safe_name, detected_mime, sha256_hash


def _scan_with_clamav(data: bytes, host: str, port: int) -> tuple[str, str]:
    """Scan raw bytes against a real ClamAV daemon using the TCP INSTREAM protocol."""
    with socket.create_connection((host, port), timeout=5.0) as sock:
        sock.settimeout(15.0)
        sock.sendall(b"zINSTREAM\0")
        chunk_size = 64 * 1024
        for offset in range(0, len(data), chunk_size):
            chunk = data[offset : offset + chunk_size]
            sock.sendall(struct.pack("!I", len(chunk)) + chunk)
        sock.sendall(struct.pack("!I", 0))
        reply = b""
        while True:
            part = sock.recv(4096)
            if not part:
                break
            reply += part
            if b"\0" in reply or b"\n" in reply:
                break
    msg = reply.decode("utf-8", errors="replace").strip("\0\r\n ")
    if "FOUND" in msg:
        return "infected", f"ClamAV detected threat: {msg}"
    if "OK" in msg:
        return "clean", "Passed ClamAV daemon scan"
    return "error", f"Unexpected ClamAV response: {msg}"


def scan_for_malware(data: bytes) -> tuple[str, str]:
    """Scan uploaded file using real ClamAV daemon when configured, plus heuristic defense-in-depth."""
    settings = get_settings()
    if settings.CLAMAV_HOST:
        try:
            clam_status, clam_detail = _scan_with_clamav(data, settings.CLAMAV_HOST, settings.CLAMAV_PORT)
            if clam_status == "infected":
                return clam_status, clam_detail
            if clam_status == "clean":
                # Also check suspicious PDF JavaScript actions as defense-in-depth
                if data.startswith(b"%PDF-") and (b"/JavaScript" in data or b"/Launch" in data):
                    return "quarantined", "PDF contains embedded script or launch action"
                return clam_status, clam_detail
            if settings.REQUIRE_CLAMAV or settings.APP_ENV.lower() == "production":
                return "infected", f"Fail-closed malware scan error: {clam_detail}"
        except Exception as exc:
            if settings.REQUIRE_CLAMAV or settings.APP_ENV.lower() == "production":
                return "infected", f"Fail-closed: ClamAV unavailable in strict mode ({exc})"

    # Standard EICAR antivirus test string detection (dev/fallback)
    eicar = b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
    if eicar in data:
        return "infected", "Heuristic signature matched EICAR test pattern"
    # Suspicious PDF JavaScript actions check
    if data.startswith(b"%PDF-") and (b"/JavaScript" in data or b"/Launch" in data):
        return "quarantined", "PDF contains embedded script or launch action"
    return "clean", "Passed heuristic check (connect CLAMAV_HOST for live AV scanning)"


def _maybe_encrypt_bytes(data: bytes) -> bytes:
    settings = get_settings()
    if settings.ENCRYPT_STORED_FILES or settings.APP_ENV.lower() == "production":
        return ENCRYPTED_ENVELOPE_MAGIC + _get_fernet().encrypt(data)
    return data


def _maybe_decrypt_bytes(data: bytes) -> bytes:
    if data.startswith(ENCRYPTED_ENVELOPE_MAGIC):
        return _get_fernet().decrypt(data[len(ENCRYPTED_ENVELOPE_MAGIC) :])
    return data


class PrivateObjectStorage(ABC):
    @abstractmethod
    def put_object(self, key: str, data: bytes, content_type: str) -> str: ...

    @abstractmethod
    def get_object(self, key: str) -> bytes: ...

    @abstractmethod
    def delete_object(self, key: str) -> None: ...

    @abstractmethod
    def exists(self, key: str) -> bool: ...


class LocalPrivateStorage(PrivateObjectStorage):
    """Private filesystem storage outside web root — never exposed as static files."""

    def __init__(self, base_dir: str) -> None:
        self.base_path = Path(base_dir).resolve()
        self.base_path.mkdir(parents=True, exist_ok=True)

    def _safe_path(self, key: str) -> Path:
        if ".." in key or key.startswith("/") or key.startswith("\\"):
            raise ValueError("Invalid storage key")
        target = (self.base_path / key).resolve()
        if not str(target).startswith(str(self.base_path)):
            raise ValueError("Storage path traversal blocked")
        return target

    def put_object(self, key: str, data: bytes, content_type: str) -> str:
        target = self._safe_path(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(_maybe_encrypt_bytes(data))
        return key

    def get_object(self, key: str) -> bytes:
        target = self._safe_path(key)
        if not target.exists():
            raise FileNotFoundError(f"Stored object not found: {key}")
        return _maybe_decrypt_bytes(target.read_bytes())

    def delete_object(self, key: str) -> None:
        target = self._safe_path(key)
        if target.exists():
            target.unlink()

    def exists(self, key: str) -> bool:
        return self._safe_path(key).exists()


class S3PrivateStorage(PrivateObjectStorage):
    """S3 / MinIO private object storage adapter (never generates public URLs)."""

    def __init__(self) -> None:
        import boto3

        settings = get_settings()
        self.bucket = settings.S3_BUCKET_NAME
        self.client = boto3.client(
            "s3",
            endpoint_url=settings.S3_ENDPOINT_URL or None,
            aws_access_key_id=settings.S3_ACCESS_KEY or None,
            aws_secret_access_key=settings.S3_SECRET_KEY or None,
            region_name=settings.S3_REGION,
        )
        try:
            self.client.head_bucket(Bucket=self.bucket)
        except Exception:
            self.client.create_bucket(Bucket=self.bucket)

    def put_object(self, key: str, data: bytes, content_type: str) -> str:
        self.client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=_maybe_encrypt_bytes(data),
            ContentType="application/octet-stream" if (get_settings().ENCRYPT_STORED_FILES or get_settings().APP_ENV.lower() == "production") else content_type,
            ACL="private",
            ServerSideEncryption="AES256",
        )
        return key

    def get_object(self, key: str) -> bytes:
        resp = self.client.get_object(Bucket=self.bucket, Key=key)
        return _maybe_decrypt_bytes(resp["Body"].read())

    def delete_object(self, key: str) -> None:
        self.client.delete_object(Bucket=self.bucket, Key=key)

    def exists(self, key: str) -> bool:
        try:
            self.client.head_object(Bucket=self.bucket, Key=key)
            return True
        except Exception:
            return False


_storage_singleton: PrivateObjectStorage | None = None


def get_storage() -> PrivateObjectStorage:
    global _storage_singleton
    if _storage_singleton is not None:
        return _storage_singleton
    settings = get_settings()
    if settings.STORAGE_BACKEND == "s3" and settings.S3_ENDPOINT_URL:
        _storage_singleton = S3PrivateStorage()
    else:
        _storage_singleton = LocalPrivateStorage(settings.LOCAL_STORAGE_DIR)
    return _storage_singleton


def build_storage_key(patient_id: str, extension: str) -> str:
    safe_ext = extension if extension.startswith(".") else f".{extension}"
    return f"patients/{patient_id}/{uuid.uuid4().hex}{safe_ext.lower()}"
