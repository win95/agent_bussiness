# app/saga/core/saga_orchestrator.py
"""
SagaOrchestrator - Main saga coordinator for distributed transaction management
Handles saga execution, compensation, and state persistence with Neo4j
"""

import logging
import asyncio
import uuid
from datetime import datetime
from typing import Dict, List, Any, Optional, Callable
from abc import ABC, abstractmethod

from .saga_state import SagaState, SagaStatus, StepStatus
from ..compensations.base_compensation import CompensationAction
from app.core.neo4j_db import neo4j_manager
from app.core.event_bus import EventBus

logger = logging.getLogger(__name__)

class SagaDefinition(ABC):
    """Abstract base class for saga definitions"""
    
    def __init__(self, saga_type: str):
        self.saga_type = saga_type
        self.steps: List[Dict[str, Any]] = []
        self.timeout_seconds: int = 300  # 5 minutes default
    
    @abstractmethod
    def get_steps(self) -> List[Dict[str, Any]]:
        """Get list of saga steps"""
        pass
    
    @abstractmethod
    def get_compensation_actions(self) -> Dict[str, str]:
        """Get compensation action mapping"""
        pass

class SagaOrchestrator:
    """Main saga orchestrator for distributed transaction management"""
    
    def __init__(self, neo4j_manager=None, event_bus=None):
        self.neo4j_manager = neo4j_manager
        self.event_bus = event_bus or EventBus()
        self.compensation_registry = {}
        self.running_sagas = {}
        
    async def execute_saga(
        self,
        saga_definition: SagaDefinition,
        initial_data: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Execute a complete saga with compensation support"""
        
        transaction_id = str(uuid.uuid4())
        saga_state = SagaState(
            transaction_id=transaction_id,
            saga_type=saga_definition.saga_type,
            status=SagaStatus.RUNNING,
            initial_data=initial_data,
            context=context or {},
            total_steps=len(saga_definition.get_steps())
        )
        
        logger.info(f"Starting saga execution: {transaction_id} ({saga_definition.saga_type})")
        
        try:
            # Persist initial state
            await self._save_saga_state(saga_state)
            self.running_sagas[transaction_id] = saga_state
            
            # Emit saga start event
            await self.event_bus.emit("saga_started", {
                "transaction_id": transaction_id,
                "saga_type": saga_definition.saga_type,
                "initial_data": initial_data,
                "timestamp": datetime.utcnow().isoformat()
            })
            
            # Execute steps sequentially
            steps = saga_definition.get_steps()
            compensation_actions = saga_definition.get_compensation_actions()
            
            for i, step in enumerate(steps):
                saga_state.current_step_index = i
                step_name = step["name"]
                
                # Check if saga was aborted
                if saga_state.status == SagaStatus.ABORTED:
                    logger.info(f"Saga {transaction_id} was aborted, stopping execution")
                    break
                
                try:
                    # Execute step
                    logger.info(f"Executing step {i+1}/{len(steps)}: {step_name}")
                    await self._execute_step(saga_state, step, compensation_actions)
                    
                    # Check if can proceed
                    if not saga_state.can_proceed():
                        logger.error(f"Step {step_name} failed, cannot proceed with saga")
                        break
                        
                except Exception as e:
                    logger.error(f"Step {step_name} failed: {str(e)}")
                    saga_state.update_step_state(
                        step_name, 
                        StepStatus.FAILED, 
                        error_message=str(e)
                    )
                    
                    # Start compensation process
                    await self._compensate_saga(saga_state, compensation_actions)
                    break
            
            # Update final saga status
            if saga_state.status == SagaStatus.RUNNING:
                saga_state.status = SagaStatus.COMPLETED
                saga_state.completed_at = datetime.utcnow()
            
            # Save final state
            await self._save_saga_state(saga_state)
            
            # Emit saga completion event
            await self.event_bus.emit("saga_completed", {
                "transaction_id": transaction_id,
                "saga_type": saga_definition.saga_type,
                "status": saga_state.status.value,
                "result": saga_state.get_execution_summary(),
                "timestamp": datetime.utcnow().isoformat()
            })
            
            logger.info(f"Saga {transaction_id} completed with status: {saga_state.status.value}")
            
            return {
                "transaction_id": transaction_id,
                "status": saga_state.status.value,
                "result": saga_state.get_execution_summary(),
                "context": saga_state.context
            }
            
        except Exception as e:
            logger.error(f"Saga execution failed: {str(e)}")
            saga_state.status = SagaStatus.FAILED
            saga_state.failed_at = datetime.utcnow()
            saga_state.error_message = str(e)
            
            await self._compensate_saga(saga_state, saga_definition.get_compensation_actions())
            
            return {
                "transaction_id": transaction_id,
                "status": SagaStatus.FAILED.value,
                "error": str(e),
                "result": saga_state.get_execution_summary()
            }
        
        finally:
            # Remove from running sagas
            self.running_sagas.pop(transaction_id, None)

    async def compensate_saga(
        self,
        transaction_id: str,
        reason: Optional[str] = None
    ) -> Dict[str, Any]:
        """Manually compensate a saga"""
        
        # Load saga state
        saga_state = await self._load_saga_state(transaction_id)
        if not saga_state:
            return {"error": f"Saga {transaction_id} not found"}
        
        if not saga_state.is_compensatable():
            return {"error": f"Saga {transaction_id} is not in compensatable state"}
        
        logger.info(f"Starting manual compensation for saga {transaction_id}: {reason}")
        
        # This would need to be implemented based on specific saga type
        compensation_actions = {}  # Would be loaded from saga definition
        
        result = await self._compensate_saga(saga_state, compensation_actions, reason)
        
        return {
            "transaction_id": transaction_id,
            "compensation_result": result,
            "reason": reason
        }

    async def get_saga_status(self, transaction_id: str) -> Dict[str, Any]:
        """Get current status of a saga"""
        saga_state = await self._load_saga_state(transaction_id)
        if not saga_state:
            return {"error": f"Saga {transaction_id} not found"}
        
        return saga_state.get_execution_summary()

    async def _execute_step(
        self,
        saga_state: SagaState,
        step: Dict[str, Any],
        compensation_actions: Dict[str, str]
    ):
        """Execute a single saga step"""
        step_name = step["name"]
        
        # Update step status to running
        saga_state.update_step_state(step_name, StepStatus.RUNNING)
        await self._save_saga_state(saga_state)
        
        try:
            # Get step execution function
            step_func = step.get("execute")
            if not step_func:
                raise ValueError(f"No execute function defined for step {step_name}")
            
            # Execute step with saga context
            step_data = {
                "saga_state": saga_state,
                "initial_data": saga_state.initial_data,
                "context": saga_state.context,
                "step_config": step
            }
            
            result = await step_func(step_data)
            
            # Update step to completed
            saga_state.update_step_state(
                step_name, 
                StepStatus.COMPLETED,
                result=result,
                compensation_action=compensation_actions.get(step_name)
            )
            
            # Update saga context with step result
            if isinstance(result, dict):
                saga_state.context.update(result)
            
            # Save state
            await self._save_saga_state(saga_state)
            
            # Emit step completion event
            await self.event_bus.emit("saga_step_completed", {
                "transaction_id": saga_state.transaction_id,
                "step_name": step_name,
                "result": result,
                "timestamp": datetime.utcnow().isoformat()
            })
            
        except Exception as e:
            # Update step to failed
            saga_state.update_step_state(
                step_name, 
                StepStatus.FAILED, 
                error_message=str(e)
            )
            
            await self._save_saga_state(saga_state)
            
            # Emit step failure event
            await self.event_bus.emit("saga_step_failed", {
                "transaction_id": saga_state.transaction_id,
                "step_name": step_name,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            })
            
            raise

    async def _compensate_saga(
        self,
        saga_state: SagaState,
        compensation_actions: Dict[str, str],
        reason: Optional[str] = None
    ) -> Dict[str, Any]:
        """Execute compensation for a failed saga"""
        
        if saga_state.status in [SagaStatus.COMPENSATING, SagaStatus.COMPENSATED]:
            logger.info(f"Saga {saga_state.transaction_id} already compensated or compensating")
            return {"status": "already_compensating"}
        
        saga_state.status = SagaStatus.COMPENSATING
        saga_state.compensation_started_at = datetime.utcnow()
        
        logger.info(f"Starting compensation for saga {saga_state.transaction_id}")
        
        # Emit compensation start event
        await self.event_bus.emit("saga_compensation_started", {
            "transaction_id": saga_state.transaction_id,
            "reason": reason,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        compensation_results = []
        
        try:
            # Compensate in reverse order (LIFO)
            completed_steps = saga_state.get_completed_steps()
            
            for step in reversed(completed_steps):
                if not step.compensation_action:
                    logger.warning(f"No compensation action for step {step.step_name}")
                    continue
                
                try:
                    logger.info(f"Compensating step: {step.step_name}")
                    
                    # Get compensation action
                    compensation_action_name = step.compensation_action
                    compensation_action = self.compensation_registry.get(compensation_action_name)
                    
                    if not compensation_action:
                        logger.error(f"Compensation action {compensation_action_name} not found")
                        continue
                    
                    # Execute compensation
                    compensation_data = {
                        "step_state": step,
                        "saga_state": saga_state,
                        "original_result": step.result,
                        "reason": reason
                    }
                    
                    compensation_result = await compensation_action.execute(compensation_data)
                    
                    saga_state.update_step_state(
                        step.step_name,
                        StepStatus.COMPENSATED,
                        compensation_result=compensation_result
                    )
                    
                    compensation_results.append({
                        "step_name": step.step_name,
                        "compensation_action": compensation_action_name,
                        "result": compensation_result,
                        "success": True
                    })
                    
                    # Emit step compensation event
                    await self.event_bus.emit("saga_step_compensated", {
                        "transaction_id": saga_state.transaction_id,
                        "step_name": step.step_name,
                        "compensation_action": compensation_action_name,
                        "result": compensation_result,
                        "timestamp": datetime.utcnow().isoformat()
                    })
                    
                except Exception as e:
                    logger.error(f"Compensation failed for step {step.step_name}: {str(e)}")
                    
                    compensation_results.append({
                        "step_name": step.step_name,
                        "compensation_action": step.compensation_action,
                        "error": str(e),
                        "success": False
                    })
            
            # Update final saga status
            all_compensated = all(r["success"] for r in compensation_results)
            
            if all_compensated:
                saga_state.status = SagaStatus.COMPENSATED
                saga_state.compensation_completed_at = datetime.utcnow()
            else:
                saga_state.status = SagaStatus.FAILED
                saga_state.error_message = f"Compensation partially failed: {len([r for r in compensation_results if not r['success']])} steps failed"
            
            await self._save_saga_state(saga_state)
            
            # Emit compensation completion event
            await self.event_bus.emit("saga_compensation_completed", {
                "transaction_id": saga_state.transaction_id,
                "status": saga_state.status.value,
                "results": compensation_results,
                "timestamp": datetime.utcnow().isoformat()
            })
            
            logger.info(f"Compensation completed for saga {saga_state.transaction_id}: {saga_state.status.value}")
            
            return {
                "status": saga_state.status.value,
                "compensation_results": compensation_results,
                "fully_compensated": all_compensated
            }
            
        except Exception as e:
            logger.error(f"Compensation process failed: {str(e)}")
            saga_state.status = SagaStatus.FAILED
            saga_state.error_message = str(e)
            
            return {
                "status": SagaStatus.FAILED.value,
                "error": str(e)
            }

    async def _save_saga_state(self, saga_state: SagaState):
        """Save saga state to Neo4j"""
        if not self.neo4j_manager:
            return
        
        try:
            async with self.neo4j_manager.get_session() as session:
                # Create or update saga state node
                query = """
                MERGE (s:SagaState {transaction_id: $transaction_id})
                SET s.saga_type = $saga_type,
                    s.status = $status,
                    s.initial_data = $initial_data,
                    s.context = $context,
                    s.created_at = $created_at,
                    s.updated_at = $updated_at,
                    s.completed_at = $completed_at,
                    s.failed_at = $failed_at,
                    s.compensation_started_at = $compensation_started_at,
                    s.compensation_completed_at = $compensation_completed_at,
                    s.error_message = $error_message,
                    s.current_step_index = $current_step_index,
                    s.total_steps = $total_steps
                RETURN s
                """
                
                await session.run(query, saga_state.to_dict())
                
        except Exception as e:
            logger.error(f"Failed to save saga state: {str(e)}")

    async def _load_saga_state(self, transaction_id: str) -> Optional[SagaState]:
        """Load saga state from Neo4j"""
        if not self.neo4j_manager:
            return None
        
        try:
            async with self.neo4j_manager.get_session() as session:
                query = """
                MATCH (s:SagaState {transaction_id: $transaction_id})
                RETURN s
                """
                
                result = await session.run(query, transaction_id=transaction_id)
                record = result.single()
                
                if record:
                    data = record["s"]
                    return SagaState.from_dict(data)
                
                return None
                
        except Exception as e:
            logger.error(f"Failed to load saga state: {str(e)}")
            return None

    def register_compensation_action(self, name: str, action: CompensationAction):
        """Register a compensation action"""
        self.compensation_registry[name] = action
        logger.info(f"Registered compensation action: {name}")

    async def get_running_sagas(self) -> List[Dict[str, Any]]:
        """Get list of currently running sagas"""
        return [
            saga_state.get_execution_summary()
            for saga_state in self.running_sagas.values()
            if saga_state.status == SagaStatus.RUNNING
        ]