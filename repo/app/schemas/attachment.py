"""
Attachment schemas.
"""

from datetime import datetime

from pydantic import BaseModel


class AttachmentResponse(BaseModel):
    id: int
    org_id: int
    instance_id: int | None = None
    filename: str
    content_type: str | None = None
    sha256_fingerprint: str
    size_bytes: int
    uploaded_by: int
    created_at: datetime

    model_config = {"from_attributes": True}
