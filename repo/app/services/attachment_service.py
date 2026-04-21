"""
Attachment service: upload with validation, fingerprint dedup, ownership-validated download.
"""

import os
import uuid

from sqlalchemy.orm import Session
from fastapi import HTTPException, status, UploadFile

from app.config import settings
from app.models.attachment import Attachment
from app.models.approval import ApprovalInstance, TaskAssignment
from app.models.role import UserRole, Role, RoleTier
from app.utils.file_utils import compute_sha256_from_bytes, validate_upload, ensure_storage_dir


def upload_attachment(
    db: Session, org_id: int, user_id: int, file: UploadFile, instance_id: int | None = None,
) -> Attachment:
    validate_upload(file)
    content = file.file.read()
    if len(content) > settings.FILE_UPLOAD_MAX_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File size exceeds limit of {settings.FILE_UPLOAD_MAX_BYTES // (1024*1024)}MB",
        )

    fingerprint = compute_sha256_from_bytes(content)
    existing = db.query(Attachment).filter(
        Attachment.org_id == org_id, Attachment.sha256_fingerprint == fingerprint
    ).first()
    if existing:
        return existing  # Dedup: return existing attachment

    if instance_id:
        inst = db.query(ApprovalInstance).filter(
            ApprovalInstance.id == instance_id, ApprovalInstance.org_id == org_id
        ).first()
        if not inst:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approval instance not found")

    storage_dir = ensure_storage_dir()
    org_dir = os.path.join(storage_dir, str(org_id))
    os.makedirs(org_dir, exist_ok=True)
    ext = os.path.splitext(file.filename or "file")[1]
    stored_name = f"{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(org_dir, stored_name)

    with open(file_path, "wb") as f:
        f.write(content)

    attachment = Attachment(
        org_id=org_id, instance_id=instance_id, filename=file.filename or "unknown",
        content_type=file.content_type, file_path=file_path,
        sha256_fingerprint=fingerprint, size_bytes=len(content), uploaded_by=user_id,
    )
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    return attachment


def _user_has_privileged_role(db: Session, user_id: int, org_id: int) -> bool:
    """Check if user has admin, auditor, or reviewer role in the org."""
    privileged_tiers = {RoleTier.ADMINISTRATOR, RoleTier.AUDITOR, RoleTier.REVIEWER}
    roles = (
        db.query(Role)
        .join(UserRole, UserRole.role_id == Role.id)
        .filter(UserRole.user_id == user_id, UserRole.org_id == org_id)
        .all()
    )
    return bool({r.tier for r in roles}.intersection(privileged_tiers))


def _user_is_instance_participant(db: Session, user_id: int, instance_id: int) -> bool:
    """Check if user is the applicant or a task assignee for this approval instance."""
    instance = db.query(ApprovalInstance).filter(ApprovalInstance.id == instance_id).first()
    if instance and instance.applicant_id == user_id:
        return True
    task = db.query(TaskAssignment).filter(
        TaskAssignment.instance_id == instance_id,
        TaskAssignment.assignee_id == user_id,
    ).first()
    return task is not None


def get_attachment(db: Session, attachment_id: int, org_id: int, user_id: int) -> Attachment:
    attachment = db.query(Attachment).filter(
        Attachment.id == attachment_id, Attachment.org_id == org_id
    ).first()
    if not attachment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found")

    # Verify business ownership: uploader, privileged role, or instance participant
    if attachment.uploaded_by != user_id:
        if not _user_has_privileged_role(db, user_id, org_id):
            if attachment.instance_id:
                if not _user_is_instance_participant(db, user_id, attachment.instance_id):
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="You do not have access to this attachment",
                    )
            else:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You do not have access to this attachment",
                )
    return attachment


def list_attachments(db: Session, org_id: int, user_id: int, instance_id: int | None = None) -> list[Attachment]:
    """List attachments the user is authorized to see.
    Privileged roles see all org attachments; others see only their uploads
    or attachments linked to instances they participate in.
    """
    if _user_has_privileged_role(db, org_id=org_id, user_id=user_id):
        q = db.query(Attachment).filter(Attachment.org_id == org_id)
        if instance_id:
            q = q.filter(Attachment.instance_id == instance_id)
        return q.order_by(Attachment.created_at.desc()).all()

    # Non-privileged: only own uploads and instance-linked attachments where user participates
    from sqlalchemy import or_
    q = db.query(Attachment).filter(Attachment.org_id == org_id)
    if instance_id:
        q = q.filter(Attachment.instance_id == instance_id)

    # Get instance IDs user participates in
    applicant_instances = db.query(ApprovalInstance.id).filter(
        ApprovalInstance.org_id == org_id,
        ApprovalInstance.applicant_id == user_id,
    ).subquery()
    assignee_instances = db.query(TaskAssignment.instance_id).filter(
        TaskAssignment.assignee_id == user_id,
    ).subquery()

    q = q.filter(
        or_(
            Attachment.uploaded_by == user_id,
            Attachment.instance_id.in_(applicant_instances),
            Attachment.instance_id.in_(assignee_instances),
        )
    )
    return q.order_by(Attachment.created_at.desc()).all()
