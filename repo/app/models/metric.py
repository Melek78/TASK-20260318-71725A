"""
Operational metric snapshot and report configuration models.
"""

import enum
from datetime import datetime, timezone, date

from sqlalchemy import String, DateTime, ForeignKey, Integer, Enum, Date, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class MetricType(str, enum.Enum):
    ACTIVITY = "activity"
    MESSAGE_REACH = "message_reach"
    ATTENDANCE_ANOMALY = "attendance_anomaly"
    WORK_ORDER_SLA = "work_order_sla"
    APPOINTMENT = "appointment"
    PATIENT = "patient"
    DOCTOR = "doctor"
    EXPENSE = "expense"


class MetricSnapshot(Base):
    __tablename__ = "metric_snapshots"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    org_id: Mapped[int] = mapped_column(Integer, ForeignKey("organizations.id"), nullable=False)
    metric_type: Mapped[MetricType] = mapped_column(Enum(MetricType), nullable=False)
    value: Mapped[dict] = mapped_column(JSONB, nullable=False)
    snapshot_date: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    __table_args__ = (
        Index("ix_metric_snapshots_org_type_date", "org_id", "metric_type", "snapshot_date"),
    )


class ReportConfig(Base):
    __tablename__ = "report_configs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    org_id: Mapped[int] = mapped_column(Integer, ForeignKey("organizations.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str | None] = mapped_column(String(512), nullable=True)
    metric_types: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    filters: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    columns: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    created_by: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
