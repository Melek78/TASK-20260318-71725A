"""
User schemas.
"""

from datetime import datetime

from pydantic import BaseModel, Field


class UserResponse(BaseModel):
    id: int
    username: str
    email: str | None = None
    full_name: str | None = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UserUpdateRequest(BaseModel):
    email: str | None = Field(default=None, max_length=255)
    full_name: str | None = Field(default=None, max_length=128)
    phone: str | None = Field(default=None, max_length=20)
    id_number: str | None = Field(default=None, max_length=30)


class UserProfileResponse(BaseModel):
    id: int
    username: str
    email: str | None = None
    full_name: str | None = None
    phone: str | None = None
    id_number: str | None = None
    is_active: bool
    created_at: datetime
    organizations: list[dict] = Field(default_factory=list)
    roles: list[dict] = Field(default_factory=list)

    model_config = {"from_attributes": True}
