"""
Approval / workflow routes.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, get_org_id, RequireRole, RequirePermission, get_user_roles_in_org
from app.models.user import User
from app.schemas.approval import (
    WorkflowDefinitionCreate, WorkflowDefinitionUpdate, WorkflowDefinitionResponse,
    ApprovalInstanceCreate, ApprovalInstanceResponse, ApprovalAuditTrail, AuditTrailEntry,
)
from app.schemas.common import PaginatedResponse
from app.services.approval_service import (
    create_workflow_definition, list_workflow_definitions, get_workflow_definition,
    update_workflow_definition, submit_approval_instance, get_approval_instance,
    list_approval_instances,
)

router = APIRouter(tags=["Workflows & Approvals"])

# ---- Workflow Definitions ----

wf_router = APIRouter(prefix="/workflows", tags=["Workflows"])


@wf_router.post("", response_model=WorkflowDefinitionResponse, status_code=201)
def create_workflow(
    req: WorkflowDefinitionCreate,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequireRole("administrator")),
    db: Session = Depends(get_db),
):
    """Create a workflow definition. Admin only."""
    data = req.model_dump()
    wf = create_workflow_definition(db, org_id, current_user.id, data)
    return WorkflowDefinitionResponse.model_validate(wf)


@wf_router.get("", response_model=list[WorkflowDefinitionResponse])
def list_workflows(
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all workflow definitions in the organization."""
    wfs = list_workflow_definitions(db, org_id)
    return [WorkflowDefinitionResponse.model_validate(w) for w in wfs]


@wf_router.get("/{wf_id}", response_model=WorkflowDefinitionResponse)
def get_workflow(
    wf_id: int,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get a workflow definition by ID."""
    wf = get_workflow_definition(db, wf_id, org_id)
    return WorkflowDefinitionResponse.model_validate(wf)


@wf_router.put("/{wf_id}", response_model=WorkflowDefinitionResponse)
def update_workflow(
    wf_id: int,
    req: WorkflowDefinitionUpdate,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequireRole("administrator")),
    db: Session = Depends(get_db),
):
    """Update a workflow definition. Admin only."""
    data = req.model_dump(exclude_unset=True)
    wf = update_workflow_definition(db, wf_id, org_id, data)
    return WorkflowDefinitionResponse.model_validate(wf)


# ---- Approval Instances ----

approval_router = APIRouter(prefix="/approvals", tags=["Approvals"])


@approval_router.post("", response_model=ApprovalInstanceResponse, status_code=201)
def submit_approval(
    req: ApprovalInstanceCreate,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("approvals", "create")),
    db: Session = Depends(get_db),
):
    """
    Submit an approval instance. Idempotent: duplicate business_number
    within 24 hours returns the same instance.
    """
    data = req.model_dump()
    instance, is_new = submit_approval_instance(db, org_id, current_user.id, data)
    return ApprovalInstanceResponse.model_validate(instance)


@approval_router.get("", response_model=PaginatedResponse[ApprovalInstanceResponse])
def list_approvals(
    status: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("approvals", "read")),
    user_roles: list = Depends(get_user_roles_in_org),
    db: Session = Depends(get_db),
):
    """List approval instances with optional status filter. Scoped by user visibility."""
    items, total = list_approval_instances(db, org_id, current_user.id, user_roles, status, page, page_size)
    total_pages = (total + page_size - 1) // page_size
    return PaginatedResponse(
        items=[ApprovalInstanceResponse.model_validate(i) for i in items],
        total=total, page=page, page_size=page_size, total_pages=total_pages,
    )


@approval_router.get("/{instance_id}", response_model=ApprovalInstanceResponse)
def get_approval(
    instance_id: int,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("approvals", "read")),
    user_roles: list = Depends(get_user_roles_in_org),
    db: Session = Depends(get_db),
):
    """Get approval instance details (participant/privileged-role access only)."""
    instance = get_approval_instance(db, instance_id, org_id, current_user.id, user_roles)
    return ApprovalInstanceResponse.model_validate(instance)


@approval_router.get("/{instance_id}/trail", response_model=ApprovalAuditTrail)
def get_audit_trail(
    instance_id: int,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("approvals", "read")),
    user_roles: list = Depends(get_user_roles_in_org),
    db: Session = Depends(get_db),
):
    """Get full-chain audit trail (participant/privileged-role access only)."""
    instance = get_approval_instance(db, instance_id, org_id, current_user.id, user_roles)
    wf = get_workflow_definition(db, instance.definition_id, org_id)

    trail = []
    for task in instance.tasks:
        step_name = None
        if task.step_index < len(wf.steps):
            step_name = wf.steps[task.step_index].get("name")
        trail.append(AuditTrailEntry(
            step_index=task.step_index, step_name=step_name,
            assignee_id=task.assignee_id, action=task.action.value,
            comment=task.comment, acted_at=task.acted_at,
        ))

    return ApprovalAuditTrail(
        instance_id=instance.id, business_number=instance.business_number,
        status=instance.status.value, applicant_id=instance.applicant_id,
        created_at=instance.created_at, completed_at=instance.completed_at,
        trail=trail,
    )
