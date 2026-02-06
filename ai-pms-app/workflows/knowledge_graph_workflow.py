# ai-pms-app/workflows/knowledge_graph_workflow.py
"""
Knowledge Graph Workflow integration for Hotel AI.
Enhances dynamic workflows with Graphiti relationship insights.
"""

from typing import Dict, Any
from models.workflow.dynamic_state import DynamicWorkflowState
from core.graphiti_manager import graphiti_manager
import logging

logger = logging.getLogger(__name__)

async def enhance_request_with_knowledge(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """Enhance workflow state with knowledge graph insights"""
    try:
        request_text = state.get("request_text", "")
        
        if not request_text:
            return state
        
        # Check if Graphiti is available
        try:
            from graphiti_core.search.search_config_recipes import (
                COMBINED_HYBRID_SEARCH_MMR,
                NODE_HYBRID_SEARCH_RRF,
                COMMUNITY_HYBRID_SEARCH_RRF
            )
            search_config_available = True
        except ImportError:
            logger.warning("Graphiti search config recipes not available - using basic search")
            search_config_available = False
            COMBINED_HYBRID_SEARCH_MMR = None
        
        # Simple check for graphiti availability
        try:
            # Test if we can perform search
            search_results = await graphiti_manager.search(query=request_text)
        except Exception as e:
            logger.warning(f"Graphiti not available or search failed: {e}")
            # Update state with warning - return dict to avoid TypedDict issues
            result = dict(state)
            result["knowledge_graph_available"] = False
            result["workflow_status"] = "knowledge_enhancement_failed"
            return result
            search_config_available = True
        except ImportError:
            logger.warning("Graphiti search config recipes not available - using basic search")
            search_config_available = False
            COMBINED_HYBRID_SEARCH_MMR = None
        
        if not graphiti_manager._initialized:
            logger.warning("Graphiti not initialized - skipping knowledge enhancement")
            state["knowledge_graph_available"] = False
            state["workflow_status"] = "knowledge_enhancement_failed"
            return state
        
        # Extract entities from request
        search_results = await graphiti_manager.search(
            query=request_text,
            **search_kwargs
        )
        
        # Add knowledge graph insights to state
        if search_results and search_results.get("success", False):
            nodes = search_results.get("episodes", [])
            if nodes:
                state_copy = dict(state)
                state_copy["knowledge_graph_results"] = {
                    "entities": [
                        {
                            "name": f"Episode {i}",
                            "type": "knowledge",
                            "summary": str(node)[:200] if node else None,
                            "properties": {},
                            "uuid": f"episode_{i}"
                        }
                        for i, node in enumerate(nodes[:5])
                    ],
                    "relationships": []
                }
                
                state_copy["knowledge_graph_available"] = True
                state_copy["workflow_status"] = "knowledge_enhanced"
                logger.info(f"Enhanced request with {len(nodes)} knowledge entities")
                return state_copy
            else:
                state_copy = dict(state)
                state_copy["knowledge_graph_available"] = False
                state_copy["workflow_status"] = "no_knowledge_found"
                return state_copy
        else:
            state_copy = dict(state)
            state_copy["knowledge_graph_available"] = False
            state_copy["workflow_status"] = "knowledge_enhancement_failed"
            return state_copy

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