"""
Audit log query routes.
"""

from datetime import date

from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, get_org_id, RequireRole
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.services.audit_service import query_audit_logs, get_audit_log

router = APIRouter(prefix="/audit", tags=["Audit"])


@router.get("/logs")
def list_logs(
    user_id: int | None = Query(default=None),
    action: str | None = Query(default=None),
    resource_type: str | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequireRole("administrator", "auditor")),
    db: Session = Depends(get_db),
):
    """Query audit logs. Admin or auditor only."""
    items, total = query_audit_logs(db, org_id, user_id, action, resource_type, date_from, date_to, page, page_size)
    total_pages = (total + page_size - 1) // page_size
    return {
        "items": [
            {
                "id": log.id, "org_id": log.org_id, "user_id": log.user_id,
                "username": log.username, "action": log.action,
                "resource_type": log.resource_type, "resource_id": log.resource_id,
                "details": log.details, "ip_address": log.ip_address,
                "created_at": log.created_at,
            }
            for log in items
        ],
        "total": total, "page": page, "page_size": page_size, "total_pages": total_pages,
    }


@router.get("/logs/{log_id}")
def get_log(
    log_id: int,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequireRole("administrator", "auditor")),
    db: Session = Depends(get_db),
):
    """Get a specific audit log entry."""
    log = get_audit_log(db, log_id, org_id)
    if not log:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audit log not found")
    return {
        "id": log.id, "org_id": log.org_id, "user_id": log.user_id,
        "username": log.username, "action": log.action,
        "resource_type": log.resource_type, "resource_id": log.resource_id,
        "details": log.details, "ip_address": log.ip_address,
        "created_at": log.created_at,
    }
