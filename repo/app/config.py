"""
Application configuration loaded from environment variables.
"""

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql://medops:medops_secret@localhost:5432/medops_db"

    # JWT
    SECRET_KEY: str = "change-me-to-a-random-64-char-string-in-production"
    ALGORITHM: str = "HS256"
    TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 10080  # 7 days

    # Encryption
    AES_KEY: str = "0123456789abcdef0123456789abcdef"  # 32-byte hex key

    # File upload
    FILE_UPLOAD_MAX_BYTES: int = 20 * 1024 * 1024  # 20MB
    ALLOWED_UPLOAD_EXTENSIONS: list[str] = Field(
        default=[".pdf", ".doc", ".docx", ".xls", ".xlsx", ".csv", ".png", ".jpg", ".jpeg", ".zip"]
    )

    # Login lockout
    LOCKOUT_THRESHOLD: int = 5
    LOCKOUT_WINDOW_MINUTES: int = 10
    LOCKOUT_DURATION_MINUTES: int = 30

    # SLA
    SLA_DEFAULT_HOURS: int = 48

    # Backup
    BACKUP_RETENTION_DAYS: int = 30

    # Retry
    MAX_TASK_RETRIES: int = 3
    RETRY_DELAY_SECONDS: int = 60

    # Storage
    STORAGE_DIR: str = "./storage"
    BACKUP_DIR: str = "./backups"

    # HTTPS enforcement — secure by default; set to False only for local non-TLS development
    ENFORCE_HTTPS: bool = True

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


settings = Settings()
