"""
Attachment model with fingerprint deduplication and ownership tracking.
"""

from datetime import datetime, timezone

from sqlalchemy import String, DateTime, ForeignKey, Integer, BigInteger, Index
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Attachment(Base):
    __tablename__ = "attachments"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    org_id: Mapped[int] = mapped_column(Integer, ForeignKey("organizations.id"), nullable=False)
    instance_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("approval_instances.id"), nullable=True)
    filename: Mapped[str] = mapped_column(String(256), nullable=False)
    content_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    file_path: Mapped[str] = mapped_column(String(512), nullable=False)
    sha256_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    uploaded_by: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    __table_args__ = (
        Index("ix_attachments_org_instance", "org_id", "instance_id"),
        Index("ix_attachments_fingerprint", "sha256_fingerprint"),
    )
