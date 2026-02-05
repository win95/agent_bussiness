"""
Enhanced Model Registry with Versioning for OpenAI v1 API
Manages model information, versions, capabilities, and metadata
"""

import logging
import json
import time
from typing import Dict, List, Any, Optional, Set
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from uuid import uuid4

from core.config import settings
from models.api.openai_v1 import ModelInfo

logger = logging.getLogger(__name__)


class ModelStatus(Enum):
    """Model status enumeration"""
    AVAILABLE = "available"
    DEGRADED = "deprecated"
    UNAVAILABLE = "unavailable"
    MAINTENANCE = "maintenance"
    LOADING = "loading"


class ModelCapability(Enum):
    """Model capability enumeration"""
    CHAT_COMPLETIONS = "chat_completions"
    FUNCTION_CALLING = "function_calling"
    STREAMING = "streaming"
    IMAGE_GENERATION = "image_generation"
    AUDIO_TRANSCRIPTION = "audio_transcription"
    CODE_GENERATION = "code_generation"
    JSON_MODE = "json_mode"
    REASONING = "reasoning"
    MULTIMODAL = "multimodal"


@dataclass
class ModelVersion:
    """Model version information"""
    version: str
    release_date: datetime
    changelog: List[str] = field(default_factory=list)
    is_stable: bool = True
    deprecation_date: Optional[datetime] = None
    migration_notes: Optional[str] = None


@dataclass
class ModelLimits:
    """Model usage limits"""
    max_tokens: int = 4096
    max_completion_tokens: Optional[int] = None
    max_context_length: int = 8192
    max_images_per_request: int = 0
    max_audio_length: int = 0
    rate_limit_per_minute: int = 60
    rate_limit_per_hour: int = 3600
    concurrent_requests: int = 5


@dataclass
class ModelPricing:
    """Model pricing information"""
    input_token_price: float = 0.001
    output_token_price: float = 0.002
    function_call_price: float = 0.005
    billing_unit: str = "per_1k_tokens"
    currency: str = "USD"
    quota_type: str = "unlimited"  # unlimited, tiered, usage_based


@dataclass
class ModelMetrics:
    """Model performance metrics"""
    requests_total: int = 0
    requests_successful: int = 0
    requests_failed: int = 0
    average_response_time_ms: float = 0.0
    p50_response_time_ms: float = 0.0
    p95_response_time_ms: float = 0.0
    p99_response_time_ms: float = 0.0
    tokens_processed_total: int = 0
    tokens_per_second: float = 0.0
    error_rate: float = 0.0
    last_updated: datetime = field(default_factory=datetime.utcnow)
    uptime_percentage: float = 100.0
    memory_usage_mb: float = 0.0
    cpu_usage_percentage: float = 0.0


@dataclass
class ModelConfiguration:
    """Model configuration and parameters"""
    name: str
    display_name: str
    description: str
    version: ModelVersion
    status: ModelStatus
    capabilities: Set[ModelCapability]
    limits: ModelLimits
    pricing: ModelPricing
    provider: str = "pms-agent-system"
    deployment: str = "internal"
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    system_requirements: Dict[str, str] = field(default_factory=dict)
    integration_endpoints: List[str] = field(default_factory=list)


class EnhancedModelRegistry:
    """
    Enhanced model registry with versioning, analytics, and monitoring
    Provides comprehensive model management for OpenAI v1 API
    """
    
    def __init__(self):
        self.models: Dict[str, ModelConfiguration] = {}
        self.metrics: Dict[str, ModelMetrics] = {}
        self.logger = logger
        self._initialize_default_models()
    
    def _initialize_default_models(self):
        """Initialize default hotel AI models with full configuration"""
        
        # Hotel AI Primary Model
        self.models["pms-agent"] = ModelConfiguration(
            name="pms-agent",
            display_name="Hotel AI Assistant",
            description="Advanced AI assistant for hotel operations with function calling capabilities",
            version=ModelVersion(
                version="2.1.0",
                release_date=datetime(2026, 2, 1),
                changelog=[
                    "Enhanced function calling pipeline",
                    "Parallel tool execution support",
                    "Streaming with progressive updates",
                    "Detailed usage tracking"
                ]
            ),
            status=ModelStatus.AVAILABLE,
            capabilities={
                ModelCapability.CHAT_COMPLETIONS,
                ModelCapability.FUNCTION_CALLING,
                ModelCapability.STREAMING,
                ModelCapability.JSON_MODE,
                ModelCapability.REASONING
            },
            limits=ModelLimits(
                max_tokens=4096,
                max_completion_tokens=4096,
                max_context_length=8192,
                rate_limit_per_minute=60,
                rate_limit_per_hour=3600,
                concurrent_requests=5
            ),
            pricing=ModelPricing(
                input_token_price=0.001,
                output_token_price=0.002,
                function_call_price=0.005,
                billing_unit="per_1k_tokens",
                currency="USD"
            ),
            provider="pms-agent-system",
            deployment="internal",
            tags=["hotel", "assistant", "function-calling", "v2"],
            metadata={
                "model_family": "pms-agent",
                "architecture": "hotel_workflow_integration",
                "training_data": "hotel_operations",
                "optimization": "function_calling"
            },
            system_requirements={
                "memory_min_mb": 512,
                "cpu_cores": 2,
                "storage_gb": 2
            },
            integration_endpoints=[
                "/v1/chat/completions",
                "/v1/models",
                "/v1/tools",
                "/v1/analytics"
            ]
        )
        
        # Initialize metrics for primary model
        self.metrics["pms-agent"] = ModelMetrics(
            requests_total=0,
            requests_successful=0,
            requests_failed=0,
            average_response_time_ms=0.0,
            p50_response_time_ms=0.0,
            p95_response_time_ms=0.0,
            p99_response_time_ms=0.0,
            tokens_processed_total=0,
            tokens_per_second=0.0,
            error_rate=0.0,
            last_updated=datetime.utcnow(),
            uptime_percentage=100.0
        )
        
        self.logger.info("Enhanced model registry initialized with pms-agent model v2.1.0")
    
    def get_model_info(self, model_id: str) -> Optional[ModelInfo]:
        """Get model information in OpenAI format"""
        
        model_config = self.models.get(model_id)
        if not model_config:
            return None
        
        return ModelInfo(
            id=model_id,
            object="model",
            created=int(model_config.created_at.timestamp()),
            owned_by=model_config.provider
        )
    
    def get_all_models(self) -> List[ModelInfo]:
        """Get all available models in OpenAI format"""
        
        models_list = []
        for model_id, config in self.models.items():
            if config.status == ModelStatus.AVAILABLE:
                models_list.append(self.get_model_info(model_id))
        
        return models_list
    
    def get_model_capabilities(self, model_id: str) -> Set[str]:
        """Get model capabilities as strings"""
        
        model_config = self.models.get(model_id)
        if not model_config:
            return set()
        
        return {cap.value for cap in model_config.capabilities}
    
    def check_model_availability(self, model_id: str) -> bool:
        """Check if model is available for requests"""
        
        model_config = self.models.get(model_id)
        if not model_config:
            return False
        
        # Check model status
        if model_config.status != ModelStatus.AVAILABLE:
            return False
        
        # Check maintenance window
        if hasattr(model_config, 'maintenance_window'):
            now = datetime.utcnow()
            start = model_config.maintenance_window.get('start')
            end = model_config.maintenance_window.get('end')
            if start and end:
                if start <= now <= end:
                    return False
        
        return True
    
    def validate_model_request(
        self, 
        model_id: str,
        capabilities: Optional[List[str]] = None,
        max_tokens: Optional[int] = None
        stream: Optional[bool] = None
    ) -> Dict[str, Any]:
        """Validate model request against model configuration"""
        
        model_config = self.models.get(model_id)
        if not model_config:
            return {
                "valid": False,
                "error": f"Model '{model_id}' not found",
                "error_type": "model_not_found"
            }
        
        validation_result = {
            "valid": True,
            "warnings": [],
            "errors": []
        }
        
        # Check availability
        if not self.check_model_availability(model_id):
            validation_result["valid"] = False
            validation_result["errors"].append(f"Model '{model_id}' is currently unavailable")
            return validation_result
        
        # Check capabilities
        if capabilities:
            model_caps = self.get_model_capabilities(model_id)
            missing_caps = set(capabilities) - set(model_caps)
            if missing_caps:
                validation_result["warnings"].append(f"Missing capabilities: {list(missing_caps)}")
        
        # Check token limits
        if max_tokens and model_config.limits.max_tokens < max_tokens:
            validation_result["warnings"].append(
                f"Requested {max_tokens} tokens exceeds model limit of {model_config.limits.max_tokens}"
            )
        
        # Check streaming support
        if stream and ModelCapability.STREAMING not in model_config.capabilities:
            validation_result["errors"].append("Model does not support streaming")
            validation_result["valid"] = False
        
        return validation_result
    
    def update_model_metrics(
        self, 
        model_id: str,
        response_time_ms: float,
        tokens_processed: int = 0,
        success: bool = True,
        error_type: Optional[str] = None
    ) -> None:
        """Update model performance metrics"""
        
        if model_id not in self.metrics:
            self.metrics[model_id] = ModelMetrics()
        
        metrics = self.metrics[model_id]
        metrics.requests_total += 1
        
        if success:
            metrics.requests_successful += 1
        else:
            metrics.requests_failed += 1
            if error_type:
                # Track error types
                if not hasattr(metrics, 'error_types'):
                    metrics.error_types = {}
                metrics.error_types[error_type] = metrics.error_types.get(error_type, 0) + 1
        
        # Update response time metrics (running average)
        if metrics.requests_total > 0:
            metrics.average_response_time_ms = (
                (metrics.average_response_time_ms * (metrics.requests_total - 1) + response_time_ms) / 
                metrics.requests_total
            )
        
        # Update token metrics
        metrics.tokens_processed_total += tokens_processed
        
        # Calculate tokens per second
        time_window = timedelta(minutes=5)
        if hasattr(metrics, 'recent_requests'):
            metrics.recent_requests.append({
                'timestamp': datetime.utcnow(),
                'tokens': tokens_processed,
                'response_time': response_time_ms
            })
        else:
            metrics.recent_requests = [{
                'timestamp': datetime.utcnow(),
                'tokens': tokens_processed,
                'response_time': response_time_ms
            }]
        
        # Keep only requests in time window
        cutoff_time = datetime.utcnow() - time_window
        metrics.recent_requests = [
            req for req in metrics.recent_requests 
            if req['timestamp'] > cutoff_time
        ]
        
        if len(metrics.recent_requests) > 1:
            total_tokens = sum(req['tokens'] for req in metrics.recent_requests)
            total_time = sum(req['response_time'] for req in metrics.recent_requests) / 1000.0  # Convert to seconds
            metrics.tokens_per_second = total_tokens / total_time if total_time > 0 else 0
        
        metrics.last_updated = datetime.utcnow()
        
        # Log significant metrics
        if metrics.requests_total % 100 == 0:
            self.logger.info(
                f"Model {model_id} metrics: {metrics.requests_total} requests, "
                f"{metrics.requests_success_rate():.1%} success rate, "
                f"{metrics.average_response_time_ms:.0f}ms avg response time"
            )
    
    def get_model_metrics(self, model_id: str) -> Optional[ModelMetrics]:
        """Get current metrics for a model"""
        
        return self.metrics.get(model_id)
    
    def get_health_status(self, model_id: Optional[str] = None) -> Dict[str, Any]:
        """Get health status of model registry"""
        
        health_status = {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "models": {},
            "registry": {
                "total_models": len(self.models),
                "available_models": len([
                    m for m in self.models.values() 
                    if m.status == ModelStatus.AVAILABLE
                ]),
                "models_with_issues": 0
            }
        }
        
        # Check each model's health
        models_to_check = [model_id] if model_id else list(self.models.keys())
        for model_id in models_to_check:
            model_config = self.models.get(model_id)
            if model_config:
                model_health = {
                    "id": model_id,
                    "status": model_config.status.value,
                    "capabilities": [cap.value for cap in model_config.capabilities],
                    "limits": {
                        "max_tokens": model_config.limits.max_tokens,
                        "rate_limit_per_minute": model_config.limits.rate_limit_per_minute
                    },
                    "metrics": self.get_model_metrics(model_id).__dict__ if model_id in self.metrics else None
                }
                
                # Check for issues
                issues = []
                if model_config.status != ModelStatus.AVAILABLE:
                    issues.append(f"Model status: {model_config.status.value}")
                
                metrics = self.get_model_metrics(model_id)
                if metrics:
                    if metrics.error_rate > 0.05:  # 5% error rate
                        issues.append(f"High error rate: {metrics.error_rate:.2%}")
                    if metrics.average_response_time_ms > 5000:  # 5 second response time
                        issues.append(f"Slow response time: {metrics.average_response_time_ms:.0f}ms")
                
                if issues:
                    model_health["issues"] = issues
                    health_status["registry"]["models_with_issues"] += 1
                
                health_status["models"][model_id] = model_health
        
        return health_status
    
    def requests_success_rate(self, model_id: str) -> float:
        """Calculate success rate for a model"""
        
        metrics = self.metrics.get(model_id)
        if not metrics or metrics.requests_total == 0:
            return 1.0
        
        return metrics.requests_successful / metrics.requests_total
    
    def get_usage_statistics(
        self, 
        model_id: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Get usage statistics for billing and analytics"""
        
        if start_date is None:
            start_date = datetime.utcnow() - timedelta(days=30)  # Last 30 days
        
        if end_date is None:
            end_date = datetime.utcnow()
        
        models_to_analyze = [model_id] if model_id else list(self.models.keys())
        usage_stats = {}
        
        for model_id in models_to_analyze:
            metrics = self.metrics.get(model_id)
            model_config = self.models.get(model_id)
            
            if metrics:
                # Calculate tokens processed in period (simplified)
                tokens_in_period = metrics.tokens_processed_total
                
                # Calculate cost estimate
                model_pricing = model_config.pricing
                input_cost = (tokens_in_period / 1000) * model_pricing.input_token_price
                output_cost = (tokens_in_period / 1000) * model_pricing.output_token_price
                
                usage_stats[model_id] = {
                    "model_name": model_config.display_name,
                    "model_version": model_config.version.version,
                    "period": {
                        "start_date": start_date.isoformat(),
                        "end_date": end_date.isoformat(),
                        "days": (end_date - start_date).days
                    },
                    "usage": {
                        "total_requests": metrics.requests_total,
                        "successful_requests": metrics.requests_successful,
                        "failed_requests": metrics.requests_failed,
                        "success_rate": self.requests_success_rate(model_id),
                        "tokens_processed": tokens_in_period,
                        "tokens_per_second": metrics.tokens_per_second,
                        "average_response_time_ms": metrics.average_response_time_ms,
                        "p95_response_time_ms": metrics.p95_response_time_ms,
                        "p99_response_time_ms": metrics.p99_response_time_ms
                    },
                    "costs": {
                        "input_cost_usd": input_cost,
                        "output_cost_usd": output_cost,
                        "total_cost_usd": input_cost + output_cost,
                        "currency": model_pricing.currency,
                        "billing_unit": model_pricing.billing_unit
                    },
                    "limits": {
                        "max_tokens": model_config.limits.max_tokens,
                        "rate_limit_per_minute": model_config.limits.rate_limit_per_minute,
                        "rate_limit_per_hour": model_config.limits.rate_limit_per_hour,
                        "concurrent_requests": model_config.limits.concurrent_requests
                    }
                }
            else:
                usage_stats[model_id] = {
                    "model_name": model_config.display_name,
                    "model_version": model_config.version.version,
                    "period": {
                        "start_date": start_date.isoformat(),
                        "end_date": end_date.isoformat(),
                        "days": (end_date - start_date).days
                    },
                    "usage": {"no_data": True},
                    "costs": {"no_data": True},
                    "limits": {
                        "max_tokens": model_config.limits.max_tokens,
                        "rate_limit_per_minute": model_config.limits.rate_limit_per_minute,
                        "rate_limit_per_hour": model_config.limits.rate_limit_per_hour,
                        "concurrent_requests": model_config.limits.concurrent_requests
                    }
                }
        
        return usage_stats
    
    def export_metrics_report(self, format: str = "json") -> str:
        """Export comprehensive metrics report"""
        
        report = {
            "generated_at": datetime.utcnow().isoformat(),
            "registry_version": "2.0.0",
            "models": {},
            "health_status": self.get_health_status(),
            "usage_statistics": self.get_usage_statistics()
        }
        
        # Add model details
        for model_id, config in self.models.items():
            report["models"][model_id] = {
                "configuration": config.__dict__,
                "metrics": self.get_model_metrics(model_id).__dict__ if model_id in self.metrics else None
            }
        
        if format.lower() == "json":
            return json.dumps(report, indent=2, default=str)
        else:
            # Could add CSV, XML formats here
            return json.dumps(report, indent=2, default=str)


# Global instance for the application
enhanced_model_registry = EnhancedModelRegistry()