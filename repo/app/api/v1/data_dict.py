"""
Data dictionary routes.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, get_org_id, RequireRole
from app.models.user import User
from app.schemas.data_governance import DataDictCreate, DataDictUpdate, DataDictResponse
from app.services.data_governance_service import (
    create_data_dict_entry, list_data_dict, update_data_dict_entry,
)

router = APIRouter(prefix="/data-dict", tags=["Data Dictionary"])


@router.post("", response_model=DataDictResponse, status_code=201)
def create_entry(
    req: DataDictCreate,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequireRole("administrator")),
    db: Session = Depends(get_db),
):
    """Create a data dictionary entry. Admin only."""
    data = req.model_dump()
    entry = create_data_dict_entry(db, org_id, data)
    return DataDictResponse.model_validate(entry)


@router.get("", response_model=list[DataDictResponse])
def list_entries(
    category: str | None = Query(default=None),
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List data dictionary entries, optionally filtered by category."""
    entries = list_data_dict(db, org_id, category)
    return [DataDictResponse.model_validate(e) for e in entries]


@router.put("/{entry_id}", response_model=DataDictResponse)
def update_entry(
    entry_id: int,
    req: DataDictUpdate,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequireRole("administrator")),
    db: Session = Depends(get_db),
):
    """Update a data dictionary entry. Admin only."""
    data = req.model_dump(exclude_unset=True)
    entry = update_data_dict_entry(db, entry_id, org_id, data)
    return DataDictResponse.model_validate(entry)
