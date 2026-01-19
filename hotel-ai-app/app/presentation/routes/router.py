# app/api/routes/router.py
from fastapi import APIRouter
from . import (
    auth,
    dynamic,
    integrations,
    reservations,
    rooms,
    reviews,
    migrations,
    seed,
    # websocket_endpoints,  # Temporarily disabled due to circular imports
    sse,
    analytics,
    # dashboard,  # Temporarily disabled due to circular imports
)

# Mock websocket and dashboard endpoints for now
websocket_endpoints_router = None
dashboard_router = None

router = APIRouter()

# Include API routes
router.include_router(auth.router, tags=["Authentication"])
router.include_router(dynamic.router, prefix="/dynamic", tags=["Dynamic AI Request"])
router.include_router(integrations.router, prefix="/integrations", tags=["Communication Integrations"])
router.include_router(reservations.router, tags=["Reservations"])
router.include_router(rooms.router, tags=["Rooms"])
router.include_router(reviews.router, tags=["Reviews"])
router.include_router(migrations.router, tags=["Database Migrations"])
router.include_router(seed.router, tags=["Seed Data"])
router.include_router(analytics.router, prefix="/analytics", tags=["Advanced Analytics"])
# websocket_endpoints and dashboard disabled due to circular imports
# if websocket_endpoints_router:
#     router.include_router(websocket_endpoints.router, tags=["WebSocket Real-time Updates"])
# if dashboard_router:
#     router.include_router(dashboard.router, tags=["Dashboard"])
router.include_router(sse.router, tags=["Server-Sent Events"])

__all__ = ["router"]