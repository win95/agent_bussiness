# hotel-ai-app/app/core/graphiti_manager.py
"""
Manages Graphiti knowledge graph integration for Hotel AI.
Provides unified interface for semantic, keyword, and graph-based searches.
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime

# Import Graphiti and Neo4j
try:
    from graphiti_core import Graphiti
    from graphiti_core.llm_client import OpenAIClient
    from graphiti_core.driver.neo4j_driver import Neo4jDriver
except ImportError as e:
    # Fallback to simple search if Graphiti not available
    logging.warning(f"Graphiti not available: {e}")
    Graphiti = None
    Neo4jDriver = None

logger = logging.getLogger(__name__)


class GraphitiManager:
    """Manages Graphiti knowledge graph for Hotel AI operations"""
    
    def __init__(self, neo4j_uri: str, openai_api_key: str):
        """Initialize Graphiti manager with Neo4j backend"""
        if not Graphiti:
            logger.warning("Graphiti not available - using fallback search")
            self.available = False
            return
            
        self.neo4j_driver = Neo4jDriver(uri=neo4j_uri)
        self.llm_client = OpenAIClient(api_key=openai_api_key)
        self.available = True
        
        try:
            self.graphiti = Graphiti(
                llm_client=self.llm_client,
                database=self.neo4j_driver
            )
            logger.info("Graphiti initialized with Neo4j backend")
        except Exception as e:
            logger.error(f"Failed to initialize Graphiti: {e}")
            self.available = False
    
    async def initialize(self):
        """Initialize Graphiti and register hotel entities"""
        if not self.available:
            return False
            
        await self.graphiti._initialize_database()
        await self._register_hotel_entities()
        logger.info("Graphiti database initialized with hotel entities")
        return True
    
    async def _register_hotel_entities(self):
        """Register hotel-specific entity types"""
        from graphiti_core import Node
        
        # Define Guest entity
        await self.graphiti.register_entity(Node(
            name="Guest",
            description="Hotel guest with booking history and preferences",
            properties={
                "email": "string",
                "phone": "string", 
                "arrival_date": "datetime",
                "departure_date": "datetime",
                "room_preference": "string",
                "loyalty_status": "string"
            }
        ))
        
        # Define Booking entity
        await self.graphiti.register_entity(Node(
            name="Booking",
            description="Hotel room reservation",
            properties={
                "booking_id": "string",
                "guest_id": "string",
                "room_id": "string",
                "status": "string",  # confirmed, pending, cancelled
                "total_amount": "float",
                "check_in_date": "datetime",
                "check_out_date": "datetime",
                "special_requests": "array[string]"
            }
        ))
        
        # Define Room entity
        await self.graphiti.register_entity(Node(
            name="Room",
            description="Hotel room with attributes",
            properties={
                "room_number": "string",
                "room_type": "string",  # single, double, suite, etc.
                "floor": "integer",
                "capacity": "integer",
                "amenities": "array[string]",
                "rate_per_night": "float",
                "status": "string"  # available, occupied, maintenance
            }
        ))
        
        # Define Staff entity
        await self.graphiti.register_entity(Node(
            name="Staff",
            description="Hotel staff member",
            properties={
                "staff_id": "string",
                "name": "string",
                "role": "string",  # reception, housekeeping, maintenance, management
                "department": "string",
                "skills": "array[string]",
                "status": "string"  # on_duty, off_duty, on_break
                "current_task": "string"
            }
        ))
        
        # Define Service entity
        await self.graphiti.register_entity(Node(
            name="Service",
            description="Hotel service offering",
            properties={
                "service_id": "string",
                "name": "string",
                "description": "string",
                "category": "string",  # accommodation, dining, entertainment, etc.
                "duration": "integer",  # in minutes
                "price": "float",
                "available_times": "array[string]",
                "metadata": "object"
            }
        ))
        
        logger.info("Hotel entities registered in Graphiti")
    
    async def search_guest_relationships(self, guest_name: str, limit: int = 10):
        """Search for relationships involving a specific guest"""
        if not self.available:
            return []
        
        try:
            from graphiti_core.search.search_config_recipes import (
                NODE_HYBRID_SEARCH_RRF,
                COMBINED_HYBRID_SEARCH_MMR,
                EDGE_HYBRID_SEARCH_RRF,
                COMMUNITY_HYBRID_SEARCH_RRF
            )
            
            search_config = NODE_HYBRID_SEARCH_RRF.model_copy(deep=True)
            search_config.limit = limit
            
            query = f"Guest {guest_name} relationships"
            results = await self.graphiti.search(query, config=search_config)
            
            # Format relationships for API response
            relationships = []
            for edge in results.edges:
                relationships.append({
                    "type": self._map_relationship_type(edge),
                    "source_uuid": edge.source_uuid,
                    "target_uuid": edge.target_uuid,
                    "properties": edge.metadata,
                    "confidence": edge.score,
                    "created_at": edge.created_at,
                    "source_name": self._get_entity_name(edge.source_uuid, results.nodes),
                    "target_name": self._get_entity_name(edge.target_uuid, results.nodes)
                })
            
            return relationships
            
        except Exception as e:
            logger.error(f"Guest relationship search failed: {e}")
            return []
    
    async def search_booking_journey(self, booking_id: str, limit: int = 20):
        """Search for complete booking journey and related entities"""
        if not self.available:
            return {}
        
        try:
            from graphiti_core.search.search_config_recipes import (
                EDGE_HYBRID_SEARCH_EPISODE_MENTIONS,
                EDGE_HYBRID_SEARCH_RRF,
                COMBINED_HYBRID_SEARCH_MMR,
                COMMUNITY_HYBRID_SEARCH_RRF
            )
            
            search_config = EDGE_HYBRID_SEARCH_EPISODE_MENTIONS.model_copy()
            search_config.limit = limit
            
            query = f"Booking {booking_id} complete journey"
            results = await self.graphiti.search(query, config=search_config)
            
            # Extract journey events
            journey = []
            for edge in results.edges:
                if edge.episode_id == booking_id:
                    journey.append({
                        "timestamp": edge.created_at,
                        "relationship": self._map_relationship_type(edge),
                        "source_uuid": edge.source_uuid,
                        "target_uuid": edge.target_uuid,
                        "properties": edge.metadata
                    })
            
            return {
                "booking_id": booking_id,
                "journey": journey,
                "total_events": len(journey)
            }
            
        except Exception as e:
            logger.error(f"Booking journey search failed: {e}")
            return {}
    
    async def search_available_rooms(self, guest_preferences: Optional[Dict] = None, limit: int = 5):
        """Search for available rooms based on guest preferences"""
        if not self.available:
            return []
        
        try:
            # Build semantic search query
            query = "Available rooms"
            if guest_preferences:
                if "room_type" in guest_preferences:
                    query += f" with {guest_preferences['room_type']}"
                if "amenities" in guest_preferences:
                    amenities = guest_preferences["amenities"]
                    if amenities:
                        query += f" with {', '.join(amenities)}"
            
            from graphiti_core.search.search_config_recipes import (
                NODE_HYBRID_SEARCH_RRF,
                COMBINED_HYBRID_SEARCH_MMR
            )
            
            search_config = NODE_HYBRID_SEARCH_RRF.model_copy(deep=True)
            search_config.limit = limit
            
            results = await self.graphiti.search(query, config=search_config)
            
            # Format room results
            rooms = []
            for node in results.nodes:
                if node.name == "Room":
                    rooms.append({
                        "uuid": node.uuid,
                        "room_number": node.properties.get("room_number"),
                        "room_type": node.properties.get("room_type"),
                        "capacity": node.properties.get("capacity"),
                        "amenities": node.properties.get("amenities", []),
                        "rate_per_night": node.properties.get("rate_per_night"),
                        "status": node.properties.get("status")
                    })
            
            return rooms
            
        except Exception as e:
            logger.error(f"Room search failed: {e}")
            return []
    
    async def search_staff_expertise(self, skill: str, department: Optional[str] = None, limit: int = 5):
        """Search for staff with specific expertise across departments"""
        if not self.available:
            return []
        
        try:
            from graphiti_core.search.search_config_recipes import (
                NODE_HYBRID_SEARCH_RRF,
                COMMUNITY_HYBRID_SEARCH_RRF
            )
            
            search_config = NODE_HYBRID_SEARCH_RRF.model_copy()
            search_config.limit = limit
            
            # Build query for staff with specific skill
            query = f"Staff with {skill} expertise"
            if department:
                query += f" in {department} department"
            
            results = await self.graphiti.search(query, config=search_config)
            
            # Format staff results
            staff = []
            for node in results.nodes:
                if node.name == "Staff":
                    staff.append({
                        "uuid": node.uuid,
                        "name": node.properties.get("name"),
                        "role": node.properties.get("role"),
                        "department": node.properties.get("department"),
                        "skills": node.properties.get("skills", []),
                        "status": node.properties.get("status")
                    })
            
            return staff
            
        except Exception as e:
            logger.error(f"Staff expertise search failed: {e}")
            return []
    
    def _map_relationship_type(self, edge):
        """Map Graphiti edge types to hotel domain relationships"""
        relationship_map = {
            "BOOKED_BY": "made_booking",
            "STAYED_IN": "stayed_in",
            "REQUESTED_SERVICE": "requested_service",
            "PAID_FOR": "paid_for",
            "WORKED_WITH": "collaborated_with",
            "REPORTED_TO": "reported_to",
            "MEMBER_OF": "member_of_team",
            "SUPERVISED_BY": "supervised_by"
        }
        
        return relationship_map.get(edge.relationship_name, edge.relationship_name)
    
    def _get_entity_name(self, entity_uuid, nodes):
        """Get entity name from UUID"""
        for node in nodes:
            if node.uuid == entity_uuid:
                return node.name
        return "Unknown"


# Global Graphiti manager instance
graphiti_manager = GraphitiManager(
    neo4j_uri="bolt://localhost:7687",
    openai_api_key="your-openai-key-here"  # This should come from settings
)