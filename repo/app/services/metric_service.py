"""
Metric service: dashboard aggregation, snapshots, reports, multi-criteria search.
"""

from datetime import date, datetime, timezone

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.metric import MetricSnapshot, MetricType, ReportConfig


def get_dashboard(db: Session, org_id: int, snapshot_date: date | None = None) -> dict:
    target_date = snapshot_date or date.today()
    result = {}
    for mt in MetricType:
        snap = (
            db.query(MetricSnapshot)
            .filter(MetricSnapshot.org_id == org_id, MetricSnapshot.metric_type == mt,
                    MetricSnapshot.snapshot_date <= target_date)
            .order_by(MetricSnapshot.snapshot_date.desc())
            .first()
        )
        result[mt.value] = snap.value if snap else None
    result["snapshot_date"] = str(target_date)
    return result


def query_snapshots(db: Session, org_id: int, metric_type: str | None = None,
                    date_from: date | None = None, date_to: date | None = None,
                    page: int = 1, page_size: int = 20) -> tuple[list[MetricSnapshot], int]:
    q = db.query(MetricSnapshot).filter(MetricSnapshot.org_id == org_id)
    if metric_type:
        q = q.filter(MetricSnapshot.metric_type == metric_type)
    if date_from:
        q = q.filter(MetricSnapshot.snapshot_date >= date_from)
    if date_to:
        q = q.filter(MetricSnapshot.snapshot_date <= date_to)
    total = q.count()
    items = q.order_by(MetricSnapshot.snapshot_date.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return items, total


def create_report_config(db: Session, org_id: int, user_id: int, data: dict) -> ReportConfig:
    report = ReportConfig(
        org_id=org_id, name=data["name"], description=data.get("description"),
        metric_types=[mt.value if hasattr(mt, 'value') else mt for mt in data["metric_types"]],
        filters=data.get("filters"), columns=data.get("columns"), created_by=user_id,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def list_report_configs(db: Session, org_id: int) -> list[ReportConfig]:
    return db.query(ReportConfig).filter(ReportConfig.org_id == org_id).all()


def execute_report(db: Session, report_id: int, org_id: int) -> dict:
    report = db.query(ReportConfig).filter(ReportConfig.id == report_id, ReportConfig.org_id == org_id).first()
    if not report:
        from fastapi import HTTPException, status
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")

    results = {}
    for mt in report.metric_types:
        q = db.query(MetricSnapshot).filter(
            MetricSnapshot.org_id == org_id, MetricSnapshot.metric_type == mt
        )
        if report.filters:
            if "date_from" in report.filters:
                q = q.filter(MetricSnapshot.snapshot_date >= report.filters["date_from"])
            if "date_to" in report.filters:
                q = q.filter(MetricSnapshot.snapshot_date <= report.filters["date_to"])
        snapshots = q.order_by(MetricSnapshot.snapshot_date.desc()).limit(100).all()
        results[mt] = [{"date": str(s.snapshot_date), "value": s.value} for s in snapshots]
    return {"report_id": report.id, "report_name": report.name, "results": results}


def multi_criteria_search(db: Session, org_id: int, params: dict) -> tuple[list[dict], int]:
    """Search metric snapshots using multi-criteria filters."""
    q = db.query(MetricSnapshot).filter(MetricSnapshot.org_id == org_id)
    search_type = params.get("search_type")
    if search_type:
        type_map = {"appointments": MetricType.APPOINTMENT, "patients": MetricType.PATIENT,
                     "doctors": MetricType.DOCTOR, "expenses": MetricType.EXPENSE}
        mt = type_map.get(search_type)
        if mt:
            q = q.filter(MetricSnapshot.metric_type == mt)

    if params.get("date_from"):
        q = q.filter(MetricSnapshot.snapshot_date >= params["date_from"])
    if params.get("date_to"):
        q = q.filter(MetricSnapshot.snapshot_date <= params["date_to"])

    total = q.count()
    page = params.get("page", 1)
    page_size = params.get("page_size", 20)
    items = q.order_by(MetricSnapshot.snapshot_date.desc()).offset((page - 1) * page_size).limit(page_size).all()
    results = [{"id": s.id, "metric_type": s.metric_type.value, "value": s.value,
                "snapshot_date": str(s.snapshot_date)} for s in items]
    return results, total
