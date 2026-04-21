# System Design

## Architecture Overview

The Medical Operations Platform follows a **layered architecture** pattern:

```
┌──────────────────────────────────────────────────┐
│                    Clients                        │
│         (Web UI / Mobile / Integration)           │
└───────────────────┬──────────────────────────────┘
                    │ HTTPS (TLS)
┌───────────────────▼──────────────────────────────┐
│              FastAPI Application                  │
│  ┌─────────────────────────────────────────────┐  │
│  │         Middleware Pipeline                  │  │
│  │  CORS → AuditLog → Desensitize → HTTPS     │  │
│  └─────────────────────────────────────────────┘  │
│  ┌─────────────────────────────────────────────┐  │
│  │         API Routes (v1)                     │  │
│  │  auth, users, orgs, roles, approvals,       │  │
│  │  tasks, attachments, metrics, exports,      │  │
│  │  governance, data_dict, audit, notifications│  │
│  └─────────────────────────────────────────────┘  │
│  ┌─────────────────────────────────────────────┐  │
│  │         Dependencies                        │  │
│  │  get_current_user, get_org_id,              │  │
│  │  RequireRole, RequirePermission             │  │
│  └─────────────────────────────────────────────┘  │
│  ┌─────────────────────────────────────────────┐  │
│  │         Service Layer                       │  │
│  │  Business logic, validation, workflows      │  │
│  └─────────────────────────────────────────────┘  │
│  ┌─────────────────────────────────────────────┐  │
│  │         Data Layer (SQLAlchemy ORM)         │  │
│  │  Models, relationships, indexes, encryption │  │
│  └─────────────────────────────────────────────┘  │
└───────────────────┬──────────────────────────────┘
                    │
┌───────────────────▼──────────────────────────────┐
│           PostgreSQL 16                           │
│  Tables: users, organizations, roles,             │
│  permissions, workflows, approvals, tasks,        │
│  attachments, metrics, exports, audit_logs,       │
│  data_versions, data_lineage, notifications       │
└──────────────────────────────────────────────────┘
```

## Security Model

### Four-Tier Role System
1. **Administrator** — Full access, permission bypass, org management
2. **Reviewer** — Approval processing, data review
3. **Auditor** — Read-only audit access, unmasked data view
4. **General** — Basic access per assigned permissions

### Authorization Stack
- **Route-level:** `RequirePermission(resource_domain, operation)` — enforces resource-operation permissions against the user's roles
- **Role-level:** `RequireRole(*allowed_tiers)` — tier-based gate for admin-only operations
- **Object-level:** Service layer validates ownership (uploader, applicant, assignee)
- **Tenant-level:** `get_org_id` dependency verifies org membership on every request

### Data Protection
- PII (email, phone, ID number) encrypted at rest via AES
- Response masking via middleware for non-privileged roles
- Immutable audit logs for all mutating operations
- Token blacklist for logout enforcement

## Key Design Decisions

1. **Idempotency:** Approval submissions use `SHA256(business_number)` as idempotency key with a 24-hour rolling window query — avoids midnight-crossover issues
2. **Workflow Engine:** Supports sequential, parallel (with `required_approvals` threshold), and conditional (expression-based) steps
3. **Background Processing:** Exports run asynchronously via FastAPI BackgroundTasks; SLA monitoring via APScheduler
4. **Versioning:** Data governance creates immutable version snapshots; rollback creates a new version from historical snapshot data
