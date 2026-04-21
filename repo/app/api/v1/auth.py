"""
Auth routes: register, login, logout, password recovery/reset, token refresh.
"""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, security_scheme
from app.models.user import User
from app.schemas.auth import (
    RegisterRequest, LoginRequest, TokenResponse,
    RefreshTokenRequest, PasswordRecoveryRequest, PasswordResetRequest,
)
from app.schemas.common import MessageResponse
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=MessageResponse, status_code=201)
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    """Register a new user. Username must be globally unique."""
    auth_service.register_user(db, req.username, req.password, req.email, req.full_name)
    return MessageResponse(message="User registered successfully")


@router.post("/login", response_model=TokenResponse)
def login(req: LoginRequest, request: Request, db: Session = Depends(get_db)):
    """Authenticate and receive JWT tokens. Locks out after 5 failed attempts in 10 min."""
    ip = request.client.host if request.client else None
    result = auth_service.login_user(db, req.username, req.password, ip)
    return TokenResponse(**result)


@router.post("/logout", response_model=MessageResponse)
def logout(
    request: Request,
    body: RefreshTokenRequest | None = None,
    current_user: User = Depends(get_current_user),
):
    """Invalidate the current access token and optionally the refresh token."""
    auth_header = request.headers.get("authorization", "")
    access_token = auth_header[7:] if auth_header.startswith("Bearer ") else None
    refresh_token = body.refresh_token if body else None
    if access_token:
        auth_service.logout_user(access_token, refresh_token)
    return MessageResponse(message="Logged out successfully")


@router.post("/token/refresh", response_model=dict)
def refresh_token(req: RefreshTokenRequest):
    """Get a new access token using a valid refresh token."""
    return auth_service.refresh_access_token(req.refresh_token)


@router.post("/password-recovery", response_model=dict)
def password_recovery(req: PasswordRecoveryRequest, db: Session = Depends(get_db)):
    """Request password recovery. Returns reset token for offline use."""
    return auth_service.request_password_recovery(db, req.username)


@router.post("/password-reset", response_model=MessageResponse)
def password_reset(req: PasswordResetRequest, db: Session = Depends(get_db)):
    """Reset password using a valid recovery token."""
    auth_service.reset_password(db, req.token, req.new_password)
    return MessageResponse(message="Password reset successfully")
