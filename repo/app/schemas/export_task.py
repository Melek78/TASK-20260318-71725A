"""
Export task schemas.
"""

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.export_task import ExportStatus


class ExportTaskCreate(BaseModel):
    export_type: str = Field(..., min_length=1, max_length=64)
    field_whitelist: list[str] = Field(..., min_length=1)
    filters: dict | None = None
    desensitization_policy: dict | None = None


class ExportTaskResponse(BaseModel):
    id: int
    org_id: int
    requested_by: int
    export_type: str
    status: ExportStatus
    field_whitelist: list[str]
    filters: dict | None = None
    desensitization_policy: dict | None = None
    file_path: str | None = None
    row_count: int | None = None
    error_message: str | None = None
    created_at: datetime
    completed_at: datetime | None = None

    model_config = {"from_attributes": True}
