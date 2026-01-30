"""
Modular Analytics Engine
Orchestrates ML models with new multi-source data architecture
"""
import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any

from application.analytics.ml_models import (
    GuestBehaviorPredictor, DemandForecaster, AnomalyDetector,
    MLRecommendationEngine, PredictionResult, AnomalyScore
)
from data.unified_manager import UnifiedDataManager
from knowledge_graph.graphiti_client import GraphitiConfig

logger = logging.getLogger(__name__)


class ModularAnalyticsEngine:
    """
    Modular analytics engine with multi-source data support
    Integrates with unified data manager for flexible data access
    """
    
    def __init__(self, config: GraphitiConfig = None):
        self.config = config or GraphitiConfig()
        self.data_manager = UnifiedDataManager()
        
        # ML models (unchanged but will use unified data)
        self.guest_behavior_model = GuestBehaviorPredictor()
        self.demand_forecaster = DemandForecaster()
        self.anomaly_detector = AnomalyDetector()
        self.recommendation_engine = MLRecommendationEngine()
        
        self._initialized = False
        self.models_dir = None
    
    async def initialize(self, config: Dict[str, Any] = None):
        """Initialize analytics engine and data sources"""
        try:
            logger.info("Initializing Modular Analytics Engine")
            
            # Initialize data sources
            data_config = config.get("data_sources", {})
            await self.data_manager.initialize(data_config)
            
            self._initialized = True
            logger.info("Modular Analytics Engine initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize analytics engine: {e}")
            raise
    
    async def analyze_guest_behavior(
        self,
        guest_ids: List[str] = None,
        prediction_horizon: int = 30,
        data_sources: List[str] = None
    ) -> Dict[str, Any]:
        """
        Analyze guest behavior using unified data sources
        Now supports multiple data sources via the unified manager
        """
        try:
            # Get guest data from multiple sources
            guest_data_records = await self.data_manager.get_guest_data(
                guest_ids=guest_ids,
                sources=data_sources
            )
            
            if not guest_data_records:
                return {
                    "error": "No guest data available from configured sources",
                    "sources_used": data_sources or ["all"]
                }
            
            # Convert records to model training format
            guest_data = []
            for record in guest_data_records:
                guest_dict = self._convert_record_to_model_format(record, "guest")
                if guest_dict:
                    guest_data.append(guest_dict)
            
            if not guest_data:
                return {
                    "error": "Failed to process guest data",
                    "records_processed": len(guest_data_records)
                }
            
            # Prepare features and train/predict
            X, feature_names = await self.guest_behavior_model.prepare_features(guest_data)
            y = [1 if g.get('total_stays', 0) > 5 else 0 for g in guest_data]
            
            await self.guest_behavior_model.train(X, y, feature_names)
            predictions = await self.guest_behavior_model.predict(X, feature_names)
            
            # Generate comprehensive analysis
            analysis = {
                "timestamp": datetime.utcnow().isoformat(),
                "prediction_horizon_days": prediction_horizon,
                "total_guests_analyzed": len(guest_data),
                "data_sources_used": self._get_data_sources_summary(guest_data_records),
                "predictions": [],
                "insights": {},
                "recommendations": []
            }
            
            # Process predictions with enhanced metadata
            for i, (record, prediction) in enumerate(zip(guest_data_records, predictions)):
                pred_analysis = {
                    "guest_id": record.entity_id,
                    "guest_name": record.data.get("name", "Unknown"),
                    "predicted_behavior": "will_book" if prediction.prediction == 1 else "wont_book",
                    "confidence": prediction.confidence,
                    "risk_level": self._calculate_risk_level(prediction.confidence),
                    "next_booking_probability": prediction.confidence if prediction.prediction == 1 else 1 - prediction.confidence,
                    "data_quality": record.quality.to_dict() if record.quality else None,
                    "primary_source": record.metadata.get("primary_source", "unknown")
                }
                analysis["predictions"].append(pred_analysis)
            
            # Generate insights from multiple sources
            analysis["insights"] = await self._generate_multi_source_guest_insights(guest_data_records, predictions)
            
            # Generate recommendations
            analysis["recommendations"] = await self._generate_data_aware_recommendations(
                guest_data_records, "guest_behavior"
            )
            
            return analysis
            
        except Exception as e:
            logger.error(f"Failed guest behavior analysis: {e}")
            return {"error": str(e)}
    
    async def forecast_demand(
        self,
        forecast_days: int = 30,
        room_types: List[str] = None,
        data_sources: List[str] = None
    ) -> Dict[str, Any]:
        """
        Forecast demand using unified data sources
        Combines historical booking data with external factors
        """
        try:
            # Get booking data for forecasting
            booking_records = await self.data_manager.get_booking_data(
                date_range=(datetime.utcnow(), datetime.utcnow() + timedelta(days=forecast_days)),
                sources=data_sources
            )
            
            # Get external factors (weather, events)
            external_records = await self.data_manager.get_operational_data(
                metrics=["weather", "events"],
                time_range=(datetime.utcnow(), datetime.utcnow() + timedelta(days=forecast_days)),
                sources=["external_api"]
            )
            
            # Combine and process data
            forecast_data = await self._process_demand_forecast_data(booking_records, external_records)
            
            if not forecast_data:
                return {
                    "error": "Insufficient data for demand forecasting",
                    "data_sources_used": data_sources or ["all"]
                }
            
            # Train forecasting model
            X, feature_names = await self.demand_forecaster.prepare_features(forecast_data)
            y = [record.get('occupancy_rate', 0) for record in forecast_data]
            
            await self.demand_forecaster.train(X, y, feature_names)
            predictions = await self.demand_forecaster.predict(X[-forecast_days:], feature_names)
            
            # Generate comprehensive forecast
            forecast = {
                "timestamp": datetime.utcnow().isoformat(),
                "forecast_horizon_days": forecast_days,
                "room_types": room_types or ["all"],
                "data_sources_used": self._get_data_sources_summary(booking_records + external_records),
                "predictions": [],
                "insights": {},
                "recommendations": [],
                "external_factors": {}
            }
            
            # Process predictions
            base_date = datetime.utcnow()
            for i, prediction in enumerate(predictions):
                pred_date = base_date + timedelta(days=i+1)
                
                pred_analysis = {
                    "date": pred_date.isoformat(),
                    "predicted_occupancy_rate": prediction.prediction,
                    "confidence": prediction.confidence,
                    "revenue_forecast": prediction.prediction * self._get_average_room_rate(),
                    "risk_level": self._calculate_demand_risk(prediction.prediction, prediction.confidence),
                    "day_type": "weekend" if pred_date.weekday() >= 5 else "weekday"
                }
                forecast["predictions"].append(pred_analysis)
            
            # Extract external factors
            forecast["external_factors"] = self._extract_external_factors(external_records)
            
            # Generate insights
            forecast["insights"] = await self._generate_demand_insights(forecast_data, predictions, external_records)
            
            # Generate recommendations
            forecast["recommendations"] = await self._generate_demand_recommendations(forecast)
            
            return forecast
            
        except Exception as e:
            logger.error(f"Failed demand forecasting: {e}")
            return {"error": str(e)}
    
    async def detect_anomalies(
        self,
        time_period_days: int = 7,
        anomaly_threshold: float = 0.7,
        data_sources: List[str] = None
    ) -> Dict[str, Any]:
        """
        Detect anomalies using unified data sources
        Analyzes operational data from multiple sources
        """
        try:
            # Get operational data from multiple sources
            operational_records = await self.data_manager.get_operational_data(
                time_range=(datetime.utcnow() - timedelta(days=time_period_days), datetime.utcnow()),
                sources=data_sources
            )
            
            if not operational_records:
                return {
                    "error": "No operational data available",
                    "data_sources_used": data_sources or ["all"]
                }
            
            # Process operational data for anomaly detection
            anomaly_data = await self._process_anomaly_data(operational_records)
            
            # Train anomaly detection model
            X, feature_names = await self.anomaly_detector.prepare_features(anomaly_data)
            
            await self.anomaly_detector.train(X, [], feature_names)
            anomaly_scores = await self.anomaly_detector.predict(X, feature_names)
            
            # Generate anomaly detection results
            detection = {
                "timestamp": datetime.utcnow().isoformat(),
                "analysis_period_days": time_period_days,
                "anomaly_threshold": anomaly_threshold,
                "data_sources_used": self._get_data_sources_summary(operational_records),
                "data_points_analyzed": len(operational_records),
                "anomalies_detected": 0,
                "anomaly_details": [],
                "insights": {},
                "recommendations": []
            }
            
            # Process anomaly scores
            for i, (record, score) in enumerate(zip(operational_records, anomaly_scores)):
                if score.is_anomaly:
                    detection["anomalies_detected"] += 1
                    
                    anomaly_detail = {
                        "timestamp": record.timestamp.isoformat(),
                        "anomaly_score": score.score,
                        "threshold": score.threshold,
                        "severity": self._calculate_anomaly_severity(score.score),
                        "affected_metrics": await self._identify_anomalous_metrics(record, score.score),
                        "explanation": score.explanation,
                        "data_sources": record.metadata.get("merge_sources", ["unknown"]),
                        "data_quality": record.quality.to_dict() if record.quality else None
                    }
                    detection["anomaly_details"].append(anomaly_detail)
            
            # Generate insights
            detection["insights"] = await self._generate_anomaly_insights(detection)
            
            # Generate recommendations
            detection["recommendations"] = await self._generate_anomaly_recommendations(detection)
            
            return detection
            
        except Exception as e:
            logger.error(f"Failed anomaly detection: {e}")
            return {"error": str(e)}
    
    async def get_personalized_recommendations(
        self,
        guest_id: str,
        recommendation_type: str = "general",
        num_recommendations: int = 10,
        data_sources: List[str] = None
    ) -> Dict[str, Any]:
        """
        Get personalized recommendations using unified data sources
        Leverages guest data, preferences, and external context
        """
        try:
            # Get guest data
            guest_records = await self.data_manager.get_guest_data(guest_ids=[guest_id], sources=data_sources)
            
            if not guest_records:
                return {
                    "error": f"No data available for guest {guest_id}",
                    "data_sources_used": data_sources or ["all"]
                }
            
            # Get contextual data (weather, events, etc.)
            contextual_records = await self.data_manager.get_operational_data(
                metrics=["weather", "events"],
                sources=["external_api"]
            )
            
            # Train recommendation engine with enhanced data
            recommendation_items = await self._prepare_recommendation_items(guest_records, contextual_records)
            
            if recommendation_items:
                await self.recommendation_engine.train_content_model(recommendation_items)
            
            # Get recommendations
            recommendations = await self.recommendation_engine.get_recommendations(
                guest_id, 
                self._get_guest_history_from_records(guest_records),
                num_recommendations
            )
            
            # Enrich recommendations with contextual data
            enriched_recommendations = await self._enrich_recommendations_with_context(
                recommendations, guest_records, contextual_records
            )
            
            result = {
                "timestamp": datetime.utcnow().isoformat(),
                "guest_id": guest_id,
                "recommendation_type": recommendation_type,
                "total_recommendations": len(enriched_recommendations),
                "data_sources_used": self._get_data_sources_summary(guest_records + contextual_records),
                "recommendations": [],
                "personalization_score": 0.0,
                "insights": {}
            }
            
            # Process recommendations
            for rec in enriched_recommendations:
                result["recommendations"].append(rec)
            
            # Calculate personalization score
            if guest_records:
                result["personalization_score"] = await self._calculate_personalization_score(
                    guest_records[0] if guest_records else None,
                    enriched_recommendations
                )
            
            # Generate insights
            result["insights"] = await self._generate_recommendation_insights(
                guest_records, enriched_recommendations
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Failed personalized recommendations: {e}")
            return {"error": str(e)}
    
    async def get_real_time_analytics(self, metrics: List[str] = None) -> Dict[str, Any]:
        """Get real-time analytics dashboard data"""
        try:
            # Get real-time data from all sources
            guest_data = await self.data_manager.get_guest_data(
                sources=["knowledge_graph", "transactional_db"]
            )
            booking_data = await self.data_manager.get_booking_data(
                date_range=(datetime.utcnow() - timedelta(hours=24), datetime.utcnow())
            )
            operational_data = await self.data_manager.get_operational_data(
                metrics=metrics or ["occupancy_rate", "checkin_duration", "staff_utilization"],
                time_range=(datetime.utcnow() - timedelta(hours=1), datetime.utcnow())
            )
            
            dashboard = {
                "timestamp": datetime.utcnow().isoformat(),
                "data_sources_health": await self.data_manager.health_check(),
                "current_metrics": self._process_real_time_metrics(guest_data, booking_data, operational_data),
                "recent_alerts": await self._generate_recent_alerts(operational_data),
                "system_health": await self._get_system_health(),
                "performance_metrics": await self.data_manager.get_metrics()
            }
            
            return dashboard
            
        except Exception as e:
            logger.error(f"Failed real-time analytics: {e}")
            return {"error": str(e)}
    
    # Helper methods for unified data processing
    def _convert_record_to_model_format(self, record: Any, entity_type: str) -> Dict[str, Any]:
        """Convert DataRecord to format expected by ML models"""
        if not hasattr(record, 'data'):
            return {}
        
        data = record.data
        if entity_type == "guest":
            return {
                "id": record.entity_id,
                "name": data.get("name", ""),
                "total_stays": data.get("total_stays", 0),
                "total_revenue": data.get("total_revenue", 0),
                "avg_stay_duration": data.get("avg_stay_duration", 0),
                "booking_frequency": data.get("booking_frequency", 0),
                "satisfaction_score": data.get("satisfaction_score", 0),
                "loyalty_tier": data.get("loyalty_tier", "Basic"),
                "preferences": data.get("preferences", []),
                "last_visit_month": data.get("last_visit_month", 6)
            }
        
        # Add more conversions as needed for other entity types
        return data
    
    def _get_data_sources_summary(self, records: List[Any]) -> Dict[str, Any]:
        """Get summary of data sources used"""
        source_counts = {}
        source_quality = {}
        
        for record in records:
            sources = record.metadata.get("merge_sources", ["unknown"])
            for source in sources:
                source_counts[source] = source_counts.get(source, 0) + 1
            
            if hasattr(record, 'quality') and record.quality:
                if source not in source_quality:
                    source_quality[source] = []
                source_quality[source].append(record.quality.overall_score)
        
        return {
            "sources": list(source_counts.keys()),
            "record_counts": source_counts,
            "avg_quality": {
                source: sum(qualities) / len(qualities) 
                for source, qualities in source_quality.items()
            }
        }
    
    def _calculate_risk_level(self, confidence: float) -> str:
        """Calculate risk level from confidence"""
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
        """Calculate anomaly severity from score"""
        if score > 0.8:
            return "critical"
        elif score > 0.6:
            return "high"
        elif score > 0.4:
            return "medium"
        else:
            return "low"
    
    def _get_average_room_rate(self) -> float:
        """Get average room rate (could be from config or data)"""
        return 250.0  # Simplified - could come from configuration
    
    # Additional helper methods for insights and recommendations
    async def _generate_multi_source_guest_insights(self, guest_records: List[Any], predictions: List[Any]) -> Dict[str, Any]:
        """Generate insights from multi-source guest data"""
        total_guests = len(guest_records)
        
        # Data quality insights
        quality_scores = []
        for record in guest_records:
            if hasattr(record, 'quality') and record.quality:
                quality_scores.append(record.quality.overall_score)
        
        # Behavior insights
        high_value_guests = len([
            record for record in guest_records
            if record.data.get("total_revenue", 0) > 10000
        ])
        
        return {
            "total_guests": total_guests,
            "avg_data_quality": sum(quality_scores) / len(quality_scores) if quality_scores else 0,
            "high_value_guests": high_value_guests,
            "data_source_diversity": len(set(
                source for record in guest_records 
                for source in record.metadata.get("merge_sources", ["unknown"])
            ))
        }
    
    async def _process_demand_forecast_data(self, booking_records: List[Any], external_records: List[Any]) -> List[Dict]:
        """Process and combine booking and external data for forecasting"""
        forecast_data = []
        
        # Process booking records
        for record in booking_records:
            forecast_entry = {
                "date": record.timestamp.isoformat() if hasattr(record, 'timestamp') else datetime.utcnow().isoformat(),
                "occupancy_rate": record.data.get("occupancy_rate", 0),
                "revenue": record.data.get("total_amount", 0),
                "is_weekend": hasattr(record, 'timestamp') and record.timestamp.weekday() >= 5,
                "source": "booking"
            }
            forecast_data.append(forecast_entry)
        
        # Add external factors
        for record in external_records:
            if record.entity_type == "weather":
                forecast_data.append({
                    "date": datetime.utcnow().isoformat(),
                    "temperature": record.data.get("temperature_avg", 20),
                    "conditions": record.data.get("conditions", []),
                    "source": "weather"
                })
        
        return forecast_data
    
    # Additional methods for insights, recommendations, etc.
    async def _generate_demand_insights(self, forecast_data: List[Dict], predictions: List[Any], external_records: List[Any]) -> Dict[str, Any]:
        """Generate demand forecasting insights"""
        if not forecast_data:
            return {}
        
        occupancy_rates = [entry.get("occupancy_rate", 0) for entry in forecast_data]
        predictions_occupancy = [pred.prediction for pred in predictions]
        
        return {
            "avg_historical_occupancy": sum(occupancy_rates) / len(occupancy_rates),
            "avg_predicted_occupancy": sum(predictions_occupancy) / len(predictions_occupancy),
            "peak_occupancy_day": max(predictions_occupancy) if predictions_occupancy else 0,
            "low_occupancy_day": min(predictions_occupancy) if predictions_occupancy else 0,
            "weather_impact_found": len([r for r in external_records if r.entity_type == "weather"]) > 0
        }
    
    async def _generate_demand_recommendations(self, forecast: Dict[str, Any]) -> List[Dict]:
        """Generate demand-based recommendations"""
        recommendations = []
        
        insights = forecast.get("insights", {})
        
        # High demand recommendations
        if insights.get("peak_occupancy_day", 0) > 0.8:
            recommendations.append({
                "type": "pricing_optimization",
                "priority": "high",
                "description": "Implement dynamic pricing during high-demand periods",
                "action": "Increase rates during peak occupancy days"
            })
        
        # Low demand recommendations
        if insights.get("low_occupancy_day", 1) < 0.4:
            recommendations.append({
                "type": "promotion_strategy",
                "priority": "medium",
                "description": "Run promotions during low-demand periods",
                "action": "Create special offers for off-peak days"
            })
        
        return recommendations
    
    # Additional helper methods would be implemented here...
    
    async def close(self):
        """Close analytics engine and all data sources"""
        try:
            await self.data_manager.shutdown()
            logger.info("Modular Analytics Engine closed")
        except Exception as e:
            logger.error(f"Error closing analytics engine: {e}")
    
    # Placeholder methods for additional functionality
    async def _identify_anomalous_metrics(self, record: Any, score: float) -> List[str]:
        """Identify which metrics are anomalous"""
        # Simplified implementation
        return ["occupancy_rate", "service_response_time"]
    
    async def _generate_anomaly_insights(self, detection: Dict[str, Any]) -> Dict[str, Any]:
        """Generate insights from anomaly detection"""
        return {
            "anomaly_rate": detection["anomalies_detected"] / max(detection["data_points_analyzed"], 1),
            "most_common_severity": "medium" if detection["anomaly_details"] else "none",
            "data_quality_impact": "low"  # Would be calculated from quality scores
        }
    
    async def _generate_anomaly_recommendations(self, detection: Dict[str, Any]) -> List[Dict]:
        """Generate recommendations from anomaly detection"""
        recommendations = []
        
        if detection["anomalies_detected"] > 0:
            recommendations.append({
                "type": "investigation",
                "priority": "high",
                "description": f"Investigate {detection['anomalies_detected']} detected anomalies",
                "action": "Review operational processes and data quality"
            })
        
        return recommendations
    
    def _get_guest_history_from_records(self, guest_records: List[Any]) -> List[str]:
        """Extract guest interaction history from records"""
        if not guest_records:
            return []
        
        # Simplified - would extract from actual data
        record = guest_records[0] if guest_records else None
        if record:
            return [record.entity_id]
        return []
    
    async def _prepare_recommendation_items(self, guest_records: List[Any], contextual_records: List[Any]) -> List[Dict]:
        """Prepare items for recommendation engine"""
        items = []
        
        # Add guest-related items
        for record in guest_records:
            if hasattr(record, 'data'):
                data = record.data
                items.append({
                    "id": f"guest_{record.entity_id}",
                    "description": f"Personalized options for {data.get('name', 'Guest')}",
                    "features": data.get("preferences", []),
                    "category": "personalization",
                    "price": data.get("total_revenue", 0) / max(data.get("total_stays", 1), 1),
                    "rating": data.get("satisfaction_score", 4) / 5,
                    "popularity": 1.0
                })
        
        # Add contextual items
        for record in contextual_records:
            if record.entity_type == "event":
                items.append({
                    "id": record.entity_id,
                    "description": record.data.get("name", ""),
                    "features": [record.entity_type] + " " + record.data.get("category", "")],
                    "category": "event",
                    "price": 0,  # Events are informational
                    "rating": 4.0,
                    "popularity": 0.8
                })
        
        return items
    
    async def _enrich_recommendations_with_context(self, recommendations: List[Dict], guest_records: List[Any], contextual_records: List[Any]) -> List[Dict]:
        """Enrich recommendations with contextual data"""
        enriched = []
        
        weather_conditions = []
        for record in contextual_records:
            if record.entity_type == "weather" and hasattr(record, 'data'):
                weather_conditions.extend(record.data.get("conditions", []))
        
        for rec in recommendations:
            enriched_rec = rec.copy()
            
            # Add weather context
            if weather_conditions:
                enriched_rec["weather_context"] = {
                    "current_conditions": weather_conditions[:3],
                    "weather_suitable": any(condition in weather_conditions for condition in ["clear", "sunny"])
                }
            
            # Add guest preferences context
            if guest_records:
                guest_record = guest_records[0]
                if hasattr(guest_record, 'data'):
                    enriched_rec["guest_preferences"] = guest_record.data.get("preferences", [])
            
            enriched.append(enriched_rec)
        
        return enriched
    
    async def _calculate_personalization_score(self, guest_record: Any, recommendations: List[Dict]) -> float:
        """Calculate personalization score"""
        if not guest_record or not recommendations:
            return 0.0
        
        guest_data = guest_record.data if hasattr(guest_record, 'data') else {}
        preferences = guest_data.get("preferences", [])
        
        if not preferences or not recommendations:
            return 0.0
        
        # Score based on preference matching
        preference_matches = 0
        for rec in recommendations:
            rec_features = rec.get("features", [])
            matches = sum(1 for pref in preferences if any(pref in feature.lower() for feature in rec_features))
            if matches > 0:
                preference_matches += 1
        
        return preference_matches / len(recommendations) if recommendations else 0.0
    
    def _process_real_time_metrics(self, guest_data: List[Any], booking_data: List[Any], operational_data: List[Any]) -> Dict[str, Any]:
        """Process real-time metrics from multiple data sources"""
        metrics = {}
        
        # Guest metrics
        if guest_data:
            metrics["total_guests"] = len(guest_data)
            metrics["active_guests"] = len(guest_data)  # Simplified
            metrics["guest_satisfaction_avg"] = sum(
                record.data.get("satisfaction_score", 4.0) 
                for record in guest_data 
                if hasattr(record, 'data')
            ) / len(guest_data) if guest_data else 0
        
        # Booking metrics
        if booking_data:
            metrics["active_bookings"] = len(booking_data)
            metrics["occupancy_rate"] = sum(
                record.data.get("occupancy_rate", 0) 
                for record in booking_data 
                if hasattr(record, 'data')
            ) / len(booking_data) if booking_data else 0
        
        # Operational metrics
        if operational_data:
            metrics["staff_utilization"] = sum(
                record.data.get("staff_utilization", 0.7) 
                for record in operational_data 
                if hasattr(record, 'data')
            ) / len(operational_data) if operational_data else 0
            
            metrics["service_response_time"] = sum(
                record.data.get("service_response_time", 5) 
                for record in operational_data 
                if hasattr(record, 'data')
            ) / len(operational_data) if operational_data else 0
        
        return metrics
    
    async def _generate_recent_alerts(self, operational_data: List[Any]) -> List[Dict]:
        """Generate recent alerts from operational data"""
        alerts = []
        
        for record in operational_data:
            if hasattr(record, 'data'):
                data = record.data
                
                # Check for alert conditions
                if data.get("service_response_time", 0) > 30:  # Slow service
                    alerts.append({
                        "type": "service_slow",
                        "severity": "medium",
                        "message": f"Slow service response: {data.get('service_response_time')}s",
                        "timestamp": record.timestamp.isoformat()
                    })
                
                if data.get("occupancy_rate", 0) > 0.95:  # High occupancy
                    alerts.append({
                        "type": "high_occupancy",
                        "severity": "info",
                        "message": f"High occupancy rate: {data.get('occupancy_rate'):.1%}",
                        "timestamp": record.timestamp.isoformat()
                    })
        
        return alerts[:5]  # Return last 5 alerts
    
    async def _get_system_health(self) -> Dict[str, Any]:
        """Get overall system health"""
        return {
            "status": "healthy",
            "data_sources": len(self.data_manager.sources),
            "models_loaded": 5,  # Simplified
            "cache_status": "active",
            "uptime_percentage": 99.9
        }