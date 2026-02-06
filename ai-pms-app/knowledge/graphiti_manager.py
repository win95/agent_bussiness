# app/knowledge/graphiti_manager.py
"""
GraphitiManager - Singleton class for centralized knowledge graph management.

Key features:
- Real-time knowledge extraction and indexing
- Hotel-specific entity and relationship management
- Query-based knowledge retrieval for LLM replacement
- Async operations with Neo4j backend
- Integration with hotel ERP and conversation systems
"""

import logging
import asyncio
from typing import List, Dict, Optional, Any
from datetime import datetime
from contextlib import asynccontextmanager

from neo4j import AsyncGraphDatabase

# Handle graphiti_core imports gracefully
try:
    from graphiti_core import Graphiti
    from graphiti_core.driver.neo4j_driver import Neo4jDriver
    graphiti_available = True
except ImportError as e:
    logging.warning(f"graphiti_core not available: {e}")
    Graphiti = None
    Neo4jDriver = None
    graphiti_available = False

from core.config import settings

logger = logging.getLogger(__name__)

class GraphitiManager:
    """
    Singleton manager for all knowledge graph operations in the pms-agent system.
    Provides comprehensive knowledge extraction, storage, and retrieval capabilities.
    """

    _instance: Optional["GraphitiManager"] = None
    _initialized: bool = False

    def __new__(cls) -> "GraphitiManager":
        """Ensure singleton instance"""
        if cls._instance is None:
            cls._instance = super(GraphitiManager, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize Graphiti manager if not already done"""
        if not self._initialized:
            self._graphiti = None
            self._driver = None
            self._neo4j_driver = None
            self._initialized = True
            logger.info("GraphitiManager singleton initialized")

    async def initialize(self) -> None:
        """Initialize Graphiti connection and build indices"""
        try:
            if not graphiti_available:
                logger.warning("Graphiti not available - knowledge graph features disabled")
                return
                
            logger.info("Initializing Graphiti knowledge graph connection...")
            
            # Disable telemetry
            import os
            os.environ['GRAPHITI_TELEMETRY_ENABLED'] = 'false'
            
            # Initialize Neo4j driver
            self._neo4j_driver = AsyncGraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USERNAME, settings.NEO4J_PASSWORD)
            )
            
            # Initialize Graphiti with Neo4j driver
            self._driver = Neo4jDriver(
                uri=settings.NEO4J_URI,
                user=settings.NEO4J_USERNAME,
                password=settings.NEO4J_PASSWORD,
                database=getattr(settings, 'GRAPHITI_DATABASE', 'neo4j')
            )
            
            self._graphiti = Graphiti(graph_driver=self._driver)
            
            # Build indices and constraints
            if hasattr(self._graphiti, 'build_indices_and_constraints'):
                await self._graphiti.build_indices_and_constraints()
            
            logger.info("✓ Graphiti initialized successfully with Neo4j")
            
        except Exception as e:
            logger.error(f"Failed to initialize Graphiti: {e}")
            raise

    @asynccontextmanager
    async def get_session(self):
        """Context manager for Neo4j sessions"""
        if not self._neo4j_driver:
            raise RuntimeError("Graphiti not initialized")
        
        session = self._neo4j_driver.session(database=getattr(settings, 'GRAPHITI_DATABASE', 'neo4j'))
        try:
            yield session
        finally:
            await session.close()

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
        if not self._graphiti:
            raise RuntimeError("Graphiti not initialized")
        
        try:
            if reference_time is None:
                reference_time = datetime.utcnow()
            
            await self._graphiti.add_episode(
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

    async def search_knowledge(
        self,
        query: str,
        max_context_length: int = 2000,
        max_episodes: int = 5
    ) -> Dict[str, Any]:
        """
        Search the knowledge graph for relevant information.
        
        Args:
            query: Search query/question
            max_context_length: Maximum length of context to return
            max_episodes: Maximum number of episodes to include
            
        Returns:
            Dictionary with search results and context
        """
        if not graphiti_available or not self._graphiti:
            logger.warning("Graphiti not available - search cannot be performed")
            return {
                "query": query,
                "context": "",
                "episodes": [],
                "entities": [],
                "relationships": [],
                "success": False,
                "error": "Graphiti not available"
            }
        
        try:
            # Perform knowledge graph search (try different API versions)
            try:
                search_results = await self._graphiti.search(query=query)
            except Exception as e:
                logger.error(f"Graphiti search failed: {e}")
                return {
                    "query": query,
                    "context": "",
                    "episodes": [],
                    "entities": [],
                    "relationships": [],
                    "success": False,
                    "error": str(e)
                }
            
            # Handle different result formats
            if isinstance(search_results, dict):
                episodes = search_results.get("episodes", [])
                context = search_results.get("context", "")
                entities = search_results.get("entities", [])
                relationships = search_results.get("relationships", [])
            elif isinstance(search_results, list):
                episodes = search_results
                context = ""
                entities = []
                relationships = []
            else:
                episodes = []
                context = ""
                entities = []
                relationships = []
            
            logger.debug(f"Knowledge search for '{query}' returned {len(episodes)} results")
            
            return {
                "query": query,
                "context": context,
                "episodes": episodes,
                "entities": entities,
                "relationships": relationships,
                "success": True
            }
            
        except Exception as e:
            logger.error(f"Knowledge search failed for query '{query}': {e}")
            return {
                "query": query,
                "context": "",
                "episodes": [],
                "entities": [],
                "relationships": [],
                "success": False,
                "error": str(e)
            }

    async def get_graph_statistics(self) -> Dict[str, Any]:
        """Get statistics about the knowledge graph"""
        try:
            async with self.get_session() as session:
                # Count nodes by label
                node_count_query = """
                MATCH (n)
                RETURN labels(n) as labels, count(n) as count
                ORDER BY count DESC
                """
                
                # Count relationships by type
                rel_count_query = """
                MATCH ()-[r]->()
                RETURN type(r) as type, count(r) as count
                ORDER BY count DESC
                """
                
                node_results = await session.run(node_count_query)
                rel_results = await session.run(rel_count_query)
                
                node_counts = [record.data() async for record in node_results]
                rel_counts = [record.data() async for record in rel_results]
                
                return {
                    "total_nodes": sum(record["count"] for record in node_counts),
                    "total_relationships": sum(record["count"] for record in rel_counts),
                    "node_types": node_counts,
                    "relationship_types": rel_counts,
                    "last_updated": datetime.utcnow().isoformat()
                }
                
        except Exception as e:
            logger.error(f"Failed to get graph statistics: {e}")
            return {
                "total_nodes": 0,
                "total_relationships": 0,
                "node_types": [],
                "relationship_types": [],
                "error": str(e)
            }

    async def clear_database(self) -> bool:
        """Clear all data from the knowledge graph (use with caution)"""
        try:
            async with self.get_session() as session:
                await session.run("MATCH (n) DETACH DELETE n")
                logger.warning("Knowledge graph database cleared")
                return True
        except Exception as e:
            logger.error(f"Failed to clear knowledge graph: {e}")
            return False

    async def close(self) -> None:
        """Close all connections"""
        try:
            if self._graphiti:
                await self._graphiti.close()
            if self._neo4j_driver:
                await self._neo4j_driver.close()
            logger.info("Graphiti connections closed")
        except Exception as e:
            logger.error(f"Error closing Graphiti connections: {e}")

    # Hotel-specific convenience methods

    async def add_guest_knowledge(
        self,
        guest_id: str,
        guest_info: Dict[str, Any],
        preferences: Optional[List[str]] = None,
        history: Optional[List[str]] = None
    ) -> bool:
        """Add guest information and preferences to knowledge graph"""
        
        episode_body = f"""
        Guest Information:
        - Guest ID: {guest_id}
        - Name: {guest_info.get('name', 'Unknown')}
        - Email: {guest_info.get('email', 'N/A')}
        - Phone: {guest_info.get('phone', 'N/A')}
        - Membership Level: {guest_info.get('membership_level', 'Standard')}
        
        Preferences: {', '.join(preferences or [])}
        Recent History: {', '.join(history or [])}
        """
        
        return await self.add_knowledge_episode(
            name=f"Guest Profile - {guest_id}",
            episode_body=episode_body,
            source_description="Hotel Management System",
            reference_time=datetime.utcnow()
        )

    async def add_room_knowledge(
        self,
        room_number: str,
        room_info: Dict[str, Any],
        amenities: Optional[List[str]] = None
    ) -> bool:
        """Add room information to knowledge graph"""
        
        episode_body = f"""
        Room Information:
        - Room Number: {room_number}
        - Type: {room_info.get('type', 'Standard')}
        - Floor: {room_info.get('floor', 'N/A')}
        - Capacity: {room_info.get('capacity', 'N/A')}
        - Status: {room_info.get('status', 'Available')}
        
        Amenities: {', '.join(amenities or [])}
        Special Features: {room_info.get('special_features', 'None')}
        """
        
        return await self.add_knowledge_episode(
            name=f"Room Details - {room_number}",
            episode_body=episode_body,
            source_description="Hotel Property Management System",
            reference_time=datetime.utcnow()
        )

    async def add_service_knowledge(
        self,
        service_name: str,
        service_info: Dict[str, Any],
        policies: Optional[List[str]] = None
    ) -> bool:
        """Add hotel service information to knowledge graph"""
        
        episode_body = f"""
        Service Information:
        - Service: {service_name}
        - Category: {service_info.get('category', 'General')}
        - Operating Hours: {service_info.get('hours', 'N/A')}
        - Location: {service_info.get('location', 'N/A')}
        - Contact: {service_info.get('contact', 'N/A')}
        
        Policies: {', '.join(policies or [])}
        Description: {service_info.get('description', 'No description available')}
        """
        
        return await self.add_knowledge_episode(
            name=f"Service Details - {service_name}",
            episode_body=episode_body,
            source_description="Hotel Services Database",
            reference_time=datetime.utcnow()
        )

# Global singleton instance
graphiti_manager = GraphitiManager()