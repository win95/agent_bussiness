"""
Function Calling Handler for OpenAI v1 API
Complete function calling pipeline with hotel workflow integration
"""

import json
import logging
from typing import List, Dict, Any, Optional, Tuple
from uuid import uuid4

from models.api.openai_v1 import (
    ChatCompletionRequest, ChatMessage, Tool, ToolCall, 
    FunctionCall, OpenAIException, OpenAIError
)
from api.v1.tools.standalone import get_tools_registry
from workflows.dynamic.state import DynamicWorkflowState
from core.config import settings

logger = logging.getLogger(__name__)


class FunctionCallingHandler:
    """
    Core function calling handler for OpenAI v1 API
    Handles decision logic, tool execution, and result processing
    with full hotel workflow integration
    """
    
    def __init__(self):
        self.tool_registry = get_tools_registry()
        self.logger = logger
    
    async def should_use_function_calling(
        self,
        request: ChatCompletionRequest,
        messages: List[ChatMessage],
        state: Optional[DynamicWorkflowState] = None
    ) -> Tuple[bool, float, str]:
        """
        LLM-based decision for when to use function calling
        Integrates with hotel workflow analysis
        
        Returns:
            Tuple[should_use_tools, confidence, reasoning]
        """
        
        # Check if tools are provided and allowed
        if not request.tools:
            return False, 1.0, "No tools provided in request"
        
        # Check tool_choice parameter
        if request.tool_choice == "none":
            return False, 1.0, "tool_choice explicitly set to 'none'"
        
        # Analyze last user message for tool-related intent
        user_message = ""
        for msg in reversed(messages):
            if msg.role == "user":
                user_message = msg.content or ""
                break
        
        if not user_message:
            return False, 0.5, "No user message to analyze"
        
        # Hotel-specific tool intent detection
        tool_intent_keywords = {
            "reservation": ["book", "reserve", "reservation", "booking", "check-in", "check out"],
            "room": ["room", "available", "search", "find", "rooms", "accommodation"],
            "client": ["guest", "customer", "client", "profile", "information"],
            "notification": ["notify", "send", "email", "sms", "message", "alert"],
            "apartment": ["apartment", "unit", "rent", "lease", "tenant"],
            "maintenance": ["repair", "fix", "maintenance", "broken", "issue"]
        }
        
        # Extract available tool names
        available_tools = []
        if request.tools:
            for tool in request.tools:
                if tool.function:
                    available_tools.append(tool.function.name.lower())
        
        # Check for tool intent in user message
        message_lower = user_message.lower()
        intent_score = 0.0
        matched_intents = []
        
        for intent, keywords in tool_intent_keywords.items():
            if any(keyword in message_lower for keyword in keywords):
                # Check if corresponding tool is available
                if intent in available_tools:
                    intent_score += 0.3
                    matched_intents.append(intent)
        
        # Additional analysis for explicit tool requests
        explicit_tool_requests = [
            "create reservation", "search rooms", "book room", "find apartment",
            "send notification", "get client", "request maintenance"
        ]
        
        for explicit_request in explicit_tool_requests:
            if explicit_request in message_lower:
                intent_score += 0.5
                matched_intents.append(explicit_request)
        
        # Check if tool_choice specifies a specific function
        if isinstance(request.tool_choice, dict):
            if request.tool_choice.get("type") == "function":
                func_name = request.tool_choice.get("function", {}).get("name", "")
                if func_name in available_tools:
                    return True, 0.9, f"tool_choice specifies function: {func_name}"
        
        # Decision threshold
        threshold = 0.4
        should_use = intent_score >= threshold or request.tool_choice == "required"
        
        reasoning = (
            f"Intent score: {intent_score:.2f}, "
            f"Matched intents: {matched_intents}, "
            f"Threshold: {threshold}"
        )
        
        return should_use, min(intent_score, 1.0), reasoning
    
    async def generate_tool_calls(
        self,
        request: ChatCompletionRequest,
        messages: List[ChatMessage],
        state: Optional[DynamicWorkflowState] = None
    ) -> List[ToolCall]:
        """
        Generate tool calls from LLM response or direct analysis
        Integrates with hotel workflow for proper parameter extraction
        """
        
        tool_calls = []
        
        # If tool_choice specifies a specific function, use direct mapping
        if isinstance(request.tool_choice, dict):
            if request.tool_choice.get("type") == "function":
                func_name = request.tool_choice.get("function", {}).get("name")
                return await self._generate_direct_tool_call(func_name, messages, request)
        
        # Otherwise, use LLM-based analysis (simplified for this implementation)
        user_message = ""
        for msg in reversed(messages):
            if msg.role == "user":
                user_message = msg.content or ""
                break
        
        # Extract parameters using hotel business logic
        tool_calls = await self._extract_tool_parameters(user_message, request.tools, state)
        
        return tool_calls
    
    async def _generate_direct_tool_call(
        self,
        func_name: str,
        messages: List[ChatMessage],
        request: ChatCompletionRequest
    ) -> List[ToolCall]:
        """Generate tool call for specific function from tool_choice"""
        
        # Find the tool definition
        tool_def = None
        if request.tools:
            for tool in request.tools:
                if tool.function and tool.function.name == func_name:
                    tool_def = tool.function
                    break
        
        if not tool_def:
            raise OpenAIException(
                message=f"Function '{func_name}' not found in provided tools",
                param="tool_choice",
                type="invalid_request_error"
            )
        
        # Extract parameters from user message
        user_message = ""
        for msg in reversed(messages):
            if msg.role == "user":
                user_message = msg.content or ""
                break
        
        parameters = await self._extract_function_parameters(user_message, tool_def)
        
        return [ToolCall(
            id=f"call_{uuid4().hex[:8]}",
            function=FunctionCall(
                name=func_name,
                arguments=json.dumps(parameters, separators=(',', ':'))
            )
        )]
    
    async def _extract_tool_parameters(
        self,
        user_message: str,
        tools: List[Tool],
        state: Optional[DynamicWorkflowState] = None
    ) -> List[ToolCall]:
        """Extract tool parameters using hotel business logic"""
        
        if not tools:
            return []
        
        tool_calls = []
        
        # Get last user message
        message_lower = user_message.lower()
        
        # Analyze each available tool
        for tool in tools:
            if not tool.function:
                continue
            
            func_name = tool.function.name
            func_desc = tool.function.description or ""
            
            # Determine if this tool should be called based on message content
            should_call, params = await self._analyze_tool_intent(
                func_name, func_desc, user_message, state
            )
            
            if should_call and params:
                tool_calls.append(ToolCall(
                    id=f"call_{uuid4().hex[:8]}",
                    function=FunctionCall(
                        name=func_name,
                        arguments=json.dumps(params, separators=(',', ':'))
                    )
                ))
        
        # Respect parallel_tool_calls parameter
        # For now, return all detected tool calls
        return tool_calls
    
    async def _analyze_tool_intent(
        self,
        func_name: str,
        func_desc: str,
        user_message: str,
        state: Optional[DynamicWorkflowState] = None
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Analyze if a specific tool should be called and extract parameters
        Uses hotel business logic for parameter extraction
        """
        
        message_lower = user_message.lower()
        
        # Tool-specific analysis based on hotel business knowledge
        if func_name == "create_reservation":
            return self._analyze_reservation_intent(user_message)
        elif func_name == "search_rooms":
            return self._analyze_room_search_intent(user_message)
        elif func_name == "search_apartments":
            return self._analyze_apartment_search_intent(user_message)
        elif func_name == "get_booking_details":
            return self._analyze_booking_details_intent(user_message)
        elif func_name == "request_maintenance":
            return self._analyze_maintenance_intent(user_message)
        elif func_name == "apply_for_lease":
            return self._analyze_lease_application_intent(user_message)
        
        # Generic analysis for other tools
        return self._generic_tool_analysis(func_name, func_desc, user_message)
    
    def _analyze_reservation_intent(self, message: str) -> Tuple[bool, Dict[str, Any]]:
        """Analyze reservation creation intent"""
        message_lower = message.lower()
        
        reservation_keywords = ["book", "reserve", "reservation", "booking", "check-in", "stay"]
        if not any(kw in message_lower for kw in reservation_keywords):
            return False, {}
        
        # Extract parameters
        import re
        
        # Guest name
        guest_name = None
        name_patterns = [
            r"for\s+(\w+\s+\w+)",
            r"guest\s+is\s+(\w+\s+\w+)",
            r"name\s+is\s+(\w+\s+\w+)",
            r"guest[:\s]+([A-Za-z\s]+)"
        ]
        
        for pattern in name_patterns:
            match = re.search(pattern, message_lower)
            if match:
                guest_name = match.group(1).title()
                break
        
        # Dates
        dates = re.findall(r"(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4}|\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w*\s+\d{4})", message_lower)
        checkin = dates[0] if len(dates) > 0 else None
        checkout = dates[1] if len(dates) > 1 else None
        
        # Number of guests
        guests_match = re.search(r"(\d+)\s+(?:guest|people|person)", message_lower)
        guests = int(guests_match.group(1)) if guests_match else None
        
        # Email
        email_match = re.search(r"([\w\.-]+@[\w\.-]+\.\w+)", message_lower)
        email = email_match.group(1) if email_match else None
        
        # Room type
        room_type = None
        room_types = ["deluxe", "standard", "suite", "king", "queen", "single", "double"]
        for rt in room_types:
            if rt in message_lower:
                room_type = rt
                break
        
        params = {}
        if guest_name:
            params["guest_name"] = guest_name
        if email:
            params["guest_email"] = email
        if checkin:
            params["checkin_date"] = checkin
        if checkout:
            params["checkout_date"] = checkout
        if guests:
            params["number_of_guests"] = guests
        if room_type:
            params["room_type"] = room_type
        
        has_required = any([
            guest_name, email, checkin, checkout, guests
        ])
        
        return has_required, params
    
    def _analyze_room_search_intent(self, message: str) -> Tuple[bool, Dict[str, Any]]:
        """Analyze room search intent"""
        message_lower = message.lower()
        
        search_keywords = ["search", "find", "available", "show", "list", "rooms"]
        if not any(kw in message_lower for kw in search_keywords):
            return False, {}
        
        import re
        
        # Extract dates
        dates = re.findall(r"(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})", message_lower)
        checkin = dates[0] if len(dates) > 0 else None
        checkout = dates[1] if len(dates) > 1 else None
        
        # Number of guests
        guests_match = re.search(r"(\d+)\s+(?:guest|people|person)", message_lower)
        guests = int(guests_match.group(1)) if guests_match else None
        
        # Room type
        room_type = None
        room_types = ["deluxe", "standard", "suite", "king", "queen"]
        for rt in room_types:
            if rt in message_lower:
                room_type = rt
                break
        
        params = {}
        if checkin:
            params["checkin_date"] = checkin
        if checkout:
            params["checkout_date"] = checkout
        if guests:
            params["number_of_guests"] = guests
        if room_type:
            params["room_type"] = room_type
        
        return True, params
    
    def _analyze_apartment_search_intent(self, message: str) -> Tuple[bool, Dict[str, Any]]:
        """Analyze apartment search intent"""
        message_lower = message.lower()
        
        apt_keywords = ["apartment", "unit", "rent", "lease"]
        if not any(kw in message_lower for kw in apt_keywords):
            return False, {}
        
        import re
        
        # Bedrooms
        bed_match = re.search(r"(\d+)\s+(?:bed|bedroom|br)", message_lower)
        bedrooms = int(bed_match.group(1)) if bed_match else None
        
        # Rent
        rent_match = re.search(r"(\d+)\s*(?:dollars?|\$)", message_lower)
        max_rent = int(rent_match.group(1)) if rent_match else None
        
        # Unit type
        unit_type = None
        unit_types = ["studio", "one_bedroom", "two_bedroom", "three_bedroom"]
        for ut in unit_types:
            if ut.replace("_", " ") in message_lower:
                unit_type = ut
                break
        
        params = {}
        if bedrooms:
            params["bedrooms"] = bedrooms
        if max_rent:
            params["max_rent"] = max_rent
        if unit_type:
            params["unit_type"] = unit_type
        
        return True, params
    
    def _analyze_booking_details_intent(self, message: str) -> Tuple[bool, Dict[str, Any]]:
        """Analyze booking details request intent"""
        message_lower = message.lower()
        
        booking_keywords = ["booking", "reservation", "confirmation", "details"]
        if not any(kw in message_lower for kw in booking_keywords):
            return False, {}
        
        import re
        
        # Booking ID
        booking_id = None
        id_patterns = [
            r"booking\s+(\w+)",
            r"reservation\s+(\w+)",
            r"confirmation\s+(\w+)",
            r"id\s+is\s+(\w+)"
        ]
        
        for pattern in id_patterns:
            match = re.search(pattern, message_lower)
            if match:
                booking_id = match.group(1)
                break
        
        # Email
        email_match = re.search(r"([\w\.-]+@[\w\.-]+\.\w+)", message_lower)
        email = email_match.group(1) if email_match else None
        
        params = {}
        if booking_id:
            params["booking_id"] = booking_id
        if email:
            params["guest_email"] = email
        
        return bool(booking_id), params
    
    def _analyze_maintenance_intent(self, message: str) -> Tuple[bool, Dict[str, Any]]:
        """Analyze maintenance request intent"""
        message_lower = message.lower()
        
        maintenance_keywords = ["repair", "fix", "broken", "maintenance", "issue", "problem"]
        if not any(kw in message_lower for kw in maintenance_keywords):
            return False, {}
        
        import re
        
        # Unit ID
        unit_match = re.search(r"unit\s+(\w+)", message_lower)
        unit_id = unit_match.group(1) if unit_match else None
        
        # Issue type
        issue_types = ["plumbing", "electrical", "hvac", "appliance", "structural", "pest"]
        issue_type = None
        for it in issue_types:
            if it in message_lower:
                issue_type = it
                break
        
        # Priority
        priority_keywords = ["emergency", "urgent", "high", "medium", "low"]
        priority = None
        for pk in priority_keywords:
            if pk in message_lower:
                priority = pk
                break
        if not priority:
            priority = "medium"  # Default
        
        # Description (use full message as description if we have unit and issue)
        description = message if unit_id and issue_type else None
        
        params = {}
        if unit_id:
            params["unit_id"] = unit_id
        if issue_type:
            params["issue_type"] = issue_type
        if priority:
            params["priority"] = priority
        if description:
            params["description"] = description
        
        return bool(unit_id and issue_type), params
    
    def _analyze_lease_application_intent(self, message: str) -> Tuple[bool, Dict[str, Any]]:
        """Analyze lease application intent"""
        message_lower = message.lower()
        
        lease_keywords = ["apply", "application", "lease", "rent", "apartment"]
        if not any(kw in message_lower for kw in lease_keywords):
            return False, {}
        
        import re
        
        # Unit ID
        unit_match = re.search(r"unit\s+(\w+)", message_lower)
        unit_id = unit_match.group(1) if unit_match else None
        
        # Tenant info (simplified)
        tenant_info = {}
        
        # Income
        income_match = re.search(r"income.*?(\d+)", message_lower)
        if income_match:
            tenant_info["annual_income"] = int(income_match.group(1))
        
        # Name
        name_patterns = [
            r"my name is (\w+\s+\w+)",
            r"i am (\w+\s+\w+)",
            r"name[:\s]+([A-Za-z\s]+)"
        ]
        
        for pattern in name_patterns:
            match = re.search(pattern, message_lower)
            if match:
                name_parts = match.group(1).split()
                if len(name_parts) >= 2:
                    tenant_info["first_name"] = name_parts[0].title()
                    tenant_info["last_name"] = name_parts[1].title()
                break
        
        params = {}
        if unit_id:
            params["unit_id"] = unit_id
        if tenant_info:
            params["tenant_info"] = tenant_info
        if unit_id:
            params["lease_start"] = "2026-02-15"  # Default for demo
            params["lease_term_months"] = 12  # Default for demo
        
        return bool(unit_id), params
    
    def _generic_tool_analysis(
        self,
        func_name: str,
        func_desc: str,
        user_message: str
    ) -> Tuple[bool, Dict[str, Any]]:
        """Generic tool analysis for unrecognized tools"""
        
        # Simple keyword matching
        if func_name.lower() in user_message.lower():
            return True, {}
        
        return False, {}
    
    async def _extract_function_parameters(
        self,
        user_message: str,
        tool_def: Any
    ) -> Dict[str, Any]:
        """Extract parameters for specific function definition"""
        
        # Use the analysis methods above
        return await self._analyze_tool_intent(
            tool_def.name, tool_def.description or "", user_message
        )[1] or {}