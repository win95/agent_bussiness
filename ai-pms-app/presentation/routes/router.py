# app/api/routes/router.py
from fastapi import APIRouter
from . import (
    dynamic,
    integrations,
    sse,
    analytics,
    staff_management,
)

router = APIRouter()

# Include API routes (WebSocket and dashboard removed)
router.include_router(dynamic.router, prefix="/dynamic", tags=["Dynamic AI Request"])
router.include_router(integrations.router, prefix="/integrations", tags=["Communication Integrations"])
router.include_router(analytics.router, prefix="/analytics", tags=["Advanced Analytics"])
# router.include_router(staff_management.router, prefix="/api/staff", tags=["Staff Management"])  # Temporarily commented
router.include_router(sse.router, tags=["Server-Sent Events"])

api_router = router

__all__ = ["router", "api_router"]