"""
Approval tests: idempotency, workflow advancement, and visibility scoping.
"""

import pytest
from tests.conftest import add_permission
from app.models.approval import WorkflowDefinition, WorkflowType


class TestApprovalIdempotency:
    """Test that duplicate approval submissions within 24h are idempotent."""

    def _setup_workflow(self, db, org_id, user_id):
        wf = WorkflowDefinition(
            org_id=org_id,
            name="Test Workflow",
            workflow_type=WorkflowType.RESOURCE_APPLICATION,
            steps=[{"name": "Step 1", "step_type": "sequential", "assignee_ids": [user_id]}],
            sla_hours=48,
            created_by=user_id,
        )
        db.add(wf)
        db.commit()
        db.refresh(wf)
        return wf

    def test_duplicate_submission_returns_same_instance(self, client, db, test_user, test_org, admin_role):
        user, _ = test_user
        add_permission(db, admin_role.id, "approvals", "create")
        add_permission(db, admin_role.id, "approvals", "read")

        # Login
        resp = client.post("/api/v1/auth/login", json={
            "username": user.username, "password": "TestPass123",
        })
        token = resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}", "X-Organization-Id": str(test_org.id)}

        wf = self._setup_workflow(db, test_org.id, user.id)

        # First submission
        resp1 = client.post("/api/v1/approvals", headers=headers, json={
            "definition_id": wf.id,
            "business_number": "BN-001",
            "form_data": {"key": "value"},
        })
        assert resp1.status_code == 201
        instance_id_1 = resp1.json()["id"]

        # Duplicate submission — same business_number within 24h
        resp2 = client.post("/api/v1/approvals", headers=headers, json={
            "definition_id": wf.id,
            "business_number": "BN-001",
            "form_data": {"key": "different"},
        })
        assert resp2.status_code == 201
        instance_id_2 = resp2.json()["id"]

        # Should return the same instance
        assert instance_id_1 == instance_id_2

    def test_different_business_number_creates_new(self, client, db, test_user, test_org, admin_role):
        user, _ = test_user
        add_permission(db, admin_role.id, "approvals", "create")

        resp = client.post("/api/v1/auth/login", json={
            "username": user.username, "password": "TestPass123",
        })
        token = resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}", "X-Organization-Id": str(test_org.id)}

        wf = self._setup_workflow(db, test_org.id, user.id)

        resp1 = client.post("/api/v1/approvals", headers=headers, json={
            "definition_id": wf.id,
            "business_number": "BN-002",
        })
        resp2 = client.post("/api/v1/approvals", headers=headers, json={
            "definition_id": wf.id,
            "business_number": "BN-003",
        })

        assert resp1.json()["id"] != resp2.json()["id"]
