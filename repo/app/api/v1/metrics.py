"""
Metrics routes: dashboard, snapshots, reports, multi-criteria search.
"""

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, get_org_id, RequirePermission
from app.models.user import User
from app.schemas.metric import (
    DashboardResponse, MetricSnapshotResponse, ReportConfigCreate,
    ReportConfigResponse, SearchParams,
)
from app.schemas.common import PaginatedResponse
from app.services.metric_service import (
    get_dashboard, query_snapshots, create_report_config,
    list_report_configs, execute_report, multi_criteria_search,
)

router = APIRouter(prefix="/metrics", tags=["Metrics & Analytics"])


@router.get("/dashboard", response_model=DashboardResponse)
def dashboard(
    snapshot_date: date | None = Query(default=None),
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("metrics", "read")),
    db: Session = Depends(get_db),
):
    """Get KPI dashboard with latest metrics across all types."""
    data = get_dashboard(db, org_id, snapshot_date)
    return DashboardResponse(**data)


@router.get("/snapshots", response_model=PaginatedResponse[MetricSnapshotResponse])
def snapshots(
    metric_type: str | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("metrics", "read")),
    db: Session = Depends(get_db),
):
    """Query metric snapshots with date range and type filter."""
    items, total = query_snapshots(db, org_id, metric_type, date_from, date_to, page, page_size)
    total_pages = (total + page_size - 1) // page_size
    return PaginatedResponse(
        items=[MetricSnapshotResponse.model_validate(i) for i in items],
        total=total, page=page, page_size=page_size, total_pages=total_pages,
    )


@router.post("/reports", response_model=ReportConfigResponse, status_code=201)
def create_report(
    req: ReportConfigCreate,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("metrics", "create")),
    db: Session = Depends(get_db),
):
    """Create a custom report configuration."""
    data = req.model_dump()
    report = create_report_config(db, org_id, current_user.id, data)
    return ReportConfigResponse.model_validate(report)


@router.get("/reports", response_model=list[ReportConfigResponse])
def list_reports(
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("metrics", "read")),
    db: Session = Depends(get_db),
):
    """List saved report configurations."""
    reports = list_report_configs(db, org_id)
    return [ReportConfigResponse.model_validate(r) for r in reports]


@router.get("/reports/{report_id}/execute")
def run_report(
    report_id: int,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("metrics", "read")),
    db: Session = Depends(get_db),
):
    """Execute a saved report and return results."""
    return execute_report(db, report_id, org_id)


@router.post("/search")
def search(
    params: SearchParams,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("metrics", "read")),
    db: Session = Depends(get_db),
):
    """Multi-criteria search across appointments, patients, doctors, expenses."""
    results, total = multi_criteria_search(db, org_id, params.model_dump())
    total_pages = (total + params.page_size - 1) // params.page_size
    return {"items": results, "total": total, "page": params.page,
            "page_size": params.page_size, "total_pages": total_pages}
