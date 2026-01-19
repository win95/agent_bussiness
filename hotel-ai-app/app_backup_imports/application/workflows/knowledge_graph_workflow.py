# hotel-ai-app/app/workflows/knowledge_graph_workflow.py
"""
Knowledge Graph Workflow integration for Hotel AI.
Enhances dynamic workflows with Graphiti relationship insights.
"""

from typing import Dict, Any
from app.workflows.dynamic.state import DynamicWorkflowState
from app.core.graphiti_manager import graphiti_manager
import logging

logger = logging.getLogger(__name__)

async def enhance_request_with_knowledge(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """Enhance workflow state with knowledge graph insights"""
    try:
        request_text = state.get("request_text", "")
        
        if not request_text:
            return state
        
        # Check if Graphiti is available
        if not graphiti_manager.available:
            logger.warning("Graphiti not available - skipping knowledge enhancement")
            state["knowledge_graph_available"] = False
            state["workflow_status"] = "knowledge_enhancement_failed"
            return state
        
        # Search for relevant knowledge
        from graphiti_core.search.search_config_recipes import (
            COMBINED_HYBRID_SEARCH_MMR,
            NODE_HYBRID_SEARCH_RRF,
            COMMUNITY_HYBRID_SEARCH_RRF
        )
        
        search_config = COMBINED_HYBRID_SEARCH_MMR.model_copy()
        search_config.limit = 5  # Limit to top 5 results for context
        
        # Extract entities from request
        search_results = await graphiti_manager.search(
            query=request_text,
            config=search_config
        )
        
        # Add knowledge graph insights to state
        if search_results["nodes"]:
            state["knowledge_graph_results"] = {
                "entities": [
                    {
                        "name": node.name,
                        "type": _infer_entity_type(node),
                        "summary": node.summary[:200] if node.summary else None,
                        "properties": node.properties,
                        "uuid": node.uuid
                    }
                    for node in search_results["nodes"][:5]
                ],
                "relationships": [
                    {
                        "type": edge.relationship_name,
                        "source_uuid": edge.source_uuid,
                        "target_uuid": edge.target_uuid,
                        "confidence": edge.score,
                        "source_name": _get_entity_name(edge.source_uuid, search_results["nodes"]),
                        "target_name": _get_entity_name(edge.target_uuid, search_results["nodes"])
                    }
                    for edge in search_results["edges"][:10]
                ]
            }
            
            state["knowledge_graph_available"] = True
            state["workflow_status"] = "knowledge_enhanced"
            logger.info(f"Enhanced request with {len(search_results['nodes'])} knowledge entities")
        
        return state
        
    except Exception as e:
        logger.error(f"Knowledge graph enhancement failed: {e}")
        state["knowledge_graph_available"] = False
        state["workflow_status"] = "knowledge_enhancement_failed"
        return state

def _infer_entity_type(node):
    """Infer entity type from node data"""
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