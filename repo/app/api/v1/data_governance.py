"""
Data governance routes: batch import, versioning, rollback, lineage, coding rules.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, get_org_id, RequireRole, RequirePermission
from app.models.user import User
from app.schemas.data_governance import (
    CodingRuleCreate, CodingRuleResponse, BatchImportResponse, BatchImportDetailResponse,
    DataVersionResponse, DataLineageResponse, RollbackRequest,
)
from app.services.data_governance_service import (
    create_coding_rule, list_coding_rules, process_batch_import,
    get_batch_import, get_batch_details, get_version_history,
    rollback_to_version, get_lineage,
)

router = APIRouter(prefix="/governance", tags=["Data Governance"])


@router.post("/rules", response_model=CodingRuleResponse, status_code=201)
def create_rule(
    req: CodingRuleCreate,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequireRole("administrator")),
    db: Session = Depends(get_db),
):
    """Create a coding/validation rule. Admin only."""
    data = req.model_dump()
    rule = create_coding_rule(db, org_id, data)
    return CodingRuleResponse.model_validate(rule)


@router.get("/rules", response_model=list[CodingRuleResponse])
def list_rules(
    entity_type: str | None = Query(default=None),
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("governance", "read")),
    db: Session = Depends(get_db),
):
    """List active coding rules."""
    rules = list_coding_rules(db, org_id, entity_type)
    return [CodingRuleResponse.model_validate(r) for r in rules]


@router.post("/import", response_model=BatchImportResponse, status_code=201)
def batch_import(
    entity_type: str = Query(...),
    filename: str = Query(default="manual_import"),
    rows: list[dict] = [],
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("governance", "create")),
    db: Session = Depends(get_db),
):
    """Import data with quality validation. Partial success allowed."""
    batch = process_batch_import(db, org_id, current_user.id, entity_type, filename, rows)
    return BatchImportResponse.model_validate(batch)


@router.get("/imports/{batch_id}", response_model=BatchImportResponse)
def get_import(
    batch_id: int,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("governance", "read")),
    db: Session = Depends(get_db),
):
    """Get batch import summary."""
    batch = get_batch_import(db, batch_id, org_id)
    return BatchImportResponse.model_validate(batch)


@router.get("/imports/{batch_id}/details", response_model=list[BatchImportDetailResponse])
def get_import_details(
    batch_id: int,
    status_filter: str | None = Query(default=None),
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("governance", "read")),
    db: Session = Depends(get_db),
):
    """Get batch import row-level details with error info."""
    details = get_batch_details(db, batch_id, org_id, status_filter)
    return [BatchImportDetailResponse.model_validate(d) for d in details]


@router.get("/versions/{entity_type}/{entity_id}", response_model=list[DataVersionResponse])
def versions(
    entity_type: str,
    entity_id: str,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("governance", "read")),
    db: Session = Depends(get_db),
):
    """Get version history for an entity."""
    versions = get_version_history(db, org_id, entity_type, entity_id)
    return [DataVersionResponse.model_validate(v) for v in versions]


@router.post("/rollback", response_model=DataVersionResponse)
def rollback(
    req: RollbackRequest,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequireRole("administrator")),
    db: Session = Depends(get_db),
):
    """Rollback an entity to a previous version. Creates a new version from snapshot."""
    version = rollback_to_version(
        db, org_id, current_user.id, req.entity_type, req.entity_id, req.version_number
    )
    return DataVersionResponse.model_validate(version)


@router.get("/lineage/{entity_type}/{entity_id}", response_model=list[DataLineageResponse])
def lineage(
    entity_type: str,
    entity_id: str,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequirePermission("governance", "read")),
    db: Session = Depends(get_db),
):
    """Get lineage trace for an entity."""
    records = get_lineage(db, org_id, entity_type, entity_id)
    return [DataLineageResponse.model_validate(r) for r in records]
