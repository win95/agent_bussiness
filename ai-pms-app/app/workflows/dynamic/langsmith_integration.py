# ai-pms-app/app/workflows/dynamic/langsmith_integration.py
"""
Minimal LangSmith Integration for Hotel AI Dynamic Workflow
Bare-bones integration focusing on core node tracing and visualization
"""

import os
import logging
from datetime import datetime
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class MinimalLangSmithIntegration:
    """Minimal LangSmith integration for dynamic workflow"""
    
    def __init__(self):
        self.enabled = os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true"
        self.project = os.getenv("LANGCHAIN_PROJECT", "hotel-ai-local")
        self.node_executions = {}
        
        if self.enabled:
            logger.info(f"LangSmith enabled for project: {self.project}")
        else:
            logger.info("LangSmith tracing disabled")
    
    def trace_node_start(self, node_name: str, state: Dict[str, Any]):
        """Trace node execution start"""
        if not self.enabled:
            return
            
        execution_data = {
            "node": node_name,
            "start_time": datetime.now().isoformat(),
            "state_keys": list(state.keys()) if isinstance(state, dict) else str(type(state))
        }
        
        self.node_executions[node_name] = execution_data
        logger.info(f"LangSmith: Started {node_name}")
    
    def trace_node_end(self, node_name: str, result: Dict[str, Any], execution_time: float):
        """Trace node execution end"""
        if not self.enabled:
            return
            
        if node_name in self.node_executions:
            self.node_executions[node_name].update({
                "end_time": datetime.now().isoformat(),
                "result_keys": list(result.keys()) if isinstance(result, dict) else str(type(result)),
                "execution_time": execution_time,
                "status": "completed"
            })
            
            logger.info(f"LangSmith: Completed {node_name} ({execution_time:.2f}s)")
    
    def trace_node_error(self, node_name: str, error: Exception, execution_time: float):
        """Trace node execution error"""
        if not self.enabled:
            return
            
        if node_name in self.node_executions:
            self.node_executions[node_name].update({
                "end_time": datetime.now().isoformat(),
                "error": str(error),
                "error_type": type(error).__name__,
                "execution_time": execution_time,
                "status": "error"
            })
            
            logger.error(f"LangSmith: Error in {node_name}: {error}")
    
    def get_node_status(self, node_name: str) -> str:
        """Get current status of a node"""
        if not self.enabled:
            return "disabled"
            
        execution_data = self.node_executions.get(node_name, {})
        return execution_data.get("status", "unknown")
    
    def get_execution_metrics(self) -> Dict[str, Any]:
        """Get all execution metrics"""
        if not self.enabled:
            return {"error": "LangSmith disabled"}
            
        metrics = {
            "total_nodes_traced": len(self.node_executions),
            "nodes_by_status": {},
            "average_execution_time": 0,
            "success_rate": 0
        }
        
        success_count = 0
        total_time = 0
        count_by_status = {}
        
        for node_name, execution in self.node_executions.items():
            status = execution.get("status", "unknown")
            count_by_status[status] = count_by_status.get(status, 0) + 1
            
            if status == "completed":
                success_count += 1
                total_time += execution.get("execution_time", 0)
        
        metrics.update({
            "nodes_by_status": count_by_status,
            "success_rate": success_count / len(self.node_executions) if self.node_executions else 0,
            "average_execution_time": total_time / success_count if success_count > 0 else 0
        })
        
        return metrics

# Global instance
_langsmith_integration: Optional[MinimalLangSmithIntegration] = None

def get_langsmith_integration() -> Optional[MinimalLangSmithIntegration]:
    """Get the global LangSmith integration instance"""
    global _langsmith_integration
    if _langsmith_integration is None:
        _langsmith_integration = MinimalLangSmithIntegration()
    return _langsmith_integration

def trace_node_execution(node_name: str):
    """Decorator to trace node execution"""
    def decorator(func):
        async def wrapper(state, *args, **kwargs):
            integration = get_langsmith_integration()
            
            # Start timing
            start_time = datetime.now()
            
            # Trace start
            integration.trace_node_start(node_name, state)
            
            try:
                # Execute the function
                result = await func(state, *args, **kwargs)
                
                # Calculate execution time
                execution_time = (datetime.now() - start_time).total_seconds()
                
                # Trace completion
                integration.trace_node_end(node_name, result, execution_time)
                
                return result
                
            except Exception as e:
                execution_time = (datetime.now() - start_time).total_seconds()
                
                # Trace error
                integration.trace_node_error(node_name, e, execution_time)
                
                raise e
                
        return wrapper
    return decorator