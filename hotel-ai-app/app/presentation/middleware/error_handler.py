# app/presentation/middleware/error_handler.py
"""
Global error handling middleware for consistent error responses
"""

from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from typing import Dict, Any, Optional
from datetime import datetime
import logging
import traceback

logger = logging.getLogger(__name__)


class ErrorResponse:
    """Standardized error response format"""
    
    @staticmethod
    def create(
        message: str,
        status_code: int,
        details: Optional[Dict[str, Any]] = None,
        error_code: Optional[str] = None,
        path: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create standardized error response"""
        response = {
            "error": True,
            "message": message,
            "status_code": status_code,
            "timestamp": datetime.utcnow().isoformat(),
        }
        
        if details:
            response["details"] = details
            
        if error_code:
            response["error_code"] = error_code
            
        if path:
            response["path"] = path
            
        return response


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """Handle HTTP exceptions"""
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse.create(
            message=exc.detail,
            status_code=exc.status_code,
            path=request.url.path,
            error_code=f"HTTP_{exc.status_code}"
        )
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Handle validation exceptions"""
    errors = []
    
    for error in exc.errors():
        field = ".".join(str(x) for x in error["loc"])
        errors.append({
            "field": field,
            "message": error["msg"],
            "type": error["type"]
        })
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=ErrorResponse.create(
            message="Validation failed",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            details={"validation_errors": errors},
            path=request.url.path,
            error_code="VALIDATION_ERROR"
        )
    )


async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle general exceptions"""
    # Log the full exception
    logger.error(f"Unhandled exception: {exc}")
    logger.error(traceback.format_exc())
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=ErrorResponse.create(
            message="Internal server error",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            path=request.url.path,
            error_code="INTERNAL_ERROR"
        )
    )


async def starlette_http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """Handle Starlette HTTP exceptions"""
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse.create(
            message=exc.detail,
            status_code=exc.status_code,
            path=request.url.path,
            error_code=f"HTTP_{exc.status_code}"
        )
    )


class CustomHTTPException(HTTPException):
    """Custom HTTP exception with additional fields"""
    
    def __init__(
        self,
        status_code: int,
        detail: str,
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(status_code=status_code, detail=detail)
        self.error_code = error_code
        self.details = details


class BusinessLogicError(Exception):
    """Exception for business logic errors"""
    
    def __init__(self, message: str, error_code: Optional[str] = None):
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)


async def business_logic_error_handler(request: Request, exc: BusinessLogicError) -> JSONResponse:
    """Handle business logic errors"""
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=ErrorResponse.create(
            message=exc.message,
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code=exc.error_code or "BUSINESS_LOGIC_ERROR",
            path=request.url.path
        )
    )


class NotFoundError(BusinessLogicError):
    """Exception for resource not found errors"""
    
    def __init__(self, resource: str, identifier: str = ""):
        message = f"{resource} not found"
        if identifier:
            message += f" with identifier: {identifier}"
        super().__init__(message, "NOT_FOUND")


class ConflictError(BusinessLogicError):
    """Exception for conflict errors"""
    
    def __init__(self, message: str):
        super().__init__(message, "CONFLICT")


class UnauthorizedError(BusinessLogicError):
    """Exception for unauthorized access"""
    
    def __init__(self, message: str = "Unauthorized access"):
        super().__init__(message, "UNAUTHORIZED")


class ForbiddenError(BusinessLogicError):
    """Exception for forbidden access"""
    
    def __init__(self, message: str = "Access forbidden"):
        super().__init__(message, "FORBIDDEN")


class ValidationError(BusinessLogicError):
    """Exception for validation errors"""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "VALIDATION_ERROR")
        self.details = details


async def validation_error_handler(request: Request, exc: ValidationError) -> JSONResponse:
    """Handle validation errors"""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=ErrorResponse.create(
            message=exc.message,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            details=exc.details,
            error_code=exc.error_code,
            path=request.url.path
        )
    )


# Exception handlers mapping
EXCEPTION_HANDLERS = {
    HTTPException: http_exception_handler,
    StarletteHTTPException: starlette_http_exception_handler,
    RequestValidationError: validation_exception_handler,
    BusinessLogicError: business_logic_error_handler,
    ValidationError: validation_error_handler,
    Exception: general_exception_handler,
}