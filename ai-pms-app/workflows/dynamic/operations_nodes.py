"""
Operations Analytics Workflow Nodes
Integrates operations analytics into dynamic workflows
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Any

from .state import DynamicWorkflowState

logger = logging.getLogger(__name__)

async def analyze_operations_maintenance(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """Predictive maintenance analysis workflow node - PRIMARY FOCUS"""
    
    try:
        # Get operations analytics from service registry
        from services.base.service_registry import service_registry
        
        operations_service = await service_registry.get_operations_analytics()
        
        if not operations_service:
            logger.error("Operations analytics service not available")
            state["workflow_status"] = "error"
            return state
        
        # Extract parameters
        action_params = state.get("action_params", {})
        equipment_id = action_params.get("equipment_id")
        location = action_params.get("location", "hotel_wide")
        horizon_days = action_params.get("horizon_days", 7)
        
        # Run predictive maintenance analysis
        maintenance_insights = await operations_service.predict_maintenance_needs(
            equipment_id=equipment_id,
            location=location,
            horizon_days=horizon_days
        )
        
        # Update state with results
        state["maintenance_predictions"] = [
            {
                "insight_id": insight.insight_id,
                "category": insight.category,
                "priority": insight.priority,
                "title": insight.title,
                "description": insight.description,
                "location": insight.location,
                "data": insight.data,
                "recommended_actions": insight.recommended_actions,
                "impact_assessment": insight.impact_assessment,
                "confidence_score": insight.confidence_score,
                "created_at": insight.timestamp.isoformat()
            }
            for insight in maintenance_insights
        ]
        
        state["workflow_status"] = "maintenance_analyzed"
        state["updated_at"] = datetime.utcnow().isoformat()
        
        # Human escalation for critical issues
        critical_items = [insight for insight in maintenance_insights 
                         if insight.priority in ['critical', 'high']]
        
        if critical_items:
            state["pending_human"] = True
            state["human_input_required"].extend([
                f"🔧 CRITICAL MAINTENANCE: {insight.title} - {insight.description}"
                for insight in critical_items
            ])
            
            # Update conversion funnel with maintenance issues
            if "conversion_funnel" not in state:
                state["conversion_funnel"] = {}
            state["conversion_funnel"]["maintenance_issues_identified"] = len(critical_items)
            state["conversion_funnel"]["critical_maintenance_cost"] = sum(
                insight.data.get('estimated_cost', 0) for insight in critical_items
            )
        
        # Add audit trail
        state["messages"].append(
            f"🔧 Predictive maintenance completed: {len(maintenance_insights)} insights generated"
        )
        
        return state
        
    except Exception as e:
        logger.error(f"Error in operations maintenance analysis: {e}")
        state["workflow_status"] = "maintenance_failed"
        
        # Add fallback actions
        state["maintenance_predictions"] = [{
            "insight_id": "fallback_error",
            "category": "maintenance",
            "priority": "medium",
            "title": "Maintenance Analysis Failed",
            "description": "Automated analysis failed - manual inspection required",
            "location": "unknown",
            "data": {"error": str(e)},
            "recommended_actions": ["Manual equipment inspection", "Contact maintenance supervisor"],
            "impact_assessment": {"operational_impact": "unknown"},
            "confidence_score": 0.0,
            "created_at": datetime.utcnow().isoformat()
        }]
        
        # Continue workflow despite error
        state["flow_decision"] = "continue"
        state["messages"].append(f"❌ Maintenance analysis error - continuing workflow")
        
        return state

async def analyze_operations_quality(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """Quality analysis workflow node"""
    
    try:
        from services.base.service_registry import service_registry
        operations_service = await service_registry.get_operations_analytics()
        
        if not operations_service:
            logger.error("Operations analytics service not available")
            state["workflow_status"] = "error"
            return state
        
        # Get quality trend analysis
        time_period = state.get("action_params", {}).get("time_period", 30)
        quality_insights = await operations_service.analyze_quality_trends(time_period)
        
        state["quality_analysis"] = [
            {
                "insight_id": insight.insight_id,
                "category": insight.category,
                "priority": insight.priority,
                "title": insight.title,
                "description": insight.description,
                "location": insight.location,
                "data": insight.data,
                "recommended_actions": insight.recommended_actions,
                "impact_assessment": insight.impact_assessment,
                "confidence_score": insight.confidence_score
            }
            for insight in quality_insights
        ]
        
        state["workflow_status"] = "quality_analyzed"
        
        # Flag critical quality issues for human review
        critical_quality = [insight for insight in quality_insights 
                           if insight.priority == 'critical']
        
        if critical_quality:
            state["pending_human"] = True
            state["human_input_required"].extend([
                f"📊 CRITICAL QUALITY ISSUE: {insight.title}"
                for insight in critical_quality
            ])
            
            # Update conversion funnel
            if "conversion_funnel" not in state:
                state["conversion_funnel"] = {}
            state["conversion_funnel"]["quality_issues_identified"] = len(critical_quality)
        
        state["messages"].append(
            f"📊 Quality analysis completed: {len(quality_insights)} trends analyzed"
        )
        
        return state
        
    except Exception as e:
        logger.error(f"Error in quality analysis: {e}")
        state["workflow_status"] = "error"
        state["messages"].append(f"❌ Quality analysis error: {str(e)}")
        return state

async def optimize_operations_resources(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """Resource optimization workflow node"""
    
    try:
        from services.base.service_registry import service_registry
        operations_service = await service_registry.get_operations_analytics()
        
        if not operations_service:
            logger.error("Operations analytics service not available")
            state["workflow_status"] = "error"
            return state
        
        category = state.get("action_params", {}).get("category")
        resource_insights = await operations_service.optimize_resource_allocation(category)
        
        state["resource_optimization"] = [
            {
                "insight_id": insight.insight_id,
                "category": insight.category,
                "priority": insight.priority,
                "title": insight.title,
                "description": insight.description,
                "location": insight.location,
                "data": insight.data,
                "recommended_actions": insight.recommended_actions,
                "impact_assessment": insight.impact_assessment,
                "confidence_score": insight.confidence_score
            }
            for insight in resource_insights
        ]
        
        state["workflow_status"] = "resources_optimized"
        
        # Calculate total savings
        total_savings = sum(
            insight.data.get('expected_savings', {}).get('annual', 0)
            for insight in resource_insights
        )
        
        if total_savings > 1000:
            state["messages"].append(
                f"💰 Resource optimization identified ${total_savings:,.2f} in potential savings"
            )
            
            # Update conversion funnel
            if "conversion_funnel" not in state:
                state["conversion_funnel"] = {}
            state["conversion_funnel"]["savings_identified"] = total_savings
        
        state["messages"].append(
            f"⚙️ Resource optimization completed: {len(resource_insights)} recommendations"
        )
        
        return state
        
    except Exception as e:
        logger.error(f"Error in resource optimization: {e}")
        state["workflow_status"] = "error"
        state["messages"].append(f"❌ Resource optimization error: {str(e)}")
        return state

async def analyze_staff_performance_workflow(state: DynamicWorkflowState) -> DynamicWorkflowState:
    """Staff performance analysis workflow node"""
    
    try:
        from services.base.service_registry import service_registry
        operations_service = await service_registry.get_operations_analytics()
        
        if not operations_service:
            logger.error("Operations analytics service not available")
            state["workflow_status"] = "error"
            return state
        
        employee_id = state.get("action_params", {}).get("employee_id")
        staff_insights = await operations_service.analyze_staff_performance(employee_id)
        
        state["staff_analysis"] = [
            {
                "insight_id": insight.insight_id,
                "category": insight.category,
                "priority": insight.priority,
                "title": insight.title,
                "description": insight.description,
                "location": insight.location,
                "data": insight.data,
                "recommended_actions": insight.recommended_actions,
                "impact_assessment": insight.impact_assessment,
                "confidence_score": insight.confidence_score
            }
            for insight in staff_insights
        ]
        
        state["workflow_status"] = "staff_analyzed"
        
        # Flag performance issues for management attention
        performance_issues = [insight for insight in staff_insights 
                           if insight.priority in ['critical', 'high']]
        
        if performance_issues:
            state["pending_human"] = True
            state["human_input_required"].extend([
                f"👥 STAFF PERFORMANCE ISSUE: {insight.title}"
                for insight in performance_issues
            ])
            
            # Update conversion funnel
            if "conversion_funnel" not in state:
                state["conversion_funnel"] = {}
            state["conversion_funnel"]["staff_issues_identified"] = len(performance_issues)
        
        state["messages"].append(
            f"👥 Staff performance analysis completed: {len(staff_insights)} insights generated"
        )
        
        return state
        
    except Exception as e:
        logger.error(f"Error in staff analysis: {e}")
        state["workflow_status"] = "error"
        state["messages"].append(f"❌ Staff analysis error: {str(e)}")
        return state

def _get_operations_analytics():
    """Get operations analytics service - helper function"""
    try:
        from services.base.service_registry import service_registry
        return asyncio.run(service_registry.get_operations_analytics())
    except Exception as e:
        logger.error(f"Error getting operations analytics service: {e}")
        return None

def _requires_operations_analytics(task_id: str) -> bool:
    """Determine if task requires operations analytics"""
    
    if not task_id:
        return False
        
    operations_tasks = [
        "predict_maintenance",
        "schedule_maintenance", 
        "check_equipment_status",
        "analyze_quality_metrics",
        "optimize_resources",
        "analyze_staff_performance",
        "get_operations_dashboard"
    ]
    
    return task_id in operations_tasks

def route_to_specific_operations_node(state: DynamicWorkflowState) -> str:
    """Route to specific operations node based on task type"""
    
    task_id = state.get("selected_task_id", "")
    action_params = state.get("action_params", {})
    
    # Map task IDs to specific operations nodes
    if task_id in ["predict_maintenance", "check_equipment_status"]:
        return "analyze_operations_maintenance"
    elif task_id in ["analyze_quality_metrics", "check_quality_trends"]:
        return "analyze_operations_quality"  
    elif task_id in ["optimize_resources", "analyze_inventory"]:
        return "optimize_operations_resources"
    elif task_id in ["analyze_staff_performance", "review_staff_metrics"]:
        return "analyze_staff_performance_workflow"
    elif task_id == "get_operations_dashboard":
        return "get_operations_dashboard_data"
    else:
        # Default to maintenance analysis
        return "analyze_operations_maintenance"

def route_after_execution_with_analytics(state: DynamicWorkflowState) -> str:
    """Enhanced routing to include operations analytics"""
    
    if state.get("workflow_status") == "executed":
        # Check if task requires operations analytics
        task_id = state.get("selected_task_id", "")
        
        if _requires_operations_analytics(task_id):
            return "route_to_specific_operations_node"
        else:
            return "analyze_flow"
    else:
        return "handle_error"