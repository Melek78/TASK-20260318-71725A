"""
User service: profile management with encrypted sensitive fields.
"""

from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.user import User
from app.models.organization import OrgMembership, Organization
from app.models.role import UserRole, Role
from app.utils.encryption import encrypt_value, decrypt_value


def get_user_profile(db: Session, user: User) -> dict:
    """Get full user profile including orgs and roles."""
    # Decrypt sensitive fields if present
    phone = None
    id_number = None
    email = None
    if user.phone_encrypted:
        try:
            phone = decrypt_value(user.phone_encrypted)
        except Exception:
            phone = "[decryption error]"
    if user.id_number_encrypted:
        try:
            id_number = decrypt_value(user.id_number_encrypted)
        except Exception:
            id_number = "[decryption error]"
    if user.email_encrypted:
        try:
            email = decrypt_value(user.email_encrypted)
        except Exception:
            email = "[decryption error]"

    # Get organizations
    memberships = (
        db.query(OrgMembership, Organization)
        .join(Organization, Organization.id == OrgMembership.org_id)
        .filter(OrgMembership.user_id == user.id)
        .all()
    )
    orgs = [
        {"id": org.id, "name": org.name, "code": org.code, "joined_at": str(mem.joined_at)}
        for mem, org in memberships
    ]

    # Get roles across all orgs
    user_roles = (
        db.query(UserRole, Role)
        .join(Role, Role.id == UserRole.role_id)
        .filter(UserRole.user_id == user.id)
        .all()
    )
    roles = [
        {"role_id": role.id, "name": role.name, "tier": role.tier.value, "org_id": ur.org_id}
        for ur, role in user_roles
    ]

    return {
        "id": user.id,
        "username": user.username,
        "email": email,
        "full_name": user.full_name,
        "phone": phone,
        "id_number": id_number,
        "is_active": user.is_active,
        "created_at": user.created_at,
        "organizations": orgs,
        "roles": roles,
    }


def update_user_profile(
    db: Session,
    user: User,
    email: str | None = None,
    full_name: str | None = None,
    phone: str | None = None,
    id_number: str | None = None,
) -> User:
    """Update user profile, encrypting sensitive fields."""
    if email is not None:
        user.email_encrypted = encrypt_value(email)
    if full_name is not None:
        user.full_name = full_name
    if phone is not None:
        user.phone_encrypted = encrypt_value(phone)
    if id_number is not None:
        user.id_number_encrypted = encrypt_value(id_number)

    db.commit()
    db.refresh(user)
    return user
