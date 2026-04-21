# API Specification

## Base URL
```
http://localhost:8000/api/v1
```

## Authentication
All protected endpoints require a Bearer token in the `Authorization` header:
```
Authorization: Bearer <access_token>
```

Organization-scoped endpoints also require:
```
X-Organization-Id: <org_id>
```

## Authentication Endpoints

### POST /auth/register
Register a new user. Username must be globally unique.

**Request Body:**
```json
{
  "username": "string (required)",
  "password": "string (min 8 chars, letters+numbers, required)",
  "email": "string (optional)",
  "full_name": "string (optional)"
}
```

**Responses:**
- `201` — `{"message": "User registered successfully"}`
- `400` — Weak password
- `409` — Username already exists
- `422` — Validation error

### POST /auth/login
Authenticate and receive JWT tokens. Locks out after 5 consecutive failed attempts within 10 minutes.

**Request Body:**
```json
{
  "username": "string",
  "password": "string"
}
```

**Responses:**
- `200` — `{"access_token": "...", "refresh_token": "...", "token_type": "bearer"}`
- `401` — Invalid credentials
- `403` — Account deactivated
- `429` — Account locked (too many failures)

### POST /auth/logout
Revoke the current access token. Token is blacklisted and rejected on subsequent requests.

**Responses:**
- `200` — `{"message": "Logged out successfully"}`

### POST /auth/token/refresh
Get a new access token using a valid refresh token.

**Request Body:**
```json
{
  "refresh_token": "string"
}
```

**Responses:**
- `200` — `{"access_token": "...", "token_type": "bearer"}`
- `401` — Invalid/expired/revoked refresh token

## Error Responses

All error responses follow this format:
```json
{
  "detail": "Human-readable error message"
}
```

### Common HTTP Status Codes
| Code | Meaning |
|------|---------|
| `400` | Bad request / validation failure |
| `401` | Not authenticated / token expired or revoked |
| `403` | Not authorized (missing role/permission) |
| `404` | Resource not found |
| `409` | Conflict (duplicate) |
| `422` | Request validation error |
| `429` | Too many requests (lockout) |
| `500` | Internal server error |

## Permission Model

Protected routes use `RequirePermission(resource_domain, operation)`. The following domains and operations are defined:

| Domain | Operations | Used By |
|--------|-----------|---------|
| `metrics` | `read`, `create` | Dashboard, snapshots, reports, search |
| `exports` | `read`, `create` | Export tasks, download |
| `approvals` | `read`, `create` | Approval instances, audit trails |
| `tasks` | `read`, `execute` | Pending tasks, approve/reject |
| `attachments` | `read`, `create` | Upload, download, list |
| `governance` | `read`, `create` | Rules, imports, versions, lineage |

Administrators bypass all permission checks.

## Interactive Documentation

Full OpenAPI/Swagger documentation is available at:
- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`
