"""
Role and permission routes.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, get_org_id, RequireRole
from app.models.user import User
from app.schemas.role import (
    RoleCreate, RoleUpdate, RoleResponse, PermissionCreate, PermissionResponse, AssignRoleRequest,
)
from app.schemas.common import MessageResponse
from app.services.role_service import (
    create_role, update_role, list_roles, assign_role_to_user, add_permission_to_role,
)

router = APIRouter(prefix="/roles", tags=["Roles & Permissions"])


@router.post("", response_model=RoleResponse, status_code=201)
def create_new_role(
    req: RoleCreate,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequireRole("administrator")),
    db: Session = Depends(get_db),
):
    """Create a new role in the organization. Admin only."""
    role = create_role(db, org_id, req.name, req.tier, req.description)
    return RoleResponse.model_validate(role)


@router.put("/{role_id}", response_model=RoleResponse)
def update_existing_role(
    role_id: int,
    req: RoleUpdate,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequireRole("administrator")),
    db: Session = Depends(get_db),
):
    """Update a role. Admin only."""
    role = update_role(db, role_id, org_id, req.name, req.description)
    return RoleResponse.model_validate(role)


@router.get("", response_model=list[RoleResponse])
def list_org_roles(
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequireRole("administrator", "reviewer")),
    db: Session = Depends(get_db),
):
    """List all roles in the organization. Admin or reviewer."""
    roles = list_roles(db, org_id)
    return [RoleResponse.model_validate(r) for r in roles]


@router.post("/{role_id}/permissions", response_model=PermissionResponse, status_code=201)
def add_permission(
    role_id: int,
    req: PermissionCreate,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequireRole("administrator")),
    db: Session = Depends(get_db),
):
    """Add a permission to a role. Admin only."""
    perm = add_permission_to_role(db, role_id, org_id, req.resource_domain, req.operation)
    return PermissionResponse.model_validate(perm)


@router.post("/assign", response_model=MessageResponse, status_code=201)
def assign_role(
    req: AssignRoleRequest,
    org_id: int = Depends(get_org_id),
    current_user: User = Depends(RequireRole("administrator")),
    db: Session = Depends(get_db),
):
    """Assign a role to a user. Admin only."""
    assign_role_to_user(db, org_id, req.user_id, req.role_id)
    return MessageResponse(message="Role assigned successfully")
