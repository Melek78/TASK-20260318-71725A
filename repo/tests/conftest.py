"""
Pytest configuration and shared fixtures for the Medical Operations Platform tests.
Uses an in-memory SQLite database for fast, isolated testing.
"""

import os
import sys

# Force test environment before any app imports
# Use a dummy postgres URL so app.database.py engine creation doesn't fail
# on SQLite-incompatible pool args. Tests override get_db to use the test engine.
os.environ["DATABASE_URL"] = "postgresql://test:test@localhost:5432/test_unused"
os.environ["SECRET_KEY"] = "test-secret-key-for-testing-only"
os.environ["AES_KEY"] = "0123456789abcdef0123456789abcdef"
os.environ["STORAGE_DIR"] = "./test_storage"
os.environ["ENFORCE_HTTPS"] = "false"

import pytest
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

# Register JSONB → JSON adapter for SQLite compatibility BEFORE importing models
from sqlalchemy.dialects.sqlite.base import SQLiteTypeCompiler
SQLiteTypeCompiler.visit_JSONB = lambda self, type_, **kw: "JSON"

# Now import app modules
from app.database import Base, get_db
from app.main import app
from app.models.user import User
from app.models.organization import Organization, OrgMembership
from app.models.role import Role, UserRole, RoleTier
from app.models.permission import Permission
from app.security import hash_password
from app.utils.encryption import encrypt_value

# Import all models to register them
from app.models import (
    user, organization, role, permission, approval, attachment,
    audit_log, data_dict, data_governance, export_task,
    login_attempt, metric, notification,
)

# Use a file-based SQLite DB that we recreate each test
TEST_DB_PATH = os.path.join(os.path.dirname(__file__), "test_db.sqlite")

def _make_engine():
    url = f"sqlite:///{TEST_DB_PATH}"
    eng = create_engine(
        url,
        connect_args={"check_same_thread": False},
    )
    return eng

test_engine = _make_engine()


@event.listens_for(test_engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="function")
def db():
    """Create a fresh database for each test function."""
    # Remove old DB file and recreate
    if os.path.exists(TEST_DB_PATH):
        test_engine.dispose()
        os.remove(TEST_DB_PATH)

    Base.metadata.create_all(bind=test_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        test_engine.dispose()
        if os.path.exists(TEST_DB_PATH):
            os.remove(TEST_DB_PATH)


@pytest.fixture(scope="function")
def client(db):
    """Create a test client with overridden DB dependency."""
    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    # Patch SessionLocal in middleware modules to use test session factory
    import app.middleware.audit_middleware as audit_mod
    import app.middleware.desensitize as desensitize_mod
    import app.database as db_mod

    original_session_local = db_mod.SessionLocal
    db_mod.SessionLocal = TestingSessionLocal
    audit_mod.SessionLocal = TestingSessionLocal
    desensitize_mod.SessionLocal = TestingSessionLocal

    with TestClient(app) as c:
        yield c

    # Restore
    db_mod.SessionLocal = original_session_local
    audit_mod.SessionLocal = original_session_local
    desensitize_mod.SessionLocal = original_session_local
    app.dependency_overrides.clear()


@pytest.fixture
def test_user(db):
    """Create a test user and return (user, raw_password)."""
    password = "TestPass123"
    u = User(
        username="testuser",
        hashed_password=hash_password(password),
        email_encrypted=encrypt_value("test@example.com"),
        full_name="Test User",
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u, password


@pytest.fixture
def test_org(db, test_user):
    """Create a test organization with the test user as creator and member."""
    u, _ = test_user
    org = Organization(name="Test Hospital", code="THOSP", created_by=u.id)
    db.add(org)
    db.commit()
    db.refresh(org)

    membership = OrgMembership(user_id=u.id, org_id=org.id)
    db.add(membership)
    db.commit()
    return org


@pytest.fixture
def admin_role(db, test_org, test_user):
    """Create an admin role and assign it to the test user."""
    u, _ = test_user
    r = Role(name="Admin", tier=RoleTier.ADMINISTRATOR, org_id=test_org.id)
    db.add(r)
    db.commit()
    db.refresh(r)

    user_role = UserRole(user_id=u.id, role_id=r.id, org_id=test_org.id)
    db.add(user_role)
    db.commit()
    return r


@pytest.fixture
def general_role(db, test_org, test_user):
    """Create a general role and assign it to the test user."""
    u, _ = test_user
    r = Role(name="Staff", tier=RoleTier.GENERAL, org_id=test_org.id)
    db.add(r)
    db.commit()
    db.refresh(r)

    user_role = UserRole(user_id=u.id, role_id=r.id, org_id=test_org.id)
    db.add(user_role)
    db.commit()
    return r


@pytest.fixture
def auth_headers(client, test_user):
    """Login the test user and return auth headers."""
    u, password = test_user
    resp = client.post("/api/v1/auth/login", json={
        "username": u.username,
        "password": password,
    })
    assert resp.status_code == 200, f"Login failed: {resp.json()}"
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def auth_headers_with_org(auth_headers, test_org):
    """Auth headers with organization context."""
    return {**auth_headers, "X-Organization-Id": str(test_org.id)}


def add_permission(db, role_id, resource_domain, operation):
    """Helper to add a permission to a role."""
    perm = Permission(role_id=role_id, resource_domain=resource_domain, operation=operation)
    db.add(perm)
    db.commit()
    return perm


def create_second_user(db, username="user2", password="Pass1234"):
    """Helper to create a second user."""
    u = User(
        username=username,
        hashed_password=hash_password(password),
        email_encrypted=encrypt_value(f"{username}@example.com"),
        full_name="Second User",
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return u, password
