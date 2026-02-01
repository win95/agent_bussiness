"""
Enhanced Model Information Endpoints for OpenAI v1 API
Advanced model management with detailed information, capabilities, and metadata
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from fastapi import APIRouter, HTTPException, Query, Path
from pydantic import BaseModel, Field

from api.models.model_registry import enhanced_model_registry
from api.analytics.performance import performance_analytics
from api.monitoring.health import model_health_monitor
from core.config import settings

logger = logging.getLogger(__name__)

# Create router for model management endpoints
model_router = APIRouter(prefix="/v1/models", tags=["Model Management"])


class ModelCapabilitiesResponse(BaseModel):
    """Model capabilities response"""
    id: str
    object: str = "model"
    created: int
    owned_by: str
    capabilities: List[str]
    limits: Dict[str, Any]
    pricing: Dict[str, Any]
    performance: Dict[str, Any]
    health: Dict[str, Any]
    metadata: Dict[str, Any]


class ModelVersionHistory(BaseModel):
    """Model version history entry"""
    version: str
    release_date: str
    changelog: List[str]
    is_stable: bool
    deprecation_date: Optional[str] = None
    migration_notes: Optional[str] = None
    breaking_changes: List[str] = []
    new_features: List[str] = []


class ModelComparisonRequest(BaseModel):
    """Request for model comparison"""
    models: List[str]
    include_capabilities: bool = True
    include_performance: bool = True
    include_pricing: bool = True
    include_health: bool = True


class ModelComparison(BaseModel):
    """Model comparison results"""
    comparison_id: str
    timestamp: str
    models: List[Dict[str, Any]]
    winner: Optional[str] = None
    recommendation: str
    scoring_criteria: Dict[str, Any]


class ModelUpdateRequest(BaseModel):
    """Request for model update"""
    model_id: str
    display_name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    capabilities: Optional[List[str]] = None
    limits: Optional[Dict[str, Any]] = None
    pricing: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None


class ModelUpdateResponse(BaseModel):
    """Model update response"""
    success: bool
    message: str
    model_id: str
    updated_fields: List[str]


class ModelMetricsRequest(BaseModel):
    """Request for model metrics"""
    model_id: str
    time_range: str = Query("24h", regex="^(1h|24h|7d|30d)$")
    include_predictions: bool = False


class ModelMetricsResponse(BaseModel):
    """Model metrics response"""
    model_id: str
    time_range: str
    timestamp: str
    metrics: Dict[str, Any]
    performance_trends: Dict[str, Any]
    predictions: Optional[Dict[str, Any]] = None


@model_router.get("/capabilities/{model_id}", response_model=ModelCapabilitiesResponse)
async def get_model_capabilities(model_id: str):
    """Get detailed model capabilities"""
    
    try:
        model_config = enhanced_model_registry.models.get(model_id)
        if not model_config:
            raise HTTPException(status_code=404, detail=f"Model '{model_id}' not found")
        
        # Get performance metrics
        perf_metrics = performance_analytics.get_model_performance(model_id)
        health_status = model_health_monitor.get_health_status(model_id)
        
        # Determine capabilities
        capabilities = [
            cap.value for cap in model_config.capabilities
        ] if model_config else []
        
        return ModelCapabilitiesResponse(
            id=model_id,
            object="model",
            created=int(model_config.created_at.timestamp()),
            owned_by=model_config.provider,
            capabilities=capabilities,
            limits={
                "max_tokens": model_config.limits.max_tokens,
                "max_completion_tokens": model_config.limits.max_completion_tokens,
                "max_context_length": model_config.limits.max_context_length,
                "rate_limit_per_minute": model_config.limits.rate_limit_per_minute,
                "rate_limit_per_hour": model_config.limits.rate_limit_per_hour,
                "concurrent_requests": model_config.limits.concurrent_requests
            },
            pricing={
                "input_token_price": model_config.pricing.input_token_price,
                "output_token_price": model_config.pricing.output_token_price,
                "function_call_price": model_config.pricing.function_call_price,
                "billing_unit": model_config.pricing.billing_unit,
                "currency": model_config.pricing.currency
            } if model_config.pricing else {},
            performance=perf_metrics if isinstance(perf_metrics, dict) else {},
            health=health_status if isinstance(health_status, dict) else {},
            metadata={
                "model_family": model_config.metadata.get("model_family", "hotel-ai"),
                "architecture": model_config.metadata.get("architecture", "hotel_workflow_integration"),
                "training_data": model_config.metadata.get("training_data", "hotel_operations"),
                "version": model_config.version.version,
                "tags": model_config.tags,
                "system_requirements": model_config.system_requirements,
                "deployment": model_config.deployment,
                "integration_endpoints": model_config.integration_endpoints
            }
        )
        
    except Exception as e:
        logger.error(f"Error getting model capabilities: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error")


@model_router.get("/compare", response_model=ModelComparison)
async def compare_models(request: ModelComparisonRequest):
    """Compare multiple models"""
    
    try:
        comparison_results = []
        model_configs = {}
        
        for model_id in request.models:
            config = enhanced_model_registry.models.get(model_id)
            if config:
                model_configs[model_id] = config
        
        if len(model_configs) < 2:
            raise HTTPException(status_code=400, detail="At least 2 models required for comparison")
        
        model_ids = list(model_configs.keys())
        
        # Generate comparison
        comparison_id = f"comp_{int(datetime.utcnow().timestamp())}"
        
        # Simple scoring algorithm
        scored_models = []
        for model_id, config in model_configs.items():
            score = 0
            
            # Performance score (0-100)
            if request.include_performance:
                perf_metrics = performance_analytics.get_model_performance(model_id)
                if isinstance(perf_metrics, dict):
                    # Score based on response time (lower is better)
                    response_time_score = max(0, 100 - int(perf_metrics.get("average_response_time_ms", 2000) / 20))
                    score += response_time_score
                    
                    # Score based on success rate
                    success_rate = perf_metrics.get("success_rate_percent", 100)
                    if success_rate >= 95:
                        score += 20  # Excellent reliability
                    elif success_rate >= 90:
                        score += 15  # Good reliability
                    elif success_rate >= 80:
                        score += 10  # Fair reliability
            
            # Capabilities score
            if request.include_capabilities:
                capability_count = len(config.capabilities)
                high_value_caps = ["function_calling", "streaming", "json_mode", "reasoning"]
                high_value_count = sum(1 for cap in config.capabilities if cap in high_value_caps)
                capabilities_score = (high_value_count / len(config.capabilities)) * 20
            
            # Pricing score (lower cost is better, but with reasonable floor)
            if request.include_pricing and config.pricing:
                cost_per_1k = config.pricing.input_token_price + config.pricing.output_token_price
                # Normalize to score (lower cost = higher score, but with reasonable limits)
                if cost_per_1k <= 0.001:
                    score += 30  # Very cheap
                elif cost_per_1k <= 0.005:
                    score += 25  # Cheap
                elif cost_per_1k <= 0.01:
                    score += 15  # Moderate
                else:
                    score += 5  # Expensive but functional
            
            scored_models.append({
                "model_id": model_id,
                "score": score,
                "config": config.__dict__
            })
        
        # Sort by score
        scored_models.sort(key=lambda x: x["score"], reverse=True)
        
        # Determine winner
        winner = scored_models[0]["model_id"] if scored_models else None
        recommendation = f"Recommended: {winner}" if winner else "No clear recommendation"
        
        comparison = ModelComparison(
            comparison_id=comparison_id,
            timestamp=datetime.utcnow().isoformat(),
            models=scored_models,
            winner=winner,
            recommendation=recommendation,
            scoring_criteria={
                "performance": 40,
                "capabilities": 20,
                "pricing": 30,
                "overall": "weighted_score"
            }
        )
        
        return comparison
        
    except Exception as e:
        logger.error(f"Error comparing models: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@model_router.put("/models/{model_id}", response_model=ModelUpdateResponse)
async def update_model(model_id: str, request: ModelUpdateRequest):
    """Update model configuration"""
    
    try:
        model_config = enhanced_model_registry.models.get(model_id)
        if not model_config:
            raise HTTPException(status_code=404, detail=f"Model '{model_id}' not found")
        
        updated_fields = []
        
        # Update fields if provided
        if request.display_name:
            model_config.display_name = request.display_name
            updated_fields.append("display_name")
        
        if request.description:
            model_config.description = request.description
            updated_fields.append("description")
        
        if request.status:
            # Validate status
            valid_statuses = ["available", "deprecated", "maintenance", "unavailable"]
            if request.status not in valid_statuses:
                raise HTTPException(status_code=400, detail=f"Invalid status: {request.status}")
            model_config.status.value = request.status
            updated_fields.append("status")
        
        if request.capabilities:
            # Validate capabilities
            valid_capabilities = [
                "chat_completions", "function_calling", "streaming", 
                "json_mode", "reasoning", "multimodal"
            ]
            for cap in request.capabilities:
                if cap not in valid_capabilities:
                    raise HTTPException(status_code=400, detail=f"Invalid capability: {cap}")
            
            # Update capabilities (ensure no duplicates)
            new_capabilities = list(set(request.capabilities + list(model_config.capabilities)))
            model_config.capabilities = new_capabilities
            updated_fields.append("capabilities")
        
        if request.limits:
            # Validate limits
            for key, value in request.limits.items():
                if key in ["max_tokens", "max_completion_tokens", "max_context_length"] and value < 1:
                    raise HTTPException(status_code=400, detail=f"Invalid limit for {key}: {value}")
            
            model_config.limits.update(request.limits)
            updated_fields.append("limits")
        
        if request.pricing:
            # Validate pricing
            required_fields = ["input_token_price", "output_token_price"]
            for field in required_fields:
                if field not in request.pricing or request.pricing[field] is None:
                    raise HTTPException(status_code=400, detail=f"Required pricing field missing: {field}")
                if request.pricing[field] < 0:
                    raise HTTPException(status_code=400, detail=f"Pricing {field} must be positive: {request.pricing[field]}")
            
            model_config.pricing.update(request.pricing)
            updated_fields.append("pricing")
        
        if request.metadata:
            model_config.metadata.update(request.metadata)
            updated_fields.append("metadata")
        
        # Update timestamp
        model_config.updated_at = datetime.utcnow()
        
        return ModelUpdateResponse(
            success=True,
            message=f"Model {model_id} updated successfully",
            model_id=model_id,
            updated_fields=updated_fields
        )
        
    except Exception as e:
        logger.error(f"Error updating model {model_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@model_router.get("/{model_id}/history", response_model=List[ModelVersionHistory])
async def get_model_history(model_id: str):
    """Get model version history"""
    
    try:
        model_config = enhanced_model_registry.models.get(model_id)
        if not model_config:
            raise HTTPException(status_code=404, detail=f"Model '{model_id}' not found")
        
        # Create history from version information
        history = [
            ModelVersionHistory(
                version=model_config.version.version,
                release_date=model_config.version.release_date.isoformat(),
                changelog=model_config.version.changelog,
                is_stable=model_config.version.is_stable,
                deprecation_date=model_config.version.deprecation_date.isoformat() if model_config.version.deprecation_date else None,
                migration_notes=model_config.version.migration_notes,
                breaking_changes=[],  # Would need to track this
                new_features=[]  # Would need to track this
            )
        ]
        
        return history
        
    except Exception as e:
        logger.error(f"Error getting model history for {model_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@model_router.get("/{model_id}/metrics", response_model=ModelMetricsResponse)
async def get_model_metrics(model_id: str, request: ModelMetricsRequest):
    """Get detailed model metrics"""
    
    try:
        model_config = enhanced_model_registry.models.get(model_id)
        if not model_config:
            raise HTTPException(status_code=404, detail=f"Model '{model_id}' not found")
        
        # Get metrics from performance analytics
        perf_metrics = performance_analytics.get_model_performance(model_id)
        
        if isinstance(perf_metrics, dict):
            # Calculate trends
            response_times = [req.response_time_ms for req in perf_metrics.get("response_times", [])]
            
            trends = {
                "response_time_trend": "stable",  # Simplified trend calculation
                "success_rate_trend": "improving" if perf_metrics.get("success_rate_percent", 0) < 95 else "stable",
                "error_rate_trend": "decreasing" if perf_metrics.get("error_rate_percent", 0) < 5 else "stable"
            }
        else:
            trends = {}
        
        return ModelMetricsResponse(
            model_id=model_id,
            time_range=request.time_range,
            timestamp=datetime.utcnow().isoformat(),
            metrics=perf_metrics if isinstance(perf_metrics, dict) else {},
            performance_trends=trends,
            predictions={}  # Not implemented yet
        )
        
    except Exception as e:
        logger.error(f"Error getting model metrics for {model_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@model_router.get("/registry", response_model=Dict[str, Any])
async def get_model_registry():
    """Get complete model registry information"""
    
    try:
        registry_info = {
            "timestamp": datetime.utcnow().isoformat(),
            "version": "2.0.0",
            "total_models": len(enhanced_model_registry.models),
            "available_models": len([
                m for m in enhanced_model_registry.models.values() 
                if m.status.value == "available"
            ]),
            "models": {}
        }
        
        for model_id, config in enhanced_model_registry.models.items():
            perf_metrics = performance_analytics.get_model_performance(model_id)
            health_status = model_health_monitor.get_health_status(model_id)
            
            registry_info["models"][model_id] = {
                "id": model_id,
                "name": config.display_name,
                "status": config.status.value,
                "version": config.version.version,
                "capabilities": [cap.value for cap in config.capabilities],
                "created_at": config.created_at.isoformat(),
                "updated_at": config.updated_at.isoformat()
                "tags": config.tags,
                "performance": perf_metrics if isinstance(perf_metrics, dict) else {},
                "health": health_status if isinstance(health_status, dict) else {},
                "limits": {
                    "max_tokens": config.limits.max_tokens,
                    "rate_limit_per_minute": config.limits.rate_limit_per_minute,
                    "concurrent_requests": config.limits.concurrent_requests
                },
                "pricing": config.pricing.__dict__ if config.pricing else {},
                "metadata": config.metadata
            }
        }
        
        return registry_info
        
    except Exception as e:
        logger.error(f"Error getting model registry: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@model_router.get("/{model_id}/health", response_model=Dict[str, Any])
async def get_model_health(model_id: str):
    """Get model health status"""
    
    try:
        health_data = model_health_monitor.get_health_status(model_id)
        
        return {
            "model_id": model_id,
            "timestamp": health_data["timestamp"],
            "overall_status": health_data.get("overall_status", "unknown"),
            "checks": health_data.get("models", {}).get(model_id, {}),
            "recommendations": model_health_monitor.get_system_recommendations(),
            "last_health_check": health_data["models", {}).get(model_id, {}).get("timestamp"),
            "uptime_percentage": health_data["system_metrics"].get("uptime_percentage", 100.0)
        }
        
    except Exception as e:
        logger.error(f"Error getting model health for {model_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@model_router.post("/{model_id}/force-check", response_model=Dict[str, Any])
async def force_model_health_check(model_id: str):
    """Force immediate health check for a model"""
    
    try:
        result = model_health_monitor.force_health_check(model_id)
        
        return result
        
    except Exception as e:
        logger.error(f"Error forcing health check for {model_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@model_router.get("/{model_id}/alerts", response_model=Dict[str, Any])
async def get_model_alerts(model_id: Optional[str] = None):
    """Get active alerts for a model"""
    
    try:
        all_alerts = model_health_monitor.active_alerts
        
        if model_id:
            model_alerts = {
                alert_id: alert_id 
                for alert_id, alert in all_alerts.items() 
                if alert.model_id == model_id
            }
        else:
            model_alerts = {
                alert_id: alert_id 
                for alert_id, alert in all_alerts.items() 
                if not alert.model_id
            }
        
        return {
            "model_id": model_id,
            "timestamp": datetime.utcnow().isoformat(),
            "total_active_alerts": len(model_alerts),
            "alerts": model_alerts,
            "alert_types": list(set(alert.alert_type.value for alert in model_alerts.values())),
            "severity_distribution": {
                "critical": len([a for a in model_alerts.values() if a.severity == "critical"]),
                "warning": len([a for a in model_alerts.values() if a.severity == "warning"]),
                "info": len([a for a in model_alerts.values() if a.severity == "info"])
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting model alerts: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")