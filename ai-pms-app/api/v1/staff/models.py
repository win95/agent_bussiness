# ai-pms-app/api/v1/staff/models.py
"""
Staff Agent API Models
OpenAI v1 compatible models for staff agent system
Replaces tool-based models with staff agent coordination
"""

from datetime import datetime
from typing import Optional, Dict, Any, List, Union, Literal
from pydantic import BaseModel, Field
from uuid import uuid4

# Core Staff Agent Models
class StaffAgentDefinition(BaseModel):
    """Staff agent definition for function calling replacement"""
    agent_id: str = Field(..., description="Staff agent ontology ID (e.g., ONTO-FD-123456)")
    staff_reference: str = Field(..., description="Staff reference (e.g., FD-1234)")
    name: str = Field(..., description="Staff agent name")
    description: Optional[str] = Field(None, description="Staff agent description")
    department_code: str = Field(..., description="Department code (FD, HK, MT, FB, MG)")
    authority_level: int = Field(..., ge=1, le=4, description="Authority level 1-4")
    skills: List[str] = Field(default_factory=list, description="Staff agent skills")
    availability: Optional[Dict[str, Any]] = Field(None, description="Agent availability information")
    capabilities: List[str] = Field(default_factory=list, description="Agent capabilities")

class StaffAssignment(BaseModel):
    """Staff assignment replacing function parameters"""
    task_type: str = Field(..., description="Type of task to assign")
    department_required: Optional[str] = Field(None, description="Required department")
    skills_required: List[str] = Field(default_factory=list, description="Required skills")
    authority_level_required: Optional[int] = Field(None, ge=1, le=4, description="Minimum authority level")
    task_parameters: Dict[str, Any] = Field(default_factory=dict, description="Task parameters")
    priority: Optional[str] = Field("medium", description="Task priority (low, medium, high, critical)")
    deadline: Optional[str] = Field(None, description="Task deadline")

class StaffAgentCall(BaseModel):
    """Staff agent call replacing tool call"""
    id: str = Field(default_factory=lambda: f"agent_call_{uuid4().hex[:8]}", description="Unique call identifier")
    type: Literal["staff_agent"] = "staff_agent"
    agent: StaffAgentDefinition = Field(..., description="Staff agent definition")

class StaffAgentMessage(BaseModel):
    """Staff agent message replacing tool message"""
    role: Literal["system", "user", "assistant", "staff_agent"] = "user"
    content: Optional[Union[str, List[Dict[str, Any]]]] = None
    staff_agent_calls: Optional[List[StaffAgentCall]] = None
    staff_assignment_result: Optional[Dict[str, Any]] = None
    agent_call_id: Optional[str] = None

# Request Models
class StaffAgentRequest(BaseModel):
    """Enhanced chat completion request with staff agent support"""
    
    # Preserve all existing OpenAI v1 fields
    model: Optional[str] = "pms-agent"
    messages: List[StaffAgentMessage]
    temperature: Optional[float] = Field(default=1.0, ge=0.0, le=2.0)
    max_tokens: Optional[int] = None
    max_completion_tokens: Optional[int] = None
    top_p: Optional[float] = Field(default=1.0, ge=0.0, le=1.0)
    frequency_penalty: Optional[float] = None
    presence_penalty: Optional[float] = None
    stop: Optional[Union[str, List[str]]] = None
    stream: Optional[bool] = False
    stream_options: Optional[Dict[str, Any]] = None
    
    # Staff agent specific fields
    staff_agents: Optional[List[StaffAgentDefinition]] = Field(
        None, 
        description="Available staff agents for coordination"
    )
    staff_agent_choice: Optional[Union[str, Literal["auto", "none"]]] = Field(
        "auto", 
        description="Staff agent selection strategy"
    )
    staff_assignment_required: Optional[bool] = Field(
        False, 
        description="Whether task requires staff assignment"
    )
    
    # Backward compatibility fields (deprecated)
    tools: Optional[List[Dict[str, Any]]] = Field(
        None, 
        deprecated=True, 
        description="Use staff_agents instead"
    )
    tool_choice: Optional[Union[str, Literal["auto", "none"]]] = Field(
        "auto", 
        deprecated=True,
        description="Use staff_agent_choice instead"
    )
    
    # Enhanced OpenAI v1 compatibility
    n: Optional[int] = Field(default=1, ge=1, le=5)
    user: Optional[str] = None
    service_tier: Optional[str] = None
    reasoning_effort: Optional[str] = None
    verbosity: Optional[str] = None
    response_format: Optional[Dict[str, Any]] = None
    seed: Optional[int] = None
    metadata: Optional[Dict[str, Any]] = None
    store: Optional[bool] = None
    parallel_tool_calls: Optional[bool] = False

# Response Models
class StaffAgentResponse(BaseModel):
    """Enhanced chat completion response with staff agent metadata"""
    
    # Preserve existing OpenAI v1 response structure
    id: str = Field(default_factory=lambda: f"chatcmpl-{uuid4().hex}")
    object: str = "chat.completion"
    created: int = Field(default_factory=lambda: int(datetime.utcnow().timestamp()))
    model: str = "pms-agent"
    choices: List[Dict[str, Any]]
    usage: Optional[Dict[str, int]] = None
    system_fingerprint: Optional[str] = None
    service_tier: Optional[str] = None
    
    # Staff agent specific metadata
    assigned_staff_agents: Optional[List[Dict[str, Any]]] = Field(
        None, 
        description="Staff agents assigned to handle request"
    )
    staff_coordination_metadata: Optional[Dict[str, Any]] = Field(
        None, 
        description="Staff coordination execution details"
    )
    department_context: Optional[Dict[str, str]] = Field(
        None, 
        description="Department involvement information"
    )
    skill_matching_results: Optional[Dict[str, Any]] = Field(
        None, 
        description="Skill matching and selection details"
    )
    
    # Enhanced hotel metadata
    thread_id: Optional[str] = Field(None, description="Conversation thread ID")
    hotel_metadata: Optional[Dict[str, Any]] = Field(
        default_factory=dict, 
        description="Extended hotel and staff system metadata"
    )

# Error Response Models
class StaffAgentError(BaseModel):
    """Staff agent specific error response"""
    error: Dict[str, Any] = Field(..., description="Error details")
    error_code: Optional[str] = Field(None, description="Staff agent specific error code")
    error_type: Optional[str] = Field(None, description="Error type category")

# Coordination Models
class DepartmentCoordinationRequest(BaseModel):
    """Department coordination request model"""
    department_code: str = Field(..., description="Department code to coordinate")
    coordination_type: Literal["sequential", "parallel", "collaborative", "hierarchical"] = "sequential"
    task_requirements: StaffAssignment = Field(..., description="Task requirements")
    timeout_seconds: Optional[int] = Field(300, description="Coordination timeout in seconds")
    priority: str = Field("medium", description="Coordination priority")

class StaffCoordinationResult(BaseModel):
    """Result of staff coordination"""
    success: bool = Field(..., description="Whether coordination was successful")
    assigned_agents: List[Dict[str, Any]] = Field(default_factory=list, description="Assigned staff agents")
    coordination_id: str = Field(default_factory=lambda: f"coord_{uuid4().hex[:8]}", description="Coordination ID")
    execution_plan: Optional[Dict[str, Any]] = Field(None, description="Execution plan details")
    errors: List[str] = Field(default_factory=list, description="Coordination errors")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional coordination metadata")