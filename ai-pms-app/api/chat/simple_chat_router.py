"""
Simple Test Chat API
Minimal working version for testing purposes
"""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
import logging
import html
from core.agent_action_logger import agent_logger
from core.llm_interaction_logger import llm_logger

logger = logging.getLogger(__name__)

# Create router
chat_router = APIRouter(prefix="/api/chat", tags=["Lean Chat"])

class SimpleChatRequest(BaseModel):
    """Simple chat request"""
    message: str
    department_hint: Optional[str] = None
    user_id: Optional[str] = None

class SimpleChatResponse(BaseModel):
    """Simple chat response"""
    response: str
    department_detected: Optional[str] = None
    timestamp: datetime
    
class SimpleDepartmentResponse(BaseModel):
    """Simple agents response for department"""
    department: str
    department_name: str
    available_agents: List[Dict[str, Any]]
    count: int
    timestamp: datetime

# Department mappings
DEPARTMENTS = {
    "FD": "Front Desk",
    "HK": "Housekeeping", 
    "MT": "Maintenance",
    "FB": "Food & Beverage",
    "SEC": "Security",
    "MG": "Management",
    "HR": "Human Resources",
    "FN": "Finance",
    "MK": "Marketing",
    "IT": "Information Technology",
    "CONC": "Concierge/Reservations"
}

@chat_router.post("/message", response_model=SimpleChatResponse, summary="Send chat message")
async def send_chat_message(request: SimpleChatRequest) -> SimpleChatResponse:
    """
    Simple chat message processing
    """
    try:
        # Detect department from message or hint
        department = request.department_hint
        if not department:
            department = detect_department_from_message(request.message)
        
        department_name = DEPARTMENTS.get(department.upper(), "General") if department else "General"
        
        # Generate response with HTML sanitization to prevent XSS
        safe_message = html.escape(request.message)
        response_text = f"Your message about '{safe_message}' has been received by the {department_name} department. I'm processing this request now."
        
        logger.info(f"Chat message processed - Department: {department}, Message: {request.message[:50]}...")
        
        return SimpleChatResponse(
            response=response_text,
            department_detected=department,
            timestamp=datetime.utcnow()
        )
        
    except Exception as e:
        logger.error(f"Chat message processing failed: {e}")
        return SimpleChatResponse(
            response=f"Sorry, I encountered an error processing your message: {str(e)}",
            department_detected=None,
            timestamp=datetime.utcnow()
        )

@chat_router.get("/agents/available/{department}", response_model=SimpleDepartmentResponse, summary="Get available agents")
async def get_available_agents(department: str) -> SimpleDepartmentResponse:
    """
    Get mock available agents by department
    """
    try:
        # Validate department code
        if department.upper() not in DEPARTMENTS:
            department_name = "Unknown"
        else:
            department_name = DEPARTMENTS[department.upper()]
        
        # Mock agents
        mock_agents = [
            {
                "id": f"agent_{department.lower()}_1",
                "name": f"{department_name} Agent 1",
                "status": "ready",
                "skills": ["customer_service", "problem_solving"]
            },
            {
                "id": f"agent_{department.lower()}_2", 
                "name": f"{department_name} Agent 2",
                "status": "busy",
                "skills": ["technical_support", "escalation"]
            }
        ]
        
        return SimpleDepartmentResponse(
            department=department.upper(),
            department_name=department_name,
            available_agents=mock_agents,
            count=len(mock_agents),
            timestamp=datetime.utcnow()
        )
        
    except Exception as e:
        logger.error(f"Failed to get available agents: {e}")
        return SimpleDepartmentResponse(
            department=department.upper(),
            department_name="Error",
            available_agents=[],
            count=0,
            timestamp=datetime.utcnow()
        )

@chat_router.get("/departments", summary="List all departments")
async def list_departments() -> Dict[str, Any]:
    """
    Get list of all available departments
    """
    try:
        return {
            "departments": DEPARTMENTS,
            "count": len(DEPARTMENTS),
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to list departments: {e}")
        return {
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }

@chat_router.get("/health", summary="Chat service health check")
async def health_check() -> Dict[str, Any]:
    """
    Health check for chat service
    """
    try:
        return {
            "status": "healthy",
            "service": "simple_chat_api",
            "timestamp": datetime.utcnow().isoformat(),
            "components": {
                "router": "healthy",
                "department_mapping": "healthy",
                "agent_selection": "mock_implementation"
            },
            "metrics": {
                "active_threads": 0,
                "available_agents": len(DEPARTMENTS) * 2,  # 2 mock agents per department
                "average_response_time_ms": 150
            }
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }

def detect_department_from_message(message: str) -> str:
    """
    Simple department detection based on keywords
    """
    message_lower = message.lower()
    
    keyword_mapping = {
        "FD": ["check in", "check out", "booking", "reservation", "front desk"],
        "HK": ["clean", "room", "housekeeping", "tidy", "linen", "amenities"],
        "MT": ["broken", "repair", "maintenance", "fix", "hvac", "plumbing", "electric"],
        "FB": ["food", "restaurant", "bar", "menu", "dining", "breakfast", "room service"],
        "SEC": ["security", "safety", "emergency", "lost", "theft", "incident"],
        "MG": ["manager", "complaint", "supervisor", "policy", "issue"],
        "HR": ["hr", "employee", "staff", "training", "hiring"],
        "FN": ["bill", "payment", "invoice", "finance", "charge", "cost"],
        "MK": ["marketing", "promotion", "offer", "advertisement", "event"],
        "IT": ["wifi", "internet", "computer", "technology", "software", "password"],
        "CONC": ["tour", "transport", "taxi", "recommendation", "attraction", "concierge"]
    }
    
    # Score departments based on keyword matches
    dept_scores = {}
    for dept_code, keywords in keyword_mapping.items():
        score = sum(1 for keyword in keywords if keyword in message_lower)
        if score > 0:
            dept_scores[dept_code] = score
    
    if dept_scores:
        best_dept = max(dept_scores, key=dept_scores.get)
        return best_dept
    
    return "FD"  # Default to front desk