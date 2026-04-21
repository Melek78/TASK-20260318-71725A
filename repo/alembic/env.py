"""
Alembic environment configuration — imports all models for autogenerate support.
"""

import os
from logging.config import fileConfig

from sqlalchemy import engine_from_config
from sqlalchemy import pool

from alembic import context

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Override sqlalchemy.url from DATABASE_URL env var if set (for Docker)
database_url = os.environ.get("DATABASE_URL")
if database_url:
    config.set_main_option("sqlalchemy.url", database_url)

# Interpret the config file for Python logging.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Import all models so Alembic can detect them for autogenerate
from app.database import Base
from app.models.user import User
from app.models.organization import Organization, OrgMembership
from app.models.role import Role, UserRole
from app.models.permission import Permission
from app.models.approval import WorkflowDefinition, ApprovalInstance, TaskAssignment
from app.models.attachment import Attachment
from app.models.metric import MetricSnapshot, ReportConfig
from app.models.data_dict import DataDictionary
from app.models.export_task import ExportTask
from app.models.audit_log import AuditLog
from app.models.data_governance import (
    DataVersion, DataLineage, BatchImport, BatchImportDetail,
    CodingRule, BackupRecord, ScheduledTask,
)
from app.models.login_attempt import LoginAttempt
from app.models.notification import Notification

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
