"""
Permission enforcement tests: verify RequirePermission is enforced on routes,
admin bypass works, and denied users get 403.
"""

import pytest
from tests.conftest import add_permission


class TestPermissionEnforcement:
    """Test that routes return 403 when user lacks the required permission."""

    def test_metrics_dashboard_requires_permission(self, client, auth_headers_with_org, general_role):
        """General user without metrics:read permission should get 403."""
        resp = client.get("/api/v1/metrics/dashboard", headers=auth_headers_with_org)
        assert resp.status_code == 403
        assert "Missing permission" in resp.json()["detail"]

    def test_metrics_dashboard_allowed_with_permission(self, client, db, auth_headers_with_org, general_role):
        """General user with metrics:read permission should succeed."""
        add_permission(db, general_role.id, "metrics", "read")
        resp = client.get("/api/v1/metrics/dashboard", headers=auth_headers_with_org)
        assert resp.status_code == 200

    def test_exports_create_requires_permission(self, client, auth_headers_with_org, general_role):
        resp = client.post("/api/v1/exports", headers=auth_headers_with_org, json={
            "export_type": "metrics",
            "field_whitelist": ["id", "metric_type"],
        })
        assert resp.status_code == 403

    def test_tasks_pending_requires_permission(self, client, auth_headers_with_org, general_role):
        resp = client.get("/api/v1/tasks/pending", headers=auth_headers_with_org)
        assert resp.status_code == 403

    def test_attachments_list_requires_permission(self, client, auth_headers_with_org, general_role):
        resp = client.get("/api/v1/attachments", headers=auth_headers_with_org)
        assert resp.status_code == 403

    def test_governance_rules_requires_permission(self, client, auth_headers_with_org, general_role):
        resp = client.get("/api/v1/governance/rules", headers=auth_headers_with_org)
        assert resp.status_code == 403


class TestAdminBypass:
    """Test that administrators bypass permission checks."""

    def test_admin_can_access_metrics_without_explicit_permission(self, client, auth_headers_with_org, admin_role):
        resp = client.get("/api/v1/metrics/dashboard", headers=auth_headers_with_org)
        assert resp.status_code == 200

    def test_admin_can_access_exports(self, client, auth_headers_with_org, admin_role):
        resp = client.get("/api/v1/exports", headers=auth_headers_with_org)
        assert resp.status_code == 200

    def test_admin_can_access_tasks(self, client, auth_headers_with_org, admin_role):
        resp = client.get("/api/v1/tasks/pending", headers=auth_headers_with_org)
        assert resp.status_code == 200

    def test_admin_can_access_attachments(self, client, auth_headers_with_org, admin_role):
        resp = client.get("/api/v1/attachments", headers=auth_headers_with_org)
        assert resp.status_code == 200

    def test_admin_can_access_governance(self, client, auth_headers_with_org, admin_role):
        resp = client.get("/api/v1/governance/rules", headers=auth_headers_with_org)
        assert resp.status_code == 200


class TestRouteAuthorization:
    """Test 401/403 for unauthenticated and unauthorized requests."""

    def test_unauthenticated_request_returns_401(self, client):
        resp = client.get("/api/v1/users/me")
        assert resp.status_code in (401, 403)  # HTTPBearer returns 403 for missing header

    def test_invalid_token_returns_401(self, client):
        resp = client.get("/api/v1/users/me", headers={"Authorization": "Bearer invalidtoken"})
        assert resp.status_code == 401

    def test_non_member_org_returns_403(self, client, auth_headers, test_org):
        """User accessing an org they don't belong to should get 403."""
        # Use a non-existent org ID
        headers = {**auth_headers, "X-Organization-Id": "99999"}
        resp = client.get("/api/v1/metrics/dashboard", headers=headers)
        assert resp.status_code == 403
