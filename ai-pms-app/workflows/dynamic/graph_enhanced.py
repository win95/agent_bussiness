# ai-pms-app/workflows/dynamic/graph_enhanced.py
"""
Enhanced dynamic workflow graph with Graphiti integration.
Replaces the basic dynamic graph with knowledge graph capabilities.
"""

from workflows.dynamic.state import DynamicWorkflowState
from workflows.dynamic.graph import DynamicApp
from workflows.knowledge_graph_workflow import enhance_request_with_knowledge
import logging

logger = logging.getLogger(__name__)

async def create_enhanced_dynamic_app():
    """Create enhanced dynamic workflow with Graphiti integration"""
    
    # Import Graphiti-enhanced components
    # from business_tools.agent_tool import AgentTool  # Temporarily disabled
    # from tools.tool_registry import tool_registry  # Temporarily disabled
    # from workflows.knowledge_graph_workflow import enhance_request_with_knowledge  # Temporarily disabled
    # from templates.loader import TemplateLoader  # Temporarily disabled
    
    # Create base workflow with enhanced features
    workflow = DynamicApp()
    
    # Add knowledge graph enhancement before task execution
    workflow.add_node("knowledge_enhancement", enhance_request_with_knowledge)
    
    # Replace standard task execution with knowledge-aware version
    workflow.add_node("enhanced_task_execution", enhanced_execute_task_with_knowledge)
    
    # Add relationship-aware agent assignment
    workflow.add_node("intelligent_agent_assignment", enhanced_assign_agent_with_knowledge)
    
    # Add knowledge graph search tool
    workflow.add_node("knowledge_graph_search", knowledge_graph_search_tool)
    
    logger.info("Enhanced dynamic workflow created with Graphiti integration")
    
    return workflow

async def enhanced_execute_task_with_knowledge(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """Enhanced task execution using knowledge graph insights"""
    try:
        # Get knowledge graph context for current task
        context = state.get("knowledge_graph_context", {})
        
        # If we have relevant knowledge, use it for task execution
        if context.get("relevant_entities"):
            entity_names = [entity["name"] for entity in context["relevant_entities"][:3]]
            context_str = f"Task context includes: {', '.join(entity_names)}"
            logger.info(f"Enhanced task execution with knowledge: {context_str}")
            
            # Add context to task parameters
            if "action_params" not in state:
                state["action_params"] = {}
            state["action_params"]["knowledge_context"] = context
            state["action_params"]["relevant_entities"] = context.get("relevant_entities", [])
        
        # Execute task normally
        from workflows.dynamic.execute_task import execute_task
        return await execute_task(state)
        
    except Exception as e:
        logger.error(f"Enhanced task execution failed: {e}")
        state["workflow_status"] = "task_failed"
        return state

async def enhanced_assign_agent_with_knowledge(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """Enhanced agent assignment using knowledge graph relationships"""
    try:
        task_config = TemplateLoader.get_task_config(state["selected_task_id"])
        
        if not task_config.get("auto_assign_agent"):
            return state
        
        # Get agent requirements from task config
        required_group = task_config.get("required_group")
        if not required_group:
            return state
            
        # Use knowledge graph to find optimal agent
        context = state.get("knowledge_graph_context", {})
        
        if context.get("relevant_entities"):
            # Find agents with relevant skills
            suitable_agents = []
            for entity in context.get("relevant_entities", []):
                if entity.get("type") == "staff":
                    suitable_agents.append(entity)
            
            if suitable_agents:
                best_agent = suitable_agents[0]
                state["assigned_agent_id"] = best_agent["id"]
                state["assigned_agent_name"] = best_agent["name"]
                
                # Add knowledge reasoning to state
                state["agent_assignment_reason"] = f"Selected based on {', '.join([best_agent["name"]] for best_agent in suitable_agents)} with relevant skills"
                
                # Update agent status in knowledge graph
                from core.graphiti_manager import graphiti_manager
                await graphiti_manager.search_guest_relationships(best_agent["id"])
                
                logger.info(f"Enhanced agent assignment: {best_agent['name']} assigned based on knowledge graph insights")
        
        return state
        
    except Exception as e:
        logger.error(f"Enhanced agent assignment failed: {e}")
        state["workflow_status"] = "agent_assignment_failed"
        return state

async def knowledge_graph_search_tool(state: Dict[str, Any]) -> Dict[str, Any]:
    """Knowledge graph search tool for dynamic workflows"""
    try:
        query = state.get("search_query", "")
        if not query:
            return {"error": "No search query provided"}
        
        # Use Graphiti for semantic and relationship search
        from core.graphiti_manager import graphiti_manager
        
        search_config = {
            "limit": 10,
            "include_summaries": True
            "include_communities": True
        }
        
        results = await graphiti_manager.search(query, **search_config)
        
        # Format results for workflow
        entities = []
        relationships = []
        
        for node in results.nodes[:5]:
            entities.append({
                "name": node.name,
                "type": _infer_entity_type(node),
                "properties": node.properties,
                "uuid": node.uuid
            })
        
        for edge in results.edges[:5]:
            relationships.append({
                "type": edge.relationship_name,
                "source_uuid": edge.source_uuid,
                "target_uuid": edge.target_uuid,
                "confidence": edge.score,
                "properties": edge.metadata
            })
        
        return {
            "entities": entities,
            "relationships": relationships,
            "total_found": len(results.nodes),
            "search_confidence": "high" if results.nodes else "low"
        }
        
    except Exception as e:
        logger.error(f"Knowledge graph search failed: {e}")
        return {"error": str(e)}