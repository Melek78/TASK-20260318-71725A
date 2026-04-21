"""
Approval / workflow service: definitions, instances, idempotency, execution.
"""

import hashlib
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.config import settings
from app.models.approval import (
    WorkflowDefinition, ApprovalInstance, TaskAssignment,
    ApprovalStatus, TaskAction, WorkflowType,
)
from app.models.notification import Notification, NotificationType
from app.models.role import UserRole, Role


def create_workflow_definition(db: Session, org_id: int, user_id: int, data: dict) -> WorkflowDefinition:
    wf = WorkflowDefinition(
        org_id=org_id, name=data["name"], workflow_type=data["workflow_type"],
        description=data.get("description"), steps=[s.model_dump() if hasattr(s, 'model_dump') else s for s in data["steps"]],
        sla_hours=data.get("sla_hours", settings.SLA_DEFAULT_HOURS), created_by=user_id,
    )
    db.add(wf)
    db.commit()
    db.refresh(wf)
    return wf


def list_workflow_definitions(db: Session, org_id: int) -> list[WorkflowDefinition]:
    return db.query(WorkflowDefinition).filter(WorkflowDefinition.org_id == org_id).all()


def get_workflow_definition(db: Session, wf_id: int, org_id: int) -> WorkflowDefinition:
    wf = db.query(WorkflowDefinition).filter(
        WorkflowDefinition.id == wf_id, WorkflowDefinition.org_id == org_id
    ).first()
    if not wf:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow definition not found")
    return wf


def update_workflow_definition(db: Session, wf_id: int, org_id: int, data: dict) -> WorkflowDefinition:
    wf = get_workflow_definition(db, wf_id, org_id)
    for key in ["name", "description", "sla_hours", "is_active"]:
        if key in data and data[key] is not None:
            setattr(wf, key, data[key])
    if "steps" in data and data["steps"] is not None:
        wf.steps = [s.model_dump() if hasattr(s, 'model_dump') else s for s in data["steps"]]
    db.commit()
    db.refresh(wf)
    return wf


def _generate_idempotency_key(business_number: str) -> str:
    """Generate a stable idempotency key from business number only.
    The 24-hour rolling window is enforced by the query in submit_approval_instance,
    not by embedding a date in the key (which would break at midnight crossover).
    """
    return hashlib.sha256(f"approval:{business_number}".encode()).hexdigest()


def submit_approval_instance(db: Session, org_id: int, applicant_id: int, data: dict) -> tuple[ApprovalInstance, bool]:
    """Submit an approval. Returns (instance, is_new). Idempotent within 24h on business_number."""
    idempotency_key = _generate_idempotency_key(data["business_number"])
    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)

    existing = db.query(ApprovalInstance).filter(
        ApprovalInstance.idempotency_key == idempotency_key,
        ApprovalInstance.org_id == org_id,
        ApprovalInstance.created_at >= cutoff,
    ).first()
    if existing:
        return existing, False

    wf = get_workflow_definition(db, data["definition_id"], org_id)
    if not wf.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Workflow is inactive")

    instance = ApprovalInstance(
        org_id=org_id, definition_id=wf.id, business_number=data["business_number"],
        applicant_id=applicant_id, status=ApprovalStatus.PENDING, current_step=0,
        form_data=data.get("form_data"), idempotency_key=idempotency_key,
    )
    db.add(instance)
    db.flush()

    # Create initial task assignments for step 0
    _create_tasks_for_step(db, instance, wf, 0)
    db.commit()
    db.refresh(instance)
    return instance, True


def _create_tasks_for_step(db: Session, instance: ApprovalInstance, wf: WorkflowDefinition, step_index: int):
    if step_index >= len(wf.steps):
        return
    step = wf.steps[step_index]
    sla_deadline = datetime.now(timezone.utc) + timedelta(hours=wf.sla_hours)
    assignee_ids = step.get("assignee_ids", [])

    if not assignee_ids and step.get("assignee_role"):
        roles = db.query(UserRole).join(Role).filter(
            UserRole.org_id == instance.org_id, Role.tier == step["assignee_role"]
        ).all()
        assignee_ids = [ur.user_id for ur in roles]

    if not assignee_ids:
        assignee_ids = [instance.applicant_id]

    for uid in assignee_ids:
        task = TaskAssignment(
            instance_id=instance.id, step_index=step_index,
            assignee_id=uid, sla_deadline=sla_deadline,
        )
        db.add(task)
        # Create notification
        notif = Notification(
            org_id=instance.org_id, user_id=uid,
            notification_type=NotificationType.TASK_ASSIGNED,
            title=f"New approval task: {instance.business_number}",
            message=f"You have been assigned step {step_index + 1} of approval {instance.business_number}",
            data={"instance_id": instance.id, "step_index": step_index},
        )
        db.add(notif)


def get_approval_instance(db: Session, instance_id: int, org_id: int,
                          user_id: int | None = None, user_roles: list | None = None) -> ApprovalInstance:
    """Get an approval instance with object-level authorization.
    Privileged roles (admin/auditor/reviewer) see all org instances.
    Others must be the applicant or a task assignee.
    """
    instance = db.query(ApprovalInstance).filter(
        ApprovalInstance.id == instance_id, ApprovalInstance.org_id == org_id
    ).first()
    if not instance:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approval instance not found")

    # Object-level authorization check
    if user_id is not None and user_roles is not None:
        from app.models.role import RoleTier
        privileged_tiers = {RoleTier.ADMINISTRATOR, RoleTier.AUDITOR, RoleTier.REVIEWER}
        user_tiers = {r.tier for r in user_roles}
        is_privileged = bool(user_tiers.intersection(privileged_tiers))

        if not is_privileged:
            # Check if user is applicant or assignee
            is_applicant = instance.applicant_id == user_id
            is_assignee = any(t.assignee_id == user_id for t in instance.tasks)
            if not is_applicant and not is_assignee:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You do not have access to this approval instance",
                )

    return instance


def list_approval_instances(db: Session, org_id: int, user_id: int, user_roles: list,
                            status_filter: str | None = None,
                            page: int = 1, page_size: int = 20) -> tuple[list[ApprovalInstance], int]:
    """List approval instances scoped to user visibility.
    Admin/auditor/reviewer roles see all org instances.
    Others see only instances they applied for or are assigned to.
    """
    from app.models.role import RoleTier
    from sqlalchemy import or_

    privileged_tiers = {RoleTier.ADMINISTRATOR, RoleTier.AUDITOR, RoleTier.REVIEWER}
    user_tiers = {r.tier for r in user_roles}
    is_privileged = bool(user_tiers.intersection(privileged_tiers))

    q = db.query(ApprovalInstance).filter(ApprovalInstance.org_id == org_id)

    if not is_privileged:
        # Scope to instances the user participates in
        assignee_instances = db.query(TaskAssignment.instance_id).filter(
            TaskAssignment.assignee_id == user_id,
        ).subquery()
        q = q.filter(
            or_(
                ApprovalInstance.applicant_id == user_id,
                ApprovalInstance.id.in_(assignee_instances),
            )
        )

    if status_filter:
        q = q.filter(ApprovalInstance.status == status_filter)
    total = q.count()
    items = q.order_by(ApprovalInstance.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return items, total
