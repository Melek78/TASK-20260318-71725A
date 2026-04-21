"""
Role and permission service.
"""

from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.role import Role, UserRole, RoleTier
from app.models.permission import Permission
from app.models.organization import OrgMembership


def create_role(db: Session, org_id: int, name: str, tier: RoleTier, description: str | None = None) -> Role:
    existing = db.query(Role).filter(Role.name == name, Role.org_id == org_id).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Role name already exists in this org")
    role = Role(name=name, tier=tier, org_id=org_id, description=description)
    db.add(role)
    db.commit()
    db.refresh(role)
    return role


def update_role(db: Session, role_id: int, org_id: int, name: str | None = None, description: str | None = None) -> Role:
    role = db.query(Role).filter(Role.id == role_id, Role.org_id == org_id).first()
    if role is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")
    if name is not None:
        existing = db.query(Role).filter(Role.name == name, Role.org_id == org_id, Role.id != role_id).first()
        if existing:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Role name already exists")
        role.name = name
    if description is not None:
        role.description = description
    db.commit()
    db.refresh(role)
    return role


def list_roles(db: Session, org_id: int) -> list[Role]:
    return db.query(Role).filter(Role.org_id == org_id).all()


def assign_role_to_user(db: Session, org_id: int, user_id: int, role_id: int) -> UserRole:
    role = db.query(Role).filter(Role.id == role_id, Role.org_id == org_id).first()
    if role is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found in this organization")
    membership = db.query(OrgMembership).filter(
        OrgMembership.user_id == user_id, OrgMembership.org_id == org_id
    ).first()
    if membership is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User is not a member of this organization")
    existing = db.query(UserRole).filter(
        UserRole.user_id == user_id, UserRole.role_id == role_id, UserRole.org_id == org_id
    ).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Role already assigned to user")
    user_role = UserRole(user_id=user_id, role_id=role_id, org_id=org_id)
    db.add(user_role)
    db.commit()
    db.refresh(user_role)
    return user_role


def add_permission_to_role(db: Session, role_id: int, org_id: int, resource_domain: str, operation: str) -> Permission:
    role = db.query(Role).filter(Role.id == role_id, Role.org_id == org_id).first()
    if role is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")
    existing = db.query(Permission).filter(
        Permission.role_id == role_id, Permission.resource_domain == resource_domain, Permission.operation == operation,
    ).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Permission already exists for this role")
    perm = Permission(resource_domain=resource_domain, operation=operation, role_id=role_id)
    db.add(perm)
    db.commit()
    db.refresh(perm)
    return perm
