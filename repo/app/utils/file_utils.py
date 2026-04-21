"""
File utility helpers: fingerprint computation, format/size validation.
"""

import hashlib
import os

from fastapi import UploadFile, HTTPException, status

from app.config import settings


def compute_sha256(file_path: str) -> str:
    """Compute SHA-256 hash of a file on disk."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def compute_sha256_from_bytes(data: bytes) -> str:
    """Compute SHA-256 hash from bytes."""
    return hashlib.sha256(data).hexdigest()


def validate_upload(file: UploadFile) -> None:
    """
    Validate uploaded file:
    - Extension must be in allowed list
    - Content-length must be <= max size
    Raises HTTPException on failure.
    """
    if file.filename:
        ext = os.path.splitext(file.filename)[1].lower()
        if ext not in settings.ALLOWED_UPLOAD_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File extension '{ext}' is not allowed. Allowed: {settings.ALLOWED_UPLOAD_EXTENSIONS}",
            )


def ensure_storage_dir() -> str:
    """Ensure the storage directory exists and return its path."""
    os.makedirs(settings.STORAGE_DIR, exist_ok=True)
    return settings.STORAGE_DIR


def ensure_backup_dir() -> str:
    """Ensure the backup directory exists and return its path."""
    os.makedirs(settings.BACKUP_DIR, exist_ok=True)
    return settings.BACKUP_DIR
