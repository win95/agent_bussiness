# app/api/routes/confirmation.py
"""
API endpoints for confirmation system
Handles confirmation requests, verification, and status checks
"""

import logging
from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, Any, Optional

from core.confirmation.confirmation_manager import confirmation_manager
from core.confirmation.confirmation_types import (
    ConfirmationRequest,
    ConfirmationResponse,
    VerificationRequest,
    VerificationResponse
)
from core.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/confirmation", tags=["confirmation"])


@router.post("/request", response_model=ConfirmationResponse)
async def request_action_confirmation(
    request: ConfirmationRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Request confirmation for tool action"""
    
    try:
        # Build user info with contact details
        user_info = {
            "user_id": current_user.get("user_id", request.user_id),
            "email": current_user.get("email", request.user_email),
            "phone": current_user.get("phone", request.user_phone),
            "name": current_user.get("name", "Unknown User")
        }
        
        # Request confirmation
        result = await confirmation_manager.request_confirmation(
            tool_name=request.tool_name,
            action=request.action,
            params=request.params,
            user_info=user_info,
            thread_id=request.thread_id
        )
        
        logger.info(f"Confirmation request processed: {result.confirmation_id}")
        return result
        
    except Exception as e:
        logger.error(f"Confirmation request failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to request confirmation: {str(e)}")


@router.post("/verify", response_model=VerificationResponse)
async def verify_action_confirmation(
    request: VerificationRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Verify confirmation codes and execute action"""
    
    try:
        # Verify confirmation
        result = await confirmation_manager.verify_confirmation(
            confirmation_id=request.confirmation_id,
            verification_codes=request.verification_codes
        )
        
        logger.info(f"Verification completed: {request.confirmation_id} - {result.status}")
        return result
        
    except Exception as e:
        logger.error(f"Verification failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Verification failed: {str(e)}")


@router.get("/status/{confirmation_id}")
async def get_confirmation_status(
    confirmation_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get confirmation request status"""
    
    try:
        record = await confirmation_manager.get_confirmation_status(confirmation_id)
        
        if not record:
            raise HTTPException(status_code=404, detail="Confirmation not found")
        
        # Check if user has permission to view this confirmation
        if record.request.user_id != current_user.get("user_id"):
            raise HTTPException(status_code=403, detail="Access denied")
        
        return {
            "confirmation_id": record.confirmation_id,
            "status": record.status.value,
            "tool_name": record.request.tool_name,
            "action": record.request.action,
            "risk_level": record.request.risk_level.value,
            "created_at": record.created_at,
            "expires_at": record.expires_at,
            "verified_at": record.verified_at,
            "executed_at": record.executed_at,
            "failed_attempts": record.failed_attempts,
            "error_message": record.error_message
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Status check failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get status: {str(e)}")


@router.post("/cancel/{confirmation_id}")
async def cancel_confirmation(
    confirmation_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Cancel confirmation request"""
    
    try:
        # Check if confirmation exists and user has permission
        record = await confirmation_manager.get_confirmation_status(confirmation_id)
        
        if not record:
            raise HTTPException(status_code=404, detail="Confirmation not found")
        
        if record.request.user_id != current_user.get("user_id"):
            raise HTTPException(status_code=403, detail="Access denied")
        
        if record.status.value not in ["pending"]:
            raise HTTPException(status_code=400, detail="Cannot cancel confirmation in this state")
        
        # Cancel confirmation
        success = await confirmation_manager.cancel_confirmation(confirmation_id)
        
        if success:
            logger.info(f"Confirmation cancelled: {confirmation_id}")
            return {"message": "Confirmation cancelled successfully"}
        else:
            raise HTTPException(status_code=500, detail="Failed to cancel confirmation")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Cancel confirmation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to cancel confirmation: {str(e)}")


@router.get("/config")
async def get_confirmation_config(current_user: Dict[str, Any] = Depends(get_current_user)):
    """Get confirmation system configuration (public info only)"""
    
    try:
        from core.confirmation.risk_assessment import RiskAssessment
        risk_assessment = RiskAssessment()
        
        # Get all tool configurations (sensitive info removed)
        all_configs = await risk_assessment.get_all_tool_configs()
        
        public_configs = {}
        for risk_level, configs in all_configs.items():
            public_configs[risk_level] = [
                {
                    "tool_name": config.tool_name,
                    "actions": config.actions,
                    "risk_level": config.risk_level.value,
                    "required_factors": [f.value for f in config.required_factors],
                    "timeout_seconds": config.timeout_seconds
                }
                for config in configs
            ]
        
        return {
            "enabled": True,
            "tool_configurations": public_configs,
            "max_attempts": 3,
            "timeout_seconds": 300
        }
        
    except Exception as e:
        logger.error(f"Config retrieval failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get configuration")


@router.post("/resend/{confirmation_id}")
async def resend_confirmation(
    confirmation_id: str,
    factor: str,  # email, sms, or in_app
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Resend confirmation code for specific factor"""
    
    try:
        # Check if confirmation exists and user has permission
        record = await confirmation_manager.get_confirmation_status(confirmation_id)
        
        if not record:
            raise HTTPException(status_code=404, detail="Confirmation not found")
        
        if record.request.user_id != current_user.get("user_id"):
            raise HTTPException(status_code=403, detail="Access denied")
        
        if record.status.value != "pending":
            raise HTTPException(status_code=400, detail="Cannot resend code for this confirmation")
        
        # Check if factor is valid
        from core.confirmation.confirmation_types import ConfirmationFactor
        try:
            confirmation_factor = ConfirmationFactor(factor)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid factor")
        
        if confirmation_factor not in record.request.required_factors:
            raise HTTPException(status_code=400, detail="Factor not required for this confirmation")
        
        # Resend notification
        user_info = {
            "user_id": current_user.get("user_id"),
            "email": current_user.get("email"),
            "phone": current_user.get("phone"),
            "name": current_user.get("name")
        }
        
        # Re-request confirmation to resend notifications
        await confirmation_manager._send_factor_notification(
            confirmation_id, confirmation_factor, record.request, user_info
        )
        
        logger.info(f"Confirmation resent: {confirmation_id}:{factor}")
        return {"message": f"Confirmation code resent to {factor}"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Resend confirmation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to resend confirmation: {str(e)}")


# Add confirmation module to FastAPI app imports
from core.confirmation.confirmation_types import *