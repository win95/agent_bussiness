"""
Simple Graphiti Manager Fallback
Basic knowledge graph search functionality when Graphiti is not available
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import random

logger = logging.getLogger(__name__)


class SimpleGraphitiManager:
    """Simple fallback for Graphiti functionality"""
    
    def __init__(self):
        self.available = False
        self._generate_mock_data()
    
    def _generate_mock_data(self):
        """Generate mock knowledge graph data for fallback operations"""
        # Mock spa services
        self.mock_spa_services = [
            {"id": "service_001", "name": "Couples Massage", "category": "spa", "description": "90-minute massage for couples"},
            {"id": "service_002", "name": "Individual Massage", "category": "spa", "description": "Deep tissue massage"},
            {"id": "service_003", "name": "Facial Treatment", "category": "spa", "description": "Rejuvenating facial treatment"},
            {"id": "service_004", "name": "Wellness Consultation", "category": "spa", "description": "Health and wellness consultation"}
        ]
        
        # Mock guest profiles
        self.mock_guest_profiles = [
            {
                "id": "guest_001", "name": "John Smith", "email": "john.smith@email.com", 
                "loyalty_tier": "Gold", "preferences": {"room_type": "Suite", "floor": "High", "away_from_elevator": False},
                "stay_history": {"total_stays": 15, "last_visit": "2023-12-15"}
            },
            {
                "id": "guest_002", "name": "Jane Doe", "email": "jane.doe@email.com", 
                "loyalty_tier": "Platinum", "preferences": {"room_type": "Presidential Suite", "spa_preferences": ["massage"]},
                "stay_history": {"total_stays": 25, "last_visit": "2024-01-10"}
            }
        ]
        
        # Mock staff expertise
        self.mock_staff_expertise = [
            {
                "id": "staff_001", "name": "Sarah Johnson", "role": "Lead Therapist", "department": "spa",
                "skills": ["massage", "aromatherapy", "wellness_consultation"], "experience_years": 8, "rating": 4.8
            },
            {
                "id": "staff_002", "name": "Michael Chen", "role": "Concierge", "department": "front_desk",
                "skills": ["concierge", "guest_services", "local_knowledge", "problem_resolution"], "experience_years": 12, "rating": 4.9"
            }
        ]
        
        # Mock hotel services
        self.mock_services = [
            {"id": "service_003", "name": "Fine Dining", "category": "restaurant", "description": "7-course fine dining experience"},
            {"id": "service_004", "name": "Room Service", "category": "dining", "description": "In-room dining delivery"},
            {"id": "service_005", "name": "Concierge", "category": "service", "description": "Personal assistance and recommendations"},
            {"id": "service_006", "name": "Valet Parking", "category": "service", "description": "Vehicle parking and retrieval"}
        ]
    
    async def search(self, query: str, search_type: str = "hybrid_rrf", entity_types: Optional[List[str]] = None, limit: int = 10) -> Dict[str, Any]:
        """Fallback search implementation"""
        if not self.available:
            logger.warning("Graphiti fallback - returning mock results")
            return self._mock_search(query, entity_types, limit)
        
        try:
            # Use simple keyword matching for mock search
            results = []
            query_lower = query.lower()
            
            # Search services
            for service in self.mock_services:
                if self._matches_query(query_lower, [service["name"].lower(), service["description"].lower()]):
                    results.append({
                        "id": service["id"],
                        "text": service["name"],
                        "type": "service",
                        "category": service["category"],
                        "score": random.uniform(0.7, 0.9),
                        "metadata": service
                    })
            
            # Search guest profiles
            if any(keyword in query_lower for keyword in ["guest", "profile", "loyalty", "history"]):
                for profile in self.mock_guest_profiles:
                    if self._matches_query(query_lower, [profile["name"].lower(), profile["email"].lower()]):
                        results.append({
                            "id": profile["id"],
                            "text": f"Guest: {profile['name']} (Loyalty: {profile['loyalty_tier']})",
                            "type": "guest",
                            "category": "profile",
                            "score": random.uniform(0.8, 0.95),
                            "metadata": profile
                        })
            
            # Search staff expertise
            if any(keyword in query_lower for keyword in ["staff", "expert", "skill", "massage", "therapy", "concierge"]):
                for staff in self.mock_staff_expertise:
                    if self._matches_query(query_lower, [staff["name"].lower()] + [skill.lower() for skill in staff["skills"]]):
                        results.append({
                            "id": staff["id"],
                            "text": f"Staff: {staff['name']} - {staff['role']} with {', '.join(staff['skills'])}",
                            "type": "staff",
                            "category": staff["department"],
                            "score": random.uniform(0.75, 0.95),
                            "metadata": staff
                        })
            
            # Search mock data if nothing matched
            if not results and limit > 0:
                results.append({
                    "id": f"mock_{random.randint(1000, 9999)}",
                    "text": f"Search result for: {query}",
                    "type": "general",
                    "category": "general",
                    "score": 0.5,
                    "metadata": {"query": query}
                })
            
            # Limit results
            results = results[:limit] if results else []
            
            logger.info(f"Fallback search returned {len(results)} results for query: {query}")
            return {
                "success": True,
                "query": query,
                "search_type": search_type,
                "entity_types": entity_types or [],
                "limit": limit,
                "results": results,
                "total_count": len(results),
                "search_time": datetime.utcnow().isoformat()
            }
    
    def _matches_query(self, query: str, keywords: List[str]) -> bool:
        """Check if query matches any keywords"""
        return any(keyword in query for keyword in keywords)
    
    async def search_guest_profiles(self, emails: Optional[List[str]] = None, names: Optional[List[str]] = None, loyalty_tiers: Optional[List[str]] = None, limit: int = 10) -> Dict[str, Any]:
        """Search guest profiles with fallback"""
        if not self.available:
            return {"success": False, "error": "Graphiti fallback not available", "results": []}
        
        try:
            profiles = self.mock_guest_profiles
            filtered = []
            
            for profile in profiles:
                include = True
                if emails and profile["email"] not in emails:
                    include = False
                if names and profile["name"] not in names:
                    include = False
                if loyalty_tiers and profile["loyalty_tier"] not in loyalty_tiers:
                    include = False
                
                if include:
                    filtered.append(profile)
            
            return {
                "success": True,
                "emails": emails or [],
                "names": names or [],
                "loyalty_tiers": loyalty_tiers or [],
                "results": filtered[:limit],
                "total_count": len(filtered)
            }
        except Exception as e:
            logger.error(f"Failed to search guest profiles: {e}")
            return {"success": False, "error": str(e), "results": []}
    
    async def search_staff_expertise(self, expertise_areas: Optional[List[str]] = None, departments: Optional[List[str]] = None, roles: Optional[List[str]] = None, limit: int = 10) -> Dict[str, Any]:
        """Search staff expertise with fallback"""
        if not self.available:
            return {"success": False, "error": "Graphiti fallback not available", "results": []}
        
        try:
            staff = self.mock_staff_expertise
            filtered = []
            
            for staff_member in staff:
                include = True
                
                # Filter by expertise areas
                if expertise_areas and not any(expertise.lower() in staff_member["skills"] for expertise in expertise_areas):
                    include = False
                
                # Filter by departments
                if departments and staff_member["department"] not in departments:
                    include = False
                
                # Filter by roles
                if roles and staff_member["role"] not in roles:
                    include = False
                
                if include:
                    filtered.append(staff_member)
            
            return {
                "success": True,
                "expertise_areas": expertise_areas or [],
                "departments": departments or [],
                "roles": roles or [],
                "results": filtered[:limit],
                "total_count": len(filtered)
            }
        except Exception as e:
            logger.error(f"Failed to search staff expertise: {e}")
            return {"success": False, "error": str(e), "results": []}
    
    async def generate_recommendations(self, guest_id: str, context: str = "general", limit: int = 5) -> Dict[str, Any]:
        """Generate personalized recommendations with fallback"""
        if not self.available:
            return {"success": False, "error": "Graphiti fallback not available", "recommendations": []}
        
        try:
            # Find guest profile
            profile = None
            for guest in self.mock_guest_profiles:
                if guest["id"] == guest_id:
                    profile = guest
                    break
            
            if not profile:
                return {"success": False, "error": "Guest profile not found", "recommendations": []}
            
            # Generate recommendations based on preferences
            recommendations = []
            
            if context == "spa" and "spa" in profile.get("preferences", {}).get("spa_services", []):
                recommendations.extend([
                    {
                        "recommendation": f"Based on your preference for spa services, we recommend our {profile['name']}'s favorite packages",
                        "type": "service_recommendation",
                        "score": 0.9,
                        "confidence": "high"
                    }
                ])
            
            if context == "dining" and profile.get("loyalty_tier") in ["Gold", "Platinum"]:
                recommendations.extend([
                    {
                        "recommendation": f"As a {profile['loyalty_tier']} member, enjoy priority restaurant reservations",
                        "type": "dining_recommendation",
                        "score": 0.85,
                        "confidence": "high"
                    }
                ])
            
            # Add general hotel services
            recommendations.append({
                "recommendation": f"Enjoy our full range of hotel services during your stay, {profile['name']}",
                "type": "general_recommendation",
                "score": 0.7,
                "confidence": "medium"
            })
            
            recommendations = recommendations[:limit] if recommendations else []
            
            return {
                "success": True,
                "guest_id": guest_id,
                "context": context,
                "recommendations": recommendations,
                "count": len(recommendations)
            }
        except Exception as e:
            logger.error(f"Failed to generate recommendations: {e}")
            return {"success": False, "error": str(e), "recommendations": []}
    
    async def health_check(self) -> Dict[str, Any]:
        """Health check for Graphiti manager"""
        return {
            "status": "healthy" if self.available else "fallback_only",
            "available": self.available,
            "graphiti_connected": self.available,  # Simplified - if Graphiti is available
            "mock_data_loaded": True,
            "last_check": datetime.utcnow().isoformat(),
            "mock_services_count": len(self.mock_services),
            "mock_guests_count": len(self.mock_guest_profiles),
            "mock_staff_count": len(self.mock_staff_expertise)
        }
    
    def get_available_search_types(self) -> List[str]:
        """Get available search types"""
        return ["hybrid_rrf", "keyword", "exact_match", "service_search", "guest_search", "staff_search"]


# Global fallback manager instance
simple_graphiti_manager = SimpleGraphitiManager()