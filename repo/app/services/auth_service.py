"""
Authentication service: register, login, logout, password recovery.
Includes login lockout logic (5 failures in 10 min → 30 min lockout).
"""

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.config import settings
from app.models.user import User
from app.models.login_attempt import LoginAttempt
from app.security import (
    hash_password,
    verify_password,
    validate_password_strength,
    create_access_token,
    create_refresh_token,
    create_password_reset_token,
    decode_token,
)
from app.utils.encryption import encrypt_value, decrypt_value

logger = logging.getLogger(__name__)

# In-memory token blacklist (for logout). In production, use Redis.
_token_blacklist: set[str] = set()


def is_token_blacklisted(token: str) -> bool:
    return token in _token_blacklist


def blacklist_token(token: str) -> None:
    _token_blacklist.add(token)


def register_user(
    db: Session,
    username: str,
    password: str,
    email: str | None = None,
    full_name: str | None = None,
) -> User:
    """Register a new user with globally unique username."""
    if not validate_password_strength(password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 8 characters and contain both letters and numbers",
        )

    existing = db.query(User).filter(User.username == username).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already exists",
        )

    user = User(
        username=username,
        hashed_password=hash_password(password),
        email_encrypted=encrypt_value(email) if email else None,
        full_name=full_name,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    logger.info(f"User registered: {username}")
    return user


def _check_lockout(db: Session, username: str) -> None:
    """Check if the user is locked out due to too many consecutive failed attempts."""
    window_start = datetime.now(timezone.utc) - timedelta(minutes=settings.LOCKOUT_WINDOW_MINUTES)

    # Find the most recent successful login within the window
    last_success = (
        db.query(LoginAttempt)
        .filter(
            LoginAttempt.username == username,
            LoginAttempt.success.is_(True),
            LoginAttempt.attempted_at >= window_start,
        )
        .order_by(LoginAttempt.attempted_at.desc())
        .first()
    )

    # Count only consecutive failures after the last success
    failure_query = db.query(LoginAttempt).filter(
        LoginAttempt.username == username,
        LoginAttempt.success.is_(False),
        LoginAttempt.attempted_at >= window_start,
    )
    if last_success:
        failure_query = failure_query.filter(
            LoginAttempt.attempted_at > last_success.attempted_at
        )
    consecutive_failures = failure_query.count()

    if consecutive_failures >= settings.LOCKOUT_THRESHOLD:
        # Find the latest failure to calculate lockout end
        latest_failure = failure_query.order_by(LoginAttempt.attempted_at.desc()).first()
        if latest_failure:
            lockout_end = latest_failure.attempted_at + timedelta(minutes=settings.LOCKOUT_DURATION_MINUTES)
            if datetime.now(timezone.utc) < lockout_end:
                remaining = (lockout_end - datetime.now(timezone.utc)).seconds // 60
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Account locked due to too many failed login attempts. Try again in {remaining} minutes.",
                )


def _record_login_attempt(db: Session, username: str, ip_address: str | None, success: bool) -> None:
    attempt = LoginAttempt(username=username, ip_address=ip_address, success=success)
    db.add(attempt)
    db.commit()


def login_user(
    db: Session,
    username: str,
    password: str,
    ip_address: str | None = None,
) -> dict:
    """Authenticate user and return JWT tokens."""
    _check_lockout(db, username)

    user = db.query(User).filter(User.username == username).first()
    if user is None or not verify_password(password, user.hashed_password):
        _record_login_attempt(db, username, ip_address, success=False)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated",
        )

    _record_login_attempt(db, username, ip_address, success=True)

    access_token = create_access_token(data={"sub": str(user.id), "username": user.username})
    refresh_token = create_refresh_token(data={"sub": str(user.id), "username": user.username})

    logger.info(f"User logged in: {username}")
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


def refresh_access_token(refresh_token: str) -> dict:
    """Generate a new access token from a valid refresh token."""
    if is_token_blacklisted(refresh_token):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has been revoked")

    payload = decode_token(refresh_token)
    if payload is None or payload.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    access_token = create_access_token(
        data={"sub": payload["sub"], "username": payload.get("username", "")}
    )
    return {"access_token": access_token, "token_type": "bearer"}


def logout_user(access_token: str, refresh_token: str | None = None) -> None:
    """Blacklist the current access token and optionally the refresh token."""
    blacklist_token(access_token)
    if refresh_token:
        blacklist_token(refresh_token)
    logger.info("User logged out, tokens blacklisted")


def request_password_recovery(db: Session, username: str) -> dict:
    """
    Generate a password reset token.
    In this offline deployment, the token is returned directly in the response.
    In production, the token would be sent via a secure email channel.
    """
    user = db.query(User).filter(User.username == username).first()
    if user is None:
        # Don't reveal whether user exists — return generic message with no token
        logger.info(f"Password recovery requested for unknown user: {username}")
        return {"message": "If the account exists, a recovery token has been generated.", "reset_token": None}

    token = create_password_reset_token(user.id)

    # Token is NOT logged to prevent credential leakage in log aggregators.
    logger.info(f"Password reset token generated for user: {username}")

    return {
        "message": "Password recovery token generated. Use it with the /password-reset endpoint.",
        "reset_token": token,
    }


def reset_password(db: Session, token: str, new_password: str) -> None:
    """Reset password using a valid recovery token."""
    if not validate_password_strength(new_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 8 characters and contain both letters and numbers",
        )

    payload = decode_token(token)
    if payload is None or payload.get("type") != "password_reset":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token")

    user_id = int(payload["sub"])
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    user.hashed_password = hash_password(new_password)
    db.commit()
    logger.info(f"Password reset for user ID {user_id}")
