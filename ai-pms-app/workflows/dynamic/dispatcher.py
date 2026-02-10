# ai-pms-app/workflows/dynamic/dispatcher.py
"""
Hotel domain-aware request analysis using LLM.
Analyzes natural language requests and selects appropriate hotel operations tasks.
"""

# Import LLM compatibility layer
from core.langchain_compat import (
    ChatPromptTemplate,
    RunnableParallel,
)

# Try to import actual LLM implementations
try:
    from langchain_ollama import ChatOllama

    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False
    ChatOllama = None

try:
    from langchain_openai import ChatOpenAI

    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    ChatOpenAI = None

from pydantic import BaseModel, Field
from typing import Dict, Optional, Any
from core.config import settings
import logging
import re

logger = logging.getLogger(__name__)


# Configure LLM based on settings
def get_llm(provider: str = None, force_new: bool = False):
    """
    Initialize LLM based on configuration with provider selection

    Args:
        provider: Specific provider to use ('openai', 'ollama', 'auto'). If None, uses settings.LLM_PROVIDER
        force_new: Force creation of new instance even if cached

    Returns:
        BaseLLM instance or None if initialization fails
    """
    global _cached_llm, _cached_provider

    # Use cached instance if available and not forced to create new
    if not force_new and _cached_llm and not provider:
        return _cached_llm

    try:
        # Determine provider to use
        if provider:
            target_provider = provider.lower()
        else:
            target_provider = settings.LLM_PROVIDER.lower()

        # Get fallback chain
        try:
            from config.llm_config import get_llm_fallback_chain

            fallback_chain = get_llm_fallback_chain() if target_provider == "auto" else [target_provider]
        except ImportError:
            # Fallback to basic chain if llm_config not available
            if target_provider == "auto":
                fallback_chain = ["openai", "ollama"]
            else:
                fallback_chain = [target_provider]

        # Try providers in order
        for prov in fallback_chain:
            try:
                if prov == "openai" and OPENAI_AVAILABLE:
                    if settings.OPENAI_API_KEY and settings.OPENAI_API_KEY.strip():
                        logger.info(f"Using OpenAI LLM: {settings.OPENAI_MODEL}")
                        llm_instance = ChatOpenAI(
                            model=settings.OPENAI_MODEL,
                            temperature=settings.OPENAI_TEMPERATURE,
                            api_key=settings.OPENAI_API_KEY,
                            base_url=settings.OPENAI_BASE_URL,
                        )
                        # Cache if not forced
                        if not force_new and not provider:
                            _cached_llm = llm_instance
                            _cached_provider = "openai"
                        return llm_instance

                elif prov == "ollama" and OLLAMA_AVAILABLE:
                    logger.info(f"Using Ollama LLM: {settings.OLLAMA_MODEL} at {settings.OLLAMA_BASE_URL}")
                    ollama_kwargs = {
                        "model": settings.OLLAMA_MODEL,
                        "temperature": settings.LLM_TEMPERATURE,
                        "base_url": settings.OLLAMA_BASE_URL,
                    }
                    # Only add timeout if supported
                    if (
                        hasattr(ChatOllama.__init__, "__code__")
                        and "timeout" in ChatOllama.__init__.__code__.co_varnames
                    ):
                        ollama_kwargs["timeout"] = settings.OLLAMA_TIMEOUT

                    llm_instance = ChatOllama(**ollama_kwargs)
                    # Cache if not forced
                    if not force_new and not provider:
                        _cached_llm = llm_instance
                        _cached_provider = "ollama"
                    return llm_instance

            except Exception as e:
                logger.warning(f"Failed to initialize {prov} LLM: {e}")
                continue  # Try next provider in fallback chain

        # All providers failed
        logger.error("Failed to initialize any LLM provider")
        return None

    except Exception as e:
        logger.error(f"Critical error in get_llm(): {e}")
        return None


def get_llm_client(provider: str = None, **kwargs):
    """
    Get LLM client with explicit provider selection and custom parameters

    Args:
        provider: Target provider ('openai', 'ollama')
        **kwargs: Additional parameters to override defaults

    Returns:
        BaseLLM instance or None
    """
    if not provider:
        return get_llm()

    try:
        if provider == "openai" and OPENAI_AVAILABLE:
            config = {
                "model": kwargs.get("model", settings.OPENAI_MODEL),
                "temperature": kwargs.get("temperature", settings.OPENAI_TEMPERATURE),
                "api_key": kwargs.get("api_key", settings.OPENAI_API_KEY),
                "base_url": kwargs.get("base_url", settings.OPENAI_BASE_URL),
            }
            return ChatOpenAI(**config)
        elif provider == "ollama" and OLLAMA_AVAILABLE:
            config = {
                "model": kwargs.get("model", settings.OLLAMA_MODEL),
                "temperature": kwargs.get("temperature", settings.LLM_TEMPERATURE),
                "base_url": kwargs.get("base_url", settings.OLLAMA_BASE_URL),
            }
            return ChatOllama(**config)
        else:
            logger.error(f"Provider {provider} not available")
            return None

    except Exception as e:
        logger.error(f"Failed to create {provider} LLM client: {e}")
        return None


def get_available_providers() -> list:
    """Get list of currently available LLM providers"""
    providers = []
    if OPENAI_AVAILABLE and settings.OPENAI_API_KEY and settings.OPENAI_API_KEY.strip():
        providers.append("openai")
    if OLLAMA_AVAILABLE:
        providers.append("ollama")
    return providers


def get_current_provider() -> str:
    """Get the currently active LLM provider"""
    global _cached_provider
    return _cached_provider or "unknown"


def clear_llm_cache():
    """Clear cached LLM instance"""
    global _cached_llm, _cached_provider
    _cached_llm = None
    _cached_provider = None


# Global caching variables
_cached_llm = None
_cached_provider = None

llm = get_llm()


def detect_property_type_and_duration(request_text: str) -> Dict[str, Any]:
    """Intelligent property type detection and duration extraction"""

    # Extended stay keywords
    extended_keywords = [
        "extended stay",
        "monthly",
        "long term",
        "corporate housing",
        "relocation",
        "temporary housing",
        "project assignment",
        "few weeks",
        "several weeks",
        "a month",
        "couple months",
    ]

    # Property-specific keywords
    apartment_keywords = [
        "apartment",
        "unit",
        "rent",
        "lease",
        "tenant",
        "rental",
        "studio",
        "bedroom",
        "move-in",
        "application",
        "maintenance",
        "apply for",
        "looking for apartment",
        "searching for unit",
    ]

    hotel_keywords = [
        "hotel",
        "room",
        "reservation",
        "booking",
        "guest",
        "check-in",
        "check-out",
        "stay",
        "night",
        "suite",
        "book a room",
        "hotel room",
        "vacation",
    ]

    # Duration extraction patterns
    duration_patterns = [
        (r"(\d+)\s*nights?", lambda m: int(m.group(1))),
        (r"(\d+)\s*weeks?", lambda m: int(m.group(1)) * 7),
        (r"(\d+)\s*months?", lambda m: int(m.group(1)) * 30),
        (r"for\s+(\d+)\s*weeks?", lambda m: int(m.group(1)) * 7),
        (r"for\s+(\d+)\s*months?", lambda m: int(m.group(1)) * 30),
        (r"(\d+)\s+day", lambda m: int(m.group(1))),
        (r"a\s+week", lambda m: 7),
        (r"couple\s+weeks?", lambda m: 14),
        (r"several\s+weeks?", lambda m: 21),
        (r"(\d+)-(\d+)\s+weeks?", lambda m: (int(m.group(1)) + int(m.group(2))) * 7 // 2),
    ]

    # Extract stay duration
    stay_duration = None
    for pattern, processor in duration_patterns:
        match = re.search(pattern, request_text.lower())
        if match:
            try:
                stay_duration = processor(match)
            except:
                continue
            break

    # Score-based classification
    request_lower = request_text.lower()
    apartment_score = sum(1 for kw in apartment_keywords if kw in request_lower)
    hotel_score = sum(1 for kw in hotel_keywords if kw in request_lower)
    extended_score = sum(1 for kw in extended_keywords if kw in request_lower)

    # Determine property type with extended stay priority
    property_type = "hotel"  # default
    extended_stay = False

    if extended_score > 0:
        property_type = "apartment"  # Extended stays default to apartment
        extended_stay = True
    elif apartment_score > hotel_score:
        property_type = "apartment"
    elif stay_duration and stay_duration >= 14:
        property_type = "apartment"  # 14+ nights qualifies as extended stay
        extended_stay = True

    return {
        "property_type": property_type,
        "extended_stay": extended_stay,
        "stay_duration_days": stay_duration,
        "scores": {"apartment": apartment_score, "hotel": hotel_score, "extended": extended_score},
    }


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

    # Property type detection
    property_type: str = Field(description="Detected property type: hotel, apartment, mixed")
    extended_stay: bool = Field(description="Whether this is a long-term stay request")
    stay_duration_days: Optional[int] = Field(description="Estimated stay duration in days")


# Enhanced multi-property system prompt
ENHANCED_SYSTEM_PROMPT = """
You are an AI assistant for multi-property operations (Hotel + Apartment). Analyze requests and determine the appropriate property type and task.

PROPERTY TYPE DETECTION:
1. **HOTEL OPERATIONS** (short-term stays, typically <30 days):
   - Keywords: "hotel", "room", "reservation", "booking", "guest", "check-in", "check-out", "night", "suite"
   - Examples: "Book a room for tonight", "Check availability for this weekend"
   
2. **APARTMENT OPERATIONS** (long-term stays, typically ≥14 days):
   - Keywords: "apartment", "unit", "rent", "lease", "tenant", "rental", "studio", "bedroom", "move-in", "application"
   - Examples: "I need to rent an apartment", "Apply for a lease"
   
3. **EXTENDED STAY** (14+ nights, hybrid operations):
   - Keywords: "extended stay", "monthly", "long term", "corporate housing", "relocation", "temporary housing"
   - Duration: 14+ nights automatically qualifies as extended stay
   - Examples: "I need accommodation for 3 weeks", "Monthly corporate housing"

HOTEL TASKS:
- check_availability, calculate_pricing, create_reservation
- modify_reservation, cancel_reservation, guest_services
- check_in_guest, check_out_guest

APARTMENT TASKS:
- apartment_search, apply_for_lease, request_maintenance
- get_lease_details, process_lease_renewal, get_property_occupancy

FIRST DETERMINE PROPERTY TYPE, THEN SELECT APPROPRIATE TASK.
Extended stays (14+ nights) should default to apartment operations for better value.
"""

prompt = ChatPromptTemplate.from_messages(
    [
        ("system", ENHANCED_SYSTEM_PROMPT),
        (
            "human",
            """
Request: {request_text}
Request Source: {request_source}
Guest Language: {guest_language}

Analyze this multi-property request and provide structured output.
First determine if it's hotel or apartment related, then select the appropriate task.
""",
        ),
    ]
)

chain = prompt | llm.with_structured_output(InitialAnalysis) if llm else None


async def analyze_initial_request(state: dict) -> dict:
    """Analyze initial natural language request with property type detection"""

    request_text = state.get("request_text", "")

    # First, detect property type and duration
    property_detection = detect_property_type_and_duration(request_text)

    if chain is None:
        logger.warning("LLM not available, using mock analysis")
        # Enhanced mock response with property type detection
        request_text = state.get("request_text", "").lower()

        # Use property detection results
        property_type = property_detection["property_type"]
        extended_stay = property_detection["extended_stay"]
        stay_duration = property_detection["stay_duration_days"]

        # Determine task based on property type
        if property_type == "apartment":
            # Apartment-specific task selection
            if "search" in request_text or "available" in request_text or "looking" in request_text:
                selected_task = "apartment_search"
                hotel_intent = "apartment_search_request"
            elif "apply" in request_text or "application" in request_text or "lease" in request_text:
                selected_task = "lease_application"
                hotel_intent = "lease_application_request"
            elif "maintenance" in request_text or "repair" in request_text or "fix" in request_text:
                selected_task = "maintenance_request"
                hotel_intent = "maintenance_request"
            elif "renew" in request_text or "renewal" in request_text or "extend" in request_text:
                selected_task = "lease_renewal"
                hotel_intent = "lease_renewal_request"
            else:
                selected_task = "apartment_search"
                hotel_intent = "apartment_general_inquiry"
        else:
            # Hotel task selection (existing logic)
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

        # Determine requirements based on property type
        if property_type == "apartment":
            requires_rooms = False  # Apartments use units, not rooms
            requires_guests = selected_task in ["lease_application", "maintenance_request"]
            requires_pricing = selected_task in ["apartment_search", "lease_application"]
            requires_operations = False
        else:
            requires_rooms = selected_task in [
                "check_availability",
                "calculate_pricing",
                "create_reservation",
                "modify_reservation",
            ]
            requires_guests = selected_task in [
                "create_reservation",
                "modify_reservation",
                "check_in_guest",
                "check_out_guest",
                "guest_services",
            ]
            requires_pricing = selected_task in ["calculate_pricing", "create_reservation"]
            requires_operations = selected_task in [
                "predict_maintenance",
                "analyze_quality_metrics",
                "optimize_resources",
                "analyze_staff_performance",
            ]

        analysis_data = {
            "selected_task_id": selected_task,
            "action_params": {"raw_request": state.get("request_text")},
            "confidence": 0.85,
            "hotel_intent": hotel_intent,
            "requires_rooms": requires_rooms,
            "requires_guests": requires_guests,
            "requires_pricing": requires_pricing,
            "requires_operations": requires_operations,
            "property_type": property_type,
            "extended_stay": extended_stay,
            "stay_duration_days": stay_duration,
        }
    else:
        # Real LLM analysis
        logger.info(f"Analyzing request with LLM: {state.get('request_text')}")
        try:
            analysis = chain.invoke(
                {
                    "request_text": state.get("request_text"),
                    "request_source": state.get("request_source", "client"),
                    "guest_language": state.get("guest_language", "en"),
                }
            )

            analysis_data = {
                "selected_task_id": analysis.selected_task_id,
                "action_params": analysis.action_params,
                "confidence": analysis.confidence,
                "hotel_intent": analysis.hotel_intent,
                "requires_rooms": analysis.requires_rooms,
                "requires_guests": analysis.requires_guests,
                "requires_pricing": analysis.requires_pricing,
                "requires_operations": getattr(analysis, "requires_operations", False),
                "property_type": getattr(analysis, "property_type", property_detection["property_type"]),
                "extended_stay": getattr(analysis, "extended_stay", property_detection["extended_stay"]),
                "stay_duration_days": getattr(analysis, "stay_duration_days", property_detection["stay_duration_days"]),
            }
        except Exception as e:
            logger.error(f"LLM analysis failed: {e}")
            # Fallback to mock with property detection
            analysis_data = {
                "selected_task_id": "check_availability",
                "action_params": {"raw_request": state.get("request_text")},
                "confidence": 0.5,
                "hotel_intent": "fallback_analysis",
                "requires_rooms": True,
                "requires_guests": False,
                "requires_pricing": False,
                "requires_operations": False,
                "property_type": property_detection["property_type"],
                "extended_stay": property_detection["extended_stay"],
                "stay_duration_days": property_detection["stay_duration_days"],
            }

    # Update state with enhanced property context
    state["selected_task_id"] = analysis_data["selected_task_id"]
    state["action_params"] = analysis_data["action_params"]
    state["intent"] = analysis_data["hotel_intent"]
    state["confidence"] = analysis_data["confidence"]
    state["workflow_status"] = "analyzed"

    # Add property type detection results
    state["property_type"] = analysis_data["property_type"]
    state["extended_stay"] = analysis_data["extended_stay"]
    state["stay_duration_days"] = analysis_data["stay_duration_days"]

    # Add hotel domain metadata (for hotel workflows)
    state["hotel_context"] = {
        "requires_rooms": analysis_data["requires_rooms"],
        "requires_guests": analysis_data["requires_guests"],
        "requires_pricing": analysis_data["requires_pricing"],
        "requires_operations": analysis_data["requires_operations"],
        "intent_type": analysis_data["hotel_intent"],
    }

    # Add apartment-specific flags if detected
    if analysis_data["property_type"] == "apartment":
        state["requires_leasing"] = True
        state["workflow_status"] = analysis_data["selected_task_id"].replace("_", "_")

    # Add audit message with property type context
    property_icon = "🏨" if analysis_data["property_type"] == "hotel" else "🏢"
    " (Extended Stay)" if analysis_data["extended_stay"] else ""

    state["messages"].append(
        f"{property_icon} {analysis_data['property_type'].title()} Analysis{extended_stay}: "
        f"{analysis_data['hotel_intent']} -> {analysis_data['selected_task_id']} "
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
