"""
Dynamic API Request/Response Models
Simplified version - OpenAI compatibility removed
"""

from pydantic import BaseModel
from typing import Dict, Any


class ResumeRequest(BaseModel):
    """Request model for resuming a pending workflow with human input"""

    human_input: Dict[str, Any]


__all__ = [
    "ResumeRequest",
]
