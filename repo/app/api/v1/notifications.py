"""
Notification routes: in-app notifications for SLA reminders and workflow events.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, get_org_id
from app.models.user import User
from app.models.notification import Notification

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("")
def list_notifications(
    is_read: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List notifications for the current user in the organization."""
    q = db.query(Notification).filter(
        Notification.org_id == org_id, Notification.user_id == current_user.id
    )
    if is_read is not None:
        q = q.filter(Notification.is_read == is_read)
    total = q.count()
    items = q.order_by(Notification.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    total_pages = (total + page_size - 1) // page_size
    return {
        "items": [
            {
                "id": n.id, "notification_type": n.notification_type.value,
                "title": n.title, "message": n.message, "data": n.data,
                "is_read": n.is_read, "created_at": n.created_at,
            }
            for n in items
        ],
        "total": total, "page": page, "page_size": page_size, "total_pages": total_pages,
    }


@router.put("/{notification_id}/read")
def mark_read(
    notification_id: int,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Mark a notification as read."""
    from fastapi import HTTPException, status
    notif = db.query(Notification).filter(
        Notification.id == notification_id, Notification.org_id == org_id,
        Notification.user_id == current_user.id,
    ).first()
    if not notif:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    notif.is_read = True
    db.commit()
    return {"message": "Notification marked as read"}


@router.put("/read-all")
def mark_all_read(
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Mark all notifications as read for the current user."""
    db.query(Notification).filter(
        Notification.org_id == org_id, Notification.user_id == current_user.id,
        Notification.is_read.is_(False),
    ).update({"is_read": True})
    db.commit()
    return {"message": "All notifications marked as read"}
