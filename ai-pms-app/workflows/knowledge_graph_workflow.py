# ai-pms-app/workflows/knowledge_graph_workflow.py
"""
Knowledge Graph Workflow integration for Hotel AI.
Enhances dynamic workflows with Graphiti relationship insights.
"""

from typing import Dict, Any
from models.workflow.dynamic_state import DynamicWorkflowState
from shared.graphiti_manager import graphiti_manager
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
        
        # Check if Graphiti manager is available
        if not graphiti_manager or not graphiti_manager.available:
            logger.warning("Graphiti not available - skipping knowledge enhancement")
            result = dict(state)
            result["knowledge_graph_available"] = False
            result["workflow_status"] = "knowledge_enhancement_failed"
            return result
        
        # Perform search
        try:
            search_results = await graphiti_manager.search(query=request_text)
        except Exception as e:
            logger.error(f"Graphiti search failed: {e}")
            result = dict(state)
            result["knowledge_graph_available"] = False
            result["workflow_status"] = "knowledge_enhancement_failed"
            return result
        
        # Add knowledge graph insights to state
        if search_results and search_results.get("success", False):
            nodes = search_results.get("nodes", [])
            episodes = search_results.get("episodes", [])
            
            # Combine nodes and episodes for better results
            all_knowledge = []
            
            # Add nodes
            for node in nodes[:5]:
                all_knowledge.append({
                    "name": getattr(node, 'name', 'Unknown Node'),
                    "type": getattr(node, 'type', 'entity'),
                    "summary": str(node)[:200] if node else None,
                    "properties": getattr(node, 'properties', {}),
                    "uuid": getattr(node, 'uuid', f"node_{len(all_knowledge)}")
                })
            
            # Add episodes
            for episode in episodes[:5]:
                all_knowledge.append({
                    "name": getattr(episode, 'name', 'Unknown Episode'),
                    "type": "episode",
                    "summary": str(episode)[:200] if episode else None,
                    "properties": getattr(episode, 'properties', {}),
                    "uuid": getattr(episode, 'uuid', f"episode_{len(all_knowledge)}")
                })
            
            if all_knowledge:
                state_copy = dict(state)
                state_copy["knowledge_graph_results"] = {
                    "entities": all_knowledge,
                    "relationships": []
                }
                
                state_copy["knowledge_graph_available"] = True
                state_copy["workflow_status"] = "knowledge_enhanced"
                logger.info(f"Enhanced request with {len(all_knowledge)} knowledge entities")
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
            
    except Exception as e:
        logger.error(f"Knowledge enhancement failed: {e}")
        state_copy = dict(state)
        state_copy["knowledge_graph_available"] = False
        state_copy["workflow_status"] = "knowledge_enhancement_failed"
        return state_copy

def _infer_entity_type(node):
    """Infer entity type from node data"""
    properties = getattr(node, 'properties', {})
    
    if "room_number" in properties:
        return "room"
    elif "staff_id" in properties:
        return "staff"
    elif "booking_id" in properties:
        return "booking"
    elif "email" in properties:
        return "guest"
    else:
        return "unknown"

def _get_entity_name(entity_uuid, nodes):
    """Get entity name from UUID"""
    for node in nodes:
        if getattr(node, 'uuid', None) == entity_uuid:
            return getattr(node, 'name', 'Unknown')
    return "Unknown"