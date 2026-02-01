# app/core/confirmation/confirmation_manager.py
"""
Central confirmation manager for action tools
Handles confirmation requests, verification, and execution
"""

import logging
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any

from .confirmation_types import (
    ConfirmationRequest,
    ConfirmationResponse,
    VerificationRequest,
    VerificationResponse,
    ConfirmationStatus,
    RiskLevel,
    ConfirmationFactor,
    ConfirmationRecord,
    ConfirmationConfig,
    ToolRiskConfig,
    VerificationCode
)
from .confirmation_storage import ConfirmationStorage
from .notification_service import ConfirmationNotificationService
from .risk_assessment import RiskAssessment
from ..config import settings

logger = logging.getLogger(__name__)


class ConfirmationManager:
    """Central manager for tool action confirmations"""
    
    def __init__(self):
        self.storage = ConfirmationStorage()
        self.notification_service = ConfirmationNotificationService()
        self.risk_assessment = RiskAssessment()
        self._config: Optional[ConfirmationConfig] = None
    
    async def _load_config(self) -> ConfirmationConfig:
        """Load confirmation configuration"""
        if self._config is None:
            self._config = await self.risk_assessment.load_config()
        return self._config
    
    async def request_confirmation(
        self,
        tool_name: str,
        action: str,
        params: Dict[str, Any],
        user_info: Dict[str, Any],
        thread_id: Optional[str] = None
    ) -> ConfirmationResponse:
        """Request confirmation for tool action"""
        
        try:
            # Check if confirmation is required
            risk_config = await self.risk_assessment.get_tool_risk(tool_name, action)
            if not risk_config:
                # No confirmation required
                return ConfirmationResponse(
                    confirmation_id="",
                    status=ConfirmationStatus.CONFIRMED,
                    requires_confirmation=False,
                    message="Action can proceed without confirmation",
                    expires_at=datetime.utcnow(),
                    required_factors=[]
                )
            
            # Generate confirmation ID
            confirmation_id = str(uuid.uuid4())
            
            # Create confirmation request
            request = ConfirmationRequest(
                tool_name=tool_name,
                action=action,
                params=params,
                user_id=user_info.get("user_id", "unknown"),
                user_email=user_info.get("email"),
                user_phone=user_info.get("phone"),
                thread_id=thread_id,
                risk_level=risk_config.risk_level,
                required_factors=risk_config.required_factors,
                timeout_seconds=risk_config.timeout_seconds
            )
            
            # Create confirmation record
            expires_at = datetime.utcnow() + timedelta(seconds=request.timeout_seconds)
            record = ConfirmationRecord(
                confirmation_id=confirmation_id,
                request=request,
                status=ConfirmationStatus.PENDING,
                expires_at=expires_at
            )
            
            # Store confirmation
            await self.storage.store_confirmation(record)
            
            # Send notifications for required factors
            for factor in request.required_factors:
                await self._send_factor_notification(
                    confirmation_id, factor, request, user_info
                )
            
            logger.info(f"Confirmation requested: {confirmation_id} - {tool_name}:{action} - user:{request.user_id}")
            
            return ConfirmationResponse(
                confirmation_id=confirmation_id,
                status=ConfirmationStatus.PENDING,
                requires_confirmation=True,
                message=f"Please verify your {request.risk_level.value}-risk action",
                expires_at=expires_at,
                required_factors=request.required_factors
            )
            
        except Exception as e:
            logger.error(f"Confirmation request failed: {str(e)}")
            return ConfirmationResponse(
                confirmation_id="",
                status=ConfirmationStatus.FAILED,
                requires_confirmation=True,
                message=f"Failed to request confirmation: {str(e)}",
                expires_at=datetime.utcnow(),
                required_factors=[]
            )
    
    async def verify_confirmation(
        self,
        confirmation_id: str,
        verification_codes: Dict[str, str]
    ) -> VerificationResponse:
        """Verify confirmation codes and execute action"""
        
        try:
            # Get confirmation record
            record = await self.storage.get_confirmation(confirmation_id)
            if not record:
                return VerificationResponse(
                    status=ConfirmationStatus.FAILED,
                    message="Confirmation not found",
                    action_executed=False
                )
            
            # Check expiration
            if datetime.utcnow() > record.expires_at:
                await self._mark_expired(confirmation_id)
                return VerificationResponse(
                    status=ConfirmationStatus.EXPIRED,
                    message="Confirmation has expired",
                    action_executed=False
                )
            
            # Check max attempts
            config = await self._load_config()
            if record.failed_attempts >= config.max_attempts:
                await self._mark_failed(confirmation_id, "Maximum attempts exceeded")
                return VerificationResponse(
                    status=ConfirmationStatus.FAILED,
                    message="Maximum verification attempts exceeded",
                    action_executed=False
                )
            
            # Verify all required factors
            required_factors = record.request.required_factors
            verified_factors = []
            
            for factor in required_factors:
                code = verification_codes.get(factor.value)
                if not code:
                    return VerificationResponse(
                        status=ConfirmationStatus.FAILED,
                        message=f"Missing verification code for {factor.value}",
                        action_executed=False
                    )
                
                # Verify code
                if await self._verify_factor_code(confirmation_id, factor, code):
                    verified_factors.append(factor)
                else:
                    # Increment failed attempts
                    await self.storage.increment_failed_attempts(confirmation_id)
                    return VerificationResponse(
                        status=ConfirmationStatus.FAILED,
                        message=f"Invalid verification code for {factor.value}",
                        action_executed=False
                    )
            
            # All factors verified
            if len(verified_factors) == len(required_factors):
                # Mark as verified
                await self._mark_verified(confirmation_id)
                
                # Execute action
                execution_result = await self._execute_confirmed_action(confirmation_id)
                
                if execution_result["success"]:
                    await self._mark_executed(confirmation_id, execution_result)
                    return VerificationResponse(
                        status=ConfirmationStatus.CONFIRMED,
                        message="Action confirmed and executed successfully",
                        action_executed=True
                    )
                else:
                    await self._mark_failed(confirmation_id, execution_result.get("error", "Execution failed"))
                    return VerificationResponse(
                        status=ConfirmationStatus.FAILED,
                        message=f"Action execution failed: {execution_result.get('error')}",
                        action_executed=False
                    )
            
            return VerificationResponse(
                status=ConfirmationStatus.FAILED,
                message="Not all factors verified",
                action_executed=False
            )
            
        except Exception as e:
            logger.error(f"Confirmation verification failed: {str(e)}")
            return VerificationResponse(
                status=ConfirmationStatus.FAILED,
                message=f"Verification failed: {str(e)}",
                action_executed=False
            )
    
    async def get_confirmation_status(self, confirmation_id: str) -> Optional[ConfirmationRecord]:
        """Get confirmation request status"""
        return await self.storage.get_confirmation(confirmation_id)
    
    async def cancel_confirmation(self, confirmation_id: str) -> bool:
        """Cancel confirmation request"""
        try:
            await self.storage.update_status(confirmation_id, ConfirmationStatus.CANCELLED)
            logger.info(f"Confirmation cancelled: {confirmation_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to cancel confirmation {confirmation_id}: {str(e)}")
            return False
    
    async def _send_factor_notification(
        self,
        confirmation_id: str,
        factor: ConfirmationFactor,
        request: ConfirmationRequest,
        user_info: Dict[str, Any]
    ):
        """Send notification for specific factor"""
        try:
            if factor == ConfirmationFactor.EMAIL and request.user_email:
                await self.notification_service.send_email_confirmation(
                    confirmation_id, request, user_info
                )
            elif factor == ConfirmationFactor.SMS and request.user_phone:
                await self.notification_service.send_sms_confirmation(
                    confirmation_id, request, user_info
                )
            elif factor == ConfirmationFactor.IN_APP:
                await self.notification_service.send_in_app_confirmation(
                    confirmation_id, request, user_info
                )
        except Exception as e:
            logger.error(f"Failed to send {factor.value} notification: {str(e)}")
    
    async def _verify_factor_code(
        self,
        confirmation_id: str,
        factor: ConfirmationFactor,
        provided_code: str
    ) -> bool:
        """Verify specific factor code"""
        stored_code = await self.storage.get_verification_code(confirmation_id, factor)
        if not stored_code:
            return False
        
        # Check if code is expired
        if datetime.utcnow() > stored_code.expires_at:
            return False
        
        # Check if code is already used
        if stored_code.used:
            return False
        
        # Verify code matches
        if stored_code.code != provided_code:
            return False
        
        # Mark as used
        await self.storage.mark_code_used(confirmation_id, factor)
        return True
    
    async def _execute_confirmed_action(self, confirmation_id: str) -> Dict[str, Any]:
        """Execute the confirmed action"""
        try:
            record = await self.storage.get_confirmation(confirmation_id)
            if not record:
                return {"success": False, "error": "Confirmation not found"}
            
            # Get tool and action
            from tools.tool_registry import tool_registry
            tool = tool_registry.get(record.request.tool_name)
            if not tool:
                return {"success": False, "error": f"Tool {record.request.tool_name} not found"}
            
            # Get action function
            action_func = getattr(tool, record.request.action, None)
            if not action_func:
                return {"success": False, "error": f"Action {record.request.action} not found"}
            
            # Execute action
            params = record.request.params
            result = await action_func(params, {"confirmation_id": confirmation_id})
            
            return {"success": True, "result": result}
            
        except Exception as e:
            logger.error(f"Action execution failed: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def _mark_verified(self, confirmation_id: str):
        """Mark confirmation as verified"""
        await self.storage.update_verified_at(confirmation_id, datetime.utcnow())
    
    async def _mark_executed(self, confirmation_id: str, execution_result: Dict[str, Any]):
        """Mark confirmation as executed"""
        await self.storage.update_executed_at(confirmation_id, datetime.utcnow(), execution_result)
    
    async def _mark_expired(self, confirmation_id: str):
        """Mark confirmation as expired"""
        await self.storage.update_status(confirmation_id, ConfirmationStatus.EXPIRED)
    
    async def _mark_failed(self, confirmation_id: str, error_message: str):
        """Mark confirmation as failed"""
        await self.storage.update_error_message(confirmation_id, error_message)


# Global confirmation manager instance
confirmation_manager = ConfirmationManager()