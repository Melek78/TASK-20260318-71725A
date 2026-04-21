"""
Organization service: create, join, list, manage members.
"""

from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.user import User
from app.models.organization import Organization, OrgMembership
from app.models.role import Role, UserRole, RoleTier


def create_organization(db: Session, user: User, name: str, code: str, description: str | None = None) -> Organization:
    """Create a new org. Creator becomes administrator automatically."""
    existing = db.query(Organization).filter(Organization.code == code).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Organization code '{code}' already exists",
        )

    org = Organization(name=name, code=code, description=description, created_by=user.id)
    db.add(org)
    db.flush()

    # Add creator as member
    membership = OrgMembership(user_id=user.id, org_id=org.id)
    db.add(membership)

    # Create default admin role and assign to creator
    admin_role = Role(
        name="Administrator",
        tier=RoleTier.ADMINISTRATOR,
        org_id=org.id,
        description="Default administrator role",
    )
    db.add(admin_role)
    db.flush()

    user_role = UserRole(user_id=user.id, role_id=admin_role.id, org_id=org.id)
    db.add(user_role)

    # Create other default roles
    for tier, role_name in [
        (RoleTier.REVIEWER, "Reviewer"),
        (RoleTier.GENERAL, "General User"),
        (RoleTier.AUDITOR, "Auditor"),
    ]:
        role = Role(name=role_name, tier=tier, org_id=org.id, description=f"Default {role_name.lower()} role")
        db.add(role)

    db.commit()
    db.refresh(org)
    return org


def join_organization(db: Session, user: User, org_id: int) -> OrgMembership:
    """Join an existing organization."""
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if org is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")

    existing = (
        db.query(OrgMembership)
        .filter(OrgMembership.user_id == user.id, OrgMembership.org_id == org_id)
        .first()
    )
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Already a member of this organization")

    membership = OrgMembership(user_id=user.id, org_id=org_id)
    db.add(membership)

    # Assign default 'General User' role
    general_role = (
        db.query(Role)
        .filter(Role.org_id == org_id, Role.tier == RoleTier.GENERAL)
        .first()
    )
    if general_role:
        user_role = UserRole(user_id=user.id, role_id=general_role.id, org_id=org_id)
        db.add(user_role)

    db.commit()
    db.refresh(membership)
    return membership


def list_user_organizations(db: Session, user_id: int) -> list[Organization]:
    """List all organizations the user belongs to."""
    return (
        db.query(Organization)
        .join(OrgMembership, OrgMembership.org_id == Organization.id)
        .filter(OrgMembership.user_id == user_id)
        .all()
    )


def list_org_members(db: Session, org_id: int) -> list[dict]:
    """List all members of an organization with their roles."""
    memberships = (
        db.query(OrgMembership, User)
        .join(User, User.id == OrgMembership.user_id)
        .filter(OrgMembership.org_id == org_id)
        .all()
    )
    result = []
    for mem, user in memberships:
        user_role = (
            db.query(UserRole, Role)
            .join(Role, Role.id == UserRole.role_id)
            .filter(UserRole.user_id == user.id, UserRole.org_id == org_id)
            .first()
        )
        result.append({
            "user_id": user.id,
            "username": user.username,
            "full_name": user.full_name,
            "role_name": user_role[1].name if user_role else None,
            "role_tier": user_role[1].tier.value if user_role else None,
            "joined_at": mem.joined_at,
        })
    return result
