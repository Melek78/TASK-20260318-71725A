"""
Approval / workflow schemas.
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.models.approval import WorkflowType, ApprovalStatus, TaskAction


class WorkflowStepSchema(BaseModel):
    """Schema for a single workflow step definition."""
    name: str
    step_type: str = Field(..., description="sequential, parallel, or conditional")
    assignee_role: str | None = None
    assignee_ids: list[int] | None = None
    condition_expression: str | None = None
    required_approvals: int | None = None  # for parallel; None = all


class WorkflowDefinitionCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    workflow_type: WorkflowType
    description: str | None = None
    steps: list[WorkflowStepSchema]
    sla_hours: int = Field(default=48, ge=1)


class WorkflowDefinitionUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=128)
    description: str | None = None
    steps: list[WorkflowStepSchema] | None = None
    sla_hours: int | None = Field(default=None, ge=1)
    is_active: bool | None = None


class WorkflowDefinitionResponse(BaseModel):
    id: int
    org_id: int
    name: str
    workflow_type: WorkflowType
    description: str | None = None
    steps: list[dict] = Field(default_factory=list)
    sla_hours: int
    is_active: bool
    created_by: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ApprovalInstanceCreate(BaseModel):
    definition_id: int
    business_number: str = Field(..., min_length=1, max_length=128)
    form_data: dict | None = None


class ApprovalInstanceResponse(BaseModel):
    id: int
    org_id: int
    definition_id: int
    business_number: str
    applicant_id: int
    status: ApprovalStatus
    current_step: int
    form_data: dict | None = None
    result_data: dict | None = None
    created_at: datetime
    completed_at: datetime | None = None
    tasks: list["TaskAssignmentResponse"] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class TaskAssignmentResponse(BaseModel):
    id: int
    instance_id: int
    step_index: int
    assignee_id: int
    action: TaskAction
    comment: str | None = None
    acted_at: datetime | None = None
    sla_deadline: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class TaskActionRequest(BaseModel):
    comment: str | None = Field(default=None, max_length=1024)


class AuditTrailEntry(BaseModel):
    step_index: int
    step_name: str | None = None
    assignee_id: int
    action: str
    comment: str | None = None
    acted_at: datetime | None = None


class ApprovalAuditTrail(BaseModel):
    instance_id: int
    business_number: str
    status: str
    applicant_id: int
    created_at: datetime
    completed_at: datetime | None = None
    trail: list[AuditTrailEntry] = Field(default_factory=list)
