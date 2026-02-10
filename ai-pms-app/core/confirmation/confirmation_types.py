# app/core/confirmation/confirmation_types.py
"""
Confirmation type definitions and data models
"""

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field


class ConfirmationStatus(str, Enum):
    """Confirmation request status"""

    PENDING = "pending"
    CONFIRMED = "confirmed"
    EXPIRED = "expired"
    FAILED = "failed"
    CANCELLED = "cancelled"


class RiskLevel(str, Enum):
    """Action risk levels"""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ConfirmationFactor(str, Enum):
    """Multi-factor confirmation factors"""

    EMAIL = "email"
    SMS = "sms"
    IN_APP = "in_app"


class ConfirmationRequest(BaseModel):
    """Confirmation request data structure"""

    tool_name: str = Field(..., description="Tool requesting confirmation")
    action: str = Field(..., description="Action to confirm")
    params: Dict[str, Any] = Field(..., description="Action parameters")
    user_id: str = Field(..., description="User requesting action")
    user_email: Optional[str] = Field(None, description="User email for verification")
    user_phone: Optional[str] = Field(None, description="User phone for SMS verification")
    thread_id: Optional[str] = Field(None, description="Conversation thread ID")
    risk_level: RiskLevel = Field(..., description="Risk level of action")
    required_factors: List[ConfirmationFactor] = Field(..., description="Required verification factors")
    timeout_seconds: int = Field(300, description="Timeout in seconds (default 5 minutes)")


class ConfirmationResponse(BaseModel):
    """Confirmation response structure"""

    confirmation_id: str = Field(..., description="Unique confirmation identifier")
    status: ConfirmationStatus = Field(..., description="Current confirmation status")
    requires_confirmation: bool = Field(True, description="Whether confirmation is required")
    message: str = Field(..., description="User-facing message")
    expires_at: datetime = Field(..., description="When confirmation expires")
    required_factors: List[ConfirmationFactor] = Field(..., description="Factors still needed")


class VerificationRequest(BaseModel):
    """Verification code submission"""

    confirmation_id: str = Field(..., description="Confirmation ID")
    verification_codes: Dict[str, str] = Field(..., description="Factor code mappings")


class VerificationResponse(BaseModel):
    """Verification response"""

    status: ConfirmationStatus = Field(..., description="Final confirmation status")
    message: str = Field(..., description="User-facing message")
    action_executed: bool = Field(False, description="Whether action was executed")


class ToolRiskConfig(BaseModel):
    """Tool risk level configuration"""

    tool_name: str = Field(..., description="Tool name")
    actions: List[str] = Field(..., description="Actions requiring confirmation")
    risk_level: RiskLevel = Field(..., description="Risk level")
    required_factors: List[ConfirmationFactor] = Field(..., description="Required factors")
    timeout_seconds: int = Field(300, description="Timeout in seconds")


class ConfirmationConfig(BaseModel):
    """Complete confirmation system configuration"""

    high_risk_tools: List[ToolRiskConfig] = Field(default_factory=list)
    medium_risk_tools: List[ToolRiskConfig] = Field(default_factory=list)
    low_risk_tools: List[ToolRiskConfig] = Field(default_factory=list)
    enabled: bool = Field(True, description="Whether confirmation system is enabled")
    max_attempts: int = Field(3, description="Maximum verification attempts")
    code_length: int = Field(6, description="Verification code length")


class VerificationCode(BaseModel):
    """Verification code data"""

    confirmation_id: str = Field(..., description="Associated confirmation ID")
    factor: ConfirmationFactor = Field(..., description="Verification factor")
    code: str = Field(..., description="Generated code")
    used: bool = Field(False, description="Whether code has been used")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime = Field(..., description="When code expires")


class ConfirmationRecord(BaseModel):
    """Stored confirmation record"""

    confirmation_id: str = Field(..., description="Unique confirmation identifier")
    request: ConfirmationRequest = Field(..., description="Original request")
    status: ConfirmationStatus = Field(ConfirmationStatus.PENDING, description="Current status")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime = Field(..., description="When confirmation expires")
    verified_at: Optional[datetime] = Field(None, description="When confirmed")
    executed_at: Optional[datetime] = Field(None, description="When action executed")
    failed_attempts: int = Field(0, description="Number of failed attempts")
    execution_result: Optional[Dict[str, Any]] = Field(None, description="Action execution result")
    error_message: Optional[str] = Field(None, description="Error message if failed")
