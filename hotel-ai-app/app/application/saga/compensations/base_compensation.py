# app/saga/compensations/base_compensation.py
"""
BaseCompensation - Abstract base class for compensation actions
Defines the interface for all compensation/rollback actions in saga pattern
"""

import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class CompensationAction(ABC):
    """Abstract base class for compensation actions"""
    
    def __init__(self, name: str, timeout_seconds: int = 60, max_retries: int = 3):
        self.name = name
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.retry_count = 0
    
    @abstractmethod
    async def execute(self, compensation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the compensation action"""
        pass
    
    @abstractmethod
    async def validate(self, compensation_data: Dict[str, Any]) -> bool:
        """Validate if compensation can be executed"""
        pass
    
    async def execute_with_retry(self, compensation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute compensation with retry logic"""
        self.retry_count = 0
        
        while self.retry_count < self.max_retries:
            try:
                # Validate before execution
                if not await self.validate(compensation_data):
                    return {
                        "success": False,
                        "error": "Validation failed",
                        "step_state": compensation_data.get("step_state"),
                        "compensation_name": self.name
                    }
                
                # Execute compensation
                result = await self.execute(compensation_data)
                
                # Mark as successful if no exception
                result["success"] = True
                result["retry_count"] = self.retry_count
                result["compensation_name"] = self.name
                
                return result
                
            except Exception as e:
                self.retry_count += 1
                logger.warning(f"Compensation {self.name} attempt {self.retry_count} failed: {str(e)}")
                
                if self.retry_count >= self.max_retries:
                    return {
                        "success": False,
                        "error": f"Failed after {self.max_retries} attempts: {str(e)}",
                        "step_state": compensation_data.get("step_state"),
                        "compensation_name": self.name,
                        "retry_count": self.retry_count
                    }
                
                # Wait before retry (exponential backoff)
                await asyncio.sleep(2 ** self.retry_count)
        
        return {
            "success": False,
            "error": "Max retries exceeded without success",
            "compensation_name": self.name,
            "retry_count": self.retry_count
        }

class BaseERPCompensation(CompensationAction):
    """Base class for ERP-related compensations"""
    
    def __init__(self, name: str, erp_adapter, timeout_seconds: int = 60):
        super().__init__(name, timeout_seconds)
        self.erp_adapter = erp_adapter
    
    async def validate(self, compensation_data: Dict[str, Any]) -> bool:
        """Default validation for ERP compensations"""
        step_state = compensation_data.get("step_state")
        if not step_state:
            logger.error("No step state provided for compensation validation")
            return False
        
        # Check if step was actually completed
        if step_state.status.value != "completed":
            logger.error(f"Step {step_state.step_name} was not completed, cannot compensate")
            return False
        
        # Check if original result exists
        if not step_state.result:
            logger.error(f"No original result for step {step_state.step_name}, cannot compensate")
            return False
        
        return True
    
    def get_compensation_context(self, compensation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract common compensation context"""
        step_state = compensation_data.get("step_state")
        saga_state = compensation_data.get("saga_state")
        original_result = compensation_data.get("original_result")
        
        return {
            "transaction_id": saga_state.transaction_id if saga_state else None,
            "step_name": step_state.step_name if step_state else None,
            "original_result": original_result,
            "compensation_reason": compensation_data.get("reason"),
            "timestamp": datetime.utcnow().isoformat()
        }

class NotificationCompensation(CompensationAction):
    """Compensation for notification-related actions"""
    
    def __init__(self, notification_service, timeout_seconds: int = 30):
        super().__init__("notification_compensation", timeout_seconds)
        self.notification_service = notification_service
    
    async def execute(self, compensation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute notification compensation (send cancellation notice)"""
        try:
            context = self.get_compensation_context(compensation_data)
            
            # Send cancellation/notification
            notification_data = {
                "type": "cancellation",
                "transaction_id": context["transaction_id"],
                "step_name": context["step_name"],
                "reason": context["compensation_reason"],
                "timestamp": context["timestamp"]
            }
            
            await self.notification_service.send_compensation_notification(notification_data)
            
            return {
                "success": True,
                "message": "Compensation notification sent successfully",
                "context": context
            }
            
        except Exception as e:
            logger.error(f"Notification compensation failed: {str(e)}")
            raise
    
    async def validate(self, compensation_data: Dict[str, Any]) -> bool:
        """Validate notification compensation"""
        # Notifications can always be compensated if there's something to notify about
        return True
    
    def get_compensation_context(self, compensation_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract notification compensation context"""
        step_state = compensation_data.get("step_state")
        saga_state = compensation_data.get("saga_state")
        
        return {
            "transaction_id": saga_state.transaction_id if saga_state else None,
            "step_name": step_state.step_name if step_state else None,
            "reason": compensation_data.get("reason"),
            "timestamp": datetime.utcnow().isoformat()
        }

class NoOpCompensation(CompensationAction):
    """No-operation compensation for steps that don't need rollback"""
    
    def __init__(self, name: str = "noop_compensation"):
        super().__init__(name, timeout_seconds=5)
    
    async def execute(self, compensation_data: Dict[str, Any]) -> Dict[str, Any]:
        """No-operation compensation"""
        logger.info(f"Executing no-op compensation: {self.name}")
        
        return {
            "success": True,
            "message": "No-op compensation executed",
            "action": "none_required"
        }
    
    async def validate(self, compensation_data: Dict[str, Any]) -> bool:
        """No-op compensation is always valid"""
        return True