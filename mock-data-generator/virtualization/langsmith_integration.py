"""
LangSmith Integration for Hotel AI Virtualization
Centralized tracing and monitoring integration
"""

import os
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
import asyncio
from contextlib import asynccontextmanager

import langsmith
from langsmith import Client, trace

logger = logging.getLogger(__name__)

@dataclass
class LangSmithConfig:
    """Configuration for LangSmith integration"""
    api_url: str
    api_key: str
    project_name: str = "hotel-ai-virtualization"
    enable_tracing: bool = True
    enable_evaluation: bool = True
    batch_size: int = 100
    trace_buffer_size: int = 50

class LangSmithIntegration:
    """Centralized LangSmith integration for virtualization"""
    
    def __init__(self, config: LangSmithConfig):
        self.config = config
        self.client: Optional[Client] = None
        self.active_traces: Dict[str, Any] = {}
        self.metric_buffer: List[Dict[str, Any]] = []
        self.trace_buffer: List[Dict[str, Any]] = []
        self.is_initialized = False
        self.datasets: Dict[str, Any] = {}
        
    async def initialize(self) -> bool:
        """Initialize LangSmith client and setup datasets"""
        try:
            logger.info("Initializing LangSmith integration...")
            
            # Initialize client
            self.client = Client(
                api_url=self.config.api_url,
                api_key=self.config.api_key
            )
            
            # Test connection
            if self.config.enable_tracing:
                await self._test_connection()
            
            # Create standard datasets
            await self._setup_datasets()
            
            self.is_initialized = True
            logger.info(f"LangSmith integration initialized successfully for project: {self.config.project_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize LangSmith integration: {e}")
            return False
    
    async def _test_connection(self):
        """Test LangSmith connection"""
        try:
            # Create a simple test trace
            with self.client.trace(
                name="connection_test",
                project_name=self.config.project_name
            ) as trace:
                trace.add_inputs({"test": True})
                trace.add_outputs({"success": True})
            logger.debug("LangSmith connection test successful")
        except Exception as e:
            logger.warning(f"LangSmith connection test failed: {e}")
            raise
    
    async def _setup_datasets(self):
        """Setup standard datasets for virtualization"""
        if not self.config.enable_evaluation:
            return
            
        datasets = [
            {
                "name": "hotel_ai_agent_coordination",
                "description": "Agent coordination and task assignment data"
            },
            {
                "name": "hotel_ai_guest_interactions", 
                "description": "Guest interaction and satisfaction data"
            },
            {
                "name": "hotel_ai_performance_metrics",
                "description": "Performance metrics and analytics data"
            },
            {
                "name": "hotel_ai_scalability_tests",
                "description": "Scalability testing results"
            }
        ]
        
        for dataset_config in datasets:
            try:
                # Check if dataset already exists
                existing_datasets = self.client.list_datasets()
                if not any(d.name == dataset_config["name"] for d in existing_datasets):
                    dataset = self.client.create_dataset(
                        dataset_name=dataset_config["name"],
                        description=dataset_config["description"]
                    )
                    self.datasets[dataset_config["name"]] = dataset
                    logger.info(f"Created dataset: {dataset_config['name']}")
                else:
                    self.datasets[dataset_config["name"]] = next(
                        d for d in existing_datasets if d.name == dataset_config["name"]
                    )
                    logger.debug(f"Using existing dataset: {dataset_config['name']}")
            except Exception as e:
                logger.warning(f"Failed to create dataset {dataset_config['name']}: {e}")
    
    class VirtualizationTrace:
        """Simple trace wrapper for virtualization operations"""
        def __init__(self, name, project_name, inputs, tags):
            self.name = name
            self.project_name = project_name
            self.inputs = inputs
            self.tags = tags
            self.outputs = {}
            self.metadata = {}
        
        def add_outputs(self, outputs):
            self.outputs.update(outputs)
        
        def add_metadata(self, metadata):
            self.metadata.update(metadata)
        
        async def __aenter__(self):
            return self
        
        async def __aexit__(self, exc_type, exc_val, exc_tb):
            pass
    
    async def create_virtualization_trace(self, operation: str, context: Dict[str, Any]):
        """Create trace for virtualization operations"""
        if not self.is_initialized or not self.config.enable_tracing:
            # Return null context if tracing is disabled
            return VirtualizationTrace(
                name=f"virtualization_{operation}",
                project_name=self.config.project_name,
                inputs=context,
                tags=[operation, "virtualization"]
            )
        
        trace_name = f"virtualization_{operation}"
        
        try:
            # Try to use LangSmith trace if available
            if hasattr(self.client, 'trace'):
                with self.client.trace(
                    name=trace_name,
                    project_name=self.config.project_name,
                    inputs=context,
                    tags=[operation, "virtualization"]
                ) as trace_obj:
                    trace_obj.add_metadata({
                        "operation": operation,
                        "timestamp": datetime.now().isoformat(),
                        "project": "hotel-ai-virtualization"
                    })
                    return trace_obj
            else:
                # Fallback to simple trace
                return VirtualizationTrace(
                    name=trace_name,
                    project_name=self.config.project_name,
                    inputs=context,
                    tags=[operation, "virtualization"]
                )
                
        except Exception as e:
            logger.error(f"Failed to create trace {trace_name}: {e}")
            # Return fallback trace
            return VirtualizationTrace(
                name=trace_name,
                project_name=self.config.project_name,
                inputs=context,
                tags=[operation, "virtualization", "fallback"]
            )
    
    async def record_metric(self, metric_name: str, value: float, 
                          tags: Dict[str, str] = None, 
                          timestamp: datetime = None,
                          context: Dict[str, Any] = None):
        """Record metric with optional LangSmith correlation"""
        if not self.is_initialized:
            return
            
        timestamp = timestamp or datetime.now()
        context = context or {}
        tags = tags or {}
        
        metric_data = {
            "metric_name": metric_name,
            "value": value,
            "tags": tags,
            "timestamp": timestamp.isoformat(),
            "context": context
        }
        
        # Buffer metrics for batch processing
        self.metric_buffer.append(metric_data)
        
        # Create LangSmith run for critical metrics
        critical_metrics = [
            "agent_coordination_efficiency",
            "guest_satisfaction_score",
            "task_completion_rate",
            "scalability_throughput"
        ]
        
        if metric_name in critical_metrics and self.client:
            try:
                run = self.client.create_run(
                    name=f"metric_{metric_name}",
                    project_name=self.config.project_name,
                    inputs={
                        "metric_name": metric_name,
                        "value": value,
                        "tags": tags,
                        "timestamp": timestamp.isoformat(),
                        **context
                    },
                    tags=[f"metric:{metric_name}"] + [f"{k}:{v}" for k, v in tags.items()]
                )
                
                # Add to buffer for potential batch processing
                self.trace_buffer.append({
                    "run": run,
                    "metric_name": metric_name,
                    "value": value,
                    "timestamp": timestamp.isoformat()
                })
                
            except Exception as e:
                logger.warning(f"Failed to create LangSmith run for metric {metric_name}: {e}")
        
        # Flush buffer if it gets too large
        if len(self.metric_buffer) >= self.config.batch_size:
            await self.flush_metrics()
    
    async def flush_metrics(self):
        """Flush buffered metrics to LangSmith"""
        if not self.metric_buffer:
            return
            
        try:
            # Create summary run for batched metrics
            if self.client:
                with self.client.trace(
                    name="metrics_batch",
                    project_name=self.config.project_name,
                    inputs={"batch_size": len(self.metric_buffer)}
                ) as trace:
                    for metric in self.metric_buffer:
                        trace.add_metadata({
                            f"metric_{metric['metric_name']}": metric['value']
                        })
            
            logger.debug(f"Flushed {len(self.metric_buffer)} metrics to LangSmith")
            self.metric_buffer.clear()
            
        except Exception as e:
            logger.error(f"Failed to flush metrics to LangSmith: {e}")
    
    async def add_to_dataset(self, dataset_name: str, example: Dict[str, Any]):
        """Add example to a dataset"""
        if not self.is_initialized or not self.config.enable_evaluation:
            return
            
        try:
            dataset = self.datasets.get(dataset_name)
            if dataset and self.client:
                self.client.create_example(
                    inputs=example.get("inputs", {}),
                    outputs=example.get("outputs", {}),
                    dataset_name=dataset_name,
                    tags=example.get("tags", [])
                )
                logger.debug(f"Added example to dataset {dataset_name}")
                
        except Exception as e:
            logger.warning(f"Failed to add example to dataset {dataset_name}: {e}")
    
    async def create_evaluation_run(self, dataset_name: str, evaluators: List[str]):
        """Create evaluation run for dataset"""
        if not self.is_initialized or not self.config.enable_evaluation:
            return None
            
        try:
            if self.client:
                evaluation = self.client.evaluate(
                    dataset_name=dataset_name,
                    evaluators=evaluators,
                    project_name=self.config.project_name
                )
                logger.info(f"Created evaluation run for dataset {dataset_name}")
                return evaluation
        except Exception as e:
            logger.error(f"Failed to create evaluation run for {dataset_name}: {e}")
            return None
    
    async def get_trace_analytics(self, operation: str = None, limit: int = 100):
        """Get analytics for traces"""
        if not self.is_initialized or not self.client:
            return {}
            
        try:
            # Get recent runs
            runs = self.client.list_runs(
                project_name=self.config.project_name,
                limit=limit,
                filters=[("name", "like", f"virtualization_{operation}%")] if operation else None
            )
            
            analytics = {
                "total_runs": len(runs),
                "operations": {},
                "performance_metrics": {},
                "recent_activity": []
            }
            
            for run in runs:
                op_name = run.name.replace("virtualization_", "")
                if op_name not in analytics["operations"]:
                    analytics["operations"][op_name] = 0
                analytics["operations"][op_name] += 1
                
                # Add to recent activity
                analytics["recent_activity"].append({
                    "name": run.name,
                    "start_time": run.start_time.isoformat() if run.start_time else None,
                    "end_time": run.end_time.isoformat() if run.end_time else None,
                    "status": run.status
                })
            
            return analytics
            
        except Exception as e:
            logger.error(f"Failed to get trace analytics: {e}")
            return {}
    
    async def shutdown(self):
        """Shutdown LangSmith integration and cleanup"""
        logger.info("Shutting down LangSmith integration...")
        
        # Flush any remaining metrics
        await self.flush_metrics()
        
        # Clear buffers
        self.active_traces.clear()
        self.metric_buffer.clear()
        self.trace_buffer.clear()
        
        self.is_initialized = False
        logger.info("LangSmith integration shutdown complete")


def create_langsmith_config() -> LangSmithConfig:
    """Create LangSmith configuration from environment variables"""
    return LangSmithConfig(
        api_url=os.getenv("LANGSMITH_ENDPOINT", "http://localhost:1980/api/v1"),
        api_key=os.getenv("LANGSMITH_API_KEY", ""),
        project_name=os.getenv("LANGSMITH_PROJECT", "hotel-ai-virtualization"),
        enable_tracing=os.getenv("LANGSMITH_TRACING_ENABLED", "true").lower() == "true",
        enable_evaluation=os.getenv("LANGSMITH_EVALUATION_ENABLED", "true").lower() == "true",
        batch_size=int(os.getenv("LANGSMITH_BATCH_SIZE", "100")),
        trace_buffer_size=int(os.getenv("LANGSMITH_TRACE_BUFFER_SIZE", "50"))
    )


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
        config = create_langsmith_config()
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