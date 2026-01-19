# app/presentation/middleware/__init__.py
"""
Middleware for the application
"""

from .error_handler import (
    ErrorResponse,
    CustomHTTPException,
    BusinessLogicError,
    NotFoundError,
    ConflictError,
    UnauthorizedError,
    ForbiddenError,
    ValidationError,
    EXCEPTION_HANDLERS
)

__all__ = [
    "ErrorResponse",
    "CustomHTTPException", 
    "BusinessLogicError",
    "NotFoundError",
    "ConflictError",
    "UnauthorizedError",
    "ForbiddenError",
    "ValidationError",
    "EXCEPTION_HANDLERS"
]