"""
Role and permission schemas.
"""

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.role import RoleTier


class RoleCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=64)
    tier: RoleTier
    description: str | None = Field(default=None, max_length=256)


class RoleUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=64)
    description: str | None = Field(default=None, max_length=256)


class RoleResponse(BaseModel):
    id: int
    name: str
    tier: RoleTier
    org_id: int
    description: str | None = None
    created_at: datetime
    permissions: list["PermissionResponse"] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class PermissionCreate(BaseModel):
    resource_domain: str = Field(..., min_length=1, max_length=128)
    operation: str = Field(..., min_length=1, max_length=64)


class PermissionResponse(BaseModel):
    id: int
    resource_domain: str
    operation: str
    role_id: int

    model_config = {"from_attributes": True}


class AssignRoleRequest(BaseModel):
    user_id: int
    role_id: int
