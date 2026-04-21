"""
Audit middleware: intercepts all state-changing requests and writes immutable audit logs.
"""

import json
import logging
import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.database import SessionLocal
from app.models.audit_log import AuditLog
from app.security import decode_token

logger = logging.getLogger(__name__)

# Methods that mutate state
_MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


class AuditMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        response: Response = await call_next(request)
        duration_ms = int((time.time() - start_time) * 1000)

        if request.method in _MUTATING_METHODS and response.status_code < 500:
            try:
                self._record_audit(request, response, duration_ms)
            except Exception as e:
                logger.error(f"Audit middleware error: {e}")

        return response

    def _record_audit(self, request: Request, response: Response, duration_ms: int):
        # Extract user info from auth header
        user_id = None
        username = None
        auth_header = request.headers.get("authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]
            payload = decode_token(token)
            if payload:
                user_id = int(payload.get("sub", 0)) or None
                username = payload.get("username")

        org_id = None
        org_header = request.headers.get("x-organization-id")
        if org_header:
            try:
                org_id = int(org_header)
            except ValueError:
                pass

        # Determine resource type and action from path
        path = request.url.path
        parts = [p for p in path.split("/") if p and p != "api" and p != "v1"]
        resource_type = parts[0] if parts else "unknown"
        resource_id = parts[1] if len(parts) > 1 else None

        action_map = {"POST": "create", "PUT": "update", "PATCH": "update", "DELETE": "delete"}
        action = action_map.get(request.method, request.method.lower())

        ip_address = request.client.host if request.client else None

        db = SessionLocal()
        try:
            log = AuditLog(
                org_id=org_id,
                user_id=user_id,
                username=username,
                action=action,
                resource_type=resource_type,
                resource_id=str(resource_id) if resource_id else None,
                details={
                    "method": request.method,
                    "path": path,
                    "status_code": response.status_code,
                    "duration_ms": duration_ms,
                },
                ip_address=ip_address,
            )
            db.add(log)
            db.commit()
        except Exception as e:
            logger.error(f"Failed to write audit log: {e}")
            db.rollback()
        finally:
            db.close()
