"""
Tenant isolation tests: verify cross-org data access is denied.
"""

import pytest
from app.models.user import User
from app.models.organization import Organization, OrgMembership
from app.models.role import Role, UserRole, RoleTier
from app.models.permission import Permission
from app.security import hash_password
from app.utils.encryption import encrypt_value


class TestTenantIsolation:
    """Test that users cannot access data from organizations they don't belong to."""

    def _create_second_org_with_user(self, db, client):
        """Create a second user in a separate org."""
        user2 = User(
            username="user2",
            hashed_password=hash_password("Pass1234"),
            email_encrypted=encrypt_value("u2@example.com"),
            full_name="User Two",
        )
        db.add(user2)
        db.commit()
        db.refresh(user2)

        org2 = Organization(name="Other Hospital", code="OTHOSP", created_by=user2.id)
        db.add(org2)
        db.commit()
        db.refresh(org2)

        membership = OrgMembership(user_id=user2.id, org_id=org2.id)
        db.add(membership)

        role = Role(name="Admin2", tier=RoleTier.ADMINISTRATOR, org_id=org2.id)
        db.add(role)
        db.commit()
        db.refresh(role)

        user_role = UserRole(user_id=user2.id, role_id=role.id, org_id=org2.id)
        db.add(user_role)
        db.commit()

        # Login user2
        resp = client.post("/api/v1/auth/login", json={
            "username": "user2",
            "password": "Pass1234",
        })
        token = resp.json()["access_token"]
        return user2, org2, {"Authorization": f"Bearer {token}", "X-Organization-Id": str(org2.id)}

    def test_user_cannot_access_other_org(self, client, db, auth_headers, test_org, admin_role):
        """User from org1 trying to access org2 should get 403."""
        # Create org2 with a different user
        _, org2, _ = self._create_second_org_with_user(db, client)

        # User1 tries to access org2
        headers = {**auth_headers, "X-Organization-Id": str(org2.id)}
        resp = client.get("/api/v1/metrics/dashboard", headers=headers)
        assert resp.status_code == 403
        assert "not a member" in resp.json()["detail"].lower()

    def test_user_can_access_own_org(self, client, db, auth_headers_with_org, admin_role):
        """User accessing their own org should succeed."""
        resp = client.get("/api/v1/metrics/dashboard", headers=auth_headers_with_org)
        assert resp.status_code == 200

    def test_cross_org_approval_access_denied(self, client, db, auth_headers, test_org, admin_role):
        """User from org1 cannot list approvals in org2."""
        _, org2, _ = self._create_second_org_with_user(db, client)

        headers = {**auth_headers, "X-Organization-Id": str(org2.id)}
        resp = client.get("/api/v1/approvals", headers=headers)
        assert resp.status_code == 403
