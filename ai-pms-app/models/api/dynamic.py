"""
Dynamic API Request/Response Models
Consolidated from multiple locations:
- api/routes/dynamic.py
- presentation/routes/dynamic.py
- app/api/routes/dynamic.py
"""

import time
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List, Union
from uuid import uuid4


class DynamicRequest(BaseModel):
    """Request model for natural language input"""

    request_text: str
    request_source: str = "client"
    thread_id: Optional[str] = None
    guest_language: str = "vi"
    additional_params: Optional[Dict[str, Any]] = None


class ResumeRequest(BaseModel):
    """Request model for resuming a pending workflow with human input"""

    human_input: Dict[str, Any]


class OpenAIMessage(BaseModel):
    """OpenAI-compatible message format"""

    role: str
    content: str
    name: Optional[str] = None


class OpenAIRequest(BaseModel):
    """OpenAI-compatible request format"""

    model: Optional[str] = "pms-agent"
    messages: List[OpenAIMessage]
    temperature: Optional[float] = 0.1
    max_tokens: Optional[int] = 4000
    stream: Optional[bool] = False
    thread_id: Optional[str] = None
    tools: Optional[List[Dict]] = None
    tool_choice: Optional[Union[str, Dict]] = None


class OpenAIChoice(BaseModel):
    """OpenAI choice response"""

    index: int
    message: OpenAIMessage
    finish_reason: Optional[str] = None


class OpenAIUsage(BaseModel):
    """OpenAI usage information"""

    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class OpenAIResponse(BaseModel):
    """OpenAI-compatible response format"""

    id: str = Field(default_factory=lambda: str(uuid4()))
    object: str = "chat.completion"
    created: int = Field(default_factory=lambda: int(time.time()))
    model: str
    choices: List[OpenAIChoice]
    usage: Optional[OpenAIUsage] = None


__all__ = [
    "DynamicRequest",
    "ResumeRequest",
    "OpenAIMessage",
    "OpenAIRequest",
    "OpenAIChoice",
    "OpenAIUsage",
    "OpenAIResponse",
]
