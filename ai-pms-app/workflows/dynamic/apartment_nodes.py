# app/workflows/dynamic/apartment_nodes.py
"""
Apartment-specific workflow nodes for residential property management.
Handles leasing, maintenance, tenant services, and property operations.
"""

from datetime import datetime
import re
from typing import Dict, Any, List, Optional
from core.langchain_compat import LANGCHAIN_AVAILABLE, SystemMessage, HumanMessage, AIMessage, warn_if_unavailable

from workflows.dynamic.state import DynamicWorkflowState
# from business_tools.apartment_tool import ApartmentTool  # Temporarily disabled
from agents.neo4j_agent_manager import neo4j_agent_manager


# Apartment request detection and analysis
async def analyze_apartment_request(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """Analyze apartment-specific requests and set appropriate flags"""
    
    request_text = state.get("request_text", "").lower()
    
    # Apartment-specific keywords
    apartment_keywords = [
        "apartment", "unit", "rent", "lease", "tenant", 
        "rental", "studio", "bedroom", "move-in", "application",
        "maintenance request", "fix", "repair", "community", "amenities"
    ]
    
    hotel_keywords = [
        "hotel", "room", "check-in", "check-out", "reservation",
        "booking", "guest", "stay", "night", "suite"
    ]
    
    # Score-based detection
    apartment_score = sum(1 for kw in apartment_keywords if kw in request_text)
    hotel_score = sum(1 for kw in hotel_keywords if kw in request_text)
    
    # Determine property type
    if apartment_score > hotel_score:
        state["property_type"] = "apartment"
        state["requires_leasing"] = True
        
        # Determine specific apartment operations
        if any(kw in request_text for kw in ["search", "available", "looking", "find"]):
            state["workflow_status"] = "apartment_search"
        elif any(kw in request_text for kw in ["apply", "application", "lease"]):
            state["requires_tenant_screening"] = True
            state["workflow_status"] = "lease_application"
        elif any(kw in request_text for kw in ["maintenance", "repair", "fix", "broken"]):
            state["requires_maintenance_request"] = True
            state["workflow_status"] = "maintenance_request"
        elif any(kw in request_text for kw in ["renewal", "renew", "extend"]):
            state["requires_lease_management"] = True
            state["workflow_status"] = "lease_renewal"
    else:
        state["property_type"] = "hotel"
        # Keep existing hotel logic
    
    # Update state
    state["updated_at"] = datetime.utcnow().isoformat()
    
    # Add analysis message
    analysis_msg = f"""
Apartment Request Analysis:
Property Type: {state.get('property_type', 'unknown')}
Apartment Score: {apartment_score}
Hotel Score: {hotel_score}
Operations Required:
- Leasing: {state.get('requires_leasing', False)}
- Tenant Screening: {state.get('requires_tenant_screening', False)}
- Maintenance: {state.get('requires_maintenance_request', False)}
- Lease Management: {state.get('requires_lease_management', False)}
    """
    
    state["messages"].append(SystemMessage(content=analysis_msg))
    
    return state


# Apartment search workflow node
async def apartment_search_node(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """Handle apartment search requests with advanced filtering"""
    
    try:
        apartment_tool = ApartmentTool()
        
        # Extract search criteria from request text
        search_criteria = extract_apartment_criteria(state["request_text"])
        
        # Perform apartment search
        search_result = await apartment_tool.search_available_units(search_criteria)
        
        if search_result["success"]:
            state["search_results"] = search_result["units"]
            state["search_count"] = search_result["count"]
            state["workflow_status"] = "search_complete"
            
            # Generate summary message
            summary_msg = f"""
Found {search_result['count']} available apartments matching your criteria:

Search Criteria: {search_criteria}

Available Units:
"""
            for unit in search_result["units"][:5]:  # Show top 5 results
                summary_msg += f"""
• Unit {unit['unit_number']} - {unit['property']['name']}
  Type: {unit['unit_type']} - {unit['bedrooms']} bed/{unit['bathrooms']} bath
  Size: {unit['square_footage']} sq ft
  Rent: ${unit['base_rent']}/month
  Furnished: {'Yes' if unit['is_furnished'] else 'No'}
"""
            
            if search_result["count"] > 5:
                summary_msg += f"\n... and {search_result['count'] - 5} more units available."
            
            state["messages"].append(AIMessage(content=summary_msg))
            
        else:
            state["workflow_status"] = "search_failed"
            error_msg = f"Apartment search failed: {search_result.get('error', 'Unknown error')}"
            state["messages"].append(AIMessage(content=error_msg))
    
    except Exception as e:
        state["workflow_status"] = "search_error"
        error_msg = f"Error during apartment search: {str(e)}"
        state["messages"].append(AIMessage(content=error_msg))
    
    state["updated_at"] = datetime.utcnow().isoformat()
    return state


# Lease application workflow node
async def lease_application_node(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """Process lease application with tenant screening"""
    
    try:
        apartment_tool = ApartmentTool()
        
        # Extract application data from request text
        application_data = extract_lease_application_data(state)
        
        if not application_data.get("tenant_info"):
            state["workflow_status"] = "application_incomplete"
            state["pending_human"] = True
            state["human_input_required"] = ["tenant_personal_info", "financial_info", "contact_info"]
            
            msg = """
I need more information to process your lease application:

Required Information:
- Full name (first and last name)
- Email address and phone number
- Annual income
- Emergency contact information
- Date of birth
- Current employer

Please provide this information to continue with your application.
            """
            state["messages"].append(AIMessage(content=msg))
            return state
        
        # Step 1: Perform tenant screening
        screening_result = await apartment_tool.screen_tenant(application_data["tenant_info"])
        
        state["screening_result"] = screening_result
        
        if not screening_result["approved"]:
            state["workflow_status"] = "application_denied"
            denial_msg = f"""
Lease Application Status: DENIED

Screening Results:
- Score: {screening_result['screening_score']}/100
- Risk Level: {screening_result['risk_level']}
- Recommendation: {screening_result['recommendation']}

Screening Details:
{format_screening_details(screening_result['screening_details'])}

Unfortunately, we cannot approve your application at this time. 
You may improve your application by increasing your income ratio or addressing credit concerns.
            """
            state["messages"].append(AIMessage(content=denial_msg))
            
        else:
            state["workflow_status"] = "application_approved"
            state["requires_tenant_screening"] = False
            
            approval_msg = f"""
Lease Application Status: APPROVED ✓

Congratulations! Your application has been approved.

Screening Results:
- Score: {screening_result['screening_score']}/100
- Risk Level: {screening_result['risk_level']}
- Recommendation: {screening_result['recommendation']}

Next Steps:
1. Choose your preferred unit from available options
2. Sign lease agreement
3. Pay security deposit
4. Schedule move-in date

Would you like me to help you choose a unit and proceed with the lease?
            """
            state["messages"].append(AIMessage(content=approval_msg))
            
            # Assign to leasing agent
            await assign_apartment_agent(state, "leasing_agents")
    
    except Exception as e:
        state["workflow_status"] = "application_error"
        error_msg = f"Error processing lease application: {str(e)}"
        state["messages"].append(AIMessage(content=error_msg))
    
    state["updated_at"] = datetime.utcnow().isoformat()
    return state


# Maintenance request workflow node
async def maintenance_request_node(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """Process apartment maintenance requests"""
    
    try:
        apartment_tool = ApartmentTool()
        
        # Extract maintenance request data
        maintenance_data = extract_maintenance_request_data(state)
        
        # Create maintenance request
        maintenance_result = await apartment_tool.create_maintenance_request(maintenance_data)
        
        if maintenance_result["success"]:
            state["maintenance_request_id"] = maintenance_result["maintenance_id"]
            state["workflow_status"] = "maintenance_created"
            
            # Assign to maintenance agent
            await assign_apartment_agent(state, "tenant_services")
            
            confirmation_msg = f"""
Maintenance Request Created ✓

Request Details:
- Request ID: {maintenance_result['maintenance_id']}
- Issue Type: {maintenance_data['issue_type']}
- Priority: {maintenance_data['priority']}
- Description: {maintenance_data['description']}
- Unit: {maintenance_data['unit_id']}

Next Steps:
1. Maintenance team has been notified
2. You'll receive updates on status
3. Technician will contact you to schedule access
4. Request will be resolved based on priority

Emergency Issues: If this is an emergency (water leak, electrical hazard, etc.), 
please contact emergency maintenance immediately.

Estimated Response Time:
- Emergency: 1-2 hours
- High Priority: 4-8 hours  
- Medium Priority: 24-48 hours
- Low Priority: 3-5 business days
            """
            state["messages"].append(AIMessage(content=confirmation_msg))
            
        else:
            state["workflow_status"] = "maintenance_failed"
            error_msg = f"Failed to create maintenance request: {maintenance_result.get('error', 'Unknown error')}"
            state["messages"].append(AIMessage(content=error_msg))
    
    except Exception as e:
        state["workflow_status"] = "maintenance_error"
        error_msg = f"Error processing maintenance request: {str(e)}"
        state["messages"].append(AIMessage(content=error_msg))
    
    state["updated_at"] = datetime.utcnow().isoformat()
    return state


# Lease renewal workflow node
async def lease_renewal_node(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """Handle lease renewal requests"""
    
    try:
        apartment_tool = ApartmentTool()
        
        # Extract renewal data
        renewal_data = extract_lease_renewal_data(state)
        
        if not renewal_data.get("lease_id"):
            state["workflow_status"] = "renewal_incomplete"
            state["pending_human"] = True
            state["human_input_required"] = ["lease_identification"]
            
            msg = """
To process your lease renewal, I need some information:

Required:
- Your current unit number or lease ID
- Desired lease term (6, 12, or 24 months)
- Preferred move-in date for new lease

Please provide this information to proceed with your renewal.
            """
            state["messages"].append(AIMessage(content=msg))
            return state
        
        # Get current lease details
        lease_result = await apartment_tool.get_lease_details(renewal_data["lease_id"])
        
        if lease_result["success"]:
            current_lease = lease_result["lease"]
            state["lease_details"] = current_lease
            
            renewal_msg = f"""
Current Lease Details:
- Unit: {lease_result['unit']['unit_number']}
- Monthly Rent: ${current_lease['monthly_rent']}
- Current End Date: {current_lease['lease_end']}
- Renewal Option: {'Yes' if current_lease['renewal_option'] else 'No'}

Renewal Options Available:
1. Standard Renewal - Same terms, 12 months
2. Extended Term - 24 months with small discount
3. Month-to-Month - 10% premium for flexibility

Please let me know which option you prefer, and I'll prepare your renewal agreement.
            """
            state["messages"].append(AIMessage(content=renewal_msg))
            state["workflow_status"] = "renewal_options_presented"
            
            # Assign to property manager
            await assign_apartment_agent(state, "property_managers")
            
        else:
            state["workflow_status"] = "lease_not_found"
            error_msg = f"Could not find lease: {lease_result.get('message', 'Unknown error')}"
            state["messages"].append(AIMessage(content=error_msg))
    
    except Exception as e:
        state["workflow_status"] = "renewal_error"
        error_msg = f"Error processing lease renewal: {str(e)}"
        state["messages"].append(AIMessage(content=error_msg))
    
    state["updated_at"] = datetime.utcnow().isoformat()
    return state


# Helper functions for data extraction
def extract_apartment_criteria(request_text: str) -> Dict[str, Any]:
    """Extract apartment search criteria from natural language"""
    criteria = {}
    
    # Extract bedroom count
    bedroom_patterns = [
        (r'(\d+)\s*bedroom', lambda m: int(m.group(1))),
        (r'(\d+)\s*br', lambda m: int(m.group(1))),
        (r'studio', lambda m: 0),
        (r'one bedroom', lambda m: 1),
        (r'two bedroom', lambda m: 2),
        (r'three bedroom', lambda m: 3)
    ]
    
    for pattern, processor in bedroom_patterns:
        match = re.search(pattern, request_text.lower())
        if match:
            criteria["bedrooms"] = processor(match)
            break
    
    # Extract max rent
    rent_patterns = [
        (r'under\s*\$?(\d+)', lambda m: int(m.group(1))),
        (r'up to\s*\$?(\d+)', lambda m: int(m.group(1))),
        (r'less than\s*\$?(\d+)', lambda m: int(m.group(1))),
        (r'max\s*\$?(\d+)', lambda m: int(m.group(1)))
    ]
    
    for pattern, processor in rent_patterns:
        match = re.search(pattern, request_text.lower())
        if match:
            criteria["max_rent"] = processor(match)
            break
    
    # Extract unit type
    unit_types = ["studio", "one_bedroom", "two_bedroom", "three_bedroom", "penthouse"]
    for unit_type in unit_types:
        if unit_type.replace("_", " ") in request_text.lower():
            criteria["unit_type"] = unit_type
            break
    
    return criteria


def extract_lease_application_data(state: DynamicWorkflowState) -> Dict[str, Any]:
    """Extract lease application data from request text and state"""
    application_data = {}
    
    request_text = state.get("request_text", "")
    
    # Try to extract basic info from request text
    name_match = re.search(r'(?:my name is|i am)\s+([a-zA-Z\s]+)', request_text, re.IGNORECASE)
    if name_match:
        application_data["name"] = name_match.group(1).strip()
    
    email_match = re.search(r'([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})', request_text)
    if email_match:
        application_data["email"] = email_match.group(1)
    
    phone_match = re.search(r'(\d{3}[-.\s]?\d{3}[-.\s]?\d{4})', request_text)
    if phone_match:
        application_data["phone"] = phone_match.group(1)
    
    # Build tenant info structure
    tenant_info = {
        "first_name": application_data.get("name", "").split()[0] if application_data.get("name") else "",
        "last_name": " ".join(application_data.get("name", "").split()[1:]) if application_data.get("name") and len(application_data.get("name", "").split()) > 1 else "",
        "email": application_data.get("email", ""),
        "phone": application_data.get("phone", ""),
        "annual_income": 50000,  # Default - should be updated
        "monthly_rent": state.get("action_params", {}).get("monthly_rent", 1500)
    }
    
    application_data["tenant_info"] = tenant_info
    application_data["unit_id"] = state.get("action_params", {}).get("unit_id")
    application_data["lease_start"] = state.get("action_params", {}).get("lease_start")
    application_data["lease_end"] = state.get("action_params", {}).get("lease_end")
    application_data["monthly_rent"] = state.get("action_params", {}).get("monthly_rent", 1500)
    application_data["security_deposit"] = state.get("action_params", {}).get("security_deposit", 2250)
    
    return application_data


def extract_maintenance_request_data(state: DynamicWorkflowState) -> Dict[str, Any]:
    """Extract maintenance request data from request text"""
    request_text = state.get("request_text", "")
    
    # Determine issue type
    issue_types = {
        "plumbing": ["plumbing", "leak", "drain", "toilet", "sink", "pipe"],
        "electrical": ["electrical", "power", "outlet", "light", "breaker"],
        "hvac": ["air conditioning", "heating", "hvac", "thermostat", "ac"],
        "appliance": ["refrigerator", "dishwasher", "washer", "dryer", "oven"],
        "structural": ["wall", "floor", "ceiling", "door", "window"],
        "pest": ["pest", "rodent", "insect", "roach", "ant"]
    }
    
    issue_type = "general"
    for category, keywords in issue_types.items():
        if any(keyword in request_text.lower() for keyword in keywords):
            issue_type = category
            break
    
    # Determine priority
    priority = "medium"
    if any(word in request_text.lower() for word in ["emergency", "urgent", "no water", "no power", "dangerous"]):
        priority = "emergency"
    elif any(word in request_text.lower() for word in ["leaking", "broken", "not working", "can't use"]):
        priority = "high"
    
    return {
        "unit_id": state.get("action_params", {}).get("unit_id", "unknown"),
        "tenant_id": state.get("tenant_info", {}).get("tenant_id", "current_tenant"),
        "issue_type": issue_type,
        "description": request_text,
        "priority": priority
    }


def extract_lease_renewal_data(state: DynamicWorkflowState) -> Dict[str, Any]:
    """Extract lease renewal data from request text"""
    request_text = state.get("request_text", "")
    
    # Extract lease ID or unit number
    unit_match = re.search(r'unit\s*([A-Z0-9-]+)', request_text, re.IGNORECASE)
    lease_match = re.search(r'lease\s*([A-Z0-9-]+)', request_text, re.IGNORECASE)
    
    lease_id = None
    if lease_match:
        lease_id = lease_match.group(1)
    elif unit_match:
        lease_id = unit_match.group(1)  # Would need to look up lease by unit
    
    # Extract term preference
    term = 12  # Default
    if "24 month" in request_text.lower() or "two year" in request_text.lower():
        term = 24
    elif "6 month" in request_text.lower() or "six month" in request_text.lower():
        term = 6
    
    return {
        "lease_id": lease_id,
        "renewal_term_months": term
    }


# Helper functions for formatting and agent assignment
def format_screening_details(screening_details: Dict[str, Any]) -> str:
    """Format screening details for display"""
    formatted = ""
    for category, details in screening_details.items():
        formatted += f"\n• {category.replace('_', ' ').title()}: {details.get('rating', 'N/A')} ({details.get('weight', 'N/A')})"
    
    return formatted


async def assign_apartment_agent(state: DynamicWorkflowState, agent_group: str) -> None:
    """Assign appropriate apartment agent to the workflow"""
    try:
        # Get available agents for the specified group
        agents = await neo4j_agent_manager.get_agents_by_group(agent_group, limit=1)
        
        if agents:
            agent = agents[0]
            state["assigned_agent_id"] = agent["id"]
            state["assigned_agent_name"] = agent["name"]
            state["agent_capabilities"] = agent.get("capabilities", [])
            
            # Update agent status to busy
            await neo4j_agent_manager.set_agent_status(agent["id"], "busy")
            
            # Add assignment message
            assignment_msg = f"Assigned to {agent['name']} ({agent_group}) for assistance."
            state["messages"].append(SystemMessage(content=assignment_msg))
    
    except Exception as e:
        error_msg = f"Failed to assign apartment agent: {str(e)}"
        state["messages"].append(SystemMessage(content=error_msg))