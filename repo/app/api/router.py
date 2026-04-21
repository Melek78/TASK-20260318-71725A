"""
Aggregate v1 API router — includes all domain routes.
"""

from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.users import router as users_router
from app.api.v1.organizations import router as orgs_router
from app.api.v1.roles import router as roles_router
from app.api.v1.approvals import wf_router, approval_router
from app.api.v1.tasks import router as tasks_router
from app.api.v1.attachments import router as attachments_router
from app.api.v1.metrics import router as metrics_router
from app.api.v1.exports import router as exports_router
from app.api.v1.data_governance import router as governance_router
from app.api.v1.data_dict import router as data_dict_router
from app.api.v1.audit import router as audit_router
from app.api.v1.notifications import router as notifications_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(orgs_router)
api_router.include_router(roles_router)
api_router.include_router(wf_router)
api_router.include_router(approval_router)
api_router.include_router(tasks_router)
api_router.include_router(attachments_router)
api_router.include_router(metrics_router)
api_router.include_router(exports_router)
api_router.include_router(governance_router)
api_router.include_router(data_dict_router)
api_router.include_router(audit_router)
api_router.include_router(notifications_router)
