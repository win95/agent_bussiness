# hotel-ai-app/app/api/routes/knowledge_graph.py
"""
Knowledge Graph API routes using Graphiti for Hotel AI.
Provides endpoints for searching entities and relationships using hybrid search.
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

from app.core.graphiti_manager import graphiti_manager
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/knowledge-graph", tags=["Knowledge Graph"])

class SearchRequest(BaseModel):
    """Request for knowledge graph search"""
    query: str = Field(..., description="Search query")
    search_type: str = Field("hybrid", description="Search type: semantic, keyword, graph, hybrid")
    limit: int = Field(10, description="Maximum results to return")
    filters: Optional[Dict[str, Any]] = Field(None, description="Optional search filters")

class SearchResponse(BaseModel):
    """Response from knowledge graph search"""
    status: str
    query: str
    total_found: int
    results: List[Dict[str, Any]]
    search_metadata: Dict[str, Any]

class RelationshipQuery(BaseModel):
    """Request for relationship analysis"""
    entity_id: str = Field(..., description="Entity UUID to analyze")
    relationship_types: Optional[List[str]] = Field(None, description="Relationship types to include")
    direction: str = Field("both", description="Direction: incoming, outgoing, both")
    depth: int = Field(3, description="Search depth")

class RelationshipResponse(BaseModel):
    """Response for relationship analysis"""
    status: str
    entity_id: str
    relationships: List[Dict[str, Any]]
    query_metadata: Dict[str, Any]

@router.post("/search")
async def search_knowledge_graph(request: SearchRequest):
    """Search knowledge graph using Graphiti hybrid search"""
    try:
        if request.search_type == "hybrid":
            # Use hybrid search for best results
            from graphiti_core.search.search_config_recipes import (
                COMBINED_HYBRID_SEARCH_MMR,
                NODE_HYBRID_SEARCH_RRF,
                EDGE_HYBRID_SEARCH_RRF,
                COMMUNITY_HYBRID_SEARCH_RRF
            )
            search_config = COMBINED_HYBRID_SEARCH_MMR.model_copy(deep=True)
        elif request.search_type == "semantic":
            from graphiti_core.search.search_config_recipes import (
                NODE_HYBRID_SEARCH_RRF,
                COMBINED_HYBRID_SEARCH_MMR
            )
            search_config = NODE_HYBRID_SEARCH_RRF.model_copy(deep=True)
        elif request.search_type == "keyword":
            from graphiti_core.search.search_config_recipes import (
                BM25_KEYWORD_SEARCH
            )
            search_config = BM25_KEYWORD_SEARCH.model_copy()
        elif request.search_type == "graph":
            from graphiti_core.search.search_config_recipes import (
                EDGE_HYBRID_SEARCH_RRF,
                COMMUNITY_HYBRID_SEARCH_RRF
            )
            search_config = EDGE_HYBRID_SEARCH_RRF.model_copy()
        else:
            search_config = COMBINED_HYBRID_SEARCH_MMR.model_copy()
        
        # Apply limit
        search_config.limit = request.limit
        
        # Execute search
        results = await graphiti_manager.search(
            query=request.query,
            config=search_config
        )
        
        # Format response for entities
        formatted_results = []
        for node in results.nodes:
            formatted_results.append({
                "type": "entity",
                "uuid": node.uuid,
                "name": node.name,
                "summary": node.summary[:200] if node.summary else None,
                "labels": node.labels,
                "properties": node.properties,
                "created_at": node.created_at,
                "entity_type": _infer_entity_type(node)
            })
        
        # Format response for edges (relationships)
        for edge in results.edges:
            formatted_results.append({
                "type": "relationship",
                "uuid": edge.uuid,
                "source_uuid": edge.source_uuid,
                "target_uuid": edge.target_uuid,
                "relationship_type": edge.relationship_name,
                "properties": edge.metadata,
                "created_at": edge.created_at,
                "confidence": edge.score,
                "source_name": _get_entity_name(edge.source_uuid, results.nodes),
                "target_name": _get_entity_name(edge.target_uuid, results.nodes)
            })
        
        return SearchResponse(
            status="success",
            query=request.query,
            total_found=len(results.nodes),
            results=formatted_results,
            search_metadata={
                "search_type": request.search_type,
                "total_nodes": len(results.nodes),
                "total_edges": len(results.edges),
                "execution_time_ms": results.metadata.get("search_time_ms", 0)
            }
        )
        
    except Exception as e:
        logger.error(f"Knowledge graph search failed: {e}")
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")

@router.post("/relationships")
async def query_relationships(request: RelationshipQuery):
    """Query relationships between entities using Graphiti"""
    try:
        # Build relationship query
        from graphiti_core.search.search_config_recipes import (
            EDGE_HYBRID_SEARCH_EPISODE_MENTIONS,
            NODE_HYBRID_SEARCH_RRF,
            COMMUNITY_HYBRID_SEARCH_RRF
        )
        
        search_config = EDGE_HYBRID_SEARCH_EPISODE_MENTIONS.model_copy()
        search_config.limit = 50
        search_config.depth = request.depth
        
        # Execute search
        results = await graphiti_manager.search(
            query=request.entity_id,
            config=search_config
        )
        
        # Format relationships for response
        relationships = []
        for edge in results.edges:
            relationships.append({
                "uuid": edge.uuid,
                "type": edge.relationship_name,
                "source_uuid": edge.source_uuid,
                "target_uuid": edge.target_uuid,
                "properties": edge.metadata,
                "confidence": edge.score,
                "direction": _determine_direction(edge, request.entity_id),
                "temporal_order": edge.created_at,
                "properties": edge.metadata,
                "source_name": _get_entity_name(edge.source_uuid, results.nodes),
                "target_name": _get_entity_name(edge.target_uuid, results.nodes)
            })
        
        return RelationshipResponse(
            status="success",
            entity_id=request.entity_id,
            relationships=relationships,
            query_metadata={
                "total_found": len(relationships),
                "relationship_types": list(set(r["relationship_type"] for r in relationships))
            }
        )
        
    except Exception as e:
        logger.error(f"Relationship query failed: {e}")
        raise HTTPException(status_code=500, detail=f"Relationship query failed: {str(e)}")

@router.get("/relationships/{entity_id}")
async def get_entity_relationships(entity_id: str, limit: int = 10):
    """Get all relationships for a specific entity"""
    try:
        from graphiti_core.search.search_config_recipes import (
            EDGE_HYBRID_SEARCH_EPISODE_MENTIONS,
            NODE_HYBRID_SEARCH_RRF,
            COMMUNITY_HYBRID_SEARCH_RRF
        )
        
        search_config = EDGE_HYBRID_SEARCH_EPISODE_MENTIONS.model_copy()
        search_config.limit = limit
        
        results = await graphiti_manager.search(
            query=entity_id,
            config=search_config
        )
        
        # Format relationships for response
        relationships = []
        for edge in results.edges:
            if edge.source_uuid == entity_id or edge.target_uuid == entity_id:
                relationships.append({
                    "uuid": edge.uuid,
                    "type": edge.relationship_name,
                    "source_uuid": edge.source_uuid,
                    "target_uuid": edge.target_uuid,
                    "properties": edge.metadata,
                    "confidence": edge.score,
                    "direction": _determine_direction(edge, entity_id),
                    "temporal_order": edge.created_at,
                    "source_name": _get_entity_name(edge.source_uuid, results.nodes),
                    "target_name": _get_entity_name(edge.target_uuid, results.nodes)
                })
        
        return RelationshipResponse(
            status="success",
            entity_id=entity_id,
            relationships=relationships,
            query_metadata={
                "total_found": len(relationships)
            }
        )
        
    except Exception as e:
        logger.error(f"Entity relationships query failed: {e}")
        raise HTTPException(status_code=500, detail=f"Entity relationships query failed: {str(e)}")

def _infer_entity_type(node):
    """Infer hotel entity type from node properties"""
    if "room_number" in node.properties:
        return "room"
    elif "staff_id" in node.properties:
        return "staff"
    elif "booking_id" in node.properties:
        return "booking"
    elif "email" in node.properties:
        return "guest"
    else:
        return "unknown"

def _get_entity_name(entity_uuid, nodes):
    """Get entity name from UUID"""
    for node in nodes:
        if node.uuid == entity_uuid:
            return node.name
    return "Unknown"

def _determine_direction(edge, query_entity_id):
    """Determine if edge is incoming, outgoing, or undirected"""
    if edge.source_uuid == query_entity_id:
        return "outgoing"
    elif edge.target_uuid == query_entity_id:
        return "incoming"
    else:
        return "connected"