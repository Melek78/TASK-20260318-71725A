"""
Organization routes: create, list, join, members.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, get_org_id, RequireRole
from app.models.user import User
from app.schemas.organization import OrganizationCreate, OrganizationResponse, OrganizationMemberResponse
from app.schemas.common import MessageResponse
from app.services.org_service import (
    create_organization, join_organization, list_user_organizations, list_org_members,
)

router = APIRouter(prefix="/organizations", tags=["Organizations"])


@router.post("", response_model=OrganizationResponse, status_code=201)
def create_org(
    req: OrganizationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new organization. Creator becomes administrator automatically."""
    org = create_organization(db, current_user, req.name, req.code, req.description)
    return OrganizationResponse.model_validate(org)


@router.get("", response_model=list[OrganizationResponse])
def list_orgs(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """List all organizations the current user belongs to."""
    orgs = list_user_organizations(db, current_user.id)
    return [OrganizationResponse.model_validate(o) for o in orgs]


@router.post("/{org_id}/join", response_model=MessageResponse)
def join_org(
    org_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Join an existing organization. User gets default 'General User' role."""
    join_organization(db, current_user, org_id)
    return MessageResponse(message="Joined organization successfully")


@router.get("/{org_id}/members", response_model=list[OrganizationMemberResponse])
def get_members(
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequireRole("administrator", "reviewer")),
    db: Session = Depends(get_db),
):
    """List members of an organization. Requires admin or reviewer role."""
    members = list_org_members(db, org_id)
    return [OrganizationMemberResponse(**m) for m in members]
