"""
Response desensitization middleware: applies role-based masking to sensitive fields.
"""

import json
import logging

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response, StreamingResponse

from app.security import decode_token
from app.database import SessionLocal
from app.models.role import UserRole, Role, RoleTier
from app.utils.desensitize import apply_desensitization

logger = logging.getLogger(__name__)

# Roles that see unmasked data
_UNMASKED_ROLES = {RoleTier.ADMINISTRATOR, RoleTier.AUDITOR}


class DesensitizeMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)

        # Apply desensitization to all JSON responses regardless of HTTP method
        content_type = response.headers.get("content-type", "")
        if "application/json" not in content_type:
            return response

        # Check if user has roles that bypass masking
        should_mask = self._should_mask(request)
        if not should_mask:
            return response

        # Read and transform body
        try:
            body = b""
            async for chunk in response.body_iterator:
                body += chunk if isinstance(chunk, bytes) else chunk.encode()

            data = json.loads(body)
            masked = self._mask_recursive(data)
            new_body = json.dumps(masked, default=str).encode()

            # Build new headers without content-length (Response sets it automatically)
            new_headers = {
                k: v for k, v in response.headers.items()
                if k.lower() not in ("content-length", "content-type")
            }

            return Response(
                content=new_body,
                status_code=response.status_code,
                headers=new_headers,
                media_type="application/json",
            )
        except Exception as e:
            logger.debug(f"Desensitize middleware skipped: {e}")
            return Response(
                content=body,
                status_code=response.status_code,
                media_type="application/json",
            )

    def _should_mask(self, request: Request) -> bool:
        auth_header = request.headers.get("authorization", "")
        if not auth_header.startswith("Bearer "):
            return True

        token = auth_header[7:]
        payload = decode_token(token)
        if not payload:
            return True

        user_id = payload.get("sub")
        org_header = request.headers.get("x-organization-id")
        if not user_id or not org_header:
            return True

        try:
            org_id = int(org_header)
            db = SessionLocal()
            try:
                roles = (
                    db.query(Role)
                    .join(UserRole, UserRole.role_id == Role.id)
                    .filter(UserRole.user_id == int(user_id), UserRole.org_id == org_id)
                    .all()
                )
                user_tiers = {r.tier for r in roles}
                return not user_tiers.intersection(_UNMASKED_ROLES)
            finally:
                db.close()
        except Exception:
            return True

    def _mask_recursive(self, data):
        if isinstance(data, dict):
            return apply_desensitization({k: self._mask_recursive(v) for k, v in data.items()})
        elif isinstance(data, list):
            return [self._mask_recursive(item) for item in data]
        return data
