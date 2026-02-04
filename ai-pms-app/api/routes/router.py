# app/api/routes/router.py
from fastapi import APIRouter
from . import (
    # dynamic,  # Temporarily disabled - causes circular import
    integrations,
    # staff_management,  # Temporarily disabled due to initialization issues
    # admin,  # Temporarily disabled due to missing dependencies
    # websocket_endpoints,  # Temporarily disabled due to circular imports
    # sse,  # Temporarily disabled due to dependency conflicts
    # analytics,  # Temporarily disabled due to missing dependencies
    # dashboard,  # Temporarily disabled due to circular imports
)

# Mock websocket and dashboard endpoints for now
websocket_endpoints_router = None
dashboard_router = None

router = APIRouter()

# Include API routes
# router.include_router(dynamic.router, prefix="/dynamic", tags=["Dynamic AI Request"])  # Temporarily disabled
router.include_router(integrations.router, prefix="/integrations", tags=["Communication Integrations"])
# router.include_router(staff_management.router, prefix="/api/staff", tags=["Staff Management"])  # Temporarily disabled
# router.include_router(admin.router, prefix="/api/admin", tags=["System Administration"])  # Temporarily disabled
# router.include_router(analytics.router, prefix="/analytics", tags=["Advanced Analytics"])  # Temporarily disabled
# websocket_endpoints and dashboard disabled due to circular imports
# if websocket_endpoints_router:
#     router.include_router(websocket_endpoints.router, tags=["WebSocket Real-time Updates"])
# if dashboard_router:
#     router.include_router(dashboard.router, tags=["Dashboard"])
# router.include_router(sse.router, tags=["Server-Sent Events"])  # Temporarily disabled

__all__ = ["router"]