# app/services/base/base_business_service.py
"""
BaseBusinessService - Enhanced base class for business services
Provides inheritance patterns for business processes and pricing integration
"""

import logging
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional
from datetime import datetime
from app.business_tools.base_business_tool import BaseBusinessTool
from app.core.event_bus import EventBus

logger = logging.getLogger(__name__)

class BaseBusinessService(BaseBusinessTool, ABC):
    """Enhanced base class for all business services with process and pricing support"""

    def __init__(self, service_name: str):
        super().__init__()
        self.service_name = service_name
        self.event_bus = EventBus()
        self.logger = logging.getLogger(f"{__name__}.{service_name}")
        
    @abstractmethod
    async def get_service_config(self) -> Dict[str, Any]:
        """Get service-specific configuration"""
        pass
    
    @abstractmethod
    async def validate_business_rules(self, operation: str, data: Dict) -> tuple[bool, Optional[str]]:
        """Validate business rules for an operation"""
        pass

    async def execute_business_process(
        self,
        process_name: str,
        data: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Execute a business process with inheritance and validation"""
        start_time = datetime.utcnow()
        process_id = f"{self.service_name}_{process_name}_{int(start_time.timestamp())}"
        
        self.logger.info(f"Starting business process: {process_name} (ID: {process_id})")
        
        try:
            # Emit process start event
            await self.event_bus.emit("process_started", {
                "process_id": process_id,
                "service": self.service_name,
                "process_name": process_name,
                "data": data,
                "context": context or {},
                "timestamp": start_time.isoformat()
            })
            
            # Validate business rules
            is_valid, error_message = await self.validate_business_rules(process_name, data)
            if not is_valid:
                raise ValueError(f"Business rule validation failed: {error_message}")
            
            # Check if saga orchestrator is available
            if hasattr(self, '_saga_orchestrator') and self._saga_orchestrator:
                # Use saga orchestrator if available
                return await self._execute_saga_process(process_name, data, context or {}, process_id)
            else:
                # Fallback to original sequential execution
                return await self._execute_sequential_process(process_name, data, context or {}, process_id)
            
        except Exception as e:
            self.logger.error(f"Business process failed: {process_name} (ID: {process_id}) - {str(e)}")
            
            # Emit process failure event
            await self.event_bus.emit("process_failed", {
                "process_id": process_id,
                "service": self.service_name,
                "process_name": process_name,
                "error": str(e),
                "data": data,
                "timestamp": datetime.utcnow().isoformat()
            })
            
            raise
    
    async def _execute_saga_process(
        self,
        process_name: str,
        data: Dict[str, Any],
        context: Dict[str, Any],
        process_id: str
    ) -> Dict[str, Any]:
        """Execute process using saga orchestrator"""
        try:
            # Get saga definition for this process
            saga_definition = await self._get_saga_definition(process_name)
            if not saga_definition:
                # Fallback to sequential execution
                return await self._execute_sequential_process(process_name, data, context, process_id)
            
            # Execute saga
            saga_result = await self._saga_orchestrator.execute_saga(
                saga_definition, data, context
            )
            
            return {
                "process_type": "saga",
                "saga_result": saga_result,
                "execution_summary": saga_result.get("result", {}),
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"Saga execution failed: {str(e)}")
            raise
    
    async def _execute_sequential_process(
        self,
        process_name: str,
        data: Dict[str, Any],
        context: Dict[str, Any],
        process_id: str
    ) -> Dict[str, Any]:
        """Execute process using original sequential approach (fallback)"""
        # Get process definition
        process_definition = await self._get_process_definition(process_name)
        
        # Execute process steps
        result = await self._execute_process_steps(
            process_definition, data, context, process_id
        )
        
        # Calculate pricing if applicable
        if process_definition.get("requires_pricing", False):
            result["pricing"] = await self._calculate_pricing(process_name, data, result)
        
        # Emit process completion event
        await self.event_bus.emit("process_completed", {
            "process_id": process_id,
            "service": self.service_name,
            "process_name": process_name,
            "result": result,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        return {
            "process_type": "sequential",
            "execution_summary": result,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    async def _get_saga_definition(self, process_name: str):
        """Get saga definition for process (to be overridden by subclasses)"""
        # Default implementation - subclasses should override this
        return None

    async def _get_process_definition(self, process_name: str) -> Dict[str, Any]:
        """Get process definition from configuration or defaults"""
        # Default process definitions for common hotel operations
        default_processes = {
            "create_reservation": {
                "steps": [
                    {"name": "validate_availability", "required": True},
                    {"name": "calculate_pricing", "required": True},
                    {"name": "create_booking", "required": True},
                    {"name": "confirm_reservation", "required": False}
                ],
                "requires_pricing": True,
                "timeout_seconds": 30
            },
            "checkin_reservation": {
                "steps": [
                    {"name": "validate_reservation", "required": True},
                    {"name": "assign_room", "required": True},
                    {"name": "update_status", "required": True},
                    {"name": "send_confirmation", "required": False}
                ],
                "requires_pricing": False,
                "timeout_seconds": 20
            },
            "checkout_reservation": {
                "steps": [
                    {"name": "validate_checkout", "required": True},
                    {"name": "calculate_final_bill", "required": True},
                    {"name": "update_room_status", "required": True},
                    {"name": "process_payment", "required": False}
                ],
                "requires_pricing": True,
                "timeout_seconds": 30
            }
        }
        
        return default_processes.get(process_name, {
            "steps": [],
            "requires_pricing": False,
            "timeout_seconds": 30
        })

    async def _execute_process_steps(
        self,
        process_definition: Dict[str, Any],
        data: Dict[str, Any],
        context: Dict[str, Any],
        process_id: str
    ) -> Dict[str, Any]:
        """Execute individual process steps"""
        result = {"data": data.copy(), "context": context.copy()}
        
        for step in process_definition["steps"]:
            step_name = step["name"]
            step_required = step.get("required", True)
            
            try:
                self.logger.info(f"Executing step: {step_name} for process {process_id}")
                step_result = await self._execute_step(step_name, result)
                result["steps"] = result.get("steps", {})
                result["steps"][step_name] = {"status": "completed", "result": step_result}
                
            except Exception as e:
                if step_required:
                    raise Exception(f"Required step {step_name} failed: {str(e)}")
                else:
                    self.logger.warning(f"Optional step {step_name} failed: {str(e)}")
                    result["steps"] = result.get("steps", {})
                    result["steps"][step_name] = {"status": "failed", "error": str(e)}
        
        return result

    async def _execute_step(self, step_name: str, data: Dict[str, Any]) -> Any:
        """Execute a single step - to be implemented by concrete services"""
        # This method should be overridden by concrete services
        # to implement specific step logic
        return {"executed": step_name}

    async def _calculate_pricing(
        self,
        process_name: str,
        data: Dict[str, Any],
        result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Calculate pricing for the process"""
        # Basic pricing calculation - can be enhanced with PricingService
        return {
            "base_rate": 0,
            "total_amount": 0,
            "currency": "USD",
            "calculated_at": datetime.utcnow().isoformat()
        }

    async def get_service_metrics(self) -> Dict[str, Any]:
        """Get service performance metrics"""
        return {
            "service_name": self.service_name,
            "uptime": 100.0,  # Placeholder
            "total_processes": 0,
            "successful_processes": 0,
            "failed_processes": 0,
            "average_response_time": 0.0
        }

    async def health_check(self) -> bool:
        """Check service health"""
        try:
            # Check ERP adapter connectivity
            await self.adapter.search("User", [], ["name"], limit=1)
            return True
        except Exception as e:
            self.logger.error(f"Health check failed: {str(e)}")
            return False