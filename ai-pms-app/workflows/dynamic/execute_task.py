# app/workflows/dynamic/execute_task.py
"""
Enhanced task execution node with confirmation integration
Handles both direct execution and confirmation-based execution with retry logic
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime, timedelta

# from tools.tool_registry import tool_registry  # Temporarily disabled
# from templates.loader import TemplateLoader  # Temporarily disabled
# from core.confirmation.confirmation_manager import confirmation_manager  # Temporarily disabled
# from core.confirmation.risk_assessment import RiskAssessment  # Temporarily disabled

logger = logging.getLogger(__name__)

async def execute_task(state: dict) -> dict:
    """Enhanced task execution with confirmation support and retry logic"""
    
    task_id = state["selected_task_id"]
    task_config = TemplateLoader.get_task_config(task_id)
    action_name = task_config["action"]
    tool_name = task_config.get("primary_tool", "reservation_tool")
    
    logger.info(f"[TASK START] {task_id} - {action_name} - Agent: {state.get('assigned_agent_name')}")
    
    # Check for existing confirmation that needs processing
    if "confirmation_id" in state and "verification_codes" in state:
        return await process_confirmation_submission(state, task_config, tool_name, action_name)
    
    # Check for pending confirmation that needs to be resumed
    if "pending_confirmation" in state and state.get("workflow_status") == "awaiting_confirmation":
        return await handle_confirmation_continuation(state, task_config, tool_name, action_name)
    
    # Auto assign agent if configured
    if task_config.get("auto_assign_agent", False):
        # from business_tools.agent_tool import AgentTool  # Temporarily disabled
        agent_tool = AgentTool()
        await agent_tool.assign(task_config, state)
    
    # Get tool and action function
    tool = tool_registry.get(tool_name)
    action_func = getattr(tool, action_name, None)
    
    if not action_func:
        state["messages"].append(f"[ERROR] Action {action_name} not found in {tool_name}")
        state["workflow_status"] = "failed"
        return state
    
    # Check if action requires confirmation
    risk_assessment = RiskAssessment()
    tool_risk = await risk_assessment.get_tool_risk(tool_name, action_name)
    
    if tool_risk:
        # Request confirmation with enhanced context
        confirmation_result = await request_enhanced_confirmation(
            tool_name, action_name, state, tool_risk
        )
        
        if confirmation_result.requires_confirmation:
            state.update({
                "pending_confirmation": confirmation_result.dict(),
                "workflow_status": "awaiting_confirmation",
                "confirmation_requested_at": datetime.utcnow().isoformat(),
                "retry_count": 0
            })
            logger.info(f"[CONFIRMATION REQUESTED] {task_id} requires {tool_risk.risk_level.value} confirmation")
            return state
    
    # Execute action directly or with confirmation context
    try:
        execution_result = await execute_with_monitoring(
            tool, action_func, state, task_config
        )
        
        state.update(execution_result)
        state["workflow_status"] = "task_completed"
        logger.info(f"[TASK SUCCESS] {task_id} - {tool_name}:{action_name}")
        
    except Exception as e:
        error_msg = f"[TASK ERROR] {str(e)}"
        state["messages"].append(error_msg)
        state["workflow_status"] = "task_failed"
        logger.error(f"[TASK FAILED] {task_id} - {str(e)}")

    return state

async def request_enhanced_confirmation(
    tool_name: str, 
    action_name: str, 
    state: Dict[str, Any], 
    tool_risk
) -> Dict[str, Any]:
    """Request enhanced confirmation with user context and risk assessment"""
    
    user_info = {
        "user_id": state.get("user_id", "unknown"),
        "email": state.get("user_email"),
        "phone": state.get("user_phone"),
        "name": state.get("user_name", "User"),
        "session_device": state.get("device_id", "unknown"),
        "session_location": state.get("location", "unknown"),
        "user_agent": state.get("user_agent", "unknown")
    }
    
    confirmation_result = await confirmation_manager.request_confirmation(
        tool_name=tool_name,
        action=action_name,
        params=state["action_params"],
        user_info=user_info,
        thread_id=state.get("thread_id")
    )
    
    return {
        "requires_confirmation": confirmation_result.requires_confirmation,
        "confirmation_id": confirmation_result.confirmation_id,
        "status": confirmation_result.status.value,
        "message": confirmation_result.message,
        "expires_at": confirmation_result.expires_at.isoformat(),
        "required_factors": [f.value for f in confirmation_result.required_factors],
        "risk_level": tool_risk.risk_level.value,
        "user_context": user_info
    }

async def process_confirmation_submission(
    state: Dict[str, Any], 
    task_config: Dict, 
    tool_name: str, 
    action_name: str
) -> Dict[str, Any]:
    """Process user confirmation submission with retry logic"""
    
    confirmation_id = state["confirmation_id"]
    verification_codes = state["verification_codes"]
    
    try:
        # Verify confirmation
        from core.confirmation.confirmation_types import ConfirmationStatus
        verification_result = await confirmation_manager.verify_confirmation(
            confirmation_id=confirmation_id,
            verification_codes=verification_codes
        )
        
        if verification_result.status == ConfirmationStatus.CONFIRMED:
            # Execute the original action
            tool = tool_registry.get(tool_name)
            action_func = getattr(tool, action_name, None)
            
            if action_func:
                # Add confirmation context to action params
                action_params = state["action_params"].copy()
                action_params["confirmation_id"] = confirmation_id
                action_params["confirmed_at"] = datetime.utcnow().isoformat()
                
                execution_result = await action_func(action_params, state)
                
                state.update({
                    **execution_result,
                    "pending_confirmation": None,
                    "workflow_status": "task_completed",
                    "confirmation_completed_at": datetime.utcnow().isoformat(),
                    "retry_count": 0  # Reset retry count on success
                })
                
                logger.info(f"[CONFIRMATION SUCCESS] {task_id} action confirmed and executed")
            
            else:
                state.update({
                    "pending_confirmation": None,
                    "workflow_status": "failed",
                    "error": "Action function not found after confirmation"
                })
        
        elif verification_result.status == ConfirmationStatus.FAILED:
            # Handle failed verification with retry logic
            current_retry_count = state.get("retry_count", 0)
            
            if current_retry_count >= 3:
                state.update({
                    "pending_confirmation": None,
                    "workflow_status": "confirmation_failed",
                    "error": "Maximum confirmation attempts reached",
                    "retry_blocked_until": (datetime.utcnow() + timedelta(minutes=15)).isoformat(),
                    "retry_count": current_retry_count + 1
                })
            else:
                state.update({
                    "pending_confirmation": {
                        **state.get("pending_confirmation", {}),
                        "retry_count": current_retry_count + 1
                    },
                    "workflow_status": "awaiting_confirmation"
                })
        
        elif verification_result.status == ConfirmationStatus.EXPIRED:
            # Handle expired confirmation
            state.update({
                "pending_confirmation": None,
                "workflow_status": "confirmation_expired",
                "error": "Confirmation expired after 5 minutes",
                "action_cancelled": True,
                "retry_available": True
            })
        
        return state
        
    except Exception as e:
        state.update({
            "pending_confirmation": None,
            "workflow_status": "confirmation_failed", 
            "error": f"Confirmation processing failed: {str(e)}"
        })
        return state

async def handle_confirmation_continuation(
    state: Dict[str, Any], 
    task_config: Dict, 
    tool_name: str, 
    action_name: str
) -> Dict[str, Any]:
    """Handle continuing workflow from existing confirmation"""
    
    confirmation_id = state.get("pending_confirmation", {}).get("confirmation_id")
    
    if not confirmation_id:
        state["messages"].append("[ERROR] No confirmation ID found for continuation")
        state["workflow_status"] = "failed"
        return state
    
    try:
        # Check confirmation status
        from core.confirmation.confirmation_manager import ConfirmationManager
        confirmation_manager = ConfirmationManager()
        current_status = await confirmation_manager.get_confirmation_status(confirmation_id)
        
        if not current_status:
            state["messages"].append("[ERROR] Confirmation not found")
            state["workflow_status"] = "confirmation_failed"
            return state
        
        if current_status.status.value in ["confirmed", "expired", "failed", "cancelled"]:
            # Process confirmation result
            if current_status.status.value == "confirmed":
                return await execute_confirmed_action(state, task_config, tool_name, action_name, confirmation_id)
            else:
                return await handle_confirmation_failure(state, current_status)
        
        # Continue waiting for confirmation
        time_remaining = current_status.expires_at - datetime.utcnow()
        
        if time_remaining.total_seconds() <= 60:
            state["messages"].append(f"[CONFIRMATION] Less than 1 minute remaining for confirmation {confirmation_id}")
        
        return state
        
    except Exception as e:
        state["messages"].append(f"[ERROR] Confirmation continuation failed: {str(e)}")
        state["workflow_status"] = "confirmation_failed"
        return state

async def execute_confirmed_action(
    state: Dict[str, Any], 
    task_config: Dict, 
    tool_name: str, 
    action_name: str, 
    confirmation_id: str
) -> Dict[str, Any]:
    """Execute action after successful confirmation"""
    
    tool = tool_registry.get(tool_name)
    action_func = getattr(tool, action_name, None)
    
    if not action_func:
        return {
            "pending_confirmation": None,
            "workflow_status": "failed",
            "error": f"Action {action_name} not found in {tool_name}"
        }
    
    try:
        # Add confirmation context to action
        action_params = state["action_params"].copy()
        action_params["confirmation_id"] = confirmation_id
        action_params["confirmed_at"] = datetime.utcnow().isoformat()
        
        # Execute the action
        result = await action_func(action_params, state)
        
        # Mark confirmation as fully processed
        from core.confirmation.confirmation_manager import ConfirmationManager
        confirmation_manager = ConfirmationManager()
        await confirmation_manager.mark_confirmation_completed(confirmation_id, result)
        
        return {
            **result,
            "pending_confirmation": None,
            "workflow_status": "task_completed",
            "confirmation_executed_at": datetime.utcnow().isoformat(),
            "action_completed": True
        }
        
    except Exception as e:
        return {
            "pending_confirmation": None,
            "workflow_status": "failed",
            "error": f"Confirmed action execution failed: {str(e)}"
        }

async def execute_with_monitoring(
    tool, action_func, state: Dict[str, Any], task_config: Dict
) -> Dict[str, Any]:
    """Execute action with comprehensive monitoring"""
    
    start_time = datetime.utcnow()
    
    try:
        # Add execution context
        execution_params = state["action_params"].copy()
        execution_params["execution_id"] = str(uuid.uuid4())
        execution_params["execution_started_at"] = start_time.isoformat()
        
        # Execute the action
        result = await action_func(execution_params, state)
        
        # Calculate execution metrics
        end_time = datetime.utcnow()
        duration = (end_time - start_time).total_seconds()
        
        # Enhance result with monitoring data
        result.update({
            "execution_metrics": {
                "duration_seconds": duration,
                "started_at": start_time.isoformat(),
                "completed_at": end_time.isoformat(),
                "tool_name": task_config.get("primary_tool"),
                "action_name": task_config["action"],
                "execution_id": execution_params["execution_id"]
            }
        })
        
        logger.info(f"[EXECUTION METRICS] {task_config.get('primary_tool')}:{task_config['action']} - Duration: {duration}s")
        
        return result
        
    except Exception as e:
        logger.error(f"[EXECUTION ERROR] {str(e)}")
        return {
            "error": str(e),
            "execution_failed_at": datetime.utcnow().isoformat(),
            "execution_metrics": {
                "failed": True,
                "error_message": str(e)
            }
        }

async def handle_confirmation_failure(
    state: Dict[str, Any], 
    confirmation_status
) -> Dict[str, Any]:
    """Handle different types of confirmation failures"""
    
    status_value = confirmation_status.status.value
    
    if status_value == "expired":
        return {
            "pending_confirmation": None,
            "workflow_status": "confirmation_expired", 
            "error": f"Confirmation expired at {confirmation_status.expires_at}",
            "action_cancelled": True,
            "retry_available": True
        }
    elif status_value == "cancelled":
        return {
            "pending_confirmation": None,
            "workflow_status": "confirmation_cancelled", 
            "error": f"Confirmation was cancelled by user",
            "action_cancelled": True
        }
    elif status_value == "failed":
        current_retry_count = state.get("retry_count", 0)
        
        return {
            "pending_confirmation": None,
            "workflow_status": "confirmation_failed", 
            "error": f"Confirmation verification failed (attempt {current_retry_count + 1})",
            "retry_count": current_retry_count + 1,
            "retry_available": current_retry_count < 3
        }
    else:
        return {
            "pending_confirmation": None,
            "workflow_status": "confirmation_failed", 
            "error": f"Unknown confirmation status: {status_value}"
        }

# Legacy compatibility function
async def request_tool_confirmation(
    tool_name: str,
    action: str,
    params: dict,
    state: dict
) -> dict:
    """Request confirmation for tool action (legacy compatibility)"""
    user_info = {
        "user_id": state.get("user_id", "unknown"),
        "email": state.get("user_email"),
        "phone": state.get("user_phone"),
        "name": state.get("user_name", "User")
    }
    
    result = await confirmation_manager.request_confirmation(
        tool_name=tool_name,
        action=action,
        params=params,
        user_info=user_info,
        thread_id=state.get("thread_id")
    )
    
    return {
        "requires_confirmation": result.requires_confirmation,
        "confirmation_id": result.confirmation_id,
        "status": result.status.value,
        "message": result.message,
        "expires_at": result.expires_at.isoformat() if result.expires_at else None,
        "required_factors": [f.value for f in result.required_factors]
    }

    # Check if action requires confirmation
    risk_assessment = RiskAssessment()
    tool_risk = await risk_assessment.get_tool_risk(tool_name, action_name)
    
    if tool_risk:
        # Request confirmation
        user_info = {
            "user_id": state.get("user_id", "unknown"),
            "email": state.get("user_email"),
            "phone": state.get("user_phone"),
            "name": state.get("user_name", "User")
        }
        
        confirmation_result = await confirmation_manager.request_confirmation(
            tool_name=tool_name,
            action=action_name,
            params=state["action_params"],
            user_info=user_info,
            thread_id=state.get("thread_id")
        )
        
        if confirmation_result.requires_confirmation:
            state["pending_confirmation"] = {
                "confirmation_id": confirmation_result.confirmation_id,
                "status": confirmation_result.status.value,
                "message": confirmation_result.message,
                "expires_at": confirmation_result.expires_at.isoformat(),
                "required_factors": [f.value for f in confirmation_result.required_factors]
            }
            state["workflow_status"] = "awaiting_confirmation"
            return state

    # Execute action directly
    try:
        result = await action_func(state["action_params"], state)
        state.update(result)
        state["workflow_status"] = "task_completed"
        logger.info(f"[TASK SUCCESS] {task_id} - {tool_name}:{action_name}")
    except Exception as e:
        state["messages"].append(f"[TASK ERROR] {str(e)}")
        state["workflow_status"] = "task_failed"
        logger.error(f"[TASK FAILED] {task_id} - {str(e)}")

    return state

async def request_tool_confirmation(
    tool_name: str,
    action: str,
    params: dict,
    state: dict
) -> dict:
    """Request confirmation for tool action (legacy compatibility)"""
    user_info = {
        "user_id": state.get("user_id", "unknown"),
        "email": state.get("user_email"),
        "phone": state.get("user_phone"),
        "name": state.get("user_name", "User")
    }
    
    result = await confirmation_manager.request_confirmation(
        tool_name=tool_name,
        action=action,
        params=params,
        user_info=user_info,
        thread_id=state.get("thread_id")
    )
    
    return {
        "requires_confirmation": result.requires_confirmation,
        "confirmation_id": result.confirmation_id,
        "status": result.status.value,
        "message": result.message,
        "expires_at": result.expires_at.isoformat() if result.expires_at else None,
        "required_factors": [f.value for f in result.required_factors]
    }

    try:
        result = await action_func(state["action_params"], state)
        state.update(result)
        state["workflow_status"] = "task_completed"
    except Exception as e:
        state["messages"].append(f"[TASK ERROR] {str(e)}")
        state["workflow_status"] = "task_failed"

    return state