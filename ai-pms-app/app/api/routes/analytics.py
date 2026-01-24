"""
Advanced Analytics API Routes
FastAPI endpoints for ML-powered hotel analytics and predictive insights
"""
from fastapi import APIRouter, HTTPException, Query, Body
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging

from ...analytics.analytics_engine import AdvancedAnalyticsEngine
from ...knowledge_graph.graphiti_manager import GraphitiManager
from ...knowledge_graph.graphiti_client import GraphitiConfig
from ...knowledge_graph.graphiti_cache import GraphitiCacheManager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/analytics", tags=["advanced-analytics"])

# Global analytics engine instance
analytics_engine: Optional[AdvancedAnalyticsEngine] = None


async def get_analytics_engine() -> AdvancedAnalyticsEngine:
    """Get or initialize analytics engine"""
    global analytics_engine
    
    if analytics_engine is None:
        try:
            # Initialize components
            config = GraphitiConfig()
            graphiti_manager = GraphitiManager(config)
            cache_manager = GraphitiCacheManager(config)
            
            await graphiti_manager.initialize()
            await cache_manager.initialize()
            
            # Initialize analytics engine
            analytics_engine = AdvancedAnalyticsEngine(graphiti_manager, cache_manager)
            await analytics_engine.initialize()
            
            logger.info("Analytics engine initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize analytics engine: {e}")
            raise HTTPException(status_code=500, detail="Analytics engine unavailable")
    
    return analytics_engine


@router.get("/health")
async def analytics_health():
    """Health check for analytics service"""
    try:
        engine = await get_analytics_engine()
        
        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "models_loaded": len([m for m in [engine.guest_behavior_model, 
                      engine.demand_forecaster, engine.anomaly_detector] 
                      if m.model is not None]),
            "cache_status": "active",
            "version": "1.0.0"
        }
        
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Analytics unhealthy: {e}")


@router.post("/guest-behavior/analyze")
async def analyze_guest_behavior(
    guest_ids: Optional[List[str]] = Body(None, description="List of guest IDs to analyze"),
    prediction_horizon: int = Body(30, description="Prediction horizon in days")
):
    """
    Analyze guest behavior and predict future patterns
    
    - **guest_ids**: Optional list of specific guest IDs to analyze
    - **prediction_horizon**: Number of days to predict ahead
    """
    try:
        engine = await get_analytics_engine()
        
        result = await engine.analyze_guest_behavior(
            guest_ids=guest_ids,
            prediction_horizon=prediction_horizon
        )
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return {
            "success": True,
            "data": result,
            "message": f"Analyzed behavior for {result.get('total_guests_analyzed', 0)} guests"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Guest behavior analysis failed: {e}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {e}")


@router.post("/demand/forecast")
async def forecast_demand(
    forecast_days: int = Body(30, description="Number of days to forecast"),
    room_types: Optional[List[str]] = Body(None, description="Specific room types to forecast")
):
    """
    Forecast hotel demand and occupancy
    
    - **forecast_days**: Number of future days to forecast (1-90)
    - **room_types**: Optional specific room types to focus on
    """
    try:
        if forecast_days < 1 or forecast_days > 90:
            raise HTTPException(status_code=400, detail="Forecast days must be between 1 and 90")
        
        engine = await get_analytics_engine()
        
        result = await engine.forecast_demand(
            forecast_days=forecast_days,
            room_types=room_types
        )
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return {
            "success": True,
            "data": result,
            "message": f"Generated {forecast_days}-day demand forecast"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Demand forecasting failed: {e}")
        raise HTTPException(status_code=500, detail=f"Forecasting failed: {e}")


@router.post("/anomalies/detect")
async def detect_anomalies(
    time_period_days: int = Body(7, description="Time period in days to analyze"),
    anomaly_threshold: float = Body(0.7, description="Anomaly detection threshold (0.0-1.0)")
):
    """
    Detect anomalies in hotel operations
    
    - **time_period_days**: Number of past days to analyze (1-30)
    - **anomaly_threshold**: Sensitivity threshold for anomaly detection
    """
    try:
        if time_period_days < 1 or time_period_days > 30:
            raise HTTPException(status_code=400, detail="Time period must be between 1 and 30 days")
        
        if anomaly_threshold < 0.0 or anomaly_threshold > 1.0:
            raise HTTPException(status_code=400, detail="Anomaly threshold must be between 0.0 and 1.0")
        
        engine = await get_analytics_engine()
        
        result = await engine.detect_anomalies(
            time_period_days=time_period_days,
            anomaly_threshold=anomaly_threshold
        )
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return {
            "success": True,
            "data": result,
            "message": f"Analyzed {time_period_days} days for anomalies"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Anomaly detection failed: {e}")
        raise HTTPException(status_code=500, detail=f"Anomaly detection failed: {e}")


@router.post("/recommendations/personalized")
async def get_personalized_recommendations(
    guest_id: str = Body(..., description="Guest ID for recommendations"),
    recommendation_type: str = Body("general", description="Type of recommendations"),
    num_recommendations: int = Body(10, description="Number of recommendations to return")
):
    """
    Get personalized recommendations for a guest
    
    - **guest_id**: Unique guest identifier
    - **recommendation_type**: Type of recommendations (general, dining, activities, services)
    - **num_recommendations**: Number of recommendations to generate (1-20)
    """
    try:
        if not guest_id or guest_id.strip() == "":
            raise HTTPException(status_code=400, detail="Guest ID is required")
        
        if num_recommendations < 1 or num_recommendations > 20:
            raise HTTPException(status_code=400, detail="Number of recommendations must be between 1 and 20")
        
        engine = await get_analytics_engine()
        
        result = await engine.get_personalized_recommendations(
            guest_id=guest_id,
            recommendation_type=recommendation_type,
            num_recommendations=num_recommendations
        )
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return {
            "success": True,
            "data": result,
            "message": f"Generated {result.get('total_recommendations', 0)} personalized recommendations"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Personalized recommendations failed: {e}")
        raise HTTPException(status_code=500, detail=f"Recommendations failed: {e}")


# REMOVED: Dashboard real-time analytics endpoint
# @router.get("/dashboard/real-time")
# async def get_real_time_analytics(...
# This endpoint was removed as part of web UI cleanup
# Real-time analytics should be handled via SSE streaming instead


# REMOVED: Models status dashboard endpoint
# @router.get("/models/status")
# async def get_models_status():
#     """Get status of all ML models"""
#     # This endpoint was removed as part of web UI cleanup
#     # Model status should be handled via system info endpoint

# REMOVED: Insights summary dashboard endpoint  
# @router.get("/insights/summary")
# async def get_insights_summary(...
#     """Get comprehensive insights summary"""
#     # This endpoint was removed as part of web UI cleanup
#     # Insights should be handled via basic analytics or SSE streaming

# Keep only essential analytics (no dashboard-specific endpoints)
@router.get("/models/status")
async def get_basic_models_status():
    """Get basic model status (non-dashboard)"""
    try:
        return {
            "status": "success", 
            "models": {
                "guest_behavior": {"status": "available", "name": "GuestBehaviorModel"},
                "demand_forecaster": {"status": "available", "name": "DemandForecaster"},
                "anomaly_detector": {"status": "available", "name": "AnomalyDetector"}
            }, 
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        return {"status": "error", "error": str(e)}


# Error handlers
@router.exception_handler(ValueError)
async def value_error_handler(request, exc):
    """Handle ValueError exceptions"""
    logger.error(f"Value error in analytics: {exc}")
    raise HTTPException(status_code=400, detail=str(exc))


@router.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle general exceptions"""
    logger.error(f"Unexpected error in analytics: {exc}")
    raise HTTPException(status_code=500, detail="Internal server error")