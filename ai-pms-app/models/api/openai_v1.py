"""
OpenAI API v1 Compatible Models
Full specification compliance for frontend integration
"""

import time
import random
import re
import json
from uuid import uuid4
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List, Union, Literal


# Core Message Models
class ChatMessage(BaseModel):
    """OpenAI-compatible chat message"""
    role: Literal["system", "user", "assistant", "developer", "function", "tool"]
    content: Optional[Union[str, List[Dict[str, Any]]]] = None
    name: Optional[str] = None
    tool_call_id: Optional[str] = None
    tool_calls: Optional[List["ToolCall"]] = None




class ToolCall(BaseModel):
    """Function/tool call in chat completion"""
    id: str = Field(default_factory=lambda: f"call_{uuid4().hex[:8]}")
    type: Literal["function"] = "function"
    function: "FunctionCall"


class FunctionCall(BaseModel):
    """Function call details"""
    name: str
    arguments: str  # JSON string
    



# Tool/Function Definition Models
class FunctionParameters(BaseModel):
    """Function parameter schema"""
    type: Literal["object"] = "object"
    properties: Dict[str, Any] = Field(default_factory=dict)
    required: List[str] = Field(default_factory=list)
    additionalProperties: Optional[bool] = None
    description: Optional[str] = None


class FunctionDefinition(BaseModel):
    """Function definition for tool calling"""
    name: str = Field(..., min_length=1, max_length=64)
    description: Optional[str] = None
    parameters: Optional[FunctionParameters] = None
    strict: Optional[bool] = None


class Tool(BaseModel):
    """Tool definition for function calling"""
    type: Literal["function", "code_interpreter", "file_search"] = "function"
    function: Optional[FunctionDefinition] = None




# Request Configuration Models
class ResponseFormat(BaseModel):
    """Response format configuration"""
    type: Literal["text", "json_object", "json_schema"] = "text"
    json_schema: Optional[Dict[str, Any]] = None


class StreamOptions(BaseModel):
    """Streaming options configuration"""
    include_usage: bool = True


class AudioConfig(BaseModel):
    """Audio configuration for multimodal models"""
    voice: Optional[Literal["alloy", "echo", "fable", "onyx", "nova", "shimmer"]] = None
    input_format: Optional[Literal["mp3", "wav", "flac", "ogg", "m4a"]] = None
    output_format: Optional[Literal["mp3", "opus", "aac", "flac", "wav", "pcm16"]] = None


# Main Request Model
class ChatCompletionRequest(BaseModel):
    """OpenAI API v1 chat completion request model"""
    
    # Core parameters
    model: Optional[str] = "pms-agent"
    messages: List[ChatMessage]
    
    # Generation parameters
    temperature: Optional[float] = Field(default=1.0, ge=0.0, le=2.0)
    top_p: Optional[float] = Field(default=1.0, ge=0.0, le=1.0)
    n: Optional[int] = Field(default=1, ge=1, le=5)
    stream: Optional[bool] = False
    stream_options: Optional[StreamOptions] = None
    stop: Optional[Union[str, List[str]]] = None
    max_tokens: Optional[int] = None
    max_completion_tokens: Optional[int] = None
    
    # Behavior modifiers
    frequency_penalty: Optional[float] = Field(default=0.0, ge=-2.0, le=2.0)
    presence_penalty: Optional[float] = Field(default=0.0, ge=-2.0, le=2.0)
    logit_bias: Optional[Dict[str, int]] = Field(default_factory=dict)
    
    # Advanced options
    response_format: Optional[ResponseFormat] = None
    seed: Optional[int] = Field(default=None, ge=0)
    user: Optional[str] = None  # Deprecated
    service_tier: Optional[Literal["auto", "default", "flex", "priority"]] = "auto"
    
    # Reasoning and modalities
    reasoning_effort: Optional[Literal["none", "minimal", "low", "medium", "high", "xhigh"]] = "medium"
    verbosity: Optional[Literal["low", "medium", "high"]] = "medium"
    modalities: Optional[List[Literal["text", "audio"]]] = Field(default=["text"])
    audio: Optional[AudioConfig] = None
    
    # Function calling
    tools: Optional[List[Tool]] = None
    tool_choice: Optional[Union[Literal["none", "auto", "required"], Dict[str, Any]]] = "auto"
    parallel_tool_calls: Optional[bool] = True
    
    # Storage and metadata
    store: Optional[bool] = False
    metadata: Optional[Dict[str, str]] = Field(default_factory=dict)
    
    # Additional hotel-specific extensions (maintained for compatibility)
    thread_id: Optional[str] = None  # Custom hotel extension for workflow persistence
    

    

    

    



# Response Usage Models
class PromptTokensDetails(BaseModel):
    """Detailed prompt token breakdown"""
    cached_tokens: int = 0
    audio_tokens: int = 0


class CompletionTokensDetails(BaseModel):
    """Detailed completion token breakdown"""
    reasoning_tokens: int = 0
    audio_tokens: int = 0
    accepted_prediction_tokens: int = 0
    rejected_prediction_tokens: int = 0


class ChatCompletionUsage(BaseModel):
    """Token usage information with detailed breakdown"""
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    prompt_tokens_details: Optional[PromptTokensDetails] = None
    completion_tokens_details: Optional[CompletionTokensDetails] = None


# Response Models
class ChatCompletionChoice(BaseModel):
    """Choice in chat completion response"""
    index: int
    message: Optional[ChatMessage] = None
    finish_reason: Optional[Literal["stop", "length", "tool_calls", "content_filter", "function_call", "max_tokens"]] = "stop"
    logprobs: Optional[Dict[str, Any]] = None
    tool_calls: Optional[List[ToolCall]] = None


class ChatCompletionResponse(BaseModel):
    """OpenAI API v1 chat completion response"""
    id: str = Field(default_factory=lambda: f"chatcmpl-{uuid4().hex}")
    object: Literal["chat.completion"] = "chat.completion"
    created: int = Field(default_factory=lambda: int(time.time()))
    model: str
    choices: List[ChatCompletionChoice]
    usage: Optional[ChatCompletionUsage] = None
    system_fingerprint: Optional[str] = Field(default_factory=lambda: f"fp_{random.getrandbits(128):032x}")
    service_tier: Optional[str] = "default"
    thread_id: Optional[str] = None  # Thread ID for conversation tracking
    
    # Hotel-specific extensions (maintained for compatibility)
    hotel_metadata: Optional[Dict[str, Any]] = None


# Streaming Response Models
class ChatCompletionChunk(BaseModel):
    """Chat completion streaming chunk"""
    id: str
    object: Literal["chat.completion.chunk"] = "chat.completion.chunk"
    created: int
    model: str
    choices: List[Dict[str, Any]]  # Using Dict for flexibility with delta
    usage: Optional[ChatCompletionUsage] = None
    system_fingerprint: Optional[str] = None
    service_tier: Optional[str] = "default"


# Model Information
class ModelInfo(BaseModel):
    """Model information for /v1/models endpoint"""
    id: str
    object: Literal["model"] = "model"
    created: int = Field(default_factory=lambda: int(time.time()))
    owned_by: str


class ModelList(BaseModel):
    """Model list response"""
    object: Literal["list"] = "list"
    data: List[ModelInfo]


# Error Response Models
class OpenAIError(Exception):
    """OpenAI API error exception"""
    def __init__(self, message: str, error_type: str = "invalid_request_error", param: Optional[str] = None, code: Optional[str] = None):
        self.message = message
        self.type = error_type
        self.param = param
        self.code = code
        super().__init__(message)


class ErrorResponse(BaseModel):
    """Standard error response wrapper"""
    error: Dict[str, Any]
    model_config = {"arbitrary_types_allowed": True}


# Validation Functions
def validate_chat_request(request: ChatCompletionRequest) -> None:
    """Comprehensive validation for chat completion request"""
    
    # Check model availability (would integrate with model registry)
    available_models = ["pms-agent"]  # This would come from config/model registry
    if request.model not in available_models:
        raise OpenAIError(
            f"Model '{request.model}' not found. Available models: {', '.join(available_models)}",
            "model",
            "model_not_found"
        )
    
    # Validate message sequence
    if len(request.messages) > 1:
        for i, msg in enumerate(request.messages[:-1]):
            if msg.role == 'user' and request.messages[i + 1].role not in ['assistant', 'function', 'tool']:
                raise OpenAIError(
                    "Messages must alternate between user and assistant",
                    "messages"
                )
    
    # Validate tools and tool_choice
    if request.tools and request.tool_choice:
        if isinstance(request.tool_choice, dict):
            if request.tool_choice.get('type') == 'function':
                func_name = request.tool_choice.get('function', {}).get('name')
                tool_names = [tool.function.name for tool in request.tools if tool.function]
                if func_name and func_name not in tool_names:
                    raise OpenAIError(
                        f"Function '{func_name}' not found in tools",
                        "tool_choice"
                    )


# OpenAI Exception
class OpenAIException(Exception):
    """OpenAI base exception"""
    pass

# OpenAI Error Exception  
class OpenAIErrorException(Exception):
    """OpenAI API error exception"""
    def __init__(self, message: str, type: str = "api_error", param: str = None, code: str = None):
        self.message = message
        self.type = type
        self.param = param
        self.code = code
        super().__init__(message)


# Forward references for circular imports
ChatMessage.update_forward_refs()
ToolCall.update_forward_refs()
FunctionCall.update_forward_refs()