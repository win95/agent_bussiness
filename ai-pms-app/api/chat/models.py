"""
Lean Chat API Models
Comprehensive chat request/response models for department-aware AI agent system
Integrates with dynamic workflow and agent manager systems
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_validator
from enum import Enum
from uuid import uuid4


class MessagePriority(str, Enum):
    """Message priority levels"""
    LOW = "1"
    NORMAL = "2"
    HIGH = "3"
    URGENT = "4"
    EMERGENCY = "5"


class AgentInfo(BaseModel):
    """Information about responding agent"""
    agent_id: str = Field(..., description="Unique agent identifier")
    agent_name: str = Field(..., description="Display name")
    department: str = Field(..., description="2-letter department code")
    department_name: str = Field(..., description="Full department name")
    avatar_url: Optional[str] = Field(None, description="Agent avatar URL")
    confidence_level: float = Field(..., ge=0.0, le=1.0, description="Agent's confidence")
    skills_used: List[str] = Field(default_factory=list, description="Skills utilized")
    response_time_ms: int = Field(..., ge=0, description="Agent response time")
    status: str = Field(..., description="Agent current status")


class WorkflowExecutionInfo(BaseModel):
    """Information about workflow execution if enabled"""
    workflow_id: str = Field(..., description="Unique workflow execution ID")
    execution_steps: List[Dict[str, Any]] = Field(
        default_factory=list, 
        description="Step-by-step execution log"
    )
    execution_time_ms: int = Field(..., ge=0, description="Total workflow execution time")
    tasks_created: List[str] = Field(default_factory=list, description="Tasks created by workflow")
    business_outcome: Optional[str] = Field(None, description="Business result (booking_ref, task_id, etc.)")
    requires_human_followup: bool = Field(False, description="Needs human attention")
    workflow_type: str = Field(..., description="Type of workflow executed")


class ChatRequest(BaseModel):
    """
    Primary chat request model for department-aware AI agent system
    """
    # Core message content
    message: str = Field(..., description="User message content", min_length=1, max_length=2000)
    
    # Department targeting (2-letter codes as requested)
    department_hint: Optional[str] = Field(
        None, 
        description="Department hint (FD, HK, MT, FB, SEC, MG, HR, FN, MK, IT, CONC)",
        pattern=r"^[A-Z]{2}$"
    )
    
    # User and session context
    user_id: Optional[str] = Field(None, description="User identifier for personalization")
    thread_id: Optional[str] = Field(None, description="Conversation thread for continuity")
    session_id: Optional[str] = Field(None, description="Chat session for tracking")
    
    # Message metadata
    language: str = Field("en", description="Message language (2-letter code)", pattern=r"^[a-z]{2}$")
    priority: MessagePriority = Field(MessagePriority.NORMAL, description="Message priority 1-5")
    
    # Request preferences
    preferred_agent_id: Optional[str] = Field(None, description="Preferred agent ID")
    require_human_agent: bool = Field(False, description="Request human agent specifically")
    
    # Context and metadata
    additional_context: Optional[Dict[str, Any]] = Field(
        default_factory=dict, 
        description="Additional context (room_number, booking_id, etc.)"
    )
    
    # Technical controls
    max_response_time_ms: Optional[int] = Field(
        30000, 
        ge=1000, 
        le=120000,
        description="Maximum response time in milliseconds"
    )
    enable_workflow_execution: bool = Field(True, description="Enable dynamic workflow execution")
    
    # Timestamp
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Request timestamp")


class ChatResponse(BaseModel):
    """
    Comprehensive chat response with agent and workflow information
    """
    # Primary response
    response: str = Field(..., description="Agent's response message")
    
    # Agent information
    responding_agent: Optional[AgentInfo] = Field(None, description="Agent who responded")
    suggested_agents: List[AgentInfo] = Field(default_factory=list, description="Alternative agents")
    
    # Conversation management
    thread_id: str = Field(..., description="Conversation thread identifier")
    session_id: str = Field(..., description="Chat session identifier")
    message_id: str = Field(..., description="Unique message identifier")
    
    # Workflow information (if enabled)
    workflow_execution: Optional[WorkflowExecutionInfo] = Field(None, description="Workflow execution details")
    
    # Quality and metrics
    confidence: float = Field(..., ge=0.0, le=1.0, description="Response confidence score")
    satisfaction_prediction: Optional[float] = Field(None, ge=1.0, le=5.0, description="Predicted user satisfaction")
    
    # Next steps and suggestions
    suggestions: List[str] = Field(default_factory=list, description="Follow-up suggestions")
    requires_escalation: bool = Field(False, description="Needs human escalation")
    escalation_options: List[str] = Field(default_factory=list, description="Escalation options")
    
    # Timing and performance
    total_response_time_ms: int = Field(..., ge=0, description="End-to-end response time")
    agent_load_percentage: Optional[float] = Field(None, ge=0.0, le=100.0, description="Agent current load")
    
    # Technical info
    processing_language: str = Field("en", description="Language processed in")
    model_version: str = Field("1.0", description="Response model version")
    
    # Timestamp
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")


class ChatError(BaseModel):
    """Standardized chat error response"""
    error_code: str = Field(..., description="Machine-readable error code")
    error_message: str = Field(..., description="Human-readable error message")
    error_details: Optional[Dict[str, Any]] = Field(None, description="Additional error context")
    suggested_retry: bool = Field(False, description="Suggest retry to user")
    retry_after_ms: Optional[int] = Field(None, description="Suggested retry delay")
    fallback_options: List[str] = Field(default_factory=list, description="Alternative options")
    request_id: Optional[str] = Field(None, description="Original request ID for tracking")


class DepartmentAgentsResponse(BaseModel):
    """Response for available agents by department"""
    department: str = Field(..., description="2-letter department code")
    department_name: str = Field(..., description="Full department name")
    available_agents: List[Dict[str, Any]] = Field(..., description="List of available agents")
    count: int = Field(..., description="Number of available agents")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")


class ThreadHistoryResponse(BaseModel):
    """Response for conversation thread history"""
    thread_id: str = Field(..., description="Conversation thread identifier")
    messages: List[Dict[str, Any]] = Field(..., description="Message history")
    total_count: int = Field(..., description="Total messages in thread")
    limit: int = Field(..., description="Maximum messages returned")
    has_more: bool = Field(False, description="If more messages exist")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")


class EscalationResponse(BaseModel):
    """Response for thread escalation"""
    thread_id: str = Field(..., description="Conversation thread identifier")
    escalation_id: str = Field(..., description="Unique escalation identifier")
    status: str = Field(..., description="Escalation status")
    reason: str = Field(..., description="Escalation reason")
    priority: int = Field(..., description="Escalation priority")
    estimated_response_time: str = Field(..., description="Estimated human response time")
    assigned_to: Optional[str] = Field(None, description="Human agent assigned")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")