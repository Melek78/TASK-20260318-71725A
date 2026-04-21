"""
Authentication tests: register, login, lockout, logout+blacklist, password reset.
"""

import pytest
from app.services.auth_service import _token_blacklist


class TestRegistration:
    def test_register_success(self, client):
        resp = client.post("/api/v1/auth/register", json={
            "username": "newuser",
            "password": "StrongPass1",
            "email": "new@example.com",
        })
        assert resp.status_code == 201
        assert resp.json()["message"] == "User registered successfully"

    def test_register_duplicate_username(self, client, test_user):
        user, _ = test_user
        resp = client.post("/api/v1/auth/register", json={
            "username": user.username,
            "password": "AnotherPass1",
        })
        assert resp.status_code == 409
        assert "already exists" in resp.json()["detail"]

    def test_register_weak_password(self, client):
        resp = client.post("/api/v1/auth/register", json={
            "username": "weakuser",
            "password": "short",
        })
        assert resp.status_code == 422  # Pydantic validation

    def test_register_password_no_numbers(self, client):
        resp = client.post("/api/v1/auth/register", json={
            "username": "weakuser2",
            "password": "onlylettershere",
        })
        assert resp.status_code == 422


class TestLogin:
    def test_login_success(self, client, test_user):
        user, password = test_user
        resp = client.post("/api/v1/auth/login", json={
            "username": user.username,
            "password": password,
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    def test_login_invalid_password(self, client, test_user):
        user, _ = test_user
        resp = client.post("/api/v1/auth/login", json={
            "username": user.username,
            "password": "WrongPassword1",
        })
        assert resp.status_code == 401

    def test_login_nonexistent_user(self, client):
        resp = client.post("/api/v1/auth/login", json={
            "username": "nonexistent",
            "password": "SomePass1",
        })
        assert resp.status_code == 401


class TestLockout:
    def test_lockout_after_consecutive_failures(self, client, test_user):
        user, _ = test_user
        statuses = []
        # Send enough failures to trigger lockout (threshold is 5)
        for _ in range(7):
            resp = client.post("/api/v1/auth/login", json={
                "username": user.username,
                "password": "WrongPass1",
            })
            statuses.append(resp.status_code)

        # Should have at least one 429 (lockout) after the threshold
        assert 429 in statuses, f"Expected 429 in statuses but got: {statuses}"
        # First few should be 401
        assert statuses[0] == 401

    def test_successful_login_resets_consecutive_count(self, client, test_user):
        user, password = test_user
        # 3 failures
        for _ in range(3):
            client.post("/api/v1/auth/login", json={
                "username": user.username,
                "password": "WrongPass1",
            })

        # 1 success — should reset counter
        resp = client.post("/api/v1/auth/login", json={
            "username": user.username,
            "password": password,
        })
        assert resp.status_code == 200

        # 3 more failures — should NOT trigger lockout (only 3 consecutive, not 5)
        for _ in range(3):
            client.post("/api/v1/auth/login", json={
                "username": user.username,
                "password": "WrongPass1",
            })

        # Should still be able to login (only 3 consecutive failures after success)
        resp = client.post("/api/v1/auth/login", json={
            "username": user.username,
            "password": password,
        })
        assert resp.status_code == 200


class TestLogout:
    def test_logout_revokes_access_token(self, client, test_user):
        user, password = test_user
        # Login
        login_resp = client.post("/api/v1/auth/login", json={
            "username": user.username,
            "password": password,
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Logout
        resp = client.post("/api/v1/auth/logout", headers=headers)
        assert resp.status_code == 200

        # Subsequent request with same token should be rejected
        resp = client.get("/api/v1/users/me", headers=headers)
        assert resp.status_code == 401
        assert "revoked" in resp.json()["detail"].lower()

    def test_logout_revokes_refresh_token(self, client, test_user):
        """After logout with refresh_token, the refresh token should be revoked."""
        user, password = test_user
        login_resp = client.post("/api/v1/auth/login", json={
            "username": user.username,
            "password": password,
        })
        data = login_resp.json()
        access_token = data["access_token"]
        refresh_token = data["refresh_token"]
        headers = {"Authorization": f"Bearer {access_token}"}

        # Logout with refresh token in body
        resp = client.post("/api/v1/auth/logout", headers=headers, json={
            "refresh_token": refresh_token,
        })
        assert resp.status_code == 200

        # Attempting to refresh with the revoked token should fail
        resp = client.post("/api/v1/auth/token/refresh", json={
            "refresh_token": refresh_token,
        })
        assert resp.status_code == 401
        assert "revoked" in resp.json()["detail"].lower()

    def test_logout_blacklist_cleanup(self, client, test_user):
        """Verify the token is actually in the blacklist after logout."""
        user, password = test_user
        login_resp = client.post("/api/v1/auth/login", json={
            "username": user.username,
            "password": password,
        })
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Logout
        client.post("/api/v1/auth/logout", headers=headers)

        # Verify token is blacklisted
        from app.services.auth_service import is_token_blacklisted
        assert is_token_blacklisted(token) is True


class TestPasswordReset:
    def test_password_recovery_returns_token(self, client, test_user):
        """For existing user, reset_token should be returned."""
        user, _ = test_user
        resp = client.post("/api/v1/auth/password-recovery", json={
            "username": user.username,
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["reset_token"] is not None
        assert len(data["reset_token"]) > 0

    def test_password_recovery_unknown_user_returns_null_token(self, client):
        """Should not reveal whether user exists — token should be null."""
        resp = client.post("/api/v1/auth/password-recovery", json={
            "username": "nonexistent",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["reset_token"] is None

    def test_end_to_end_password_reset(self, client, test_user):
        """Full flow: recover token → reset password → login with new password."""
        user, old_password = test_user

        # Step 1: Get reset token
        resp = client.post("/api/v1/auth/password-recovery", json={
            "username": user.username,
        })
        reset_token = resp.json()["reset_token"]
        assert reset_token is not None

        # Step 2: Reset password
        new_password = "NewSecure123"
        resp = client.post("/api/v1/auth/password-reset", json={
            "token": reset_token,
            "new_password": new_password,
        })
        assert resp.status_code == 200

        # Step 3: Login with new password succeeds
        resp = client.post("/api/v1/auth/login", json={
            "username": user.username,
            "password": new_password,
        })
        assert resp.status_code == 200

        # Step 4: Old password no longer works
        resp = client.post("/api/v1/auth/login", json={
            "username": user.username,
            "password": old_password,
        })
        assert resp.status_code == 401

    def test_invalid_reset_token_rejected(self, client):
        """Invalid token should be rejected."""
        resp = client.post("/api/v1/auth/password-reset", json={
            "token": "invalid-token-value",
            "new_password": "ValidPass123",
        })
        assert resp.status_code == 400
