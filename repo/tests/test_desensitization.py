"""
Desensitization tests: verify masking on GET and non-GET responses.
"""

import pytest
from app.models.role import Role, UserRole, RoleTier
from app.models.permission import Permission
from app.utils.encryption import encrypt_value


class TestDesensitization:
    """Test that sensitive fields are masked in responses."""

    def test_get_profile_masks_sensitive_fields_for_general_user(self, client, db, test_user, test_org, general_role):
        """General user should see masked email/phone in GET response."""
        user, password = test_user
        # Set phone and id_number
        user.phone_encrypted = encrypt_value("13812345678")
        user.id_number_encrypted = encrypt_value("110101199001011234")
        db.commit()

        # Login
        resp = client.post("/api/v1/auth/login", json={
            "username": user.username,
            "password": password,
        })
        token = resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}", "X-Organization-Id": str(test_org.id)}

        # Get profile
        resp = client.get("/api/v1/users/me", headers=headers)
        assert resp.status_code == 200
        data = resp.json()

        # Phone should be masked (contains asterisks)
        if data.get("phone"):
            assert "*" in data["phone"]
        # Email should be masked
        if data.get("email"):
            assert "*" in data["email"]

    def test_put_profile_also_masks_response(self, client, db, test_user, test_org, general_role):
        """Non-GET (PUT) responses should also have masking applied."""
        user, password = test_user

        resp = client.post("/api/v1/auth/login", json={
            "username": user.username,
            "password": password,
        })
        token = resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}", "X-Organization-Id": str(test_org.id)}

        # Update profile (PUT)
        resp = client.put("/api/v1/users/me", headers=headers, json={
            "phone": "13899998888",
        })
        assert resp.status_code == 200
        data = resp.json()

        # Phone in PUT response should also be masked for general user
        if data.get("phone"):
            assert "*" in data["phone"]

    def test_unmasked_roles_includes_admin_and_auditor(self):
        """Verify that _UNMASKED_ROLES configuration includes admin and auditor."""
        from app.middleware.desensitize import _UNMASKED_ROLES
        from app.models.role import RoleTier
        assert RoleTier.ADMINISTRATOR in _UNMASKED_ROLES
        assert RoleTier.AUDITOR in _UNMASKED_ROLES
        # General users should NOT be in unmasked roles
        assert RoleTier.GENERAL not in _UNMASKED_ROLES
