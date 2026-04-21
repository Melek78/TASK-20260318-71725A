"""
Task routes: approve, reject, list pending tasks.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, get_org_id, RequirePermission
from app.models.user import User
from app.schemas.approval import TaskAssignmentResponse, TaskActionRequest
from app.services.task_service import get_pending_tasks, approve_task, reject_task

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.get("/pending", response_model=list[TaskAssignmentResponse])
def list_pending(
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("tasks", "read")),
    db: Session = Depends(get_db),
):
    """List all pending tasks assigned to the current user."""
    tasks = get_pending_tasks(db, current_user.id, org_id)
    return [TaskAssignmentResponse.model_validate(t) for t in tasks]


@router.post("/{task_id}/approve", response_model=TaskAssignmentResponse)
def approve(
    task_id: int,
    req: TaskActionRequest,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("tasks", "execute")),
    db: Session = Depends(get_db),
):
    """Approve a task assignment. Advances workflow if step is complete."""
    task = approve_task(db, task_id, current_user.id, org_id, req.comment)
    return TaskAssignmentResponse.model_validate(task)


@router.post("/{task_id}/reject", response_model=TaskAssignmentResponse)
def reject(
    task_id: int,
    req: TaskActionRequest,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("tasks", "execute")),
    db: Session = Depends(get_db),
):
    """Reject a task assignment. Terminates the workflow."""
    task = reject_task(db, task_id, current_user.id, org_id, req.comment)
    return TaskAssignmentResponse.model_validate(task)
