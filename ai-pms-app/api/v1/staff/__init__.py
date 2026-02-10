# ai-pms-app/api/v1/staff/__init__.py
"""
Staff Agent API Module
Replaces tool-based API with staff agent coordination system
Provides OpenAI v1 compatible endpoints for staff agent operations
"""

from .router import staff_router
from .models import StaffAgentRequest, StaffAgentResponse

__all__ = ["staff_router", "StaffAgentRequest", "StaffAgentResponse"]
