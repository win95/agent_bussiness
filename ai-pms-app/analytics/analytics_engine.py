"""
Advanced Analytics Engine
Orchestrates ML models and provides predictive insights for hotel operations
"""
import asyncio
import json
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import logging
from pathlib import Path

from .ml_models import (
    GuestBehaviorPredictor, DemandForecaster, AnomalyDetector,
    MLRecommendationEngine, PredictionResult, AnomalyScore
)
from ..knowledge_graph.graphiti_manager import GraphitiManager
from ..knowledge_graph.graphiti_client import GraphitiConfig
from ..knowledge_graph.graphiti_cache import GraphitiCacheManager

logger = logging.getLogger(__name__)


class AdvancedAnalyticsEngine:
    """
    Advanced analytics engine for hotel operations
    Integrates ML models with knowledge graph for predictive insights
    """
    
    def __init__(self, graphiti_manager: GraphitiManager, cache_manager: GraphitiCacheManager):
        self.graphiti_manager = graphiti_manager
        self.cache_manager = cache_manager
        
        # Initialize ML models
        self.guest_behavior_model = GuestBehaviorPredictor()
        self.demand_forecaster = DemandForecaster()
        self.anomaly_detector = AnomalyDetector()
        self.recommendation_engine = MLRecommendationEngine()
        
        # Model storage paths
        self.models_dir = Path("models")
        self.models_dir.mkdir(exist_ok=True)
        
        # Analytics cache
        self.analytics_cache = {}
        self.cache_ttl = 3600  # 1 hour
        
        self._initialized = False
    
    async def initialize(self):
        """Initialize analytics engine and load models"""
        try:
            # Try to load existing models
            await self._load_models()
            
            # Initialize training data
            await self._prepare_training_data()
            
            self._initialized = True
            logger.info("Advanced Analytics Engine initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize analytics engine: {e}")
            raise
    
    async def _load_models(self):
        """Load pre-trained models if available"""
        try:
            await self.guest_behavior_model.load_model(
                str(self.models_dir / "guest_behavior_model.joblib")
            )
            
            await self.demand_forecaster.load_model(
                str(self.models_dir / "demand_forecaster_model.joblib")
            )
            
            await self.anomaly_detector.load_model(
                str(self.models_dir / "anomaly_detector_model.joblib")
            )
            
            logger.info("ML models loaded successfully")
            
        except Exception as e:
            logger.warning(f"Could not load models (will train new ones): {e}")
    
    async def _prepare_training_data(self):
        """Prepare training data from knowledge graph"""
        try:
            # This would normally fetch historical data
            # For now, use sample data
            logger.info("Training data preparation completed")
        except Exception as e:
            logger.error(f"Failed to prepare training data: {e}")
    
    async def analyze_guest_behavior(
        self,
        guest_ids: List[str] = None,
        prediction_horizon: int = 30
    ) -> Dict[str, Any]:
        """Analyze and predict guest behavior patterns"""
        try:
            cache_key = f"guest_behavior_analysis_{prediction_horizon}_{len(guest_ids or [])}"
            
            # Check cache
            cached_result = await self.cache_manager.get(cache_key)
            if cached_result:
                return cached_result
            
            # Get guest data from knowledge graph
            guest_data = await self._get_guest_analytics_data(guest_ids)
            
            if not guest_data:
                return {"error": "No guest data available"}
            
            # Prepare features
            X, feature_names = await self.guest_behavior_model.prepare_features(guest_data)
            
            # Make predictions
            predictions = await self.guest_behavior_model.predict(X, feature_names)
            
            # Analyze patterns
            analysis = {
                "timestamp": datetime.utcnow().isoformat(),
                "prediction_horizon_days": prediction_horizon,
                "total_guests_analyzed": len(guest_data),
                "predictions": [],
                "insights": {},
                "recommendations": []
            }
            
            # Process predictions
            for i, (guest, prediction) in enumerate(zip(guest_data, predictions)):
                guest_id = guest.get('id')
                
                pred_analysis = {
                    "guest_id": guest_id,
                    "guest_name": guest.get('name'),
                    "predicted_behavior": prediction.prediction,
                    "confidence": prediction.confidence,
                    "key_features": await self._get_top_features(
                        self.guest_behavior_model.feature_importance, 5
                    ),
                    "risk_level": self._calculate_risk_level(prediction.confidence),
                    "next_booking_probability": prediction.confidence if prediction.prediction == "will_book" else 1 - prediction.confidence
                }
                
                analysis["predictions"].append(pred_analysis)
            
            # Generate insights
            analysis["insights"] = await self._generate_guest_insights(guest_data, predictions)
            
            # Generate recommendations
            analysis["recommendations"] = await self._generate_guest_recommendations(analysis)
            
            # Cache result
            await self.cache_manager.set(cache_key, analysis, ttl=self.cache_ttl)
            
            return analysis
            
        except Exception as e:
            logger.error(f"Failed to analyze guest behavior: {e}")
            return {"error": str(e)}
    
    async def forecast_demand(
        self,
        forecast_days: int = 30,
        room_types: List[str] = None
    ) -> Dict[str, Any]:
        """Forecast hotel demand for future periods"""
        try:
            cache_key = f"demand_forecast_{forecast_days}_{len(room_types or [])}"
            
            # Check cache
            cached_result = await self.cache_manager.get(cache_key)
            if cached_result:
                return cached_result
            
            # Get historical data
            historical_data = await self._get_historical_demand_data(room_types)
            
            if len(historical_data) < 30:
                return {"error": "Insufficient historical data for forecasting"}
            
            # Prepare features
            X, feature_names = await self.demand_forecaster.prepare_features(historical_data)
            y = np.array([record.get('occupancy_rate', 0) for record in historical_data])
            
            # Train on recent data
            train_size = max(int(len(X) * 0.8), 60)
            X_train, y_train = X[-train_size:], y[-train_size:]
            
            await self.demand_forecaster.train(X_train, y_train, feature_names)
            
            # Generate future dates
            future_dates = []
            last_date = datetime.fromisoformat(historical_data[-1]['date'].replace('Z', '+00:00'))
            
            for i in range(1, forecast_days + 1):
                future_date = last_date + timedelta(days=i)
                future_dates.append({
                    'date': future_date,
                    'weekday': future_date.weekday(),
                    'month': future_date.month,
                    'day': future_date.day,
                    'dayofyear': future_date.timetuple().tm_yday,
                    'is_holiday': self._is_holiday(future_date),
                    'is_weekend': future_date.weekday() >= 5,
                    'temperature': 20,  # Would use weather API
                    'events_count': 0
                })
            
            # Prepare future features
            future_X, _ = await self.demand_forecaster.prepare_features(historical_data + future_dates)
            future_X = future_X[-forecast_days:]
            
            # Make predictions
            predictions = await self.demand_forecaster.predict(future_X, feature_names)
            
            # Process forecast
            forecast = {
                "timestamp": datetime.utcnow().isoformat(),
                "forecast_horizon_days": forecast_days,
                "historical_data_points": len(historical_data),
                "model_confidence": np.mean([p.confidence for p in predictions]),
                "predictions": [],
                "insights": {},
                "recommendations": []
            }
            
            # Process daily predictions
            for i, (date_data, prediction) in enumerate(zip(future_dates, predictions)):
                pred_analysis = {
                    "date": date_data['date'].isoformat(),
                    "predicted_occupancy_rate": prediction.prediction,
                    "confidence": prediction.confidence,
                    "revenue_forecast": prediction.prediction * self._get_average_room_rate(),
                    "risk_level": self._calculate_demand_risk(prediction.prediction, prediction.confidence),
                    "day_type": "weekend" if date_data['is_weekend'] else "weekday",
                    "is_holiday": date_data['is_holiday']
                }
                
                forecast["predictions"].append(pred_analysis)
            
            # Generate insights
            forecast["insights"] = await self._generate_demand_insights(forecast)
            
            # Generate recommendations
            forecast["recommendations"] = await self._generate_demand_recommendations(forecast)
            
            # Cache result
            await self.cache_manager.set(cache_key, forecast, ttl=self.cache_ttl)
            
            return forecast
            
        except Exception as e:
            logger.error(f"Failed to forecast demand: {e}")
            return {"error": str(e)}
    
    async def detect_anomalies(
        self,
        time_period_days: int = 7,
        anomaly_threshold: float = 0.7
    ) -> Dict[str, Any]:
        """Detect anomalies in hotel operations"""
        try:
            cache_key = f"anomaly_detection_{time_period_days}_{anomaly_threshold}"
            
            # Check cache
            cached_result = await self.cache_manager.get(cache_key)
            if cached_result:
                return cached_result
            
            # Get operational data
            operational_data = await self._get_operational_data(time_period_days)
            
            if len(operational_data) < 5:
                return {"error": "Insufficient data for anomaly detection"}
            
            # Prepare features
            X, feature_names = await self.anomaly_detector.prepare_features(operational_data)
            
            # Train model
            await self.anomaly_detector.train(X, [], feature_names)  # Unsupervised
            
            # Detect anomalies
            anomaly_scores = await self.anomaly_detector.predict(X, feature_names)
            
            # Process anomaly detection
            detection = {
                "timestamp": datetime.utcnow().isoformat(),
                "analysis_period_days": time_period_days,
                "anomaly_threshold": anomaly_threshold,
                "data_points_analyzed": len(operational_data),
                "anomalies_detected": 0,
                "anomaly_details": [],
                "insights": {},
                "recommendations": []
            }
            
            # Process anomaly scores
            for i, (data_point, anomaly_score) in enumerate(zip(operational_data, anomaly_scores)):
                if anomaly_score.is_anomaly:
                    detection["anomalies_detected"] += 1
                    
                    anomaly_detail = {
                        "date": data_point.get('date'),
                        "anomaly_score": anomaly_score.score,
                        "threshold": anomaly_score.threshold,
                        "severity": self._calculate_anomaly_severity(anomaly_score.score),
                        "affected_metrics": await self._identify_anomalous_metrics(
                            data_point, feature_names, anomaly_score.score
                        ),
                        "explanation": anomaly_score.explanation,
                        "context": {
                            "occupancy_rate": data_point.get('occupancy_rate'),
                            "staff_utilization": data_point.get('staff_utilization'),
                            "guest_satisfaction": data_point.get('guest_satisfaction')
                        }
                    }
                    
                    detection["anomaly_details"].append(anomaly_detail)
            
            # Generate insights
            detection["insights"] = await self._generate_anomaly_insights(detection)
            
            # Generate recommendations
            detection["recommendations"] = await self._generate_anomaly_recommendations(detection)
            
            # Cache result
            await self.cache_manager.set(cache_key, detection, ttl=self.cache_ttl)
            
            return detection
            
        except Exception as e:
            logger.error(f"Failed to detect anomalies: {e}")
            return {"error": str(e)}
    
    async def get_personalized_recommendations(
        self,
        guest_id: str,
        recommendation_type: str = "general",
        num_recommendations: int = 10
    ) -> Dict[str, Any]:
        """Get personalized recommendations for guests"""
        try:
            cache_key = f"recommendations_{guest_id}_{recommendation_type}_{num_recommendations}"
            
            # Check cache
            cached_result = await self.cache_manager.get(cache_key)
            if cached_result:
                return cached_result
            
            # Get guest history from knowledge graph
            guest_history = await self._get_guest_interaction_history(guest_id)
            
            # Get recommendation items
            recommendation_data = await self._get_recommendation_data(recommendation_type)
            
            # Train recommendation model if needed
            if self.recommendation_engine.content_matrix is None:
                await self.recommendation_engine.train_content_model(recommendation_data)
            
            # Get recommendations
            recommendations = await self.recommendation_engine.get_recommendations(
                guest_id, guest_history, num_recommendations
            )
            
            # Process recommendations
            recommendation_result = {
                "timestamp": datetime.utcnow().isoformat(),
                "guest_id": guest_id,
                "recommendation_type": recommendation_type,
                "total_recommendations": len(recommendations),
                "recommendations": [],
                "personalization_score": await self._calculate_personalization_score(
                    guest_history, recommendations
                ),
                "insights": {}
            }
            
            # Enrich recommendations with knowledge graph data
            for rec in recommendations:
                enriched_rec = await self._enrich_recommendation(rec, guest_id)
                recommendation_result["recommendations"].append(enriched_rec)
            
            # Generate insights
            recommendation_result["insights"] = await self._generate_recommendation_insights(
                recommendation_result
            )
            
            # Cache result
            await self.cache_manager.set(cache_key, recommendation_result, ttl=self.cache_ttl)
            
            return recommendation_result
            
        except Exception as e:
            logger.error(f"Failed to get recommendations: {e}")
            return {"error": str(e)}
    
    async def get_real_time_analytics(
        self,
        metrics: List[str] = None
    ) -> Dict[str, Any]:
        """Get real-time analytics dashboard data"""
        try:
            # Get current operational metrics
            current_metrics = await self._get_current_metrics(metrics)
            
            # Get recent predictions
            recent_predictions = await self._get_recent_predictions()
            
            # Get alert status
            active_alerts = await self._get_active_alerts()
            
            dashboard = {
                "timestamp": datetime.utcnow().isoformat(),
                "current_metrics": current_metrics,
                "recent_predictions": recent_predictions,
                "active_alerts": active_alerts,
                "system_health": await self._get_system_health(),
                "performance_metrics": await self._get_performance_metrics()
            }
            
            return dashboard
            
        except Exception as e:
            logger.error(f"Failed to get real-time analytics: {e}")
            return {"error": str(e)}
    
    # Helper methods
    async def _get_guest_analytics_data(self, guest_ids: List[str] = None) -> List[Dict]:
        """Get guest data for analytics"""
        try:
            # This would fetch from knowledge graph
            # For now, return sample data
            return [
                {
                    "id": "guest_001",
                    "name": "John Anderson",
                    "total_stays": 15,
                    "total_revenue": 12500,
                    "avg_stay_duration": 3.2,
                    "booking_frequency": 0.8,
                    "satisfaction_score": 4.6,
                    "loyalty_tier": "Platinum",
                    "preferences": ["ocean_view", "high_floor", "late_checkout"],
                    "last_visit_month": 6
                },
                {
                    "id": "guest_002", 
                    "name": "Maria Garcia",
                    "total_stays": 8,
                    "total_revenue": 5400,
                    "avg_stay_duration": 2.1,
                    "booking_frequency": 0.5,
                    "satisfaction_score": 4.2,
                    "loyalty_tier": "Gold",
                    "preferences": ["spa_access", "restaurant"],
                    "last_visit_month": 11
                }
            ]
        except Exception as e:
            logger.error(f"Failed to get guest analytics data: {e}")
            return []
    
    async def _get_top_features(self, feature_importance: Dict, top_n: int) -> List[Dict]:
        """Get top N important features"""
        sorted_features = sorted(
            feature_importance.items(), key=lambda x: x[1], reverse=True
        )[:top_n]
        
        return [
            {"feature": feature, "importance": importance}
            for feature, importance in sorted_features
        ]
    
    def _calculate_risk_level(self, confidence: float) -> str:
        """Calculate risk level based on confidence"""
        if confidence > 0.8:
            return "low"
        elif confidence > 0.6:
            return "medium"
        else:
            return "high"
    
    def _calculate_demand_risk(self, occupancy: float, confidence: float) -> str:
        """Calculate demand risk level"""
        risk_score = (1 - occupancy) * (1 - confidence)
        
        if risk_score > 0.6:
            return "high"
        elif risk_score > 0.3:
            return "medium"
        else:
            return "low"
    
    def _calculate_anomaly_severity(self, score: float) -> str:
        """Calculate anomaly severity"""
        if score > 0.8:
            return "critical"
        elif score > 0.6:
            return "high"
        elif score > 0.4:
            return "medium"
        else:
            return "low"
    
    def _is_holiday(self, date: datetime) -> bool:
        """Check if date is a holiday"""
        # Simplified holiday check
        holidays = [
            (12, 25), (1, 1), (7, 4)  # Christmas, New Year, Independence Day
        ]
        return (date.month, date.day) in holidays
    
    def _get_average_room_rate(self) -> float:
        """Get average room rate"""
        return 250  # Simplified
    
    async def _generate_guest_insights(
        self, guest_data: List[Dict], predictions: List[PredictionResult]
    ) -> Dict[str, Any]:
        """Generate insights from guest behavior analysis"""
        insights = {
            "total_guests": len(guest_data),
            "avg_confidence": np.mean([p.confidence for p in predictions]),
            "high_value_guests": len([g for g in guest_data if g.get('total_revenue', 0) > 10000]),
            "loyalty_distribution": {},
            "booking_patterns": {}
        }
        
        # Calculate loyalty distribution
        loyalty_tiers = [g.get('loyalty_tier', 'Basic') for g in guest_data]
        for tier in loyalty_tiers:
            insights["loyalty_distribution"][tier] = insights["loyalty_distribution"].get(tier, 0) + 1
        
        return insights
    
    async def _generate_guest_recommendations(self, analysis: Dict) -> List[Dict]:
        """Generate recommendations from guest analysis"""
        recommendations = []
        
        # High-value guest recommendations
        high_value_count = analysis["insights"]["high_value_guests"]
        if high_value_count > 0:
            recommendations.append({
                "type": "high_value_retention",
                "priority": "high",
                "description": f"Focus retention efforts on {high_value_count} high-value guests",
                "action": "Implement personalized loyalty programs"
            })
        
        # Low confidence predictions
        low_confidence_guests = len([
            p for p in analysis["predictions"] 
            if p["risk_level"] == "high"
        ])
        
        if low_confidence_guests > 0:
            recommendations.append({
                "type": "data_collection",
                "priority": "medium",
                "description": f"Improve data for {low_confidence_guests} guests with low prediction confidence",
                "action": "Collect more interaction data"
            })
        
        return recommendations
    
    async def _generate_demand_insights(self, forecast: Dict) -> Dict[str, Any]:
        """Generate insights from demand forecast"""
        predictions = forecast["predictions"]
        
        insights = {
            "avg_occupancy": np.mean([p["predicted_occupancy_rate"] for p in predictions]),
            "peak_occupancy_day": max(predictions, key=lambda x: x["predicted_occupancy_rate"])["date"],
            "lowest_occupancy_day": min(predictions, key=lambda x: x["predicted_occupancy_rate"])["date"],
            "revenue_forecast_total": sum([p["revenue_forecast"] for p in predictions]),
            "high_demand_days": len([p for p in predictions if p["predicted_occupancy_rate"] > 0.8]),
            "low_demand_days": len([p for p in predictions if p["predicted_occupancy_rate"] < 0.4])
        }
        
        return insights
    
    async def _generate_demand_recommendations(self, forecast: Dict) -> List[Dict]:
        """Generate recommendations from demand forecast"""
        recommendations = []
        insights = forecast["insights"]
        
        # High demand recommendations
        if insights["high_demand_days"] > 5:
            recommendations.append({
                "type": "pricing_optimization",
                "priority": "high",
                "description": "Implement dynamic pricing for high-demand periods",
                "action": "Increase rates during peak days"
            })
        
        # Low demand recommendations
        if insights["low_demand_days"] > 10:
            recommendations.append({
                "type": "promotion_strategy",
                "priority": "medium",
                "description": "Run promotions during low-demand periods",
                "action": "Create special offers for off-peak days"
            })
        
        return recommendations
    
    async def _get_operational_data(self, days: int) -> List[Dict]:
        """Get operational data for anomaly detection"""
        # Sample operational data
        return [
            {
                "date": (datetime.utcnow() - timedelta(days=i)).isoformat(),
                "checkin_duration": 15 + np.random.normal(0, 3),
                "checkout_duration": 10 + np.random.normal(0, 2),
                "service_response_time": 5 + np.random.normal(0, 1),
                "complaint_rate": np.random.uniform(0, 0.1),
                "staff_utilization": np.random.uniform(0.6, 0.9),
                "occupancy_rate": np.random.uniform(0.5, 0.95),
                "revenue_per_room": 200 + np.random.normal(0, 30),
                "guest_satisfaction": 4.0 + np.random.normal(0, 0.5),
                "booking_cancellation_rate": np.random.uniform(0, 0.15)
            }
            for i in range(days, 0, -1)
        ]
    
    # Additional helper methods would be implemented here...
    
    async def save_models(self):
        """Save all trained models"""
        try:
            await self.guest_behavior_model.save_model(
                str(self.models_dir / "guest_behavior_model.joblib")
            )
            await self.demand_forecaster.save_model(
                str(self.models_dir / "demand_forecaster_model.joblib")
            )
            await self.anomaly_detector.save_model(
                str(self.models_dir / "anomaly_detector_model.joblib")
            )
            
            logger.info("All ML models saved successfully")
            
        except Exception as e:
            logger.error(f"Failed to save models: {e}")
    
    async def close(self):
        """Close analytics engine"""
        try:
            await self.save_models()
            logger.info("Advanced Analytics Engine closed")
        except Exception as e:
            logger.error(f"Error closing analytics engine: {e}")