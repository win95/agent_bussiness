# ai-pms-app/core/graphiti_manager.py
"""
Manages Graphiti knowledge graph integration for AI PMS.
Provides unified interface for semantic, keyword, and graph-based searches.
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime

# Import Graphiti and Neo4j with fallback handling
try:
    from graphiti_core import Graphiti
    from graphiti_core.llm_client import OpenAIClient
    from graphiti_core.driver.neo4j_driver import Neo4jDriver
except ImportError as e:
    logging.warning(f"Graphiti core not available: {e}")
    Graphiti = None
    Neo4jDriver = None
    # Try to import neo4j-ogm directly if Graphiti core unavailable
    try:
        from neo4j_ogm import OGMGraphSession
        Neo4jDriver = None
    except ImportError:
        logging.warning("Neither Graphiti core nor neo4j-ogm available - using mock search")
        Graphiti = None
        Neo4jDriver = None

from .config import settings

logger = logging.getLogger(__name__)


class GraphitiManager:
    """Manages Graphiti knowledge graph for Hotel AI operations"""
    
    def __init__(self, neo4j_uri: Optional[str] = None, openai_api_key: Optional[str] = None):
        """Initialize Graphiti manager with Neo4j backend"""
        if not Graphiti:
            logger.warning("Graphiti not available - using fallback search")
            self._available = False
            self.graphiti = None
            return
            
        # Use settings if parameters not provided
        neo4j_uri = neo4j_uri or settings.NEO4J_URI
        openai_api_key = openai_api_key or settings.OPENAI_API_KEY
        
        # Neo4j driver initialization with fallback for missing arguments
        neo4j_config = {
            'uri': neo4j_uri,
            'database': 'neo4j'
        }
        
        # Add credentials if available
        if settings.NEO4J_USERNAME and settings.NEO4J_PASSWORD:
            neo4j_config['auth'] = (settings.NEO4J_USERNAME, settings.NEO4J_PASSWORD)
        
        try:
            self.neo4j_driver = Neo4jDriver(**neo4j_config)
        except Exception as e:
            logger.warning(f"Failed to initialize Neo4j driver with credentials, trying without auth: {e}")
            try:
                # Try without authentication for local development
                self.neo4j_driver = Neo4jDriver(uri=neo4j_uri)
            except Exception as e2:
                logger.error(f"Failed to initialize Neo4j driver completely: {e2}")
                self.neo4j_driver = None
            self.llm_client = OpenAIClient(api_key=openai_api_key)
            self._available = True
            
            self.graphiti = Graphiti(
                llm_client=self.llm_client,
                database=self.neo4j_driver
            )
            logger.info("Graphiti initialized with Neo4j backend")
        except Exception as e:
            logger.error(f"Failed to initialize Graphiti: {e}")
            self._available = False
            self.graphiti = None
    
    @property
    def available(self) -> bool:
        """Check if Graphiti is available and initialized"""
        return self._available and self.graphiti is not None
    
    async def search(self, query: str, config=None) -> Dict[str, Any]:
        """
        Generic search method compatible with workflow expectations.
        
        Args:
            query: Search query string
            config: Optional search configuration
            
        Returns:
            Dictionary with search results including nodes and edges
        """
        if not self.available:
            logger.warning("Graphiti not available - returning empty results")
            return {"nodes": [], "edges": [], "context": ""}
        
        try:
            # Use default config if none provided
            if config is None:
                from graphiti_core.search.search_config_recipes import (
                    COMBINED_HYBRID_SEARCH_MMR
                )
                config = COMBINED_HYBRID_SEARCH_MMR.model_copy(deep=True)
                config.limit = 5
            
            # Perform search
            results = await self.graphiti.search(query, config=config)
            
            # Format results for workflow compatibility
            formatted_results = {
                "nodes": list(results.nodes) if hasattr(results, 'nodes') else [],
                "edges": list(results.edges) if hasattr(results, 'edges') else [],
                "context": getattr(results, 'context', ''),
                "query": query
            }
            
            logger.info(f"Search returned {len(formatted_results['nodes'])} nodes, {len(formatted_results['edges'])} edges")
            return formatted_results
            
        except Exception as e:
            logger.error(f"Search failed for query '{query}': {e}")
            return {"nodes": [], "edges": [], "context": "", "error": str(e)}
    
    async def add_knowledge_episode(
        self,
        name: str,
        episode_body: str,
        source_description: str = "",
        reference_time: Optional[datetime] = None
    ) -> bool:
        """
        Add a knowledge episode to the graph.
        
        Args:
            name: Episode name/title
            episode_body: Content to extract knowledge from
            source_description: Source of the knowledge
            reference_time: Timestamp for the episode
            
        Returns:
            True if successfully added, False otherwise
        """
        if not self.available:
            logger.warning("Graphiti not available - cannot add episode")
            return False
        
        try:
            if reference_time is None:
                reference_time = datetime.utcnow()
            
            await self.graphiti.add_episode(
                name=name,
                episode_body=episode_body,
                reference_time=reference_time,
                source_description=source_description
            )
            
            logger.info(f"✓ Added knowledge episode: {name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add knowledge episode '{name}': {e}")
            return False
    
    async def add_guest_knowledge(
        self,
        guest_id: str,
        knowledge_data: Dict[str, Any],
        source_description: str = ""
    ) -> bool:
        """
        Add guest-specific knowledge to the graph.
        
        Args:
            guest_id: Guest identifier
            knowledge_data: Guest knowledge data
            source_description: Source of the knowledge
            
        Returns:
            True if successfully added, False otherwise
        """
        try:
            # Format knowledge as episode
            episode_body = f"Guest {guest_id} knowledge: {str(knowledge_data)}"
            name = f"Guest Knowledge - {guest_id}"
            
            return await self.add_knowledge_episode(
                name=name,
                episode_body=episode_body,
                source_description=f"Guest Data - {source_description}",
                reference_time=datetime.utcnow()
            )
            
        except Exception as e:
            logger.error(f"Failed to add guest knowledge for {guest_id}: {e}")
            return False
    
    async def add_room_knowledge(
        self,
        room_id: str,
        room_data: Dict[str, Any],
        source_description: str = ""
    ) -> bool:
        """
        Add room-specific knowledge to the graph.
        
        Args:
            room_id: Room identifier
            room_data: Room knowledge data
            source_description: Source of the knowledge
            
        Returns:
            True if successfully added, False otherwise
        """
        try:
            # Format knowledge as episode
            episode_body = f"Room {room_id} information: {str(room_data)}"
            name = f"Room Knowledge - {room_id}"
            
            return await self.add_knowledge_episode(
                name=name,
                episode_body=episode_body,
                source_description=f"Room Data - {source_description}",
                reference_time=datetime.utcnow()
            )
            
        except Exception as e:
            logger.error(f"Failed to add room knowledge for {room_id}: {e}")
            return False
    
    async def add_service_knowledge(
        self,
        service_id: str,
        service_data: Dict[str, Any],
        source_description: str = ""
    ) -> bool:
        """
        Add service-specific knowledge to the graph.
        
        Args:
            service_id: Service identifier
            service_data: Service knowledge data
            source_description: Source of the knowledge
            
        Returns:
            True if successfully added, False otherwise
        """
        try:
            # Format knowledge as episode
            episode_body = f"Service {service_id} information: {str(service_data)}"
            name = f"Service Knowledge - {service_id}"
            
            return await self.add_knowledge_episode(
                name=name,
                episode_body=episode_body,
                source_description=f"Service Data - {source_description}",
                reference_time=datetime.utcnow()
            )
            
        except Exception as e:
            logger.error(f"Failed to add service knowledge for {service_id}: {e}")
            return False
    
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
                "status": "string",  # on_duty, off_duty, on_break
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


# Global Graphiti manager instance - uses settings from config
graphiti_manager = GraphitiManager()