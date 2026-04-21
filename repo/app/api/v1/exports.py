"""
Export routes: create export tasks, list, detail, download.
"""

import os

from fastapi import APIRouter, Depends, Query, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db, SessionLocal
from app.dependencies import get_current_user, get_org_id, RequirePermission
from app.models.user import User
from app.schemas.export_task import ExportTaskCreate, ExportTaskResponse
from app.schemas.common import PaginatedResponse
from app.services.export_service import create_export_task, list_export_tasks, get_export_task, process_export_task

router = APIRouter(prefix="/exports", tags=["Exports"])


def _run_export(task_id: int):
    """Background task runner for exports."""
    db = SessionLocal()
    try:
        process_export_task(db, task_id)
    finally:
        db.close()


@router.post("", response_model=ExportTaskResponse, status_code=201)
def create_export(
    req: ExportTaskCreate,
    background_tasks: BackgroundTasks,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("exports", "create")),
    db: Session = Depends(get_db),
):
    """Create an export task. Processed asynchronously with field whitelist and desensitization."""
    data = req.model_dump()
    task = create_export_task(db, org_id, current_user.id, data)
    background_tasks.add_task(_run_export, task.id)
    return ExportTaskResponse.model_validate(task)


@router.get("", response_model=PaginatedResponse[ExportTaskResponse])
def list_exports(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("exports", "read")),
    db: Session = Depends(get_db),
):
    """List export tasks with status."""
    items, total = list_export_tasks(db, org_id, page, page_size)
    total_pages = (total + page_size - 1) // page_size
    return PaginatedResponse(
        items=[ExportTaskResponse.model_validate(i) for i in items],
        total=total, page=page, page_size=page_size, total_pages=total_pages,
    )


@router.get("/{task_id}", response_model=ExportTaskResponse)
def get_export(
    task_id: int,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("exports", "read")),
    db: Session = Depends(get_db),
):
    """Get export task details."""
    task = get_export_task(db, task_id, org_id)
    return ExportTaskResponse.model_validate(task)


@router.get("/{task_id}/download")
def download_export(
    task_id: int,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("exports", "read")),
    db: Session = Depends(get_db),
):
    """Download the exported file."""
    from fastapi import HTTPException, status
    task = get_export_task(db, task_id, org_id)
    if not task.file_path or not os.path.exists(task.file_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Export file not ready or not found")
    return FileResponse(path=task.file_path, filename=f"export_{task.id}.json", media_type="application/json")
