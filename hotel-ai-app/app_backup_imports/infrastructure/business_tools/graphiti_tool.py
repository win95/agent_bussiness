# hotel-ai-app/app/business_tools/graphiti_tool.py
"""
Graphiti tool for Hotel AI business operations.
Provides knowledge graph search and entity management capabilities.
"""

from typing import Dict, List, Any, Optional
from app.core.graphiti_manager import graphiti_manager
import logging

# Try to import Graphiti search configurations
try:
    from graphiti_core.search.search_config_recipes import (
        COMBINED_HYBRID_SEARCH_MMR,
        NODE_HYBRID_SEARCH_RRF,
        COMMUNITY_HYBRID_SEARCH_RRF
    )
except ImportError:
    # Fallback configurations if Graphiti core not available
    COMBINED_HYBRID_SEARCH_MMR = None
    NODE_HYBRID_SEARCH_RRF = None
    COMMUNITY_HYBRID_SEARCH_RRF = None

logger = logging.getLogger(__name__)

class GraphitiTool:
    """Business tool for Graphiti knowledge graph operations"""
    
    async def search_guest_profiles(self, guest_identifiers: List[str], limit: int = 5) -> Dict[str, Any]:
        """Search for guest profiles using Graphiti"""
        try:
            profiles = []
            
            for identifier in guest_identifiers:
                if identifier.startswith("email:"):
                    query = f"Guest profile for {identifier}"
                elif identifier.startswith("phone:"):
                    query = f"Guest with phone number {identifier}"
                else:
                    query = f"Guest {identifier}"
                
                # Search using semantic and relationships
                if COMBINED_HYBRID_SEARCH_MMR is not None:
                    search_config = COMBINED_HYBRID_SEARCH_MMR.model_copy(deep=True)
                    search_config.limit = limit
                    
                    if hasattr(graphiti_manager, 'search'):
                        results = await graphiti_manager.search(query, config=search_config)
                    else:
                        results = []  # Fallback if search method not available
                else:
                    results = []  # Fallback if Graphiti configs not available
                
                # Extract guest information
                for node in results.nodes:
                    if node.name == "Guest":
                        profile_data = {
                            "identifier": identifier,
                            "name": node.properties.get("name"),
                            "email": node.properties.get("email"),
                            "phone": node.properties.get("phone"),
                            "loyalty_level": node.properties.get("loyalty_status"),
                            "total_stays": node.properties.get("total_stays", 0),
                            "preferred_room_types": node.properties.get("room_preference", [])
                        }
                        profiles.append(profile_data)
            
                return {
                    "profiles": profiles,
                    "total_found": len(profiles),
                    "search_confidence": "high" if results.nodes else "low"
                }
                
        except Exception as e:
            logger.error(f"Guest profile search failed: {e}")
            return {"error": str(e)}
    
    async def analyze_booking_patterns(self, guest_id: str, days: int = 30) -> Dict[str, Any]:
        """Analyze booking patterns using Graphiti temporal analysis"""
        try:
            query = f"Booking patterns for guest {guest_id} over last {days} days"
            from graphiti_core.search.search_config_recipes import (
                EDGE_HYBRID_SEARCH_EPISODE_MENTIONS,
                COMBINED_HYBRID_SEARCH_MMR
            )
            
            search_config = EDGE_HYBRID_SEARCH_EPISODE_MENTIONS.model_copy()
            search_config.limit = 50
            
            results = await graphiti_manager.search(query, config=search_config)
            
            # Extract booking journey
            journey = []
            if hasattr(results, 'edges'):
                booking_events = [edge for edge in results.edges if edge.episode_id]
            else:
                booking_events = []
            
            # Analyze patterns
            patterns = self._analyze_booking_patterns(booking_events)
            
            return {
                "guest_id": guest_id,
                "time_period_days": days,
                "total_bookings": len(booking_events),
                "patterns": patterns,
                "insights": self._generate_insights(booking_events, patterns)
            }
            
        except Exception as e:
            logger.error(f"Booking pattern analysis failed: {e}")
            return {"error": str(e)}
    
    async def find_optimal_rooms_for_guest(
        self, 
        guest_id: str, 
        check_in_date: str, 
        check_out_date: str, 
        preferences: Optional[Dict] = None
        limit: int = 5
    ) -> Dict[str, Any]:
        """Find optimal room recommendations for guest based on Graphiti"""
        try:
            # Get guest profile
            profile_results = await self.search_guest_profiles([guest_id])
            
            if not profile_results.get("profiles") or not profile_results["profiles"][0]:
                return {"error": "Guest profile not found"}
            
            guest_profile = profile_results["profiles"][0]
            
            # Build search query based on preferences
            query = "Available rooms"
            if guest_profile.get("preferred_room_types"):
                room_types = guest_profile["preferred_room_types"]
                query += f" with {', '.join(room_types)}"
            
            if guest_profile.get("min_rate") and guest_profile.get("max_rate"):
                query += f" between {guest_profile['min_rate']} and {guest_profile['max_rate']}"
            
            # Search available rooms
            rooms = []
            if hasattr(graphiti_manager, 'search_available_rooms'):
                rooms = await graphiti_manager.search_available_rooms(
                    guest_preferences=preferences,
                    limit=limit
                )
            
            # Optimize recommendations based on guest history
            optimized_rooms = self._optimize_room_recommendations(rooms, guest_profile)
            
            return {
                "guest_id": guest_id,
                "recommended_rooms": optimized_rooms,
                "optimization_reason": self._get_optimization_reason(optimized_rooms, guest_profile),
                "confidence": "high" if optimized_rooms else "medium"
            }
            
        except Exception as e:
            logger.error(f"Room optimization failed: {e}")
            return {"error": str(e)}
    
    def _analyze_booking_patterns(self, booking_events: List[Dict[str, Any]]) -> List[str]:
        """Analyze patterns in booking journey"""
        patterns = []
        
        # Pattern 1: Repeat bookings
        bookings = [j for j in booking_events if j["relationship"] == "BOOKED_BY"]
        if len(bookings) > 2:
            patterns.append("repeat_guest")
        
        # Pattern 2: Early departures
        checkouts = [j for j in booking_events if j["relationship"] == "STAYED_IN" and j["properties"].get("actual_checkout_time")]
        if checkouts:
            patterns.append("early_checkout_tendency")
        
        # Pattern 3: Service upgrades
        service_events = [j for j in booking_events if j["relationship"] == "REQUESTED_SERVICE"]
        if len(service_events) > 1:
            patterns.append("service_upgrade_pattern")
        
        return patterns
    
    def _generate_insights(self, booking_events: List[Dict[str, Any]], patterns: List[str]) -> List[str]:
        """Generate actionable insights from booking patterns"""
        insights = []
        
        if "repeat_guest" in patterns:
            insights.append("Consider loyalty program enhancement")
        
        if "early_checkout_tendency" in patterns:
            insights.append("Review checkout process for earlier departure times")
        
        if "service_upgrade_pattern" in patterns:
            insights.append("Analyze service upgrade drivers for upsell opportunities")
        
        insights.append(f"Analyzed {len(booking_events)} booking events over period")
        
        return insights
    
    def _optimize_room_recommendations(self, rooms: List[Dict[str, Any]], guest_profile: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Optimize room recommendations based on guest profile and history"""
        optimized = []
        
        for room in rooms:
            room_score = self._calculate_room_score(room, guest_profile)
            
            # Add optimization reasons
            optimization_reason = ""
            
            if guest_profile.get("loyalty_status") == "gold" and room["room_type"] == "suite":
                room_score += 20
                optimization_reason = "gold_member_suite_upgrade"
            elif guest_profile.get("room_type") == room.get("room_type"):
                room_score += 15
                optimization_reason = "room_type_preference_match"
            
            if "min_rate" in guest_profile and room.get("rate_per_night") <= guest_profile.get("max_rate"):
                room_score += 10
                optimization_reason = "within_budget_preference"
            
            # Add confidence based on guest history
            if guest_profile.get("total_stays", 0) > 5:
                room_score += 5
                optimization_reason = "loyalty_guest_bonus"
            
            if room_score >= 80:
                room["recommendation_priority"] = "high"
            elif room_score >= 60:
                room["recommendation_priority"] = "medium"
            else:
                room["recommendation_priority"] = "low"
            
            optimized.append({
                **room,
                "optimization_score": room_score,
                "optimization_reason": optimization_reason,
                "recommendation_priority": room["recommendation_priority"]
            })
        
        # Sort by optimization score
        optimized.sort(key=lambda x: x["optimization_score"], reverse=True)
        
        return optimized[:3]  # Top 3 recommendations
    
    def _calculate_room_score(self, room: Dict[str, Any], guest_profile: Dict[str, Any]) -> int:
        """Calculate room optimization score based on guest profile"""
        score = 0
        
        # Base score for room type match
        room_type_matches = (
            guest_profile.get("room_type") == room.get("room_type") and
            guest_profile.get("room_type") in guest_profile.get("preferred_room_types", [])
        )
        if room_type_matches:
            score += 25
        
        # Loyalty status bonus
        if guest_profile.get("loyalty_status") == "gold":
            score += 20
        elif guest_profile.get("loyalty_status") == "platinum":
            score += 15
        elif guest_profile.get("loyalty_status") == "silver":
            score += 10
        
        # Rate range preference
        min_rate = guest_profile.get("min_rate", 0)
        max_rate = guest_profile.get("max_rate", 1000)
        room_rate = room.get("rate_per_night", 0)
        
        if min_rate and max_rate and room_rate >= min_rate and room_rate <= max_rate:
            score += 15
            # Perfect match within budget
        elif min_rate and room_rate < min_rate:
            score += 5
            # Room is below minimum preferred rate
        elif max_rate and room_rate <= max_rate:
            score += 5
            # Room is within budget but not optimal
        
        return score
    
    def _get_optimization_reason(self, room: Dict[str, Any], guest_profile: Dict[str, Any]) -> str:
        """Get human-readable optimization reason"""
        if room["optimization_reason"]:
            return room["optimization_reason"]
        
        if room.get("recommendation_priority") == "high":
            return "Highly recommended"
        elif room.get("recommendation_priority") == "medium":
            return "Recommended"
        else:
            return "Available option"

def _get_entity_name(self, entity_uuid, nodes: List[Dict[str, Any]]) -> str:
    """Get entity name from UUID"""
    for node in nodes:
        if hasattr(node, 'uuid') and node.uuid == entity_uuid:
            return node.get("name", "Unknown")
    return "Unknown"
    
    def _get_optimization_reason(self, rooms: List[Dict[str, Any]], guest_profile: Dict[str, Any]) -> str:
        """Get optimization reason for room recommendations"""
        if not rooms:
            return "No available rooms"
        
        # Get the primary optimization reason from top recommendation
        top_room = rooms[0] if rooms else {}
        reason = top_room.get("optimization_reason", "Standard recommendation")
        
        # Add context-specific reasons
        if guest_profile.get("loyalty_status") == "gold":
            reason += " with gold member benefits"
        
        return reason