"""
Attachment routes: upload, download, list.
"""

import os

from fastapi import APIRouter, Depends, UploadFile, File, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, get_org_id, RequirePermission
from app.models.user import User
from app.schemas.attachment import AttachmentResponse
from app.services.attachment_service import upload_attachment, get_attachment, list_attachments

router = APIRouter(prefix="/attachments", tags=["Attachments"])


@router.post("/upload", response_model=AttachmentResponse, status_code=201)
def upload(
    file: UploadFile = File(...),
    instance_id: int | None = Query(default=None),
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("attachments", "create")),
    db: Session = Depends(get_db),
):
    """
    Upload a file attachment. Max 20MB. Validates format and deduplicates via SHA-256.
    """
    att = upload_attachment(db, org_id, current_user.id, file, instance_id)
    return AttachmentResponse.model_validate(att)


@router.get("/{attachment_id}")
def download(
    attachment_id: int,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("attachments", "read")),
    db: Session = Depends(get_db),
):
    """Download an attachment. Validates org ownership."""
    att = get_attachment(db, attachment_id, org_id, current_user.id)
    if not os.path.exists(att.file_path):
        from fastapi import HTTPException, status
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found on disk")
    return FileResponse(
        path=att.file_path,
        filename=att.filename,
        media_type=att.content_type or "application/octet-stream",
    )


@router.get("", response_model=list[AttachmentResponse])
def list_atts(
    instance_id: int | None = Query(default=None),
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("attachments", "read")),
    db: Session = Depends(get_db),
):
    """List attachments, optionally filtered by approval instance."""
    atts = list_attachments(db, org_id, current_user.id, instance_id)
    return [AttachmentResponse.model_validate(a) for a in atts]
