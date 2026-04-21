"""
Approval/workflow models: definitions, instances, task assignments.
"""

import enum
from datetime import datetime, timezone

from sqlalchemy import (
    String, DateTime, ForeignKey, Integer, Enum, Text, Index,
    UniqueConstraint, Boolean,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class WorkflowType(str, enum.Enum):
    RESOURCE_APPLICATION = "resource_application"
    CREDIT_CHANGE = "credit_change"


class ApprovalStatus(str, enum.Enum):
    DRAFT = "draft"
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"
    OVERDUE = "overdue"


class TaskAction(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class WorkflowDefinition(Base):
    __tablename__ = "workflow_definitions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    org_id: Mapped[int] = mapped_column(Integer, ForeignKey("organizations.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    workflow_type: Mapped[WorkflowType] = mapped_column(Enum(WorkflowType), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    steps: Mapped[dict] = mapped_column(JSONB, nullable=False, default=list)
    sla_hours: Mapped[int] = mapped_column(Integer, default=48, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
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

    # Relationships
    instances = relationship("ApprovalInstance", back_populates="definition", lazy="select")


class ApprovalInstance(Base):
    __tablename__ = "approval_instances"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    org_id: Mapped[int] = mapped_column(Integer, ForeignKey("organizations.id"), nullable=False)
    definition_id: Mapped[int] = mapped_column(Integer, ForeignKey("workflow_definitions.id"), nullable=False)
    business_number: Mapped[str] = mapped_column(String(128), nullable=False)
    applicant_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    status: Mapped[ApprovalStatus] = mapped_column(
        Enum(ApprovalStatus), default=ApprovalStatus.PENDING, nullable=False
    )
    current_step: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    form_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    result_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(256), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    definition = relationship("WorkflowDefinition", back_populates="instances")
    tasks = relationship("TaskAssignment", back_populates="instance", lazy="selectin",
                         order_by="TaskAssignment.step_index")

    __table_args__ = (
        UniqueConstraint("org_id", "idempotency_key", name="uq_approval_org_idempotency"),
        Index("ix_approval_instances_business_number", "business_number"),
        Index("ix_approval_instances_idempotency", "idempotency_key"),
        Index("ix_approval_instances_created_at", "created_at"),
        Index("ix_approval_instances_org_status", "org_id", "status"),
    )


class TaskAssignment(Base):
    __tablename__ = "task_assignments"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    instance_id: Mapped[int] = mapped_column(Integer, ForeignKey("approval_instances.id"), nullable=False)
    step_index: Mapped[int] = mapped_column(Integer, nullable=False)
    assignee_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    action: Mapped[TaskAction] = mapped_column(
        Enum(TaskAction), default=TaskAction.PENDING, nullable=False
    )
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    acted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sla_deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    instance = relationship("ApprovalInstance", back_populates="tasks")

    __table_args__ = (
        Index("ix_task_assignments_sla_deadline", "sla_deadline"),
        Index("ix_task_assignments_assignee_action", "assignee_id", "action"),
    )
