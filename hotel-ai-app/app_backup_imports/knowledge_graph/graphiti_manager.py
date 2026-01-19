"""
Graphiti Knowledge Graph Manager
Main manager for Graphiti knowledge graph operations with hotel-specific features
"""
import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Any, Union
from pydantic import BaseModel
import logging

from .graphiti_client import GraphitiClient, GraphitiConfig
from .graphiti_cache import GraphitiCacheManager
from .graphiti_admin import GraphitiAdminManager

logger = logging.getLogger(__name__)


class HotelSearchConfigs(BaseModel):
    """Hotel-specific search configurations"""
    
    class GuestSearchConfig(BaseModel):
        """Configuration for guest profile searches"""
        guest_entity_types: List[str] = ["Person", "Guest"]
        relevant_attributes: List[str] = ["email", "phone", "loyalty_tier", "preferences"]
        relationship_types: List[str] = ["MADE_BOOKING", "PREFERRED_CONTACT"]
        max_results: int = 10
    
    class BookingSearchConfig(BaseModel):
        """Configuration for booking searches"""
        booking_entity_types: List[str] = ["Booking"]
        relevant_attributes: List[str] = ["booking_id", "check_in", "check_out", "status"]
        relationship_types: List[str] = ["MADE_BOOKING", "ASSIGNED_ROOM", "HANDLED_CHECKIN"]
        max_results: int = 20
    
    class RoomSearchConfig(BaseModel):
        """Configuration for room searches"""
        room_entity_types: List[str] = ["Room"]
        relevant_attributes: List[str] = ["room_number", "category", "amenities", "status"]
        relationship_types: List[str] = ["ASSIGNED_ROOM", "CONTAINS_AMENITY"]
        max_results: int = 15


class GraphitiManager:
    """
    Main Graphiti manager for hotel knowledge graph operations
    Provides high-level APIs for entity management, search, and analytics
    """
    
    def __init__(self, config: GraphitiConfig):
        self.config = config
        self.client = GraphitiClient(config)
        self.cache_manager = GraphitiCacheManager(config)
        self.admin_manager = GraphitiAdminManager(config)
        self.search_configs = HotelSearchConfigs()
        self._initialized = False
    
    async def initialize(self):
        """Initialize all Graphiti components"""
        try:
            await self.client.initialize()
            await self.cache_manager.initialize()
            await self.admin_manager.initialize()
            self._initialized = True
            logger.info("Graphiti Manager initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Graphiti Manager: {e}")
            raise
    
    # Entity Management
    async def add_entity(
        self, 
        name: str, 
        entity_type: str, 
        attributes: Dict[str, Any] = None
    ) -> str:
        """Add a new entity to the knowledge graph"""
        if not self._initialized:
            raise Exception("Graphiti Manager not initialized")
        
        entity_id = await self.client.add_entity(name, entity_type, attributes)
        
        # Cache the entity data
        entity_data = {
            "id": entity_id,
            "name": name,
            "type": entity_type,
            "attributes": attributes or {},
            "created_at": datetime.utcnow().isoformat()
        }
        await self.cache_manager.cache_entity_data(entity_id, entity_data)
        
        return entity_id
    
    async def get_entity(self, entity_id: str) -> Optional[Dict[str, Any]]:
        """Get an entity by ID, using cache when possible"""
        if not self._initialized:
            raise Exception("Graphiti Manager not initialized")
        
        # Try cache first
        cached_data = await self.cache_manager.get_cached_entity_data(entity_id)
        if cached_data:
            return cached_data
        
        # Get from database
        entity = await self.client.get_entity(entity_id)
        if entity:
            # Cache the result
            await self.cache_manager.cache_entity_data(entity_id, entity)
        
        return entity
    
    async def add_relationship(
        self,
        from_entity_id: str,
        to_entity_id: str,
        relationship_type: str,
        attributes: Dict[str, Any] = None
    ) -> str:
        """Add a relationship between two entities"""
        if not self._initialized:
            raise Exception("Graphiti Manager not initialized")
        
        rel_id = await self.client.add_relationship(
            from_entity_id, to_entity_id, relationship_type, attributes
        )
        
        # Invalidate related entity caches
        await self.cache_manager.invalidate_entity_cache(from_entity_id)
        await self.cache_manager.invalidate_entity_cache(to_entity_id)
        
        return rel_id
    
    # Search Functionality
    async def hybrid_search(
        self,
        query: str,
        search_type: str = "hybrid_rrf",
        entity_types: List[str] = None,
        limit: int = 10,
        use_cache: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Perform hybrid search using multiple strategies
        search_type: semantic, keyword, graph_traversal, hybrid_rrf, mmr, cross_encoder
        """
        if not self._initialized:
            raise Exception("Graphiti Manager not initialized")
        
        # Check cache first
        if use_cache:
            cached_results = await self.cache_manager.get_cached_search_results(query, search_type)
            if cached_results:
                logger.info(f"Cache hit for search: {query}")
                return cached_results
        
        try:
            if search_type == "semantic":
                results = await self._semantic_search(query, entity_types, limit)
            elif search_type == "keyword":
                results = await self._keyword_search(query, entity_types, limit)
            elif search_type == "graph_traversal":
                results = await self._graph_traversal_search(query, entity_types, limit)
            elif search_type == "hybrid_rrf":
                results = await self._hybrid_rrf_search(query, entity_types, limit)
            elif search_type == "mmr":
                results = await self._mmr_search(query, entity_types, limit)
            elif search_type == "cross_encoder":
                results = await self._cross_encoder_search(query, entity_types, limit)
            else:
                raise ValueError(f"Unknown search type: {search_type}")
            
            # Cache results
            if use_cache and results:
                await self.cache_manager.cache_search_results(query, search_type, results)
            
            logger.info(f"Search '{query}' ({search_type}) returned {len(results)} results")
            return results
            
        except Exception as e:
            logger.error(f"Search failed: {e}")
            raise
    
    async def _semantic_search(self, query: str, entity_types: List[str], limit: int) -> List[Dict[str, Any]]:
        """Semantic search using text similarity"""
        # For now, implement basic text search
        # In a real implementation, this would use embeddings
        results = await self.client.search_entities(query, entity_types, limit)
        return [{"entity": result, "score": 0.8, "search_type": "semantic"} for result in results]
    
    async def _keyword_search(self, query: str, entity_types: List[str], limit: int) -> List[Dict[str, Any]]:
        """Keyword-based search"""
        results = await self.client.search_entities(query, entity_types, limit)
        return [{"entity": result, "score": 0.7, "search_type": "keyword"} for result in results]
    
    async def _graph_traversal_search(self, query: str, entity_types: List[str], limit: int) -> List[Dict[str, Any]]:
        """Graph traversal-based search"""
        # Find entities, then traverse their relationships
        seed_results = await self.client.search_entities(query, entity_types, min(limit//2, 5))
        
        if not seed_results:
            return []
        
        # Get related entities
        all_results = []
        for seed_entity in seed_results:
            entity_id = seed_entity.get("id")
            if entity_id:
                relationships = await self.client.get_entity_relationships(entity_id, limit=limit//2)
                for rel_data in relationships:
                    related_entity = rel_data.get("to_entity") if rel_data.get("from_entity", {}).get("id") == entity_id else rel_data.get("from_entity")
                    if related_entity and related_entity not in all_results:
                        all_results.append(related_entity)
        
        return [{"entity": result, "score": 0.6, "search_type": "graph_traversal"} for result in all_results[:limit]]
    
    async def _hybrid_rrf_search(self, query: str, entity_types: List[str], limit: int) -> List[Dict[str, Any]]:
        """Reciprocal Rank Fusion (RRF) hybrid search"""
        k = 60  # RRF constant
        
        # Get results from multiple strategies
        semantic_results = await self._semantic_search(query, entity_types, limit)
        keyword_results = await self._keyword_search(query, entity_types, limit)
        graph_results = await self._graph_traversal_search(query, entity_types, limit)
        
        # Combine using RRF
        entity_scores = {}
        all_results = []
        
        for strategy_results in [semantic_results, keyword_results, graph_results]:
            for i, result in enumerate(strategy_results):
                entity_id = result["entity"].get("id")
                if entity_id:
                    rank = i + 1
                    rrf_score = 1.0 / (k + rank)
                    
                    if entity_id in entity_scores:
                        entity_scores[entity_id]["score"] += rrf_score
                        entity_scores[entity_id]["strategies"].append(result["search_type"])
                    else:
                        entity_scores[entity_id] = {
                            "entity": result["entity"],
                            "score": rrf_score,
                            "strategies": [result["search_type"]]
                        }
                        all_results.append(entity_scores[entity_id])
        
        # Sort by RRF score
        all_results.sort(key=lambda x: x["score"], reverse=True)
        
        # Add search_type info
        for result in all_results[:limit]:
            result["search_type"] = "hybrid_rrf"
            result["strategy_count"] = len(result["strategies"])
        
        return all_results[:limit]
    
    async def _mmr_search(self, query: str, entity_types: List[str], limit: int) -> List[Dict[str, Any]]:
        """Maximal Marginal Relevance search for diversity"""
        # Get initial results
        initial_results = await self._semantic_search(query, entity_types, limit * 2)
        
        if len(initial_results) <= limit:
            return initial_results
        
        # Simple MMR implementation - select diverse results
        selected = [initial_results[0]]
        remaining = initial_results[1:]
        
        while len(selected) < limit and remaining:
            # Find result with maximal marginal relevance
            best_idx = 0
            best_score = -1
            
            for i, result in enumerate(remaining):
                # Calculate similarity to already selected
                min_sim = 1.0
                for sel in selected:
                    # Simple similarity based on entity type and name overlap
                    sim = self._calculate_entity_similarity(result["entity"], sel["entity"])
                    min_sim = min(min_sim, sim)
                
                # MMR score: relevance - lambda * similarity
                relevance = result["score"]
                lambda_param = 0.5
                mmr_score = lambda_param * relevance - (1 - lambda_param) * min_sim
                
                if mmr_score > best_score:
                    best_score = mmr_score
                    best_idx = i
            
            selected.append(remaining.pop(best_idx))
        
        for result in selected:
            result["search_type"] = "mmr"
        
        return selected
    
    async def _cross_encoder_search(self, query: str, entity_types: List[str], limit: int) -> List[Dict[str, Any]]:
        """Cross-encoder reranking search"""
        # For now, return semantic results
        # In a real implementation, this would use cross-encoder models
        results = await self._semantic_search(query, entity_types, limit * 2)
        
        # Mock reranking scores
        for result in results:
            result["score"] = min(1.0, result["score"] * 1.2)
            result["search_type"] = "cross_encoder"
        
        return results[:limit]
    
    def _calculate_entity_similarity(self, entity1: Dict, entity2: Dict) -> float:
        """Calculate similarity between two entities"""
        # Simple similarity based on type and name
        type_match = 1.0 if entity1.get("type") == entity2.get("type") else 0.5
        name1 = entity1.get("name", "").lower()
        name2 = entity2.get("name", "").lower()
        
        if name1 == name2:
            name_match = 1.0
        elif name1 in name2 or name2 in name1:
            name_match = 0.8
        else:
            name_match = 0.2
        
        return (type_match + name_match) / 2
    
    # Hotel-specific Search Methods
    async def search_guest_profiles(
        self,
        emails: List[str] = None,
        names: List[str] = None,
        loyalty_tiers: List[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Search for guest profiles with filters"""
        query_parts = []
        
        if emails:
            query_parts.extend(emails)
        if names:
            query_parts.extend(names)
        if loyalty_tiers:
            query_parts.extend(loyalty_tiers)
        
        query = " ".join(query_parts) if query_parts else "guest"
        entity_types = ["Person", "Guest"]
        
        results = await self.hybrid_search(query, "hybrid_rrf", entity_types, limit)
        
        # Filter by specific criteria if provided
        if emails or loyalty_tiers:
            filtered_results = []
            for result in results:
                entity = result["entity"]
                attributes = entity.get("attributes", {})
                
                # Check email filter
                if emails and attributes.get("email") not in emails:
                    continue
                
                # Check loyalty tier filter
                if loyalty_tiers and attributes.get("loyalty_tier") not in loyalty_tiers:
                    continue
                
                filtered_results.append(result)
            
            return filtered_results
        
        return results
    
    async def search_booking_journeys(
        self,
        booking_ids: List[str] = None,
        guest_ids: List[str] = None,
        include_relationships: bool = True,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """Search for booking journeys and related entities"""
        if booking_ids:
            query = " ".join(booking_ids)
        elif guest_ids:
            query = " ".join(guest_ids)
        else:
            query = "booking"
        
        entity_types = ["Booking"]
        results = await self.hybrid_search(query, "hybrid_rrf", entity_types, limit)
        
        if include_relationships:
            # Add relationship information
            for result in results:
                entity_id = result["entity"].get("id")
                if entity_id:
                    relationships = await self.client.get_entity_relationships(entity_id, limit=10)
                    result["relationships"] = relationships
        
        return results
    
    async def search_available_rooms(
        self,
        preferences: List[str] = None,
        room_types: List[str] = None,
        amenities: List[str] = None,
        limit: int = 15
    ) -> List[Dict[str, Any]]:
        """Search for available rooms based on criteria"""
        query_parts = []
        
        if room_types:
            query_parts.extend(room_types)
        if amenities:
            query_parts.extend(amenities)
        if preferences:
            query_parts.extend(preferences)
        
        query = " ".join(query_parts) if query_parts else "room available"
        entity_types = ["Room"]
        
        results = await self.hybrid_search(query, "hybrid_rrf", entity_types, limit)
        
        # Filter by availability and specific criteria
        filtered_results = []
        for result in results:
            entity = result["entity"]
            attributes = entity.get("attributes", {})
            
            # Check if room is available
            if attributes.get("status") != "available":
                continue
            
            # Check room type filter
            if room_types and attributes.get("category") not in room_types:
                continue
            
            # Check amenities filter
            if amenities:
                room_amenities = attributes.get("amenities", [])
                if not any(amenity in room_amenities for amenity in amenities):
                    continue
            
            filtered_results.append(result)
        
        return filtered_results
    
    async def search_staff_expertise(
        self,
        expertise_areas: List[str] = None,
        departments: List[str] = None,
        roles: List[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Search for staff based on expertise and role"""
        query_parts = []
        
        if expertise_areas:
            query_parts.extend(expertise_areas)
        if departments:
            query_parts.extend(departments)
        if roles:
            query_parts.extend(roles)
        
        query = " ".join(query_parts) if query_parts else "staff"
        entity_types = ["Person", "Staff"]
        
        results = await self.hybrid_search(query, "hybrid_rrf", entity_types, limit)
        
        # Filter by staff-specific criteria
        filtered_results = []
        for result in results:
            entity = result["entity"]
            attributes = entity.get("attributes", {})
            
            # Check if this is staff
            if not attributes.get("role") and not attributes.get("department"):
                continue
            
            # Check expertise filter
            if expertise_areas:
                staff_expertise = attributes.get("expertise", [])
                if not any(expertise in staff_expertise for expertise in expertise_areas):
                    continue
            
            # Check department filter
            if departments and attributes.get("department") not in departments:
                continue
            
            # Check role filter
            if roles and attributes.get("role") not in roles:
                continue
            
            filtered_results.append(result)
        
        return filtered_results
    
    # Analytics Methods
    async def analyze_guest_patterns(
        self,
        guest_ids: List[str],
        pattern_types: List[str] = None
    ) -> List[Dict[str, Any]]:
        """Analyze guest behavior patterns"""
        patterns = []
        
        for guest_id in guest_ids:
            guest_entity = await self.get_entity(guest_id)
            if not guest_entity:
                continue
            
            guest_patterns = {
                "guest_id": guest_id,
                "guest_name": guest_entity.get("name"),
                "patterns": []
            }
            
            # Analyze booking patterns
            if not pattern_types or "repeat_bookings" in pattern_types:
                relationships = await self.client.get_entity_relationships(
                    guest_id, ["MADE_BOOKING"], limit=50
                )
                
                booking_count = len(relationships)
                if booking_count > 1:
                    guest_patterns["patterns"].append({
                        "type": "repeat_bookings",
                        "count": booking_count,
                        "frequency": "high" if booking_count > 5 else "medium" if booking_count > 2 else "low"
                    })
            
            # Analyze service preferences
            if not pattern_types or "service_preferences" in pattern_types:
                attributes = guest_entity.get("attributes", {})
                preferences = attributes.get("preferences", [])
                if preferences:
                    guest_patterns["patterns"].append({
                        "type": "service_preferences",
                        "preferences": preferences
                    })
            
            patterns.append(guest_patterns)
        
        return patterns
    
    async def get_relationship_strength(
        self,
        entity_id: str,
        relationship_types: List[str] = None,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """Analyze relationship strength for an entity"""
        relationships = await self.client.get_entity_relationships(
            entity_id, relationship_types, limit
        )
        
        # Calculate strength scores based on relationship attributes and frequency
        scored_relationships = []
        for rel_data in relationships:
            rel_info = rel_data.get("relationship", {})
            rel_attributes = rel_info.get("attributes", {})
            
            # Calculate strength score
            strength = 0.5  # Base strength
            
            # Boost based on relationship attributes
            if rel_attributes.get("frequency"):
                strength += min(0.3, rel_attributes["frequency"] * 0.1)
            
            if rel_attributes.get("duration"):
                strength += min(0.2, rel_attributes["duration"] * 0.01)
            
            if rel_attributes.get("satisfaction_score"):
                strength += rel_attributes["satisfaction_score"] * 0.2
            
            rel_data["strength_score"] = min(1.0, strength)
            scored_relationships.append(rel_data)
        
        # Sort by strength
        scored_relationships.sort(key=lambda x: x.get("strength_score", 0), reverse=True)
        
        return scored_relationships
    
    async def generate_recommendations(
        self,
        guest_id: str,
        context: str = "general",
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """Generate personalized recommendations based on graph data"""
        guest_entity = await self.get_entity(guest_id)
        if not guest_entity:
            return []
        
        recommendations = []
        guest_attributes = guest_entity.get("attributes", {})
        
        # Room recommendations based on preferences
        if context in ["general", "booking"]:
            preferences = guest_attributes.get("preferences", [])
            if preferences:
                room_results = await self.search_available_rooms(
                    preferences=preferences,
                    limit=limit
                )
                
                for result in room_results[:3]:
                    room = result["entity"]
                    recommendations.append({
                        "type": "room",
                        "title": f"Recommended: {room.get('name', room.get('attributes', {}).get('room_number', 'Unknown'))}",
                        "description": f"Matches your preferences: {', '.join(preferences[:3])}",
                        "confidence": result["score"],
                        "data": room
                    })
        
        # Staff recommendations based on past interactions
        if context in ["general", "service"]:
            relationships = await self.client.get_entity_relationships(
                guest_id, ["PREFERRED_CONTACT", "HANDLED_BY"], limit=10
            )
            
            if relationships:
                # Find preferred staff
                staff_recommendations = {}
                for rel_data in relationships:
                    rel_attributes = rel_data.get("relationship", {}).get("attributes", {})
                    from_entity = rel_data.get("from_entity")
                    to_entity = rel_data.get("to_entity")
                    
                    # Determine which entity is staff
                    staff_entity = None
                    if from_entity and from_entity.get("type") in ["Person", "Staff"]:
                        staff_entity = from_entity
                    elif to_entity and to_entity.get("type") in ["Person", "Staff"]:
                        staff_entity = to_entity
                    
                    if staff_entity:
                        staff_id = staff_entity.get("id")
                        score = rel_attributes.get("satisfaction_score", 0.5)
                        
                        if staff_id not in staff_recommendations or score > staff_recommendations[staff_id]["score"]:
                            staff_recommendations[staff_id] = {
                                "entity": staff_entity,
                                "score": score,
                                "reason": rel_attributes.get("reason", "Previous positive interaction")
                            }
                
                # Sort staff by score and add recommendations
                sorted_staff = sorted(staff_recommendations.values(), key=lambda x: x["score"], reverse=True)
                
                for staff_data in sorted_staff[:2]:
                    staff = staff_data["entity"]
                    recommendations.append({
                        "type": "staff",
                        "title": f"Recommended Staff: {staff.get('name')}",
                        "description": staff_data["reason"],
                        "confidence": staff_data["score"],
                        "data": staff
                    })
        
        # Sort recommendations by confidence
        recommendations.sort(key=lambda x: x["confidence"], reverse=True)
        
        return recommendations[:limit]
    
    async def close(self):
        """Close the Graphiti manager and all components"""
        try:
            await self.client.close()
            await self.cache_manager.close()
            await self.admin_manager.close()
            self._initialized = False
            logger.info("Graphiti Manager closed")
        except Exception as e:
            logger.error(f"Error closing Graphiti Manager: {e}")