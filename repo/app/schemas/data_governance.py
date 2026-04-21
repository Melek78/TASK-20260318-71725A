"""
Data governance schemas: import, versioning, lineage, coding rules.
"""

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.data_governance import RuleType, BatchImportStatus, BatchRowStatus


class CodingRuleCreate(BaseModel):
    entity_type: str = Field(..., min_length=1, max_length=64)
    field_name: str = Field(..., min_length=1, max_length=64)
    rule_type: RuleType
    rule_config: dict = Field(default_factory=dict)


class CodingRuleResponse(BaseModel):
    id: int
    org_id: int
    entity_type: str
    field_name: str
    rule_type: RuleType
    rule_config: dict
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class BatchImportResponse(BaseModel):
    id: int
    org_id: int
    entity_type: str
    filename: str
    status: BatchImportStatus
    total_rows: int
    success_count: int
    error_count: int
    created_by: int
    created_at: datetime
    completed_at: datetime | None = None

    model_config = {"from_attributes": True}


class BatchImportDetailResponse(BaseModel):
    id: int
    batch_id: int
    row_number: int
    status: BatchRowStatus
    data: dict | None = None
    error_details: dict | None = None

    model_config = {"from_attributes": True}


class DataVersionResponse(BaseModel):
    id: int
    org_id: int
    entity_type: str
    entity_id: str
    version_number: int
    snapshot_data: dict
    change_summary: str | None = None
    created_by: int
    created_at: datetime

    model_config = {"from_attributes": True}


class DataLineageResponse(BaseModel):
    id: int
    org_id: int
    entity_type: str
    entity_id: str
    operation: str
    source: str | None = None
    details: dict | None = None
    performed_by: int
    created_at: datetime

    model_config = {"from_attributes": True}


class RollbackRequest(BaseModel):
    entity_type: str
    entity_id: str
    version_number: int


class DataDictCreate(BaseModel):
    category: str = Field(..., min_length=1, max_length=64)
    code: str = Field(..., min_length=1, max_length=64)
    label: str = Field(..., min_length=1, max_length=128)
    value: dict | None = None
    sort_order: int = 0
    description: str | None = None


class DataDictUpdate(BaseModel):
    label: str | None = Field(default=None, max_length=128)
    value: dict | None = None
    sort_order: int | None = None
    is_active: bool | None = None
    description: str | None = None


class DataDictResponse(BaseModel):
    id: int
    org_id: int
    category: str
    code: str
    label: str
    value: dict | None = None
    sort_order: int
    is_active: bool
    description: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
