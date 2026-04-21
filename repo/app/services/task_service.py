"""
Task service: approve/reject tasks, advance workflow, handle parallel/conditional logic.
"""

from datetime import datetime, timezone

from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.approval import (
    TaskAssignment, ApprovalInstance, WorkflowDefinition,
    TaskAction, ApprovalStatus,
)
from app.models.notification import Notification, NotificationType
from app.services.approval_service import _create_tasks_for_step


def get_pending_tasks(db: Session, user_id: int, org_id: int) -> list[TaskAssignment]:
    return (
        db.query(TaskAssignment)
        .join(ApprovalInstance)
        .filter(
            TaskAssignment.assignee_id == user_id,
            TaskAssignment.action == TaskAction.PENDING,
            ApprovalInstance.org_id == org_id,
        )
        .order_by(TaskAssignment.created_at.desc())
        .all()
    )


def approve_task(db: Session, task_id: int, user_id: int, org_id: int, comment: str | None = None) -> TaskAssignment:
    task = _get_and_validate_task(db, task_id, user_id, org_id)
    task.action = TaskAction.APPROVED
    task.comment = comment
    task.acted_at = datetime.now(timezone.utc)
    db.flush()

    instance = task.instance
    wf = db.query(WorkflowDefinition).filter(WorkflowDefinition.id == instance.definition_id).first()

    # Check if all tasks for current step are completed
    if _is_step_complete(db, instance.id, task.step_index, wf):
        _advance_workflow(db, instance, wf)

    db.commit()
    db.refresh(task)
    return task


def reject_task(db: Session, task_id: int, user_id: int, org_id: int, comment: str | None = None) -> TaskAssignment:
    task = _get_and_validate_task(db, task_id, user_id, org_id)
    task.action = TaskAction.REJECTED
    task.comment = comment
    task.acted_at = datetime.now(timezone.utc)
    db.flush()

    instance = task.instance
    instance.status = ApprovalStatus.REJECTED
    instance.completed_at = datetime.now(timezone.utc)
    instance.result_data = {"final_action": "rejected", "rejected_at_step": task.step_index, "comment": comment}

    # Notify applicant
    notif = Notification(
        org_id=org_id, user_id=instance.applicant_id,
        notification_type=NotificationType.APPROVAL_REJECTED,
        title=f"Approval rejected: {instance.business_number}",
        message=f"Your approval request was rejected at step {task.step_index + 1}. Comment: {comment or 'N/A'}",
        data={"instance_id": instance.id},
    )
    db.add(notif)
    db.commit()
    db.refresh(task)
    return task


def _get_and_validate_task(db: Session, task_id: int, user_id: int, org_id: int) -> TaskAssignment:
    task = (
        db.query(TaskAssignment)
        .join(ApprovalInstance)
        .filter(
            TaskAssignment.id == task_id,
            TaskAssignment.assignee_id == user_id,
            ApprovalInstance.org_id == org_id,
        )
        .first()
    )
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found or not assigned to you")
    if task.action != TaskAction.PENDING:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Task already acted upon")
    return task


def _is_step_complete(db: Session, instance_id: int, step_index: int, wf: WorkflowDefinition) -> bool:
    """Check if required approvals for a step are done.
    Supports parallel signing: if `required_approvals` is set in the step definition,
    the step completes when that many approvals are reached. Otherwise, unanimous approval is required.
    """
    step_tasks = db.query(TaskAssignment).filter(
        TaskAssignment.instance_id == instance_id, TaskAssignment.step_index == step_index
    ).all()

    # Get required_approvals from step definition
    required_approvals = None
    if step_index < len(wf.steps):
        required_approvals = wf.steps[step_index].get("required_approvals")

    approved_count = sum(1 for t in step_tasks if t.action == TaskAction.APPROVED)

    if required_approvals is not None:
        # Parallel signing: complete when required threshold is met
        return approved_count >= required_approvals
    else:
        # Unanimous: all tasks must be approved
        return all(t.action == TaskAction.APPROVED for t in step_tasks)


def _advance_workflow(db: Session, instance: ApprovalInstance, wf: WorkflowDefinition):
    """Move to next step or complete the workflow.
    Supports multi-step conditional branching: evaluates each candidate step
    and skips those whose conditions are not met.
    """
    next_step = instance.current_step + 1

    # Handle conditional branching — skip steps whose conditions fail
    while next_step < len(wf.steps):
        step = wf.steps[next_step]
        if step.get("step_type") == "conditional" and step.get("condition_expression"):
            if not _evaluate_condition(step["condition_expression"], instance.form_data or {}):
                next_step += 1  # Skip this step, try the next
                continue
        break  # Found a valid step or a non-conditional step

    if next_step >= len(wf.steps):
        # Workflow complete
        instance.status = ApprovalStatus.APPROVED
        instance.completed_at = datetime.now(timezone.utc)
        instance.result_data = {"final_action": "approved", "completed_steps": next_step}
        # Notify applicant
        notif = Notification(
            org_id=instance.org_id, user_id=instance.applicant_id,
            notification_type=NotificationType.APPROVAL_COMPLETED,
            title=f"Approval completed: {instance.business_number}",
            message="Your approval request has been fully approved.",
            data={"instance_id": instance.id},
        )
        db.add(notif)
    else:
        instance.current_step = next_step
        instance.status = ApprovalStatus.IN_PROGRESS
        _create_tasks_for_step(db, instance, wf, next_step)


def _evaluate_condition(expression: str, form_data: dict) -> bool:
    """Simple condition evaluation. Supports basic key=value checks."""
    try:
        if "==" in expression:
            key, value = expression.split("==", 1)
            return str(form_data.get(key.strip(), "")).strip() == value.strip()
        if ">=" in expression:
            key, value = expression.split(">=", 1)
            return float(form_data.get(key.strip(), 0)) >= float(value.strip())
        if "<=" in expression:
            key, value = expression.split("<=", 1)
            return float(form_data.get(key.strip(), 0)) <= float(value.strip())
        return True
    except Exception:
        return True
