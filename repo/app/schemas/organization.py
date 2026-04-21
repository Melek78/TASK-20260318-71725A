"""
Organization schemas.
"""

from datetime import datetime

from pydantic import BaseModel, Field


class OrganizationCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    code: str = Field(..., min_length=1, max_length=64)
    description: str | None = Field(default=None, max_length=512)


class OrganizationResponse(BaseModel):
    id: int
    name: str
    code: str
    description: str | None = None
    created_by: int
    created_at: datetime

    model_config = {"from_attributes": True}


class OrganizationMemberResponse(BaseModel):
    user_id: int
    username: str
    full_name: str | None = None
    role_name: str | None = None
    role_tier: str | None = None
    joined_at: datetime
