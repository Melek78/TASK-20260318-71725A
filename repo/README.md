# Medical Operations & Process Governance Platform API

A comprehensive FastAPI-based middle-platform service for hospital operations management, featuring multi-tenant organization isolation, four-tier role-based access control, approval workflows, data governance, analytics, and security compliance.

## Technology Stack

- **Framework:** FastAPI (Python 3.11+)
- **Database:** PostgreSQL 16 with SQLAlchemy ORM
- **Migrations:** Alembic
- **Authentication:** JWT (access + refresh tokens) via `python-jose`
- **Password Hashing:** bcrypt
- **Encryption:** AES (for PII fields: email, phone, ID number)
- **Background Jobs:** APScheduler (SLA monitoring)
- **Containerization:** Docker + Docker Compose

## Prerequisites

- Python 3.11+
- PostgreSQL 16+
- Docker & Docker Compose (for containerized deployment)

## Quick Start (Docker)

```bash
# Clone and start all services
docker compose up -d --build

# The API will be available at http://localhost:8000
# API docs at http://localhost:8000/docs
```

## Local Development

```bash
# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment (set required env vars or export them)
export DATABASE_URL=postgresql://medops:medops_secret@localhost:5432/medops_db
export SECRET_KEY=change-me-to-a-random-64-char-string-in-production
export AES_KEY=0123456789abcdef0123456789abcdef
export ENFORCE_HTTPS=false  # Disable for local non-TLS development

# Run database migrations
alembic upgrade head

# Start the development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://medops:medops_secret@localhost:5432/medops_db` |
| `SECRET_KEY` | JWT signing key (change in production!) | `change-me-to-a-random-64-char-string-in-production` |
| `AES_KEY` | 32-byte hex key for PII encryption | `0123456789abcdef0123456789abcdef` |
| `STORAGE_DIR` | File storage directory | `./storage` |
| `BACKUP_DIR` | Backup storage directory | `./backups` |
| `ENFORCE_HTTPS` | Enable HTTPS redirect middleware | `true` |
| `LOCKOUT_THRESHOLD` | Failed login attempts before lockout | `5` |
| `LOCKOUT_WINDOW_MINUTES` | Window for counting consecutive failures | `10` |
| `LOCKOUT_DURATION_MINUTES` | Lockout duration | `30` |
| `SLA_DEFAULT_HOURS` | Default SLA for approval workflows | `48` |

## API Overview

All endpoints are prefixed with `/api/v1`. Authentication uses Bearer JWT tokens.

### Authentication (`/api/v1/auth`)
- `POST /register` — Register a new user
- `POST /login` — Authenticate and get JWT tokens
- `POST /logout` — Revoke access + refresh tokens
- `POST /token/refresh` — Refresh access token
- `POST /password-recovery` — Get password reset token (returned in response for offline use)
- `POST /password-reset` — Reset password with token

### Users (`/api/v1/users`)
- `GET /me` — Get current user profile
- `PUT /me` — Update profile (PII fields encrypted)

### Organizations (`/api/v1/organizations`)
- `POST /` — Create organization
- `POST /{org_id}/join` — Join an organization
- `GET /` — List user's organizations

### Roles & Permissions (`/api/v1/roles`)
- `POST /` — Create role (admin only)
- `POST /{role_id}/permissions` — Assign permissions
- `POST /assign` — Assign role to user

### Workflows (`/api/v1/workflows`)
- `POST /` — Create workflow definition (admin only)
- `GET /` — List workflow definitions
- `PUT /{wf_id}` — Update workflow (admin only)

### Approvals (`/api/v1/approvals`)
- `POST /` — Submit approval (idempotent within 24h)
- `GET /` — List approval instances (visibility-scoped)
- `GET /{id}` — Get approval details
- `GET /{id}/trail` — Full audit trail

### Tasks (`/api/v1/tasks`)
- `GET /pending` — List pending tasks for current user
- `POST /{id}/approve` — Approve a task
- `POST /{id}/reject` — Reject a task

### Attachments (`/api/v1/attachments`)
- `POST /upload` — Upload file (max 20MB, SHA-256 dedup)
- `GET /{id}` — Download (ownership-validated)
- `GET /` — List accessible attachments

### Metrics & Analytics (`/api/v1/metrics`)
- `GET /dashboard` — KPI dashboard
- `GET /snapshots` — Query metric snapshots
- `POST /reports` — Create report config
- `POST /search` — Multi-criteria search

### Exports (`/api/v1/exports`)
- `POST /` — Create export task (async, with field whitelist)
- `GET /` — List export tasks
- `GET /{id}/download` — Download export file

### Data Governance (`/api/v1/governance`)
- `POST /rules` — Create coding rule (admin only)
- `POST /import` — Batch import with validation
- `GET /versions/{type}/{id}` — Version history
- `POST /rollback` — Rollback to previous version
- `GET /lineage/{type}/{id}` — Data lineage trace

### Audit Logs (`/api/v1/audit`)
- `GET /logs` — Query audit logs (admin/auditor only)

### Notifications (`/api/v1/notifications`)
- `GET /` — List notifications
- `PUT /{id}/read` — Mark as read

## Security Features

- **Four-tier RBAC:** Administrator, Reviewer, Auditor, General roles
- **Resource-operation permissions:** Fine-grained `RequirePermission(domain, operation)` on all business routes
- **Tenant isolation:** All data scoped by `org_id` with membership verification
- **Object-level authorization:** Attachment/approval access validated by ownership or role
- **Login lockout:** 5 consecutive failures within 10 min → 30 min lockout
- **Token revocation:** Access token blacklist enforced on all authenticated requests
- **PII encryption:** Email, phone, ID number encrypted at rest (AES)
- **Response masking:** Role-based desensitization on all JSON responses
- **Immutable audit logs:** All mutating operations recorded via middleware
- **HTTPS enforcement:** Secure by default (configurable for local dev)

## Running Tests

```bash
# Run the automated test suite
python -m pytest tests/ -v

# Run with coverage
python -m pytest tests/ --cov=app --cov-report=term-missing

# Run the shell-based smoke tests (requires running containers)
bash run_tests.sh
```

## Project Structure

```
repo/
├── app/
│   ├── api/v1/          # Route handlers per domain
│   ├── middleware/       # Audit logging, response desensitization
│   ├── models/          # SQLAlchemy ORM models
│   ├── schemas/         # Pydantic request/response schemas
│   ├── services/        # Business logic layer
│   ├── utils/           # Encryption, file handling, scheduler
│   ├── config.py        # Settings from environment
│   ├── database.py      # DB session management
│   ├── dependencies.py  # Auth, org, permission dependencies
│   ├── main.py          # FastAPI app factory
│   └── security.py      # JWT, password, hashing utilities
├── alembic/             # Database migrations
├── tests/               # Automated test suite (pytest)
├── docker-compose.yml   # Container orchestration
├── Dockerfile           # Container image
└── requirements.txt     # Python dependencies
```
