"""
Advanced Analytics API Routes
FastAPI endpoints for ML-powered hotel analytics and predictive insights
"""
from fastapi import APIRouter, HTTPException, Query, Body
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging
import numpy as np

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


@router.get("/dashboard/real-time")
async def get_real_time_analytics(
    metrics: Optional[List[str]] = Query(None, description="Specific metrics to retrieve")
):
    """
    Get real-time analytics dashboard data
    
    - **metrics**: Optional list of specific metrics to retrieve
    """
    try:
        engine = await get_analytics_engine()
        
        result = await engine.get_real_time_analytics(metrics=metrics)
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return {
            "success": True,
            "data": result,
            "message": "Real-time analytics dashboard data retrieved"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Real-time analytics failed: {e}")
        raise HTTPException(status_code=500, detail=f"Dashboard data retrieval failed: {e}")


@router.get("/models/status")
async def get_models_status():
    """Get status of all ML models"""
    try:
        engine = await get_analytics_engine()
        
        models_status = {
            "guest_behavior_predictor": {
                "name": engine.guest_behavior_model.name,
                "version": engine.guest_behavior_model.version,
                "last_trained": engine.guest_behavior_model.last_trained,
                "is_trained": engine.guest_behavior_model.model is not None,
                "feature_importance": engine.guest_behavior_model.feature_importance
            },
            "demand_forecaster": {
                "name": engine.demand_forecaster.name,
                "version": engine.demand_forecaster.version,
                "last_trained": engine.demand_forecaster.last_trained,
                "is_trained": engine.demand_forecaster.model is not None,
                "feature_importance": engine.demand_forecaster.feature_importance
            },
            "anomaly_detector": {
                "name": engine.anomaly_detector.name,
                "version": engine.anomaly_detector.version,
                "last_trained": engine.anomaly_detector.last_trained,
                "is_trained": engine.anomaly_detector.model is not None,
                "feature_importance": engine.anomaly_detector.feature_importance
            },
            "recommendation_engine": {
                "name": "MLRecommendationEngine",
                "version": "1.0.0",
                "is_trained": engine.recommendation_engine.content_matrix is not None,
                "items_indexed": engine.recommendation_engine.content_matrix.shape[0] if engine.recommendation_engine.content_matrix is not None else 0
            }
        }
        
        return {
            "success": True,
            "data": models_status,
            "message": "ML models status retrieved"
        }
        
    except Exception as e:
        logger.error(f"Models status retrieval failed: {e}")
        raise HTTPException(status_code=500, detail=f"Status retrieval failed: {e}")


@router.post("/models/retrain")
async def retrain_models(
    model_types: Optional[List[str]] = Body(None, description="Types of models to retrain")
):
    """
    Retrain ML models with latest data
    
    - **model_types**: Optional list of model types to retrain
                      Options: ["guest_behavior", "demand_forecast", "anomaly_detection", "recommendations"]
    """
    try:
        engine = await get_analytics_engine()
        
        if not model_types:
            model_types = ["guest_behavior", "demand_forecast", "anomaly_detection", "recommendations"]
        
        retrain_results = {
            "timestamp": datetime.utcnow().isoformat(),
            "models_retrained": [],
            "errors": []
        }
        
        for model_type in model_types:
            try:
                if model_type == "guest_behavior":
                    # Retrain guest behavior model
                    guest_data = await engine._get_guest_analytics_data()
                    if len(guest_data) > 0:
                        X, feature_names = await engine.guest_behavior_model.prepare_features(guest_data)
                        y = np.array([1 if g.get('total_stays', 0) > 5 else 0 for g in guest_data])
                        await engine.guest_behavior_model.train(X, y, feature_names)
                        retrain_results["models_retrained"].append("guest_behavior")
                    
                elif model_type == "demand_forecast":
                    # Retrain demand forecast model
                    historical_data = await engine._get_historical_demand_data()
                    if len(historical_data) > 30:
                        X, feature_names = await engine.demand_forecaster.prepare_features(historical_data)
                        y = np.array([record.get('occupancy_rate', 0) for record in historical_data])
                        await engine.demand_forecaster.train(X, y, feature_names)
                        retrain_results["models_retrained"].append("demand_forecast")
                    
                elif model_type == "anomaly_detection":
                    # Retrain anomaly detection model
                    operational_data = await engine._get_operational_data(30)
                    if len(operational_data) > 5:
                        X, feature_names = await engine.anomaly_detector.prepare_features(operational_data)
                        await engine.anomaly_detector.train(X, [], feature_names)
                        retrain_results["models_retrained"].append("anomaly_detection")
                    
                elif model_type == "recommendations":
                    # Retrain recommendation model
                    recommendation_data = await engine._get_recommendation_data("general")
                    if len(recommendation_data) > 0:
                        await engine.recommendation_engine.train_content_model(recommendation_data)
                        retrain_results["models_retrained"].append("recommendations")
                
            except Exception as e:
                retrain_results["errors"].append({
                    "model": model_type,
                    "error": str(e)
                })
        
        # Save updated models
        await engine.save_models()
        
        return {
            "success": len(retrain_results["errors"]) == 0,
            "data": retrain_results,
            "message": f"Retrained {len(retrain_results['models_retrained'])} models"
        }
        
    except Exception as e:
        logger.error(f"Model retraining failed: {e}")
        raise HTTPException(status_code=500, detail=f"Retraining failed: {e}")


@router.get("/insights/summary")
async def get_insights_summary(
    time_period_days: int = Query(7, description="Time period for insights"),
    insight_types: Optional[List[str]] = Query(None, description="Types of insights to generate")
):
    """
    Get comprehensive insights summary
    
    - **time_period_days**: Time period in days for analysis
    - **insight_types**: Types of insights (guest_behavior, demand, anomalies, performance)
    """
    try:
        if not insight_types:
            insight_types = ["guest_behavior", "demand", "anomalies", "performance"]
        
        engine = await get_analytics_engine()
        
        insights_summary = {
            "timestamp": datetime.utcnow().isoformat(),
            "time_period_days": time_period_days,
            "insights": {}
        }
        
        # Get guest behavior insights
        if "guest_behavior" in insight_types:
            guest_analysis = await engine.analyze_guest_behavior(prediction_horizon=30)
            if "insights" in guest_analysis:
                insights_summary["insights"]["guest_behavior"] = guest_analysis["insights"]
        
        # Get demand insights
        if "demand" in insight_types:
            demand_forecast = await engine.forecast_demand(forecast_days=30)
            if "insights" in demand_forecast:
                insights_summary["insights"]["demand"] = demand_forecast["insights"]
        
        # Get anomaly insights
        if "anomalies" in insight_types:
            anomaly_detection = await engine.detect_anomalies(time_period_days=time_period_days)
            if "insights" in anomaly_detection:
                insights_summary["insights"]["anomalies"] = anomaly_detection["insights"]
        
        # Get performance insights
        if "performance" in insight_types:
            performance = await engine.get_real_time_analytics()
            if "performance_metrics" in performance:
                insights_summary["insights"]["performance"] = performance["performance_metrics"]
        
        return {
            "success": True,
            "data": insights_summary,
            "message": f"Generated insights for {len(insights_summary['insights'])} categories"
        }
        
    except Exception as e:
        logger.error(f"Insights summary failed: {e}")
        raise HTTPException(status_code=500, detail=f"Insights generation failed: {e}")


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