# app/api/routes/confirmation_processing.py
"""
Confirmation processing endpoints for workflow integration
Handles confirmation submission, status checking, and workflow resumption
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime, timedelta

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field

from core.confirmation.confirmation_manager import confirmation_manager
from core.confirmation.confirmation_types import (
    ConfirmationRequest, ConfirmationResponse, VerificationRequest, 
    VerificationResponse, ConfirmationStatus
)
from workflows.neo4j_checkpointer import save_workflow_state, get_workflow_state
from core.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/confirmation", tags=["confirmation"])

class ConfirmationProcessRequest(BaseModel):
    """Request to submit verification for pending confirmation"""
    thread_id: str = Field(..., description="Workflow thread ID")
    confirmation_id: str = Field(..., description="Confirmation ID")
    verification_codes: Dict[str, str] = Field(..., description="Verification codes by factor")
    auto_retry: Optional[bool] = Field(False, description="Automatically retry on failure")

class ConfirmationCancelRequest(BaseModel):
    """Request to cancel pending confirmation"""
    thread_id: str = Field(..., description="Workflow thread ID")
    confirmation_id: str = Field(..., description="Confirmation ID")
    reason: Optional[str] = Field(None, description="Cancellation reason")
    user_confirmed: bool = Field(False, description="User confirmed cancellation")

class ConfirmationResumeRequest(BaseModel):
    """Request to resume confirmation session"""
    thread_id: str = Field(..., description="Workflow thread ID")
    session_token: Optional[str] = Field(None, description="Session recovery token")
    device_id: Optional[str] = Field(None, description="New device ID for validation")

@router.post("/submit-verification")
async def process_confirmation_submission(
    request: ConfirmationProcessRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Process confirmation verification for workflow actions"""
    
    try:
        # Get or create workflow state
        state = await get_workflow_state(request.thread_id)
        
        if not state:
            state = {
                "thread_id": request.thread_id,
                "messages": [],
                "workflow_status": "confirmation_processing",
                "user_id": current_user.get("user_id"),
                "user_email": current_user.get("email"),
                "user_name": current_user.get("name")
            }
        
        # Add verification data to state
        state.update({
            "confirmation_id": request.confirmation_id,
            "verification_codes": request.verification_codes,
            "user_confirmed": True
            "verification_submitted_at": datetime.utcnow().isoformat()
        })
        
        # Process the confirmation through manager
        verification_result = await confirmation_manager.verify_confirmation(
            confirmation_id=request.confirmation_id,
            verification_codes=request.verification_codes
        )
        
        if verification_result.status == ConfirmationStatus.CONFIRMED:
            # Update workflow state and complete task
            state.update({
                "pending_confirmation": None,
                "workflow_status": "task_completed",
                "confirmation_completed_at": datetime.utcnow().isoformat(),
                "retry_count": 0,  # Reset on success
                "confirmation_result": {
                    "success": True,
                    "message": verification_result.message,
                    "executed_at": datetime.utcnow().isoformat()
                }
            })
            
            # Get pending task info to execute
            pending_task = state.get("pending_task")
            if pending_task:
                # Execute the original task
                from workflows.dynamic.execute_task import execute_task
                execution_result = await execute_task({
                    **state,
                    "selected_task_id": pending_task["task_id"],
                    "action_params": pending_task["action_params"]
                })
                
                state.update(execution_result)
            
            logger.info(f"[CONFIRMATION SUCCESS] Thread {request.thread_id} verification confirmed")
        
        elif verification_result.status == ConfirmationStatus.FAILED:
            # Handle failed verification
            current_retry_count = state.get("retry_count", 0)
            
            if current_retry_count >= 3:
                state.update({
                    "pending_confirmation": None,
                    "workflow_status": "confirmation_failed",
                    "error": "Maximum confirmation attempts reached. Please wait 15 minutes.",
                    "retry_blocked_until": (datetime.utcnow() + timedelta(minutes=15)).isoformat(),
                    "retry_count": current_retry_count + 1
                })
            elif request.auto_retry and current_retry_count < 3:
                state.update({
                    "pending_confirmation": state.get("pending_confirmation"),
                    "workflow_status": "awaiting_confirmation",
                    "retry_count": current_retry_count + 1
                })
            else:
                state.update({
                    "pending_confirmation": None,
                    "workflow_status": "confirmation_failed",
                    "error": f"Confirmation failed: {verification_result.message}",
                    "retry_count": current_retry_count + 1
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
        
        # Save updated state
        await save_workflow_state(request.thread_id, state)
        
        return {
            "status": state["workflow_status"],
            "message": verification_result.message,
            "success": verification_result.status == ConfirmationStatus.CONFIRMED,
            "retry_available": state.get("retry_available", False),
            "retry_count": state.get("retry_count", 0),
            "blocked_until": state.get("retry_blocked_until")
        }
        
    except Exception as e:
        logger.error(f"Confirmation submission failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Confirmation processing failed: {str(e)}")

@router.post("/cancel")
async def cancel_confirmation_request(
    request: ConfirmationCancelRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Cancel pending confirmation request"""
    
    try:
        # Get workflow state
        state = await get_workflow_state(request.thread_id)
        
        if not state:
            raise HTTPException(status_code=404, detail="Thread not found")
        
        pending_confirmation = state.get("pending_confirmation")
        if not pending_confirmation or pending_confirmation.get("confirmation_id") != request.confirmation_id:
            raise HTTPException(status_code=400, detail="No pending confirmation found")
        
        # Cancel the confirmation
        cancel_success = await confirmation_manager.cancel_confirmation(request.confirmation_id)
        
        if cancel_success:
            state.update({
                "pending_confirmation": None,
                "workflow_status": "confirmation_cancelled",
                "confirmation_cancelled_at": datetime.utcnow().isoformat(),
                "cancellation_reason": request.reason or "User cancelled",
                "user_confirmed": request.user_confirmed
            })
        
        # Save updated state
        await save_workflow_state(request.thread_id, state)
        
        return {
            "status": state["workflow_status"],
            "message": "Confirmation cancelled" if cancel_success else "Failed to cancel confirmation",
            "cancelled": cancel_success,
            "reason": request.reason
        }
        
    except Exception as e:
        logger.error(f"Confirmation cancellation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to cancel confirmation: {str(e)}")

@router.get("/status/{thread_id}")
async def get_thread_confirmation_status(
    thread_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get confirmation status for entire thread"""
    
    try:
        state = await get_workflow_state(thread_id)
        
        if not state:
            raise HTTPException(status_code=404, detail="Thread not found")
        
        # Return comprehensive status
        response = {
            "thread_id": thread_id,
            "workflow_status": state.get("workflow_status"),
            "pending_confirmation": state.get("pending_confirmation"),
            "retry_count": state.get("retry_count", 0),
            "retry_available": state.get("retry_available", True),
            "blocked_until": state.get("retry_blocked_until"),
            "confirmation_completed_at": state.get("confirmation_completed_at"),
            "confirmation_result": state.get("confirmation_result"),
            "messages": state.get("messages", [])[-5:]  # Last 5 messages
        }
        
        # Add user info if pending confirmation
        if response["pending_confirmation"]:
            response["confirmation_info"] = {
                "confirmation_id": response["pending_confirmation"].get("confirmation_id"),
                "expires_at": response["pending_confirmation"].get("expires_at"),
                "required_factors": response["pending_confirmation"].get("required_factors", []),
                "time_remaining": _calculate_time_remaining(response["pending_confirmation"].get("expires_at")),
                "status": response["pending_confirmation"].get("status")
            }
        
        return response
        
    except Exception as e:
        logger.error(f"Status check failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get status: {str(e)}")

@router.post("/resume")
async def resume_confirmation_session(
    request: ConfirmationResumeRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Resume confirmation session across devices"""
    
    try:
        # Validate session token
        if request.session_token:
            # Implement session token validation (simplified for now)
            pass  # TODO: Implement secure token validation
        
        # Get workflow state
        state = await get_workflow_state(request.thread_id)
        
        if not state:
            raise HTTPException(status_code=404, detail="Thread not found")
        
        # Update state with new device info
        state.update({
            "session_device": request.device_id,
            "session_resumed_at": datetime.utcnow().isoformat(),
            "device_verified": True if request.session_token else False
        })
        
        # Save state
        await save_workflow_state(request.thread_id, state)
        
        return {
            "status": "session_resumed",
            "thread_id": request.thread_id,
            "device_id": request.device_id,
            "verified": state.get("device_verified", False)
        }
        
    except Exception as e:
        logger.error(f"Session resume failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to resume session: {str(e)}")

@router.get("/status/{confirmation_id}")
async def get_confirmation_details(
    confirmation_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get detailed status for specific confirmation"""
    
    try:
        confirmation_status = await confirmation_manager.get_confirmation_status(confirmation_id)
        
        if not confirmation_status:
            raise HTTPException(status_code=404, detail="Confirmation not found")
        
        return {
            "confirmation_id": confirmation_id,
            "status": confirmation_status.status.value,
            "created_at": confirmation_status.created_at.isoformat(),
            "expires_at": confirmation_status.expires_at.isoformat(),
            "verified_at": confirmation_status.verified_at.isoformat() if confirmation_status.verified_at else None,
            "executed_at": confirmation_status.executed_at.isoformat() if confirmation_status.executed_at else None,
            "failed_attempts": confirmation_status.failed_attempts,
            "execution_result": confirmation_status.execution_result,
            "error_message": confirmation_status.error_message,
            "time_remaining": _calculate_time_remaining(confirmation_status.expires_at) if confirmation_status.status.value in ["pending"] else None
        }
        
    except Exception as e:
        logger.error(f"Confirmation details failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get confirmation details: {str(e)}")

def _calculate_time_remaining(expires_at_str: Optional[str]) -> Optional[int]:
    """Calculate remaining time until confirmation expires"""
    
    if not expires_at_str:
        return None
    
    try:
        expires_at = datetime.fromisoformat(expires_at_str)
        remaining = (expires_at - datetime.utcnow()).total_seconds()
        return max(0, remaining)
    except:
        return None