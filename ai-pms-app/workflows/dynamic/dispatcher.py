# ai-pms-app/workflows/dynamic/dispatcher.py
"""
Hotel domain-aware request analysis using LLM.
Analyzes natural language requests and selects appropriate hotel operations tasks.
"""

from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field
from templates.loader import TemplateLoader
from typing import Literal, Dict, Optional, Any
from langchain_core.runnables import RunnableParallel
from core.config import settings
import os
import logging

logger = logging.getLogger(__name__)

# Configure LLM based on settings
def get_llm():
    """Initialize LLM based on configuration"""
    try:
        # Try OpenAI first if API key is available
        if os.getenv("OPENAI_API_KEY"):
            logger.info("Using OpenAI LLM")
            return ChatOpenAI(
                model=settings.OPENAI_MODEL,
                temperature=settings.LLM_TEMPERATURE,
                max_tokens=settings.LLM_MAX_TOKENS,
                api_key=os.getenv("OPENAI_API_KEY")
            )
        
        # Enhanced Ollama with custom URL support
        logger.info(f"Using Ollama LLM: {settings.LLM_MODEL} at {settings.OLLAMA_BASE_URL}")
        return ChatOllama(
            model=settings.LLM_MODEL,  # Will be "qwen3-coder:30b"
            temperature=settings.LLM_TEMPERATURE,
            base_url=settings.OLLAMA_BASE_URL,  # http://192.168.19.142:11434/v1
            timeout=settings.OLLAMA_TIMEOUT  # 60s for 30B model
        )
    except Exception as e:
        logger.error(f"Failed to initialize LLM: {e}")
        return None

llm = get_llm()

class InitialAnalysis(BaseModel):
    """Hotel domain request analysis result"""
    model_config = {"arbitrary_types_allowed": True}
    
    selected_task_id: str = Field(description="ID of selected hotel task")
    action_params: Dict[str, Any] = Field(default_factory=dict, description="Extracted parameters for task")
    confidence: float = Field(description="Confidence score 0-1", ge=0.0, le=1.0)
    hotel_intent: str = Field(description="Hotel-specific intent classification")
    requires_rooms: bool = Field(description="Whether this involves room operations")
    requires_guests: bool = Field(description="Whether this involves guest operations")
    requires_pricing: bool = Field(description="Whether this involves pricing")
    requires_operations: bool = Field(description="Whether this involves operations analytics")

# Hotel domain specific prompts
HOTEL_SYSTEM_PROMPT = """
You are an AI assistant for hotel operations. Analyze guest requests and convert them into structured tasks.

Available hotel tasks:
1. **check_availability** - Check room availability
   - Parameters: checkin_date, checkout_date, number_of_guests, room_type
   - Example: "I need a room for this weekend for 2 people"

2. **calculate_pricing** - Get room pricing
   - Parameters: room_id, checkin_date, checkout_date, number_of_guests
   - Example: "How much is a deluxe room for next week?"

3. **create_reservation** - Create booking
   - Parameters: guest_name, guest_email, guest_phone, room_id, checkin_date, checkout_date, number_of_guests
   - Example: "Book a deluxe room for John Doe for this weekend"

4. **modify_reservation** - Change existing booking
   - Parameters: booking_id, modifications
   - Example: "Change my booking to different dates"

5. **cancel_reservation** - Cancel booking
   - Parameters: booking_id, reason
   - Example: "Cancel my booking for next week"

6. **guest_services** - Handle guest service requests
   - Parameters: service_type, room_number, guest_name, details
   - Example: "I need towels in room 204"

7. **check_in_guest** - Process guest check-in
   - Parameters: booking_id, guest_name, identification
   - Example: "Check in John Doe with booking 12345"

8. **check_out_guest** - Process guest check-out
   - Parameters: booking_id, room_number, guest_name
   - Example: "Check out from room 204"

9. **predict_maintenance** - Predictive maintenance analysis
   - Parameters: equipment_id, location, horizon_days
   - Example: "Check HVAC maintenance needs for next week"

10. **analyze_quality_metrics** - Quality trend analysis
   - Parameters: time_period, location
   - Example: "Analyze quality metrics for this month"

11. **optimize_resources** - Resource optimization recommendations
   - Parameters: category, timeframe
   - Example: "Optimize inventory for room supplies"

12. **analyze_staff_performance** - Staff performance analysis
   - Parameters: employee_id, time_period
   - Example: "Analyze performance of front desk staff"

Classify the request and extract parameters. Be precise and handle natural language variations.
"""

prompt = ChatPromptTemplate.from_messages([
    ("system", HOTEL_SYSTEM_PROMPT),
    ("human", """
Request: {request_text}
Request Source: {request_source}
Guest Language: {guest_language}

Analyze this hotel request and provide structured output.
""")
])

chain = prompt | llm.with_structured_output(InitialAnalysis) if llm else None

async def analyze_initial_request(state: dict) -> dict:
    """Analyze initial natural language request and select first hotel task"""

    if chain is None:
        logger.warning("LLM not available, using mock analysis")
        # Enhanced mock response with hotel context
        request_text = state.get("request_text", "").lower()
        
        # Simple keyword-based hotel task selection
        if "check" in request_text and ("available" in request_text or "room" in request_text):
            selected_task = "check_availability"
            hotel_intent = "availability_inquiry"
        elif "book" in request_text or "reserve" in request_text or "reservation" in request_text:
            selected_task = "create_reservation"
            hotel_intent = "booking_request"
        elif "price" in request_text or "cost" in request_text or "how much" in request_text:
            selected_task = "calculate_pricing"
            hotel_intent = "pricing_inquiry"
        elif "cancel" in request_text:
            selected_task = "cancel_reservation"
            hotel_intent = "cancellation_request"
        elif "change" in request_text or "modify" in request_text:
            selected_task = "modify_reservation"
            hotel_intent = "modification_request"
        elif "maintenance" in request_text or "equipment" in request_text or "hvac" in request_text:
            selected_task = "predict_maintenance"
            hotel_intent = "maintenance_request"
        elif "quality" in request_text or "satisfaction" in request_text or "metrics" in request_text:
            selected_task = "analyze_quality_metrics"
            hotel_intent = "quality_analysis_request"
        elif "optimize" in request_text or "resource" in request_text or "inventory" in request_text:
            selected_task = "optimize_resources"
            hotel_intent = "resource_optimization_request"
        elif "performance" in request_text or "staff" in request_text or "employee" in request_text:
            selected_task = "analyze_staff_performance"
            hotel_intent = "staff_performance_request"
        elif "check" in request_text or "checking in" in request_text:
            selected_task = "check_in_guest"
            hotel_intent = "check_in_request"
        elif "check out" in request_text or "checking out" in request_text:
            selected_task = "check_out_guest"
            hotel_intent = "check_out_request"
        elif "service" in request_text or "need" in request_text or "towel" in request_text:
            selected_task = "guest_services"
            hotel_intent = "service_request"
        else:
            selected_task = "check_availability"
            hotel_intent = "general_inquiry"

        analysis_data = {
            "selected_task_id": selected_task,
            "action_params": {"raw_request": state.get("request_text")},
            "confidence": 0.85,
            "hotel_intent": hotel_intent,
            "requires_rooms": selected_task in ["check_availability", "calculate_pricing", "create_reservation", "modify_reservation"],
            "requires_guests": selected_task in ["create_reservation", "modify_reservation", "check_in_guest", "check_out_guest", "guest_services"],
            "requires_pricing": selected_task in ["calculate_pricing", "create_reservation"],
            "requires_operations": selected_task in ["predict_maintenance", "analyze_quality_metrics", "optimize_resources", "analyze_staff_performance"]
        }
    else:
        # Real LLM analysis
        logger.info(f"Analyzing request with LLM: {state.get('request_text')}")
        try:
            analysis = chain.invoke({
                "request_text": state.get("request_text"),
                "request_source": state.get("request_source", "client"),
                "guest_language": state.get("guest_language", "en")
            })
            
            analysis_data = {
                "selected_task_id": analysis.selected_task_id,
                "action_params": analysis.action_params,
                "confidence": analysis.confidence,
                "hotel_intent": analysis.hotel_intent,
                "requires_rooms": analysis.requires_rooms,
                "requires_guests": analysis.requires_guests,
                "requires_pricing": analysis.requires_pricing,
                "requires_operations": getattr(analysis, 'requires_operations', False)
            }
        except Exception as e:
            logger.error(f"LLM analysis failed: {e}")
            # Fallback to mock
            analysis_data = {
                "selected_task_id": "check_availability",
                "action_params": {"raw_request": state.get("request_text")},
                "confidence": 0.5,
                "hotel_intent": "fallback_analysis",
                "requires_rooms": True,
                "requires_guests": False,
                "requires_pricing": False,
                "requires_operations": False
            }

    # Update state with enhanced hotel context
    state["selected_task_id"] = analysis_data["selected_task_id"]
    state["action_params"] = analysis_data["action_params"]
    state["intent"] = analysis_data["hotel_intent"]
    state["confidence"] = analysis_data["confidence"]
    state["workflow_status"] = "analyzed"
    
    # Add hotel domain metadata
    state["hotel_context"] = {
        "requires_rooms": analysis_data["requires_rooms"],
        "requires_guests": analysis_data["requires_guests"],
        "requires_pricing": analysis_data["requires_pricing"],
        "requires_operations": analysis_data["requires_operations"],
        "intent_type": analysis_data["hotel_intent"]
    }
    
    # Add audit message
    state["messages"].append(
        f"🏨 Hotel Analysis: {analysis_data['hotel_intent']} -> {analysis_data['selected_task_id']} "
        f"(confidence: {analysis_data['confidence']:.2f})"
    )
    
    logger.info(f"Analysis complete: {analysis_data['hotel_intent']} -> {analysis_data['selected_task_id']}")
    return state

# Parallel execution - dynamically created based on state
async def create_parallel_runner(state):
    """Create parallel execution runner for hotel tasks"""
    from .execute_task import execute_task
    
    tasks = state.get("parallel_tasks", [])
    runners = {}
    for task in tasks:
        runners[task["task_id"]] = lambda s=state, t=task["task_id"]: execute_task({**s, "selected_task_id": t})
    return RunnableParallel(**runners)