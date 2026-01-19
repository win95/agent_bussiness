"""
Graphiti Knowledge Graph Client
Core client for interacting with Neo4j knowledge graph
"""
import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Any
from pydantic import BaseModel
import logging

from app.core.neo4j_db import Neo4jManager

logger = logging.getLogger(__name__)


class GraphitiConfig(BaseModel):
    """Configuration for Graphiti client"""
    neo4j_uri: str = "neo4j://localhost:7687"
    neo4j_username: str = "neo4j"
    neo4j_password: str = "password"
    redis_url: str = "redis://localhost:6379"
    database: str = "neo4j"


class GraphitiClient:
    """
    Core Graphiti client for knowledge graph operations
    Handles Neo4j connectivity and basic graph operations
    """
    
    def __init__(self, config: GraphitiConfig):
        self.config = config
        self.neo4j_manager = Neo4jManager()
        self._is_connected = False
    
    async def initialize(self) -> bool:
        """Initialize the Graphiti client and verify connections"""
        try:
            logger.info("Initializing Graphiti client...")
            
            # Connect to Neo4j
            connected = await self.neo4j_manager.connect()
            if not connected:
                raise Exception("Failed to connect to Neo4j")
            
            # Create necessary indexes and constraints
            await self.create_indexes()
            
            self._is_connected = True
            logger.info("Graphiti client initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Graphiti client: {e}")
            return False
    
    async def create_indexes(self):
        """Create necessary Neo4j indexes for Graphiti operations"""
        logger.info("Creating Graphiti indexes...")
        
        index_queries = [
            # Entity indexes
            "CREATE INDEX entity_name_index IF NOT EXISTS FOR (e:Entity) ON (e.name)",
            "CREATE INDEX entity_type_index IF NOT EXISTS FOR (e:Entity) ON (e.type)",
            "CREATE INDEX entity_created_at_index IF NOT EXISTS FOR (e:Entity) ON (e.created_at)",
            
            # Relationship indexes
            "CREATE INDEX rel_type_index IF NOT EXISTS FOR ()-[r:RELATED_TO]-() ON (r.type)",
            "CREATE INDEX rel_created_at_index IF NOT EXISTS FOR ()-[r:RELATED_TO]-() ON (r.created_at)",
            
            # Hotel-specific indexes
            "CREATE INDEX guest_email_index IF NOT EXISTS FOR (g:Guest) ON (g.email)",
            "CREATE INDEX booking_id_index IF NOT EXISTS FOR (b:Booking) ON (b.booking_id)",
            "CREATE INDEX room_number_index IF NOT EXISTS FOR (r:Room) ON (r.room_number)",
            "CREATE INDEX staff_role_index IF NOT EXISTS FOR (s:Staff) ON (s.role)",
        ]
        
        for query in index_queries:
            try:
                await self.neo4j_manager.execute_query(query)
                logger.debug(f"Created index: {query[:50]}...")
            except Exception as e:
                logger.warning(f"Index creation failed (may already exist): {e}")
    
    async def check_indexes(self) -> Dict[str, Any]:
        """Check status of Graphiti indexes"""
        try:
            result = await self.neo4j_manager.execute_query("SHOW INDEXES")
            
            index_count = len(result)
            index_names = [index.get("name", "unknown") for index in result]
            
            return {
                "status": "ready",
                "index_count": index_count,
                "indexes": index_names
            }
            
        except Exception as e:
            logger.error(f"Index check failed: {e}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    async def add_entity(
        self, 
        name: str, 
        entity_type: str, 
        attributes: Dict[str, Any] = None
    ) -> str:
        """Add a new entity to the knowledge graph"""
        if not self._is_connected:
            raise Exception("Graphiti client not initialized")
        
        if not name.strip():
            raise ValueError("Entity name cannot be empty")
        
        try:
            entity_id = f"entity_{datetime.utcnow().timestamp()}"
            created_at = datetime.utcnow().isoformat()
            
            # Merge entity by name to avoid duplicates
            query = """
            MERGE (e:Entity {name: $name})
            SET e.type = $type,
                e.id = $entity_id,
                e.created_at = $created_at,
                e.updated_at = $updated_at,
                e += $attributes
            RETURN e.id as id, e.name as name
            """
            
            parameters = {
                "name": name,
                "type": entity_type,
                "entity_id": entity_id,
                "created_at": created_at,
                "updated_at": created_at,
                "attributes": attributes or {}
            }
            
            result = await self.neo4j_manager.execute_query(query, parameters)
            
            if result:
                logger.info(f"Added entity: {name} ({entity_type})")
                return result[0]["id"]
            else:
                raise Exception("Failed to add entity")
                
        except Exception as e:
            logger.error(f"Failed to add entity {name}: {e}")
            raise
    
    async def add_relationship(
        self,
        from_entity_id: str,
        to_entity_id: str,
        relationship_type: str,
        attributes: Dict[str, Any] = None
    ) -> str:
        """Add a relationship between two entities"""
        if not self._is_connected:
            raise Exception("Graphiti client not initialized")
        
        try:
            rel_id = f"rel_{datetime.utcnow().timestamp()}"
            created_at = datetime.utcnow().isoformat()
            
            query = """
            MATCH (from:Entity), (to:Entity)
            WHERE from.id = $from_id AND to.id = $to_id
            CREATE (from)-[r:RELATED_TO {
                id: $rel_id,
                type: $rel_type,
                created_at: $created_at,
                updated_at: $updated_at
            }]->(to)
            SET r += $attributes
            RETURN r.id as id
            """
            
            parameters = {
                "from_id": from_entity_id,
                "to_id": to_entity_id,
                "rel_type": relationship_type,
                "rel_id": rel_id,
                "created_at": created_at,
                "updated_at": created_at,
                "attributes": attributes or {}
            }
            
            result = await self.neo4j_manager.execute_query(query, parameters)
            
            if result:
                logger.info(f"Added relationship: {from_entity_id} -> {to_entity_id} ({relationship_type})")
                return result[0]["id"]
            else:
                raise Exception("Failed to add relationship")
                
        except Exception as e:
            logger.error(f"Failed to add relationship: {e}")
            raise
    
    async def get_entity(self, entity_id: str) -> Optional[Dict[str, Any]]:
        """Get an entity by ID"""
        if not self._is_connected:
            raise Exception("Graphiti client not initialized")
        
        try:
            query = """
            MATCH (e:Entity)
            WHERE e.id = $entity_id
            RETURN e
            """
            
            result = await self.neo4j_manager.execute_query(query, {"entity_id": entity_id})
            
            if result:
                entity = dict(result[0]["e"])
                return entity
            else:
                return None
                
        except Exception as e:
            logger.error(f"Failed to get entity {entity_id}: {e}")
            raise
    
    async def search_entities(
        self, 
        query_text: str, 
        entity_types: List[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Search entities using text search"""
        if not self._is_connected:
            raise Exception("Graphiti client not initialized")
        
        try:
            # Basic text search using contains
            query = """
            MATCH (e:Entity)
            WHERE toLower(e.name) CONTAINS toLower($query_text)
            """
            
            if entity_types:
                query += " AND e.type IN $entity_types"
            
            query += """
            RETURN e
            LIMIT $limit
            """
            
            parameters = {
                "query_text": query_text,
                "entity_types": entity_types,
                "limit": limit
            }
            
            result = await self.neo4j_manager.execute_query(query, parameters)
            
            entities = []
            for record in result:
                entity = dict(record["e"])
                entities.append(entity)
            
            logger.info(f"Found {len(entities)} entities for query: {query_text}")
            return entities
            
        except Exception as e:
            logger.error(f"Failed to search entities: {e}")
            raise
    
    async def get_entity_relationships(
        self, 
        entity_id: str,
        relationship_types: List[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get relationships for an entity"""
        if not self._is_connected:
            raise Exception("Graphiti client not initialized")
        
        try:
            query = """
            MATCH (from:Entity)-[r:RELATED_TO]-(to:Entity)
            WHERE from.id = $entity_id OR to.id = $entity_id
            """
            
            if relationship_types:
                query += " AND r.type IN $relationship_types"
            
            query += """
            RETURN from, r, to
            LIMIT $limit
            """
            
            parameters = {
                "entity_id": entity_id,
                "relationship_types": relationship_types,
                "limit": limit
            }
            
            result = await self.neo4j_manager.execute_query(query, parameters)
            
            relationships = []
            for record in result:
                rel_data = {
                    "from_entity": dict(record["from"]),
                    "relationship": dict(record["r"]),
                    "to_entity": dict(record["to"])
                }
                relationships.append(rel_data)
            
            logger.info(f"Found {len(relationships)} relationships for entity {entity_id}")
            return relationships
            
        except Exception as e:
            logger.error(f"Failed to get entity relationships: {e}")
            raise
    
    async def get_graph_statistics(self) -> Dict[str, Any]:
        """Get overall graph statistics"""
        if not self._is_connected:
            raise Exception("Graphiti client not initialized")
        
        try:
            # Get entity counts by type
            entity_query = """
            MATCH (e:Entity)
            RETURN e.type as type, count(e) as count
            """
            entity_result = await self.neo4j_manager.execute_query(entity_query)
            
            entity_counts = {record["type"]: record["count"] for record in entity_result}
            
            # Get relationship counts by type
            rel_query = """
            MATCH ()-[r:RELATED_TO]-()
            RETURN r.type as type, count(r) as count
            """
            rel_result = await self.neo4j_manager.execute_query(rel_query)
            
            relationship_counts = {record["type"]: record["count"] for record in rel_result}
            
            statistics = {
                "total_entities": sum(entity_counts.values()),
                "total_relationships": sum(relationship_counts.values()),
                "entity_counts_by_type": entity_counts,
                "relationship_counts_by_type": relationship_counts,
                "last_updated": datetime.utcnow().isoformat()
            }
            
            return statistics
            
        except Exception as e:
            logger.error(f"Failed to get graph statistics: {e}")
            raise
    
    async def close(self):
        """Close the Graphiti client and clean up resources"""
        try:
            await self.neo4j_manager.close()
            self._is_connected = False
            logger.info("Graphiti client closed")
        except Exception as e:
            logger.error(f"Error closing Graphiti client: {e}")