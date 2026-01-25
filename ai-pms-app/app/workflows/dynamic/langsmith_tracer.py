# LangSmith Integration for Hotel AI
# Enhanced tracing and node visualization for LangGraph workflows

import os
import logging
from datetime import datetime
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class LangSmithNodeTracer:
    """Simple LangSmith node tracer for Hotel AI workflows"""
    
    def __init__(self):
        self.enabled = os.getenv("LANGCHAIN_TRACING_V2", "true").lower() == "true"
        self.project_name = os.getenv("LANGCHAIN_PROJECT", "hotel-ai-local")
        self.api_key = os.getenv("LANGCHAIN_API_KEY", "")
        self.endpoint = os.getenv("LANGCHAIN_ENDPOINT", "https://api.smith.langchain.com")
        
        if self.enabled and not self.api_key:
            logger.warning("LangSmith tracing enabled but no API key provided")
    
    def trace_node_start(self, node_name: str, state: Dict[str, Any]) -> Dict[str, Any]:
        """Trace the start of node execution"""
        if not self.enabled:
            return {}
            
        trace_data = {
            "node_name": node_name,
            "event_type": "start",
            "timestamp": datetime.now().isoformat(),
            "state_keys": list(state.keys()) if isinstance(state, dict) else str(type(state)),
            "project": self.project_name
        }
        
        logger.info(f"Starting node trace: {node_name}")
        return trace_data
    
    def trace_node_end(self, node_name: str, state: Dict[str, Any], 
                    execution_time: float, result: Dict[str, Any] = None) -> Dict[str, Any]:
        """Trace the end of node execution"""
        if not self.enabled:
            return {}
            
        trace_data = {
            "node_name": node_name,
            "event_type": "end",
            "timestamp": datetime.now().isoformat(),
            "execution_time": execution_time,
            "result_keys": list(result.keys()) if isinstance(result, dict) else str(type(result)),
            "project": self.project_name
        }
        
        logger.info(f"Ending node trace: {node_name} ({execution_time:.2f}s)")
        return trace_data
    
    def trace_node_error(self, node_name: str, error: Exception, 
                     execution_time: float) -> Dict[str, Any]:
        """Trace node execution error"""
        if not self.enabled:
            return {}
            
        trace_data = {
            "node_name": node_name,
            "event_type": "error",
            "timestamp": datetime.now().isoformat(),
            "execution_time": execution_time,
            "error_message": str(error),
            "error_type": type(error).__name__,
            "project": self.project_name
        }
        
        logger.error(f"Node error trace: {node_name} - {error}")
        return trace_data
    
    def log_trace(self, trace_data: Dict[str, Any]):
        """Log trace data (placeholder for LangSmith API)"""
        if not self.enabled:
            return
            
        # TODO: Implement actual LangSmith API call
        # For now, log the trace data
        logger.info(f"LangSmith Trace: {trace_data}")
        
        # In a real implementation, this would send to LangSmith:
        # import langsmith
        # client = langsmith.Client(api_key=self.api_key)
        # client.create_run(...)

# Global tracer instance
_tracer = None

def get_tracer() -> LangSmithNodeTracer:
    """Get global tracer instance"""
    global _tracer
    if _tracer is None:
        _tracer = LangSmithNodeTracer()
    return _tracer

def trace_node_execution(node_name: str):
    """Decorator to trace node execution"""
    def decorator(func):
        async def wrapper(state, *args, **kwargs):
            tracer = get_tracer()
            start_time = datetime.now()
            
            # Trace start
            start_trace = tracer.trace_node_start(node_name, state)
            tracer.log_trace(start_trace)
            
            try:
                # Execute the node function
                result = await func(state, *args, **kwargs)
                
                # Calculate execution time
                execution_time = (datetime.now() - start_time).total_seconds()
                
                # Trace end
                end_trace = tracer.trace_node_end(node_name, state, execution_time, result)
                tracer.log_trace(end_trace)
                
                return result
                
            except Exception as e:
                execution_time = (datetime.now() - start_time).total_seconds()
                
                # Trace error
                error_trace = tracer.trace_node_error(node_name, e, execution_time)
                tracer.log_trace(error_trace)
                
                raise e
                
        return wrapper
    return decorator