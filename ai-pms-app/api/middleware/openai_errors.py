"""
OpenAI API v1 Compatible Error Handling Middleware
Provides standardized error responses in OpenAI format
"""

import logging
import traceback
from typing import Dict, Any, Optional
from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from models.api.openai_v1 import ErrorResponse, OpenAIError

logger = logging.getLogger(__name__)


class OpenAIException(Exception):
    """Custom exception for OpenAI API compliant errors"""
    
    def __init__(
        self, 
        message: str, 
        error_type: str = "invalid_request_error", 
        param: Optional[str] = None, 
        code: Optional[str] = None,
        status_code: int = 400
    ):
        self.message = message
        self.type = error_type
        self.param = param
        self.code = code
        self.status_code = status_code
        super().__init__(message)


# Error type mappings
ERROR_TYPE_MAP = {
    # Validation errors
    "validation": "invalid_request_error",
    "missing_param": "invalid_request_error", 
    "invalid_param": "invalid_request_error",
    "invalid_format": "invalid_request_error",
    
    # Model errors
    "model_not_found": "model_not_found",
    "model_unavailable": "model_unavailable",
    
    # Authentication errors (though not required for this system)
    "invalid_api_key": "invalid_api_key",
    "insufficient_quota": "insufficient_quota",
    
    # Rate limiting
    "rate_limit": "rate_limit_exceeded",
    
    # Content policy
    "content_policy": "content_policy_violation",
    
    # System errors
    "internal": "internal_server_error",
    "timeout": "timeout",
    "service_unavailable": "service_unavailable"
}


def create_openai_error_response(
    message: str,
    error_type: str = "invalid_request_error",
    param: Optional[str] = None,
    code: Optional[str] = None,
    status_code: int = 400
) -> JSONResponse:
    """Create standardized OpenAI error response"""
    
    error_data = OpenAIError(
        message=message,
        type=error_type,
        param=param,
        code=code
    )
    
    response_data = ErrorResponse(error=error_data)
    
    return JSONResponse(
        status_code=status_code,
        content=response_data.model_dump(),
        headers={"Content-Type": "application/json"}
    )


def map_exception_to_openai_error(exc: Exception) -> Dict[str, Any]:
    """Map various exception types to OpenAI error format"""
    
    if isinstance(exc, OpenAIException):
        return {
            "message": exc.message,
            "type": exc.type,
            "param": exc.param,
            "code": exc.code,
            "status_code": exc.status_code
        }
    
    elif isinstance(exc, ValidationError):
        # Pydantic validation error
        error_msg = str(exc)
        param = None
        
        # Try to extract parameter from validation error
        if hasattr(exc, 'errors'):
            errors = exc.errors()
            if errors:
                first_error = errors[0]
                param = '.'.join(str(x) for x in first_error.get('loc', []))
                error_msg = f"Invalid value for {param}: {first_error.get('msg', 'validation error')}"
        
        return {
            "message": error_msg,
            "type": "invalid_request_error",
            "param": param,
            "code": "validation_error",
            "status_code": 400
        }
    
    elif isinstance(exc, HTTPException):
        # FastAPI HTTPException
        detail = exc.detail
        if isinstance(detail, dict):
            return {
                "message": detail.get("error", {}).get("message", str(exc)),
                "type": detail.get("error", {}).get("type", "invalid_request_error"),
                "param": detail.get("error", {}).get("param"),
                "code": detail.get("error", {}).get("code"),
                "status_code": exc.status_code
            }
        else:
            return {
                "message": str(detail),
                "type": "invalid_request_error",
                "param": None,
                "code": None,
                "status_code": exc.status_code
            }
    
    elif isinstance(exc, ValueError):
        # Value error
        return {
            "message": str(exc),
            "type": "invalid_request_error",
            "param": None,
            "code": "invalid_value",
            "status_code": 400
        }
    
    elif isinstance(exc, TimeoutError):
        # Timeout error
        return {
            "message": "Request timed out",
            "type": "timeout",
            "param": None,
            "code": "request_timeout",
            "status_code": 408
        }
    
    elif isinstance(exc, ConnectionError):
        # Connection error
        return {
            "message": "Service temporarily unavailable",
            "type": "service_unavailable",
            "param": None,
            "code": "connection_error",
            "status_code": 503
        }
    
    else:
        # Unknown error
        error_id = f"err_{id(exc)}"
        logger.error(f"Unhandled exception {error_id}: {type(exc).__name__}: {exc}")
        logger.error(f"Traceback: {traceback.format_exc()}")
        
        return {
            "message": "An internal error occurred",
            "type": "internal_server_error",
            "param": None,
            "code": error_id,
            "status_code": 500
        }


# Global exception handler
async def openai_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Global exception handler for OpenAI v1 API endpoints
    Converts all exceptions to OpenAI-compliant error responses
    """
    
    # Log the error
    logger.error(f"OpenAI v1 API error: {type(exc).__name__}: {exc}")
    
    # Map exception to OpenAI error format
    error_info = map_exception_to_openai_error(exc)
    
    # Create response
    return create_openai_error_response(
        message=error_info["message"],
        error_type=error_info["type"],
        param=error_info["param"],
        code=error_info["code"],
        status_code=error_info["status_code"]
    )


# Validation helpers
def validate_chat_message_structure(messages: list) -> None:
    """Validate chat message structure and sequence"""
    
    if not messages:
        raise OpenAIException(
            message="Messages list cannot be empty",
            param="messages",
            code="empty_messages"
        )
    
    # Check for at least one user message
    has_user = any(msg.get("role") == "user" for msg in messages)
    if not has_user:
        raise OpenAIException(
            message="Messages must contain at least one user message",
            param="messages",
            code="missing_user_message"
        )
    
    # Validate message sequence (should alternate properly)
    for i, msg in enumerate(messages):
        role = msg.get("role")
        content = msg.get("content")
        
        # Check valid role
        valid_roles = ["system", "user", "assistant", "developer", "function", "tool"]
        if role not in valid_roles:
            raise OpenAIException(
                message=f"Invalid message role: {role}. Valid roles: {', '.join(valid_roles)}",
                param=f"messages[{i}].role",
                code="invalid_role"
            )
        
        # Check content requirements
        if role == "user" and not content:
            raise OpenAIException(
                message="User message must have content",
                param=f"messages[{i}].content",
                code="missing_user_content"
            )
        
        if role == "assistant" and not content and not msg.get("tool_calls"):
            raise OpenAIException(
                message="Assistant message must have content or tool_calls",
                param=f"messages[{i}]",
                code="invalid_assistant_message"
            )
        
        if role in ["function", "tool"] and not content:
            raise OpenAIException(
                message=f"{role} message must have content",
                param=f"messages[{i}].content",
                code=f"missing_{role}_content"
            )


def validate_model_parameters(model: str, available_models: list) -> None:
    """Validate model availability"""
    
    if model not in available_models:
        raise OpenAIException(
            message=f"Model '{model}' not found. Available models: {', '.join(available_models)}",
            param="model",
            error_type="model_not_found",
            status_code=404
        )


def validate_token_limits(max_tokens: Optional[int], model_limits: Dict[str, int]) -> None:
    """Validate token limits against model constraints"""
    
    if max_tokens is None:
        return
    
    # Get model limit (would be configured based on actual model limits)
    default_limit = 4096
    limit = model_limits.get("pms-agent", default_limit)
    
    if max_tokens < 1:
        raise OpenAIException(
            message="max_tokens must be at least 1",
            param="max_tokens",
            code="invalid_token_limit"
        )
    
    if max_tokens > limit:
        raise OpenAIException(
            message=f"max_tokens cannot exceed {limit} for this model",
            param="max_tokens",
            code="token_limit_exceeded"
        )


def validate_temperature_params(temperature: Optional[float]) -> None:
    """Validate temperature parameter"""
    
    if temperature is not None:
        if not 0.0 <= temperature <= 2.0:
            raise OpenAIException(
                message="temperature must be between 0 and 2",
                param="temperature",
                code="invalid_temperature"
            )


def validate_top_p_params(top_p: Optional[float]) -> None:
    """Validate top_p parameter"""
    
    if top_p is not None:
        if not 0.0 <= top_p <= 1.0:
            raise OpenAIException(
                message="top_p must be between 0 and 1",
                param="top_p",
                code="invalid_top_p"
            )


def validate_penalty_params(frequency_penalty: Optional[float], presence_penalty: Optional[float]) -> None:
    """Validate frequency and presence penalty parameters"""
    
    if frequency_penalty is not None:
        if not -2.0 <= frequency_penalty <= 2.0:
            raise OpenAIException(
                message="frequency_penalty must be between -2 and 2",
                param="frequency_penalty",
                code="invalid_frequency_penalty"
            )
    
    if presence_penalty is not None:
        if not -2.0 <= presence_penalty <= 2.0:
            raise OpenAIException(
                message="presence_penalty must be between -2 and 2",
                param="presence_penalty",
                code="invalid_presence_penalty"
            )


def validate_tools_and_tool_choice(tools: Optional[list], tool_choice: Optional[Any]) -> None:
    """Validate tools and tool_choice parameters"""
    
    if tools is not None:
        # Validate tools structure
        for i, tool in enumerate(tools):
            tool_type = tool.get("type")
            if tool_type not in ["function", "code_interpreter", "file_search"]:
                raise OpenAIException(
                    message=f"Invalid tool type: {tool_type}",
                    param=f"tools[{i}].type",
                    code="invalid_tool_type"
                )
            
            if tool_type == "function":
                func = tool.get("function")
                if not func or not func.get("name"):
                    raise OpenAIException(
                        message="Function tool must have a name",
                        param=f"tools[{i}].function.name",
                        code="missing_function_name"
                    )
    
    # Validate tool_choice
    if tool_choice is not None:
        if isinstance(tool_choice, str):
            if tool_choice not in ["none", "auto", "required"]:
                raise OpenAIException(
                    message="tool_choice must be 'none', 'auto', 'required', or an object",
                    param="tool_choice",
                    code="invalid_tool_choice"
                )
        elif isinstance(tool_choice, dict):
            if tool_choice.get("type") == "function":
                func_name = tool_choice.get("function", {}).get("name")
                if not func_name:
                    raise OpenAIException(
                        message="tool_choice function must have a name",
                        param="tool_choice.function.name",
                        code="missing_function_name"
                    )
                
                # Check if function exists in tools
                if tools:
                    tool_names = []
                    for tool in tools:
                        if tool.get("type") == "function":
                            tool_names.append(tool.get("function", {}).get("name"))
                    
                    if func_name not in tool_names:
                        raise OpenAIException(
                            message=f"Function '{func_name}' not found in tools",
                            param="tool_choice.function.name",
                            code="function_not_found"
                        )


# Comprehensive validation function
def validate_openai_request(request_data: Dict[str, Any]) -> None:
    """Comprehensive validation for OpenAI v1 request"""
    
    # Model validation
    model = request_data.get("model", "pms-agent")
    available_models = ["pms-agent"]  # This would come from config
    validate_model_parameters(model, available_models)
    
    # Messages validation
    messages = request_data.get("messages", [])
    validate_chat_message_structure(messages)
    
    # Token limit validation
    max_tokens = request_data.get("max_tokens")
    model_limits = {"pms-agent": 4096}  # This would come from model config
    validate_token_limits(max_tokens, model_limits)
    
    # Generation parameter validation
    temperature = request_data.get("temperature")
    top_p = request_data.get("top_p")
    frequency_penalty = request_data.get("frequency_penalty")
    presence_penalty = request_data.get("presence_penalty")
    
    validate_temperature_params(temperature)
    validate_top_p_params(top_p)
    validate_penalty_params(frequency_penalty, presence_penalty)
    
    # Tools validation
    tools = request_data.get("tools")
    tool_choice = request_data.get("tool_choice")
    validate_tools_and_tool_choice(tools, tool_choice)
    
    # Additional validations can be added here as needed