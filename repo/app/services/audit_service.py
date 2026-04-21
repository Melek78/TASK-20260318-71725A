"""
Audit service: immutable log querying.
"""

from datetime import datetime, date

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def create_audit_log(
    db: Session, org_id: int | None, user_id: int | None, username: str | None,
    action: str, resource_type: str, resource_id: str | None = None,
    details: dict | None = None, ip_address: str | None = None,
) -> AuditLog:
    log = AuditLog(
        org_id=org_id, user_id=user_id, username=username,
        action=action, resource_type=resource_type, resource_id=resource_id,
        details=details, ip_address=ip_address,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def query_audit_logs(
    db: Session, org_id: int, user_id: int | None = None,
    action: str | None = None, resource_type: str | None = None,
    date_from: date | None = None, date_to: date | None = None,
    page: int = 1, page_size: int = 20,
) -> tuple[list[AuditLog], int]:
    q = db.query(AuditLog).filter(AuditLog.org_id == org_id)
    if user_id:
        q = q.filter(AuditLog.user_id == user_id)
    if action:
        q = q.filter(AuditLog.action == action)
    if resource_type:
        q = q.filter(AuditLog.resource_type == resource_type)
    if date_from:
        q = q.filter(AuditLog.created_at >= datetime.combine(date_from, datetime.min.time()))
    if date_to:
        q = q.filter(AuditLog.created_at <= datetime.combine(date_to, datetime.max.time()))
    total = q.count()
    items = q.order_by(AuditLog.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return items, total


def get_audit_log(db: Session, log_id: int, org_id: int) -> AuditLog | None:
    return db.query(AuditLog).filter(AuditLog.id == log_id, AuditLog.org_id == org_id).first()
