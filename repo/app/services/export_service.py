"""
Export service: async export with field whitelist and desensitization.
"""

import os
import json
import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.config import settings
from app.models.export_task import ExportTask, ExportStatus
from app.models.metric import MetricSnapshot
from app.utils.desensitize import apply_desensitization
from app.utils.file_utils import ensure_storage_dir

logger = logging.getLogger(__name__)

# Server-enforced allowed field policy per export type
ALLOWED_EXPORT_FIELDS = {
    "metrics": {"id", "metric_type", "snapshot_date", "value", "org_id", "created_at"},
    "approvals": {"id", "business_number", "status", "applicant_id", "created_at", "completed_at", "current_step"},
    "audit_logs": {"id", "action", "resource_type", "resource_id", "username", "created_at", "ip_address"},
}


def create_export_task(db: Session, org_id: int, user_id: int, data: dict) -> ExportTask:
    export_type = data["export_type"]
    requested_fields = set(data["field_whitelist"])

    # Validate against server-side allowed fields
    allowed = ALLOWED_EXPORT_FIELDS.get(export_type)
    if allowed is not None:
        disallowed = requested_fields - allowed
        if disallowed:
            from fastapi import HTTPException, status
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Disallowed fields for '{export_type}' export: {sorted(disallowed)}. "
                       f"Allowed: {sorted(allowed)}",
            )

    task = ExportTask(
        org_id=org_id, requested_by=user_id, export_type=export_type,
        field_whitelist=data["field_whitelist"], filters=data.get("filters"),
        desensitization_policy=data.get("desensitization_policy"),
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def list_export_tasks(db: Session, org_id: int, page: int = 1, page_size: int = 20) -> tuple[list[ExportTask], int]:
    q = db.query(ExportTask).filter(ExportTask.org_id == org_id)
    total = q.count()
    items = q.order_by(ExportTask.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return items, total


def get_export_task(db: Session, task_id: int, org_id: int) -> ExportTask:
    task = db.query(ExportTask).filter(ExportTask.id == task_id, ExportTask.org_id == org_id).first()
    if not task:
        from fastapi import HTTPException, status
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Export task not found")
    return task


def process_export_task(db: Session, task_id: int) -> None:
    """Process an export task (runs in background)."""
    task = db.query(ExportTask).filter(ExportTask.id == task_id).first()
    if not task:
        return

    task.status = ExportStatus.PROCESSING
    db.commit()

    try:
        q = db.query(MetricSnapshot).filter(MetricSnapshot.org_id == task.org_id)
        if task.filters:
            if "metric_type" in task.filters:
                q = q.filter(MetricSnapshot.metric_type == task.filters["metric_type"])
            if "date_from" in task.filters:
                q = q.filter(MetricSnapshot.snapshot_date >= task.filters["date_from"])
            if "date_to" in task.filters:
                q = q.filter(MetricSnapshot.snapshot_date <= task.filters["date_to"])

        rows = q.all()
        export_data = []
        for row in rows:
            record = {"id": row.id, "metric_type": row.metric_type.value,
                       "snapshot_date": str(row.snapshot_date), **row.value}
            filtered = {k: v for k, v in record.items() if k in task.field_whitelist}
            if task.desensitization_policy:
                fields_to_mask = task.desensitization_policy.get("mask_fields", [])
                filtered = apply_desensitization(filtered, fields_to_mask)
            export_data.append(filtered)

        storage = ensure_storage_dir()
        export_dir = os.path.join(storage, "exports", str(task.org_id))
        os.makedirs(export_dir, exist_ok=True)
        file_path = os.path.join(export_dir, f"export_{task.id}.json")
        with open(file_path, "w") as f:
            json.dump(export_data, f, indent=2, default=str)

        task.status = ExportStatus.COMPLETED
        task.file_path = file_path
        task.row_count = len(export_data)
        task.completed_at = datetime.now(timezone.utc)
    except Exception as e:
        logger.error(f"Export task {task_id} failed: {e}")
        task.status = ExportStatus.FAILED
        task.error_message = str(e)
    db.commit()
