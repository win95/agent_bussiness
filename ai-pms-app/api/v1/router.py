# ai-pms-app/api/v1/router.py (Updated for Staff Agent Integration)
"""
Consolidated OpenAI v1 API Router
Wires together all v1 endpoints including new staff agent system
Replaces old dynamic API with enhanced staff agent coordination
"""

import logging
from fastapi import APIRouter

from .tools import tools_router
from .models import model_router

# Import staff router
try:
    from .staff import router as staff_router
except ImportError:
    staff_router = None
    logger.warning("Staff router not available")

logger = logging.getLogger(__name__)

# Create main v1 router with prefix
v1_router = APIRouter(
    prefix="/v1",
    tags=["OpenAI v1 API"],
    responses={
        404: {"description": "Not found"},
        500: {"description": "Internal server error"},
        429: {"description": "Rate limit exceeded"},
    },
)

# Include all sub-routers (preserving existing order)
v1_router.include_router(chat_router, tags=["Enhanced Chat Completions"])
v1_router.include_router(tools_router, tags=["Tool Management"])
v1_router.include_router(model_router, tags=["Model Information"])

# Add staff agent router if available
if staff_router:
    v1_router.include_router(staff_router, tags=["Staff Management"])


# Root endpoint for API information
@v1_router.get(
    "/",
    summary="OpenAI v1 API Root with Staff Agent Support",
    description="Information about available endpoints and enhanced staff agent capabilities",
)
async def api_root():
    """
    API root endpoint.
    Returns information about available endpoints with enhanced staff agent coordination features.
    """

    api_info = {
        "name": "Hotel AI OpenAI v1 API",
        "version": "1.0.0",
        "description": "OpenAI v1 compatible API for hotel operations with enhanced staff agent coordination",
        "endpoints": {
            "chat_completions": "/v1/chat/completions",
            "chat_completions_stream": "/v1/chat/completions/stream",
            "chat_completions_legacy": "/v1/chat/completions/legacy",
            "models": "/v1/models",
            "tools": "/v1/tools",
        },
        "capabilities": [
            "chat",
            "function_calling",
            "streaming",
            "hotel_reservations",
            "room_management",
            "staff_coordination",
            "multi_agent_workflow",
            "department_management",
            "authority_validation",
            "cross_department_coordination",
        ],
        "staff_features": {
            "agent_detection": True,
            "department_coordination": True,
            "authority_validation": True,
            "multi_agent_execution": True,
            "skill_matching": True,
            "cross_department_coordination": True,
            "staff_agent_chat": True,
            "legacy_compatibility": True,
            "auto_agent_assignment": True,
            "workload_tracking": True,
            "real_time_coordination": True,
        },
        "models": [
            {"id": "pms-agent", "description": "Standard hotel AI model"},
            {"id": "pms-agent-turbo", "description": "Fast hotel AI model"},
            {"id": "pms-agent-pro", "description": "Advanced hotel AI model with staff coordination"},
        ],
        "staff_agent_types": [
            {
                "department_code": "FD",
                "name": "Front Desk Staff Agent",
                "capabilities": ["guest_communication", "reservation_management", "checkin_checkout", "multilingual"],
                "authority_levels": [1, 2, 3, 4],
            },
            {
                "department_code": "HK",
                "name": "Housekeeping Staff Agent",
                "capabilities": ["room_preparation", "cleaning_standards", "inventory_management", "quality_assurance"],
                "authority_levels": [1, 2, 3, 4],
            },
            {
                "department_code": "MT",
                "name": "Maintenance Staff Agent",
                "capabilities": [
                    "technical_repair",
                    "preventive_maintenance",
                    "equipment_diagnosis",
                    "safety_compliance",
                ],
                "authority_levels": [1, 2, 3, 4],
            },
            {
                "department_code": "FB",
                "name": "Food & Beverage Staff Agent",
                "capabilities": ["service_coordination", "order_management", "hygiene_standards", "event_planning"],
                "authority_levels": [1, 2, 3, 4],
            },
            {
                "department_code": "MG",
                "name": "Management Staff Agent",
                "capabilities": [
                    "approval_authority",
                    "staff_coordination",
                    "business_analytics",
                    "conflict_resolution",
                ],
                "authority_levels": [2, 3, 4],
            },
            {
                "department_code": "SEC",
                "name": "Security Staff Agent",
                "capabilities": ["emergency_response", "access_control", "surveillance", "incident_reporting"],
                "authority_levels": [1, 2, 3, 4],
            },
            {
                "department_code": "SPA",
                "name": "Spa & Wellness Staff Agent",
                "capabilities": [
                    "wellness_services",
                    "appointment_management",
                    "customer_service",
                    "treatment_coordination",
                ],
                "authority_levels": [1, 2, 3, 4],
            },
        ],
        "openai_compatibility": "full",
        "backward_compatibility": "full",
        "documentation": {
            "openai_spec": "https://platform.openai.com/docs/api-reference",
            "staff_agents": "/docs/staff-agents",
            "coordination": "/docs/staff-coordination",
            "api_changes": "/docs/api-changes",
        },
    }

    return api_info
