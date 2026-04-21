"""
User routes: profile view and update.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.user import UserProfileResponse, UserUpdateRequest
from app.services.user_service import get_user_profile, update_user_profile

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserProfileResponse)
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Get current user's profile including organizations and roles."""
    profile = get_user_profile(db, current_user)
    return UserProfileResponse(**profile)


@router.put("/me", response_model=UserProfileResponse)
def update_me(
    req: UserUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update current user's profile. Sensitive fields (phone, ID) are encrypted."""
    update_user_profile(db, current_user, req.email, req.full_name, req.phone, req.id_number)
    profile = get_user_profile(db, current_user)
    return UserProfileResponse(**profile)
