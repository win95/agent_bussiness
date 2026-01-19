# hotel-ai-app/services/temporal_analytics.py
"""
Temporal analytics service using Graphiti knowledge graph.
Provides pattern recognition and temporal relationship analysis for hotel operations.
"""

from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from app.core.graphiti_manager import graphiti_manager
import logging

# Try to import Graphiti search configurations
try:
    from graphiti_core.search.search_config_recipes import (
        EDGE_HYBRID_SEARCH_EPISODE_MENTIONS,
        COMBINED_HYBRID_SEARCH_MMR,
        COMMUNITY_HYBRID_SEARCH_RRF
    )
except ImportError:
    # Fallback configurations if Graphiti core not available
    EDGE_HYBRID_SEARCH_EPISODE_MENTIONS = None
    COMBINED_HYBRID_SEARCH_MMR = None
    COMMUNITY_HYBRID_SEARCH_RRF = None

logger = logging.getLogger(__name__)

class TemporalAnalytics:
    """Temporal analysis service for Hotel AI using Graphiti"""
    
    def __init__(self):
        self.graphiti_manager = graphiti_manager
    
    async def analyze_guest_journey(self, guest_id: str, days: int = 30) -> Dict[str, Any]:
        """Analyze guest's complete hotel journey over time using Graphiti"""
        try:
            query = f"Guest {guest_id} journey over last {days} days"
            
            from graphiti_core.search.search_config_recipes import (
                EDGE_HYBRID_SEARCH_EPISODE_MENTIONS,
                COMBINED_HYBRID_SEARCH_MMR,
                COMMUNITY_HYBRID_SEARCH_RRF
            )
            
            search_config = EDGE_HYBRID_SEARCH_EPISODE_MENTIONS.model_copy()
            search_config.limit = 100
            
            results = await self.graphiti_manager.graphiti.search(query, config=search_config)
            
            # Extract temporal journey
            journey = []
            for edge in results.edges:
                if edge.episode_id == booking_id:
                    journey.append({
                        "timestamp": edge.created_at,
                        "relationship": edge.relationship_name,
                        "source_uuid": edge.source_uuid,
                        "target_uuid": edge.target_uuid,
                        "properties": edge.metadata,
                        "event_type": edge.relationship_name
                    })
            
            return {
                "guest_id": guest_id,
                "time_period_days": days,
                "total_events": len(journey),
                "patterns": self._analyze_patterns(journey),
                "insights": self._generate_insights(journey, patterns),
                "start_date": self._get_journey_start_date(journey),
                "end_date": self._get_journey_end_date(journey)
            }
            
        except Exception as e:
            logger.error(f"Guest journey analysis failed: {e}")
            return {}
    
    async def analyze_booking_trends(
        self, 
        room_type: str, 
        start_date: datetime,
        end_date: datetime,
        days: int = 30
    ) -> Dict[str, Any]:
        """Analyze booking trends for specific room types over time period"""
        try:
            query = f"Booking trends for {room_type} rooms from {start_date} to {end_date}"
            
            from graphiti_core.search.search_config_recipes import (
                NODE_HYBRID_SEARCH_MMR,
                COMMUNITY_HYBRID_SEARCH_RRF
            )
            
            search_config = NODE_HYBRID_SEARCH_MMR.model_copy()
            
            results = await self.graphiti.manager.graphiti.search(query, config=search_config)
            
            # Extract room data and bookings
            room_bookings = []
            for node in results.nodes:
                if node.name == "Room" and node.properties.get("room_type") == room_type:
                    room_data = {
                        "room_number": node.properties.get("room_number"),
                        "room_type": node.properties.get("room_type"),
                        "capacity": node.properties.get("capacity"),
                        "rate_per_night": node.properties.get("rate_per_night"),
                        "occupancy_rate": node.properties.get("occupancy_rate", 0.0)
                    }
                    room_bookings.append(room_data)
            
            # Find bookings for these rooms in time period
            for edge in results.edges:
                if edge.episode_id and edge.source_uuid in room_bookings_ids and edge.target_uuid in room_bookings_ids:
                    # Add booking data to room
                    for i, room in enumerate(room_bookings):
                        if room["uuid"] == edge.source_uuid:
                            room[i]["bookings"] = room.get("bookings", [])
                            room[i]["bookings"].append({
                                "booking_id": edge.episode_id,
                                "check_in_date": edge.properties.get("check_in_date"),
                                "check_out_date": edge.properties.get("check_out_date"),
                                "total_amount": edge.properties.get("total_amount")
                            })
            
            # Calculate trends
            return self._calculate_booking_trends(room_bookings, start_date, end_date)
            
        except Exception as e:
            logger.error(f"Booking trends analysis failed: {e}")
            return {}
    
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
            
            # Analyze patterns and make predictions
            demand_indicators = []
            predictions = []
            
            for node in results.nodes:
                if node.name == "Room" and node.properties.get("room_type"):
                    indicators = {
                        "room_number": node.properties.get("room_number"),
                        "room_type": node.properties.get("room_type"),
                        "historical_occupancy": node.properties.get("occupancy_rate", 0.0),
                        "booking_trends": node.properties.get("booking_trends", []),
                        "seasonal_factors": node.properties.get("seasonal_factors", [])
                    }
                    demand_indicators.append(indicators)
            
            return self._make_demand_predictions(demand_indicators, days_ahead)
            
        except Exception as e:
            logger.error(f"Room demand prediction failed: {e}")
            return {}
    
    def _analyze_patterns(self, journey: List[Dict[str, Any]]) -> List[str]:
        """Identify patterns in guest journey"""
        patterns = []
        
        # Pattern 1: Repeat bookings
        bookings = [j for j in journey if j["relationship"] == "BOOKED_BY"]
        if len(bookings) > 2:
            patterns.append("repeat_guest")
        
        # Pattern 2: Service requests
        services = [j for j in journey if j["relationship"] == "REQUESTED_SERVICE"]
        if len(services) > 1:
            patterns.append("service_explorer")
        
        # Pattern 3: Loyalty tier analysis
        loyalty_levels = set()
        for j in journey:
            if j.get("properties", {}).get("loyalty_status"):
                loyalty_levels.add(j["properties"]["loyalty_status"])
        
        if len(loyalty_levels) > 1:
            patterns.append("loyalty_level_changes")
        
        # Pattern 4: Stay duration patterns
        stays = []
        for j in journey:
            if j["relationship"] in ["BOOKED_BY", "STAYED_IN"]:
                if "check_in_date" in j and "check_out_date" in j:
                    duration = (j["check_out_date"] - j["check_in_date"]).days
                    stays.append(duration)
        
        if stays:
            avg_stay = sum(stays) / len(stays)
            if avg_stay > 10:
                patterns.append("extended_stays")
            elif avg_stay > 5:
                patterns.append("medium_stays")
        
        return patterns
    
    def _generate_insights(self, journey: List[Dict[str, Any]], patterns: List[str]) -> List[str]:
        """Generate actionable insights from patterns"""
        insights = []
        
        if "repeat_guest" in patterns:
            insights.append("Consider loyalty program enhancement")
        
        if "early_checkout_tendency" in patterns:
            insights.append("Review checkout process for earlier departure times")
        
        if "service_explorer" in patterns:
            insights.append("Analyze service upgrade drivers for upsell opportunities")
        
        insights.append(f"Analyzed {len(journey)} events over time period")
        
        return insights
    
    def _calculate_booking_trends(self, room_bookings: List[Dict[str, Any]], start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """Calculate booking trends for room type"""
        trends = {
            "total_bookings": len(room_bookings),
            "occupancy_rate": 0.0,
            "average_stay_duration": 0,
            "revenue_per_night": 0.0,
            "cancellation_rate": 0.0
            "popular_rooms": [],
            "booking_trends": []
        }
        
        if not room_bookings:
            return trends
        
        # Calculate metrics
        total_nights = 0
        total_revenue = 0.0
        
        for room in room_bookings:
            nights = self._calculate_stay_duration(room)
            revenue = room.get("total_amount", 0) * nights
            total_nights += nights
            total_revenue += revenue
            
            trends["total_nights"] = total_nights
            trends["total_revenue"] = total_revenue
            
            # Find most popular room types
            room_type_counts = {}
            for room in room_bookings:
                room_type = room.get("room_type", "unknown")
                room_type_counts[room_type] = room_type_counts.get(room_type, 0) + 1
            
            if room_type_counts:
                most_popular = max(room_type_counts, key=room_type_counts.get)
                trends["popular_rooms"] = [{"room_type": most_popular, "count": room_type_counts[most_popular]}]
        
        return trends
    
    def _calculate_stay_duration(self, room: Dict[str, Any]) -> float:
        """Calculate stay duration from booking data"""
        check_in = room.get("check_in_date")
        check_out = room.get("check_out_date")
        
        if check_in and check_out:
            return (check_out - check_in).days
        else:
            return 0.0
    
    def _make_demand_predictions(
        self, 
        demand_indicators: List[Dict[str, Any]], 
        days_ahead: int
    ) -> Dict[str, Any]:
        """Make demand predictions based on indicators"""
        predictions = []
        
        for indicators in demand_indicators:
            # Simple linear regression based on historical patterns
            # Weights: recent more heavily, seasonal adjustment
            weights = [0.7, 0.2, 0.1]
            
            # Extract historical data safely
            historical_occupancy = indicators.get("historical_occupancy", 0.0)
            rate_per_night_values = indicators.get("rate_per_night", [])
            
            # Predict demand (simplified)
            base_demand = historical_occupancy * weights[0]
            
            # Calculate average rate safely
            if rate_per_night_values:
                base_rate = sum(rate_per_night_values) / len(rate_per_night_values)
            else:
                base_rate = 0.0
            
            # Apply seasonal factor (simplified model)
            seasonal_factor = 1.1 if days_ahead > 30 else 1.0
            base_demand = base_occupancy * base_rate
            
            # Predicted demand with weights and seasonal adjustment
            predicted_demand = min(0.95, max(0.05, base_demand * seasonal_factor))
            
            predictions.append({
                "indicator": indicators,
                "predicted_demand": predicted_demand,
                "confidence": self._calculate_model_confidence(predictions, len(demand_indicators)),
                "based_on_patterns": len(indicators)
            })
        
        return predictions
    
    def _calculate_confidence(self, indicators: List[Dict[str, Any]], days_ahead: int) -> float:
        """Calculate prediction confidence based on data quality"""
        if len(indicators) >= 10:
            return 0.8  # High confidence with rich data
        elif len(indicators) >= 5:
            return 0.6  # Medium confidence
        elif len(indicators) >= 2:
            return 0.4  # Low confidence
        else:
            return 0.2  # Low confidence