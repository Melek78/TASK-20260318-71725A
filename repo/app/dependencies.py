"""
FastAPI dependencies: authentication, org context, permission checks.
"""

from fastapi import Depends, HTTPException, status, Header, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.database import get_db
from app.security import decode_token
from app.models.user import User
from app.models.organization import OrgMembership
from app.models.role import UserRole, Role
from app.models.permission import Permission
from app.services.auth_service import is_token_blacklisted

security_scheme = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Extract and validate the current user from the JWT bearer token."""
    # Check if the token has been revoked (logout)
    if is_token_blacklisted(credentials.credentials):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked",
        )
    payload = decode_token(credentials.credentials)
    if payload is None or payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )
    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )
    user = db.query(User).filter(User.id == int(user_id), User.is_active.is_(True)).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )
    return user


def get_org_id(
    x_organization_id: int = Header(..., description="Organization ID for request scoping"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> int:
    """
    Extract org ID from header and verify user membership.
    All org-scoped endpoints must use this dependency.
    """
    membership = (
        db.query(OrgMembership)
        .filter(
            OrgMembership.user_id == current_user.id,
            OrgMembership.org_id == x_organization_id,
        )
        .first()
    )
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this organization",
        )
    return x_organization_id


def get_user_roles_in_org(
    current_user: User = Depends(get_current_user),
    org_id: int = Depends(get_org_id),
    db: Session = Depends(get_db),
) -> list[Role]:
    """Get all roles the current user has in the current organization."""
    user_roles = (
        db.query(Role)
        .join(UserRole, UserRole.role_id == Role.id)
        .filter(UserRole.user_id == current_user.id, UserRole.org_id == org_id)
        .all()
    )
    return user_roles


class RequireRole:
    """Dependency that checks if the user has one of the required role tiers."""

    def __init__(self, *allowed_tiers: str):
        self.allowed_tiers = allowed_tiers

    def __call__(
        self,
        current_user: User = Depends(get_current_user),
        org_id: int = Depends(get_org_id),
        db: Session = Depends(get_db),
    ) -> User:
        user_roles = (
            db.query(Role)
            .join(UserRole, UserRole.role_id == Role.id)
            .filter(UserRole.user_id == current_user.id, UserRole.org_id == org_id)
            .all()
        )
        user_tiers = {r.tier.value for r in user_roles}
        if not user_tiers.intersection(set(self.allowed_tiers)):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires one of roles: {', '.join(self.allowed_tiers)}",
            )
        return current_user


class RequirePermission:
    """Dependency that checks if the user has a specific resource+operation permission."""

    def __init__(self, resource_domain: str, operation: str):
        self.resource_domain = resource_domain
        self.operation = operation

    def __call__(
        self,
        current_user: User = Depends(get_current_user),
        org_id: int = Depends(get_org_id),
        db: Session = Depends(get_db),
    ) -> User:
        # Get user's role IDs in this org
        role_ids = (
            db.query(UserRole.role_id)
            .filter(UserRole.user_id == current_user.id, UserRole.org_id == org_id)
            .all()
        )
        role_id_list = [r[0] for r in role_ids]
        if not role_id_list:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No roles assigned in this organization",
            )

        # Check if any role has the required permission
        perm = (
            db.query(Permission)
            .filter(
                Permission.role_id.in_(role_id_list),
                Permission.resource_domain == self.resource_domain,
                Permission.operation == self.operation,
            )
            .first()
        )
        # Also allow administrators to bypass permission checks
        admin_role = (
            db.query(Role)
            .join(UserRole, UserRole.role_id == Role.id)
            .filter(
                UserRole.user_id == current_user.id,
                UserRole.org_id == org_id,
                Role.tier == "administrator",
            )
            .first()
        )
        if perm is None and admin_role is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing permission: {self.resource_domain}:{self.operation}",
            )
        return current_user
