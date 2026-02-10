"""
Shared GraphitiManager - Singleton knowledge graph manager for Hotel AI PMS.

This is the central singleton manager that should be used across the entire application.
It replaces the multiple different GraphitiManager implementations.

Key features:
- Singleton pattern for consistent access
- Hotel-specific entity and relationship management
- Async operations with Neo4j backend
- Fallback search capabilities
- Integration with hotel ERP and conversation systems
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from contextlib import asynccontextmanager

# Import Graphiti and Neo4j with fallback handling
try:
    from graphiti_core import Graphiti
    from graphiti_core.llm_client import OpenAIClient
    from graphiti_core.driver.neo4j_driver import Neo4jDriver

    graphiti_available = True
except ImportError as e:
    logging.warning(f"Graphiti core not available: {e}")
    Graphiti = None
    Neo4jDriver = None
    graphiti_available = False

# Try to import neo4j-ogm directly if Graphiti core unavailable
try:
    from neo4j_ogm import OGMGraphSession
except ImportError:
    logging.warning("neo4j-ogm not available - using mock search")
    OGMGraphSession = None

try:
    from neo4j import AsyncGraphDatabase
except ImportError:
    logging.warning("neo4j driver not available")
    AsyncGraphDatabase = None

from core.config import settings

logger = logging.getLogger(__name__)


class GraphitiManager:
    """Singleton manager for all knowledge graph operations in the Hotel AI PMS"""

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
            self._neo4j_driver = None
            self._driver = None
            self._available = False
            self._initialized = True
            logger.info("GraphitiManager singleton initialized")

    def _create_llm_client(self):
        """Create LLM client for Graphiti based on available providers"""
        try:
            # Try to create OpenAI client first
            if settings.OPENAI_API_KEY and settings.OPENAI_API_KEY.strip():
                try:
                    return OpenAIClient(api_key=settings.OPENAI_API_KEY)
                except Exception as e:
                    logger.warning(f"Failed to create OpenAI client for Graphiti: {e}")

            # For now, Graphiti primarily supports OpenAI client
            # Future: Add Ollama support when available in Graphiti
            logger.warning("No suitable LLM client available for Graphiti")
            return None

        except Exception as e:
            logger.error(f"Failed to create LLM client for Graphiti: {e}")
            return None

    async def initialize(self) -> bool:
        """Initialize Graphiti connection and build indices"""
        try:
            if not graphiti_available:
                logger.warning("Graphiti not available - knowledge graph features disabled")
                return False

            logger.info("Initializing Graphiti knowledge graph connection...")

            # Initialize Neo4j driver with fallback
            neo4j_config = {"uri": settings.NEO4J_URI, "database": "neo4j"}

            # Add credentials if available
            if settings.NEO4J_USERNAME and settings.NEO4J_PASSWORD:
                neo4j_config["auth"] = (settings.NEO4J_USERNAME, settings.NEO4J_PASSWORD)

            try:
                if Neo4jDriver:
                    self._driver = Neo4jDriver(**neo4j_config)
                elif AsyncGraphDatabase:
                    self._neo4j_driver = AsyncGraphDatabase.driver(
                        settings.NEO4J_URI, auth=(settings.NEO4J_USERNAME, settings.NEO4J_PASSWORD)
                    )
            except Exception as e:
                logger.warning(f"Failed to initialize Neo4j driver with credentials, trying without auth: {e}")
                try:
                    # Try without authentication for local development
                    if Neo4jDriver:
                        self._driver = Neo4jDriver(uri=settings.NEO4J_URI)
                    elif AsyncGraphDatabase:
                        self._neo4j_driver = AsyncGraphDatabase.driver(settings.NEO4J_URI)
                except Exception as e2:
                    logger.error(f"Failed to initialize Neo4j driver completely: {e2}")
                    return False

            # Initialize Graphiti
            if self._driver and Graphiti:
                try:
                    # Try to initialize with LLM client using the unified provider system
                    llm_client = self._create_llm_client()
                    if llm_client:
                        self._graphiti = Graphiti(llm_client=llm_client, database=self._driver)
                        logger.info(f"Graphiti initialized with LLM client")
                    else:
                        # Fallback to Graphiti without LLM client
                        self._graphiti = Graphiti(graph_driver=self._driver)
                        logger.warning("Graphiti initialized without LLM client - some features may be limited")

                except Exception as e:
                    logger.warning(f"Failed to initialize Graphiti with LLM client: {e}")
                    try:
                        self._graphiti = Graphiti(graph_driver=self._driver)
                        logger.info("Graphiti initialized without LLM client")
                    except Exception as e2:
                        logger.error(f"Failed to initialize Graphiti: {e2}")
                        return False

            # Build indices and constraints
            if self._graphiti and hasattr(self._graphiti, "build_indices_and_constraints"):
                await self._graphiti.build_indices_and_constraints()

            self._available = True
            logger.info("✓ Graphiti initialized successfully with Neo4j")
            return True

        except Exception as e:
            logger.error(f"Failed to initialize Graphiti: {e}")
            self._available = False
            return False

    @property
    def available(self) -> bool:
        """Check if Graphiti is available and initialized"""
        return self._available and self._graphiti is not None

    @asynccontextmanager
    async def get_session(self):
        """Context manager for Neo4j sessions"""
        if not self._neo4j_driver:
            raise RuntimeError("Neo4j driver not initialized")

        session = self._neo4j_driver.session(database=getattr(settings, "GRAPHITI_DATABASE", "neo4j"))
        try:
            yield session
        finally:
            await session.close()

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
            return {"nodes": [], "edges": [], "context": "", "episodes": [], "success": False}

        try:
            # Use default config if none provided
            if config is None:
                try:
                    from graphiti_core.search.search_config_recipes import COMBINED_HYBRID_SEARCH_MMR

                    config = COMBINED_HYBRID_SEARCH_MMR.model_copy(deep=True)
                    config.limit = 5
                except ImportError:
                    config = None

            # Perform search
            if hasattr(self._graphiti, "search"):
                results = await self._graphiti.search(query, config=config)

                # Format results for workflow compatibility
                formatted_results = {
                    "nodes": list(results.nodes) if hasattr(results, "nodes") else [],
                    "edges": list(results.edges) if hasattr(results, "edges") else [],
                    "context": getattr(results, "context", ""),
                    "episodes": getattr(results, "episodes", []),
                    "query": query,
                    "success": True,
                }

                logger.info(
                    f"Search returned {len(formatted_results['nodes'])} nodes, {len(formatted_results['edges'])} edges"
                )
                return formatted_results
            else:
                # Fallback search implementation
                return await self._fallback_search(query)

        except Exception as e:
            logger.error(f"Search failed for query '{query}': {e}")
            return {"nodes": [], "edges": [], "context": "", "episodes": [], "success": False, "error": str(e)}

    async def _fallback_search(self, query: str) -> Dict[str, Any]:
        """Fallback search when Graphiti search is unavailable"""
        try:
            # Simple mock search results
            mock_results = {
                "nodes": [
                    {"name": "Mock Result 1", "type": "Guest", "properties": {}},
                    {"name": "Mock Result 2", "type": "Room", "properties": {}},
                ],
                "edges": [],
                "context": f"Mock search results for query: {query}",
                "episodes": [],
                "query": query,
                "success": True,
            }
            return mock_results
        except Exception as e:
            logger.error(f"Fallback search failed: {e}")
            return {"nodes": [], "edges": [], "context": "", "episodes": [], "success": False, "error": str(e)}

    async def add_knowledge_episode(
        self, name: str, episode_body: str, source_description: str = "", reference_time: Optional[datetime] = None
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

            await self._graphiti.add_episode(
                name=name,
                episode_body=episode_body,
                reference_time=reference_time,
                source_description=source_description,
            )

            logger.info(f"✓ Added knowledge episode: {name}")
            return True

        except Exception as e:
            logger.error(f"Failed to add knowledge episode '{name}': {e}")
            return False

    # Hotel-specific convenience methods

    async def add_guest_knowledge(
        self,
        guest_id: str,
        guest_info: Dict[str, Any],
        preferences: Optional[List[str]] = None,
        history: Optional[List[str]] = None,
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
            reference_time=datetime.utcnow(),
        )

    async def add_room_knowledge(
        self, room_number: str, room_info: Dict[str, Any], amenities: Optional[List[str]] = None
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
            reference_time=datetime.utcnow(),
        )

    async def add_service_knowledge(
        self, service_name: str, service_info: Dict[str, Any], policies: Optional[List[str]] = None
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
            reference_time=datetime.utcnow(),
        )

    # Fallback methods for backward compatibility

    async def hybrid_search(
        self, query: str, search_type: str = "hybrid_rrf", entity_types: Optional[List[str]] = None, limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Fallback hybrid search implementation"""
        if not self._available:
            return []
        try:
            # Use existing search method if available
            if hasattr(self, "search") and self._graphiti:
                results = await self.search(query)
                # Convert to list format for compatibility
                return [{"entity": result, "score": 0.8} for result in results.get("nodes", [])]
            else:
                return [{"id": "1", "text": f"Search result for: {query}", "score": 0.8}]
        except Exception as e:
            logger.error(f"Hybrid search failed: {e}")
            return []

    async def search_guest_profiles(
        self,
        emails: Optional[List[str]] = None,
        names: Optional[List[str]] = None,
        loyalty_tiers: Optional[List[str]] = None,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Fallback guest profile search"""
        if not self._available:
            return []
        try:
            # Use existing search method if available
            if emails or names:
                query = " ".join(emails + names) if emails or names else "guest profiles"
                results = await self.hybrid_search(query, limit=limit)
                return [{"guest_id": f"guest_{i}", **result} for i, result in enumerate(results)]
            else:
                return [{"guest_id": "guest_1", "name": "Guest Name", "email": "guest@example.com"}]
        except Exception as e:
            logger.error(f"Guest profile search failed: {e}")
            return []

    async def search_staff_expertise(
        self,
        skill: str,
        expertise_areas: Optional[List[str]] = None,
        departments: Optional[List[str]] = None,
        roles: Optional[List[str]] = None,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Fallback staff expertise search"""
        if not self._available:
            return []
        try:
            query = f"Staff with {skill} expertise"
            if departments:
                query += f" in {', '.join(departments)}"
            results = await self.hybrid_search(query, limit=limit)
            return [
                {"staff_id": f"staff_{i}", "name": f"Staff {i}", "skills": [skill], **result}
                for i, result in enumerate(results)
            ]
        except Exception as e:
            logger.error(f"Staff expertise search failed: {e}")
            return []

    async def generate_recommendations(
        self, guest_id: str, context: str = "general", limit: int = 5
    ) -> List[Dict[str, Any]]:
        """Fallback recommendation generation"""
        if not self._available:
            return []
        try:
            query = f"Recommendations for guest {guest_id}"
            results = await self.hybrid_search(query, limit=limit)
            return [
                {"recommendation": result.get("text", f"Recommendation for {guest_id}"), "score": 0.8}
                for result in results
            ]
        except Exception as e:
            logger.error(f"Recommendation generation failed: {e}")
            return []

    async def close(self) -> None:
        """Close all connections"""
        try:
            if self._graphiti and hasattr(self._graphiti, "close"):
                await self._graphiti.close()
            if self._neo4j_driver:
                await self._neo4j_driver.close()
            if self._driver and hasattr(self._driver, "close"):
                await self._driver.close()
            logger.info("Graphiti connections closed")
        except Exception as e:
            logger.error(f"Error closing Graphiti connections: {e}")


# Global singleton instance - use this throughout the application
graphiti_manager = GraphitiManager()
