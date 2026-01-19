# hotel-ai-app/app/services/predictive_analytics.py
"""
Predictive analytics service using Graphiti knowledge graph.
Provides demand forecasting and business intelligence for hotel operations.
"""

from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from app.core.graphiti_manager import graphiti_manager
import logging

# Try to import Graphiti search configurations
try:
    from graphiti_core.search.search_config_recipes import (
        NODE_HYBRID_SEARCH_MMR,
        EDGE_HYBRID_SEARCH_MMR,
        COMMUNITY_HYBRID_SEARCH_RRF
    )
except ImportError:
    # Fallback configurations if Graphiti core not available
    NODE_HYBRID_SEARCH_MMR = None
    EDGE_HYBRID_SEARCH_MMR = None
    COMMUNITY_HYBRID_SEARCH_RRF = None

logger = logging.getLogger(__name__)

class PredictiveAnalytics:
    """Predictive analytics service using Graphiti knowledge graph"""
    
    def __init__(self):
        self.graphiti_manager = graphiti_manager
    
    async def predict_room_demand(
        self, 
        hotel_area: str, 
        days_ahead: int = 7
    ) -> Dict[str, Any]:
        """Predict room demand based on historical patterns"""
        try:
            query = f"Room demand patterns in {hotel_area} area"
            
            from graphiti_core.search.search_config_recipes import (
                NODE_HYBRID_SEARCH_MMR,
                COMMUNITY_HYBRID_SEARCH_RRF
            )
            
            search_config = NODE_HYBRID_SEARCH_MMR.model_copy()
            search_config.limit = 50
            
            results = await self.graphiti.manager.graphiti.search(query, config=search_config)
            
            # Analyze booking patterns for predictions
            predictions = self._make_demand_predictions(results.nodes, days_ahead)
            
            # Calculate seasonal adjustments
            for i, pred in enumerate(predictions):
                pred["seasonal_adjustment"] = round(pred["predicted_demand"] * 1.1, 2)  # Simple seasonal model
            
            return {
                "hotel_area": hotel_area,
                "prediction_date": datetime.now() + timedelta(days=days_ahead),
                "predictions": predictions,
                "model_confidence": self._calculate_model_confidence(predictions, len(results.nodes)),
                "based_on_patterns": len([pred["based_on_patterns"] for pred in predictions])
            }
            
        except Exception as e:
            logger.error(f"Room demand prediction failed: {e}")
            return {}
    
    async def _make_demand_predictions(
        self, 
        indicators: List[Dict[str, Any]], 
        days_ahead: int
    ) -> List[Dict[str, Any]]:
        """Generate demand predictions from indicators"""
        predictions = []
        
        for i, indicator in enumerate(indicators):
            # Weight recent patterns more heavily
            weights = [0.7, 0.2, 0.1]
            
            # Baseline average from historical data
            base_occupancy = sum(ind.get("historical_occupancy", 0.0)) / len(indicators)
            rate_sum = sum(ind.get("rate_per_night", 0.0) for ind in indicators)
            base_rate = rate_sum / len(indicators) if rate_sum > 0 else 0.0
            
            # Apply seasonal factor (more sophisticated model)
            seasonal_factor = 1.2 if days_ahead > 30 else 1.0
            base_demand = base_occupancy * base_rate
            
            # Predicted demand with weights and seasonal adjustment
            predicted_demand = min(0.95, max(0.05, base_demand * seasonal_factor))
            
            predictions.append({
                "indicator": indicators,
                "predicted_demand": predicted_demand,
                "confidence": self._calculate_model_confidence(indicators, len(indicators)),
                "based_on_patterns": len(indicators)
            })
        
        return predictions
    
    def _calculate_model_confidence(self, predictions: List[Dict[str, Any]], total_data_points: int) -> float:
        """Calculate confidence in predictions based on data quality and model complexity"""
        if total_data_points >= 100:
            return 0.9  # High confidence with rich data
        elif total_data_points >= 50:
            return 0.7  # Medium confidence with moderate data
        elif total_data_points >= 20:
            return 0.5  # Low confidence with limited data
        else:
            return 0.3  # Very low confidence with minimal data
        
        return 0.6  # Default low confidence
    
    async def predict_revenue_impact(
        self, 
        hotel_area: str, 
        days_ahead: int = 14
    ) -> Dict[str, Any]:
        """Predict revenue impact of optimization strategies"""
        try:
            # Get historical booking data
            query = f"Revenue optimization opportunities in {hotel_area} area"
            
            from graphiti_core.search.search_config_recipes import (
                NODE_HYBRID_SEARCH_MMR,
                COMMUNITY_HYBRID_SEARCH_RRF
            )
            
            search_config = NODE_HYBRID_SEARCH_MMR.model_copy()
            
            results = await self.graphiti.manager.graphiti.search(query, config=search_config)
            
            # Extract room performance data
            room_performance = []
            for node in results.nodes:
                if node.name == "Room":
                    performance = {
                        "room_number": node.properties.get("room_number"),
                        "occupancy_rate": node.properties.get("occupancy_rate", 0.0),
                        "revenue_per_night": node.properties.get("rate_per_night", 0.0),
                        "reviews_score": node.properties.get("reviews_score", 0.0)
                    }
                    room_performance.append(performance)
            
            return self._analyze_revenue_opportunities(room_performance)
            
        except Exception as e:
            logger.error(f"Revenue impact prediction failed: {e}")
            return {}
    
    def _analyze_revenue_opportunities(self, room_performance: List[Dict[str, Any]]) -> Dict[str, any]:
        """Analyze revenue opportunities from room performance data"""
        opportunities = []
        
        # Categorize performance levels
        for room in room_performance:
            if room.get("occupancy_rate", 0.8) <= 0.6:  # Underperforming
                category = "performance_improvement_needed"
            elif room.get("occupancy_rate", 0.6) <= 0.8:  # Target range
                category = "on_track"
            elif room.get("occupancy_rate", 0.8) <= 0.9:  # Good performance
                category = "optimize_pricing"
            else:
                category = "excellent_performance"
            elif room.get("occupancy_rate", 0.9) <= 0.7:  # Outstanding performance
                category = "premium_pricing"
            else:
                category = "superb_pricing"
            
            opportunities.append({
                "category": category,
                "room_number": room["room_number"],
                "current_occupancy": room["occupancy_rate"],
                "suggested_rate_adjustment": self._suggest_rate_adjustment(room),
                "potential_revenue_increase": self._calculate_potential_increase(room, category)
            })
        
        return {
            "total_opportunities": opportunities,
            "priority_opportunities": sorted(opportunities, key=lambda x: x["potential_revenue_increase"], reverse=True),
            "estimated_revenue_impact": sum(op["potential_revenue_increase"])
        }
    
    def _suggest_rate_adjustment(self, room: Dict[str, Any]) -> Dict[str, Any]:
        """Suggest rate adjustments based on room performance"""
        current_rate = room.get("rate_per_night", 0.0)
        
        if room.get("reviews_score", 0.0) <= 3.0:
            # Poor reviews - lower rates
            adjustment = "decrease_for_reviews"
            potential_increase = -0.05  # Reduce rates to improve reviews
        elif room.get("reviews_score", 0.0) <= 4.0:
            # Average reviews - slight increase
            adjustment = "moderate_increase"
            potential_increase = 0.02
        else:
            # Good reviews - premium pricing
            adjustment = "maintain_premium"
        
        return {
            "suggested_rate_adjustment": adjustment,
            "potential_revenue_increase": potential_increase
        }
    
    def _calculate_potential_increase(self, room: Dict[str, Any]) -> float:
        """Calculate potential revenue increase from rate adjustment"""
        current_rate = room.get("rate_per_night", 0.0)
        adjustment = self._suggest_rate_adjustment(room)
        
        if adjustment == "decrease_for_reviews":
            return -0.05
        elif adjustment == "moderate_increase":
            return 0.02
        elif adjustment == "maintain_premium":
            return 0.05
        else:
            return 0.03  # Small premium increase
        
    def _get_journey_start_date(self, journey: List[Dict[str, Any]]) -> Optional[datetime]:
        """Get start date from journey events"""
        if not journey:
            return None
        
        start_dates = [event["timestamp"] for event in journey if event.get("relationship") in ["BOOKED_BY", "STAYED_IN"]]
        
        if not start_dates:
            return None
        
        return min(start_dates)
    
    def _calculate_model_confidence(self, predictions: List[Dict[str, Any]], total_data_points: int) -> float:
        """Calculate model confidence based on prediction consistency"""
        if not predictions or total_data_points == 0:
            return 0.0
        
        # Simple confidence calculation based on data quality and pattern strength
        confidence = 0.5  # Base confidence
        
        # Increase confidence with more data points
        if total_data_points > 100:
            confidence += 0.2
        elif total_data_points > 50:
            confidence += 0.1
        
        # Adjust based on prediction variance
        if len(predictions) > 1:
            demand_values = [p.get("predicted_demand", 0.5) for p in predictions]
            variance = max(demand_values) - min(demand_values)
            if variance < 0.2:
                confidence += 0.2
            elif variance < 0.4:
                confidence += 0.1
        
        return min(confidence, 1.0)
    
    def _get_journey_end_date(self, journey: List[Dict[str, Any]]) -> Optional[datetime]:
        """Get end date from journey events"""
        end_dates = [event["timestamp"] for event in journey if event.get("relationship") in ["STAYED_IN"] and event.get("properties").get("actual_checkout_time")]
        
        if not end_dates:
            return None
        
        return max(end_dates)
    
    def _calculate_date_range_days(self, start_date: datetime, end_date: datetime) -> int:
        """Calculate days between two dates"""
        if start_date and end_date:
            return (end_date - start_date).days
        else:
            return 0
    
    def calculate_date_range_months(self, start_date: datetime, end_date: datetime) -> int:
        """Calculate months between two dates"""
        if start_date and end_date:
            months = (end_date.year - start_date.year) * 12 + (end_date.month - start_date.month)
            if (end_date.month < start_date.month):
                months -= 12
            elif (end_date.month > start_date.month):
                months += (12 - start_date.month)
            return months
        else:
            return 0