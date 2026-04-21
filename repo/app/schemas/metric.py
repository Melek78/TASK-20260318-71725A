"""
Metric and report schemas.
"""

from datetime import datetime, date
from typing import Any

from pydantic import BaseModel, Field

from app.models.metric import MetricType


class MetricSnapshotResponse(BaseModel):
    id: int
    org_id: int
    metric_type: MetricType
    value: dict
    snapshot_date: date
    created_at: datetime

    model_config = {"from_attributes": True}


class MetricQueryParams(BaseModel):
    metric_type: MetricType | None = None
    date_from: date | None = None
    date_to: date | None = None


class DashboardResponse(BaseModel):
    activity: dict | None = None
    message_reach: dict | None = None
    attendance_anomaly: dict | None = None
    work_order_sla: dict | None = None
    appointment: dict | None = None
    patient: dict | None = None
    doctor: dict | None = None
    expense: dict | None = None
    snapshot_date: date | None = None


class ReportConfigCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    description: str | None = None
    metric_types: list[MetricType]
    filters: dict | None = None
    columns: list[str] | None = None


class ReportConfigResponse(BaseModel):
    id: int
    org_id: int
    name: str
    description: str | None = None
    metric_types: list[str]
    filters: dict | None = None
    columns: list[str] | None = None
    created_by: int
    created_at: datetime

    model_config = {"from_attributes": True}


class SearchParams(BaseModel):
    """Multi-criteria search with advanced filtering."""
    search_type: str = Field(..., description="appointments, patients, doctors, expenses")
    keyword: str | None = None
    date_from: date | None = None
    date_to: date | None = None
    status: str | None = None
    department: str | None = None
    specialization: str | None = None
    category: str | None = None
    min_amount: float | None = None
    max_amount: float | None = None
    sort_by: str | None = None
    sort_order: str = "desc"
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
