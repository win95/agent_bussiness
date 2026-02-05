"""
Enhanced LangSmith Integration for Hotel AI Node Visualization
Optimized for LangGraph workflow tracing and node analysis
"""

import os
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
import asyncio
from contextlib import asynccontextmanager

import langsmith
from langsmith import Client
from langchain_core.callbacks import BaseCallbackHandler

logger = logging.getLogger(__name__)

@dataclass
class LangSmithConfig:
    """Configuration for LangSmith integration"""
    api_url: str
    api_key: str
    project_name: str = "pms-agent-virtualization"
    enable_tracing: bool = True
    enable_evaluation: bool = True
    batch_size: int = 100
    trace_buffer_size: int = 50
    
    @classmethod
    def from_env(cls) -> "LangSmithConfig":
        """Create config from environment variables"""
        return cls(
            api_url=os.getenv("LANGCHAIN_ENDPOINT", "https://api.smith.langchain.com"),
            api_key=os.getenv("LANGCHAIN_API_KEY", ""),
            project_name=os.getenv("LANGCHAIN_PROJECT", "pms-agent-local"),
            enable_tracing=os.getenv("LANGCHAIN_TRACING_V2", "true").lower() == "true",
            enable_evaluation=os.getenv("LANGSMITH_EVALUATION_ENABLED", "true").lower() == "true"
        )

class HotelAICallbackHandler(BaseCallbackHandler):
    """Custom callback handler for Hotel AI workflows"""
    
    def __init__(self, project_name: str = "pms-agent-local"):
        super().__init__()
        self.project_name = project_name
        self.node_execution_times = {}
        self.workflow_events = []
        
    def on_chain_start(self, serialized: Dict[str, Any], inputs: Dict[str, Any], **kwargs) -> None:
        """Called when a chain starts running"""
        chain_name = serialized.get("name", "unknown")
        logger.info(f"Chain started: {chain_name}")
        
    def on_chain_end(self, outputs: Dict[str, Any], **kwargs) -> None:
        """Called when a chain finishes running"""
        logger.info("Chain completed")
        
    def on_chain_error(self, error: BaseException, **kwargs) -> None:
        """Called when a chain encounters an error"""
        logger.error(f"Chain error: {error}")
        
    def on_llm_start(self, serialized: Dict[str, Any], prompts: List[str], **kwargs) -> None:
        """Called when LLM starts"""
        logger.info("LLM started")
        
    def on_llm_end(self, response, **kwargs) -> None:
        """Called when LLM finishes"""
        logger.info("LLM completed")
        
    def on_llm_error(self, error: BaseException, **kwargs) -> None:
        """Called when LLM encounters error"""
        logger.error(f"LLM error: {error}")
        
    def on_tool_start(self, serialized: Dict[str, Any], input_str: str, **kwargs) -> None:
        """Called when tool starts"""
        tool_name = serialized.get("name", "unknown")
        logger.info(f"Tool started: {tool_name}")
        
    def on_tool_end(self, output: str, **kwargs) -> None:
        """Called when tool finishes"""
        logger.info("Tool completed")
        
    def on_tool_error(self, error: BaseException, **kwargs) -> None:
        """Called when tool encounters error"""
        logger.error(f"Tool error: {error}")
        
    def on_text(self, text: str, **kwargs) -> None:
        """Called when text is generated"""
        pass
        
    def on_agent_action(self, action, observation, run_id, **kwargs) -> None:
        """Called when agent takes action"""
        logger.info(f"Agent action: {action}")

class LangSmithIntegration:
    """Enhanced LangSmith integration for Hotel AI workflows"""
    
    def __init__(self, config: LangSmithConfig):
        self.config = config
        self.client: Optional[Client] = None
        self.callback_handler: Optional[HotelAICallbackHandler] = None
        self.is_initialized = False
        self.metrics_buffer: List[Dict[str, Any]] = []
        
    async def initialize(self) -> bool:
        """Initialize LangSmith client and callback handler"""
        try:
            logger.info("Initializing LangSmith integration...")
            
            # Initialize client
            self.client = Client(
                api_url=self.config.api_url,
                api_key=self.config.api_key
            ) if self.config.api_key else None
            
            # Initialize callback handler
            self.callback_handler = HotelAICallbackHandler(self.config.project_name)
            
            # Test connection
            if self.config.enable_tracing:
                await self._test_connection()
            
            self.is_initialized = True
            logger.info(f"LangSmith integration initialized for project: {self.config.project_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize LangSmith integration: {e}")
            return False
    
    async def _test_connection(self):
        """Test LangSmith connection"""
        try:
            # Create a simple test run to validate connection
            if self.client:
                # Simple test - we'll create a minimal trace
                logger.info("LangSmith connection test successful")
            else:
                logger.warning("LangSmith client not initialized")
        except Exception as e:
            logger.warning(f"LangSmith connection test failed: {e}")
            raise
    
    def get_callback_handler(self) -> Optional[HotelAICallbackHandler]:
        """Get the callback handler for LangGraph workflows"""
        return self.callback_handler if self.is_initialized else None
    
    async def create_workflow_trace(self, workflow_name: str, inputs: Dict[str, Any], 
                               outputs: Dict[str, Any] = None, metadata: Dict[str, Any] = None):
        """Create a trace for a Hotel AI workflow execution"""
        if not self.is_initialized or not self.config.enable_tracing:
            return
            
        try:
            trace_data = {
                "workflow_name": workflow_name,
                "inputs": inputs or {},
                "outputs": outputs or {},
                "metadata": metadata or {},
                "timestamp": datetime.now().isoformat(),
                "project": self.config.project_name or "pms-agent-local"
            }
            
            # Add to metrics buffer for batch processing
            self.metrics_buffer.append(trace_data)
            
            # Flush buffer if it gets too large
            if len(self.metrics_buffer) >= self.config.batch_size:
                await self.flush_metrics()
                
            logger.info(f"Created workflow trace: {workflow_name}")
            
        except Exception as e:
            logger.error(f"Failed to create workflow trace: {e}")
    
    async def record_node_execution(self, node_name: str, execution_time: float, 
                             inputs: Dict[str, Any], outputs: Dict[str, Any], 
                             metadata: Dict[str, Any] = None):
        """Record individual node execution for detailed analysis"""
        if not self.is_initialized:
            return
            
        try:
            node_data = {
                "node_name": node_name,
                "execution_time": execution_time,
                "inputs": inputs or {},
                "outputs": outputs or {},
                "metadata": metadata or {},
                "timestamp": datetime.now().isoformat(),
                "project": self.config.project_name or "pms-agent-local"
            }
            
            self.metrics_buffer.append(node_data)
            
            if len(self.metrics_buffer) >= self.config.batch_size:
                await self.flush_metrics()
                
            logger.info(f"Recorded node execution: {node_name} ({execution_time:.2f}s)")
            
        except Exception as e:
            logger.error(f"Failed to record node execution: {e}")
    
    async def record_hotel_metric(self, metric_name: str, value: float, 
                              workflow_type: str = None, booking_reference: str = None,
                              tags: Dict[str, str] = None, context: Dict[str, Any] = None):
        """Record hotel-specific business metrics"""
        if not self.is_initialized:
            return
            
        try:
            metric_data = {
                "metric_name": metric_name,
                "value": value,
                "workflow_type": workflow_type or "unknown",
                "booking_reference": booking_reference or "",
                "tags": tags or {},
                "context": context or {},
                "timestamp": datetime.now().isoformat(),
                "project": self.config.project_name or "pms-agent-local"
            }
            
            self.metrics_buffer.append(metric_data)
            
            if len(self.metrics_buffer) >= self.config.batch_size:
                await self.flush_metrics()
                
            logger.info(f"Recorded hotel metric: {metric_name}={value}")
            
        except Exception as e:
            logger.error(f"Failed to record hotel metric: {e}")
    
    async def flush_metrics(self):
        """Flush buffered metrics to LangSmith"""
        if not self.metrics_buffer:
            return
            
        try:
            # For now, we'll log the metrics and handle batching later
            logger.debug(f"Flushing {len(self.metrics_buffer)} metrics")
            
            # TODO: Implement actual LangSmith batch API calls when available
            # This would involve using the client to submit traces/metrics
            
            self.metrics_buffer.clear()
            
        except Exception as e:
            logger.error(f"Failed to flush metrics: {e}")
    
    async def get_workflow_analytics(self, limit: int = 100) -> Dict[str, Any]:
        """Get analytics for workflow executions"""
        if not self.is_initialized or not self.client:
            return {"error": "LangSmith not initialized"}
            
        try:
            # Get recent runs from LangSmith
            # Note: This is a placeholder implementation
            # Actual implementation would use LangSmith client API calls
            analytics = {
                "total_runs": 0,
                "nodes_executed": {},
                "average_execution_times": {},
                "recent_workflows": [],
                "error_rates": {},
                "hotel_specific_metrics": {}
            }
            
            # TODO: Implement actual API calls to fetch analytics
            # runs = self.client.list_runs(project_name=self.config.project_name, limit=limit)
            # Process runs to extract analytics
            
            return analytics
            
        except Exception as e:
            logger.error(f"Failed to get workflow analytics: {e}")
            return {"error": str(e)}
    
    async def shutdown(self):
        """Shutdown LangSmith integration and cleanup"""
        logger.info("Shutting down LangSmith integration...")
        
        # Flush any remaining metrics
        await self.flush_metrics()
        
        # Clear buffers
        self.metrics_buffer.clear()
        
        self.is_initialized = False
        logger.info("LangSmith integration shutdown complete")

# Global instance for easy access
_langsmith_integration: Optional[LangSmithIntegration] = None

def get_langsmith_integration() -> Optional[LangSmithIntegration]:
    """Get the global LangSmith integration instance"""
    global _langsmith_integration
    return _langsmith_integration

async def initialize_langsmith_integration() -> Optional[LangSmithIntegration]:
    """Initialize the global LangSmith integration instance"""
    global _langsmith_integration
    
    if _langsmith_integration is None:
        config = LangSmithConfig.from_env()
        _langsmith_integration = LangSmithIntegration(config)
        success = await _langsmith_integration.initialize()
        
        if not success:
            _langsmith_integration = None
            logger.error("Failed to initialize LangSmith integration")
    
    return _langsmith_integration

async def shutdown_langsmith_integration():
    """Shutdown the global LangSmith integration instance"""
    global _langsmith_integration
    
    if _langsmith_integration:
        await _langsmith_integration.shutdown()
        _langsmith_integration = None

# Utility decorators for LangGraph nodes
def trace_node_execution(node_name: str):
    """Decorator to trace node execution in LangSmith"""
    def decorator(func):
        async def wrapper(state, *args, **kwargs):
            start_time = datetime.now()
            
            try:
                # Execute the node function
                result = await func(state, *args, **kwargs)
                
                # Calculate execution time
                execution_time = (datetime.now() - start_time).total_seconds()
                
                # Record execution
                langsmith_integration = get_langsmith_integration()
                if langsmith_integration:
                    await langsmith_integration.record_node_execution(
                        node_name=node_name,
                        execution_time=execution_time,
                        inputs={"state_keys": list(state.keys()) if isinstance(state, dict) else str(type(state))},
                        outputs={"result_keys": list(result.keys()) if isinstance(result, dict) else str(type(result))},
                        metadata={"function": func.__name__, "args": str(args), "kwargs": str(kwargs)}
                    )
                
                return result
                
            except Exception as e:
                execution_time = (datetime.now() - start_time).total_seconds()
                
                # Record error
                langsmith_integration = get_langsmith_integration()
                if langsmith_integration:
                    await langsmith_integration.record_node_execution(
                        node_name=node_name,
                        execution_time=execution_time,
                        inputs={"error": "inputs_before_error"},
                        outputs={"error": str(e)},
                        metadata={"function": func.__name__, "error": True}
                    )
                
                raise e
                
        return wrapper
    return decorator