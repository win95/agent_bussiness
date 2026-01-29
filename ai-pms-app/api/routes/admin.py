"""
Admin API routes for AI agent management and system administration.
Provides endpoints for agent CRUD operations, bulk operations, and system management.
"""

from datetime import datetime, date
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Depends, Query, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import logging
import uuid

# Import admin authentication
from core.admin_auth import admin_authenticator
from core.rbac import UserRole, Permission

# Import agent management
from agents.database import AIAgent
from agents.neo4j_agent_manager import neo4j_agent_manager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin", tags=["System Administration"])

# Pydantic models for request/response
class AgentCreateRequest(BaseModel):
    erp_agent_id: str = Field(..., description="ERP agent identifier")
    erp_type: str = Field(..., description="ERP type (tryton/erpnext)")
    name: str = Field(..., description="Agent display name")
    group_names: List[str] = Field(default=[], description="Agent groups")
    permissions: List[str] = Field(default=[], description="Agent permissions")
    status: str = Field(default="ready", description="Agent status")
    email: Optional[str] = Field(None, description="Agent email")
    phone: Optional[str] = Field(None, description="Agent phone")

class AgentUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, description="Agent display name")
    group_names: Optional[List[str]] = Field(None, description="Agent groups")
    permissions: Optional[List[str]] = Field(None, description="Agent permissions")
    email: Optional[str] = Field(None, description="Agent email")
    phone: Optional[str] = Field(None, description="Agent phone")

class AgentStatusUpdateRequest(BaseModel):
    status: str = Field(..., description="New agent status")
    reason: Optional[str] = Field(None, description="Status change reason")
    current_task_id: Optional[str] = Field(None, description="Current task ID if busy")

class BulkOperationRequest(BaseModel):
    agent_ids: List[str] = Field(..., description="List of agent IDs")
    operation: str = Field(..., description="Operation type")
    parameters: Dict[str, Any] = Field(default={}, description="Operation parameters")

class GroupManagementRequest(BaseModel):
    groups: List[str] = Field(..., description="List of groups to add")

class TaskAssignmentRequest(BaseModel):
    task_id: str = Field(..., description="Task identifier")
    priority: str = Field(default="medium", description="Task priority")
    due_date: Optional[datetime] = Field(None, description="Task due date")
    metadata: Dict[str, Any] = Field(default={}, description="Task metadata")

class AgentSearchRequest(BaseModel):
    text_query: Optional[str] = Field(None, description="Text search query")
    status: Optional[str] = Field(None, description="Filter by status")
    groups: Optional[List[str]] = Field(None, description="Filter by groups")
    min_efficiency: Optional[float] = Field(None, description="Minimum efficiency score")
    limit: int = Field(default=20, description="Result limit")
    offset: int = Field(default=0, description="Result offset")

# Authentication dependency
async def get_current_admin_user(
    request_data: Dict[str, Any] = Depends(admin_authenticator.verify_admin_token)
) -> Dict[str, Any]:
    """Get current authenticated admin user"""
    return request_data

# Agent CRUD endpoints
@router.post("/agents", response_model=Dict[str, Any])
async def create_agent(
    agent_data: AgentCreateRequest,
    current_user: Dict[str, Any] = Depends(get_current_admin_user)
):
    """Create a new AI agent"""
    try:
        # Check permissions
        if not current_user.get("permissions", {}).get("create_agents", False):
            raise HTTPException(status_code=403, detail="Insufficient permissions to create agents")
        
        # Create agent using Neo4j manager
        agent_id = await neo4j_agent_manager.create_agent(
            erp_agent_id=agent_data.erp_agent_id,
            erp_type=agent_data.erp_type,
            name=agent_data.name,
            group_names=agent_data.group_names,
            permissions=agent_data.permissions,
            status=agent_data.status,
            email=agent_data.email,
            phone=agent_data.phone
        )
        
        logger.info(f"Created agent {agent_id} by admin {current_user['user_id']}")
        
        return {
            "status": "success",
            "message": "Agent created successfully",
            "data": {
                "agent_id": agent_id,
                "erp_agent_id": agent_data.erp_agent_id,
                "name": agent_data.name,
                "status": agent_data.status,
                "created_at": datetime.utcnow().isoformat()
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to create agent: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/agents", response_model=Dict[str, Any])
async def list_agents(
    status: Optional[str] = Query(None, description="Filter by status"),
    group: Optional[str] = Query(None, description="Filter by group"),
    limit: int = Query(50, ge=1, le=200, description="Result limit"),
    offset: int = Query(0, ge=0, description="Result offset"),
    current_user: Dict[str, Any] = Depends(get_current_admin_user)
):
    """List AI agents with pagination and filtering"""
    try:
        # Check permissions
        if not current_user.get("permissions", {}).get("read_agents", False):
            raise HTTPException(status_code=403, detail="Insufficient permissions to read agents")
        
        # Get agents from Neo4j
        agents = await neo4j_agent_manager.list_agents(
            status=status,
            group=group,
            limit=limit,
            offset=offset
        )
        
        # Format response
        formatted_agents = []
        for agent in agents:
            formatted_agents.append({
                "id": agent.get("id"),
                "erp_agent_id": agent.get("erp_agent_id"),
                "erp_type": agent.get("erp_type"),
                "name": agent.get("name"),
                "status": agent.get("status"),
                "group_names": agent.get("group_names", []),
                "permissions": agent.get("permissions", []),
                "email": agent.get("email"),
                "phone": agent.get("phone"),
                "efficiency_score": agent.get("efficiency_score", 0.0),
                "created_at": agent.get("created_at"),
                "updated_at": agent.get("updated_at")
            })
        
        return {
            "status": "success",
            "data": {
                "agents": formatted_agents,
                "total": len(formatted_agents),
                "limit": limit,
                "offset": offset,
                "filters": {
                    "status": status,
                    "group": group
                }
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to list agents: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/agents/{agent_id}", response_model=Dict[str, Any])
async def get_agent(
    agent_id: str,
    current_user: Dict[str, Any] = Depends(get_current_admin_user)
):
    """Get detailed information about a specific agent"""
    try:
        # Check permissions
        if not current_user.get("permissions", {}).get("read_agents", False):
            raise HTTPException(status_code=403, detail="Insufficient permissions to read agents")
        
        # Get agent from Neo4j
        agent = await neo4j_agent_manager.get_agent(agent_id)
        
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        return {
            "status": "success",
            "data": {
                "id": agent.get("id"),
                "erp_agent_id": agent.get("erp_agent_id"),
                "erp_type": agent.get("erp_type"),
                "name": agent.get("name"),
                "status": agent.get("status"),
                "group_names": agent.get("group_names", []),
                "permissions": agent.get("permissions", []),
                "email": agent.get("email"),
                "phone": agent.get("phone"),
                "efficiency_score": agent.get("efficiency_score", 0.0),
                "current_workload": agent.get("current_workload", 0),
                "performance_rating": agent.get("performance_rating", 0.0),
                "created_at": agent.get("created_at"),
                "updated_at": agent.get("updated_at"),
                "last_active": agent.get("last_active")
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get agent {agent_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/agents/{agent_id}", response_model=Dict[str, Any])
async def update_agent(
    agent_id: str,
    update_data: AgentUpdateRequest,
    current_user: Dict[str, Any] = Depends(get_current_admin_user)
):
    """Update agent information"""
    try:
        # Check permissions
        if not current_user.get("permissions", {}).get("update_agents", False):
            raise HTTPException(status_code=403, detail="Insufficient permissions to update agents")
        
        # Update agent in Neo4j
        success = await neo4j_agent_manager.update_agent(
            agent_id=agent_id,
            name=update_data.name,
            group_names=update_data.group_names,
            permissions=update_data.permissions,
            email=update_data.email,
            phone=update_data.phone
        )
        
        if not success:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        logger.info(f"Updated agent {agent_id} by admin {current_user['user_id']}")
        
        return {
            "status": "success",
            "message": "Agent updated successfully",
            "data": {
                "agent_id": agent_id,
                "updated_fields": [field for field in update_data.dict(exclude_unset=True).keys()],
                "updated_at": datetime.utcnow().isoformat()
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update agent {agent_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/agents/{agent_id}", response_model=Dict[str, Any])
async def delete_agent(
    agent_id: str,
    current_user: Dict[str, Any] = Depends(get_current_admin_user)
):
    """Delete an agent"""
    try:
        # Check permissions
        if not current_user.get("permissions", {}).get("delete_agents", False):
            raise HTTPException(status_code=403, detail="Insufficient permissions to delete agents")
        
        # Delete agent from Neo4j
        success = await neo4j_agent_manager.delete_agent(agent_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        logger.info(f"Deleted agent {agent_id} by admin {current_user['user_id']}")
        
        return {
            "status": "success",
            "message": "Agent deleted successfully",
            "data": {
                "agent_id": agent_id,
                "deleted_at": datetime.utcnow().isoformat()
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete agent {agent_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Agent status management
@router.put("/agents/{agent_id}/status", response_model=Dict[str, Any])
async def update_agent_status(
    agent_id: str,
    status_data: AgentStatusUpdateRequest,
    current_user: Dict[str, Any] = Depends(get_current_admin_user)
):
    """Update agent status"""
    try:
        # Check permissions
        if not current_user.get("permissions", {}).get("update_agents", False):
            raise HTTPException(status_code=403, detail="Insufficient permissions to update agents")
        
        # Update agent status in Neo4j
        success = await neo4j_agent_manager.update_agent_status(
            agent_id=agent_id,
            status=status_data.status,
            reason=status_data.reason,
            current_task_id=status_data.current_task_id
        )
        
        if not success:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        logger.info(f"Updated agent {agent_id} status to {status_data.status} by admin {current_user['user_id']}")
        
        return {
            "status": "success",
            "message": "Agent status updated successfully",
            "data": {
                "agent_id": agent_id,
                "new_status": status_data.status,
                "reason": status_data.reason,
                "current_task_id": status_data.current_task_id,
                "updated_at": datetime.utcnow().isoformat()
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update agent status {agent_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Bulk operations
@router.post("/agents/bulk", response_model=Dict[str, Any])
async def bulk_agent_operations(
    bulk_request: BulkOperationRequest,
    background_tasks: BackgroundTasks,
    current_user: Dict[str, Any] = Depends(get_current_admin_user)
):
    """Perform bulk operations on multiple agents"""
    try:
        # Check permissions
        if not current_user.get("permissions", {}).get("bulk_operations", False):
            raise HTTPException(status_code=403, detail="Insufficient permissions for bulk operations")
        
        # Validate operation
        valid_operations = ["update_status", "add_to_groups", "remove_from_groups", "delete"]
        if bulk_request.operation not in valid_operations:
            raise HTTPException(status_code=400, detail=f"Invalid operation. Valid: {valid_operations}")
        
        # Perform bulk operation
        results = []
        success_count = 0
        
        for agent_id in bulk_request.agent_ids:
            try:
                if bulk_request.operation == "update_status":
                    success = await neo4j_agent_manager.update_agent_status(
                        agent_id=agent_id,
                        status=bulk_request.parameters.get("status"),
                        reason=bulk_request.parameters.get("reason")
                    )
                elif bulk_request.operation == "add_to_groups":
                    success = await neo4j_agent_manager.add_agent_to_groups(
                        agent_id=agent_id,
                        groups=bulk_request.parameters.get("groups", [])
                    )
                elif bulk_request.operation == "remove_from_groups":
                    success = await neo4j_agent_manager.remove_agent_from_groups(
                        agent_id=agent_id,
                        groups=bulk_request.parameters.get("groups", [])
                    )
                elif bulk_request.operation == "delete":
                    success = await neo4j_agent_manager.delete_agent(agent_id)
                
                results.append({
                    "agent_id": agent_id,
                    "success": success,
                    "error": None if success else "Operation failed"
                })
                
                if success:
                    success_count += 1
                    
            except Exception as e:
                results.append({
                    "agent_id": agent_id,
                    "success": False,
                    "error": str(e)
                })
        
        logger.info(f"Bulk operation {bulk_request.operation} on {len(bulk_request.agent_ids)} agents by admin {current_user['user_id']}: {success_count}/{len(bulk_request.agent_ids)} successful")
        
        return {
            "status": "success",
            "message": f"Bulk operation completed: {success_count}/{len(bulk_request.agent_ids)} successful",
            "data": {
                "operation": bulk_request.operation,
                "total_agents": len(bulk_request.agent_ids),
                "successful": success_count,
                "failed": len(bulk_request.agent_ids) - success_count,
                "results": results
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Bulk operation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Group management
@router.get("/agents/{agent_id}/groups", response_model=Dict[str, Any])
async def get_agent_groups(
    agent_id: str,
    current_user: Dict[str, Any] = Depends(get_current_admin_user)
):
    """Get groups for a specific agent"""
    try:
        # Check permissions
        if not current_user.get("permissions", {}).get("read_agents", False):
            raise HTTPException(status_code=403, detail="Insufficient permissions to read agents")
        
        # Get agent groups from Neo4j
        groups = await neo4j_agent_manager.get_agent_groups(agent_id)
        
        if groups is None:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        return {
            "status": "success",
            "data": {
                "agent_id": agent_id,
                "groups": groups,
                "total_groups": len(groups)
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get agent groups {agent_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/agents/{agent_id}/groups", response_model=Dict[str, Any])
async def add_agent_to_groups(
    agent_id: str,
    group_request: GroupManagementRequest,
    current_user: Dict[str, Any] = Depends(get_current_admin_user)
):
    """Add agent to multiple groups"""
    try:
        # Check permissions
        if not current_user.get("permissions", {}).get("manage_groups", False):
            raise HTTPException(status_code=403, detail="Insufficient permissions to manage groups")
        
        # Add agent to groups
        success = await neo4j_agent_manager.add_agent_to_groups(
            agent_id=agent_id,
            groups=group_request.groups
        )
        
        if not success:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        logger.info(f"Added agent {agent_id} to groups {group_request.groups} by admin {current_user['user_id']}")
        
        return {
            "status": "success",
            "message": "Agent added to groups successfully",
            "data": {
                "agent_id": agent_id,
                "added_groups": group_request.groups,
                "updated_at": datetime.utcnow().isoformat()
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to add agent to groups {agent_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/agents/{agent_id}/groups/{group_name}", response_model=Dict[str, Any])
async def remove_agent_from_group(
    agent_id: str,
    group_name: str,
    current_user: Dict[str, Any] = Depends(get_current_admin_user)
):
    """Remove agent from a specific group"""
    try:
        # Check permissions
        if not current_user.get("permissions", {}).get("manage_groups", False):
            raise HTTPException(status_code=403, detail="Insufficient permissions to manage groups")
        
        # Remove agent from group
        success = await neo4j_agent_manager.remove_agent_from_groups(
            agent_id=agent_id,
            groups=[group_name]
        )
        
        if not success:
            raise HTTPException(status_code=404, detail="Agent not found or group not assigned")
        
        logger.info(f"Removed agent {agent_id} from group {group_name} by admin {current_user['user_id']}")
        
        return {
            "status": "success",
            "message": "Agent removed from group successfully",
            "data": {
                "agent_id": agent_id,
                "removed_group": group_name,
                "updated_at": datetime.utcnow().isoformat()
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to remove agent from group {agent_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Task assignment
@router.post("/agents/{agent_id}/assign-task", response_model=Dict[str, Any])
async def assign_task_to_agent(
    agent_id: str,
    task_request: TaskAssignmentRequest,
    current_user: Dict[str, Any] = Depends(get_current_admin_user)
):
    """Assign a task to an agent"""
    try:
        # Check permissions
        if not current_user.get("permissions", {}).get("manage_groups", False):
            raise HTTPException(status_code=403, detail="Insufficient permissions to assign tasks")
        
        # Assign task to agent
        success = await neo4j_agent_manager.assign_task_to_agent(
            agent_id=agent_id,
            task_id=task_request.task_id,
            priority=task_request.priority,
            due_date=task_request.due_date,
            metadata=task_request.metadata
        )
        
        if not success:
            raise HTTPException(status_code=404, detail="Agent not found or unavailable")
        
        logger.info(f"Assigned task {task_request.task_id} to agent {agent_id} by admin {current_user['user_id']}")
        
        return {
            "status": "success",
            "message": "Task assigned successfully",
            "data": {
                "agent_id": agent_id,
                "task_id": task_request.task_id,
                "priority": task_request.priority,
                "due_date": task_request.due_date.isoformat() if task_request.due_date else None,
                "metadata": task_request.metadata,
                "assigned_at": datetime.utcnow().isoformat()
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to assign task to agent {agent_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Statistics and analytics
@router.get("/agents/stats", response_model=Dict[str, Any])
async def get_agent_statistics(
    group_by: Optional[str] = Query("status", description="Group statistics by field"),
    time_range: Optional[str] = Query("7d", description="Time range for statistics"),
    current_user: Dict[str, Any] = Depends(get_current_admin_user)
):
    """Get comprehensive agent statistics"""
    try:
        # Check permissions
        if not current_user.get("permissions", {}).get("view_statistics", False):
            raise HTTPException(status_code=403, detail="Insufficient permissions to view statistics")
        
        # Get statistics from Neo4j
        stats = await neo4j_agent_manager.get_agent_statistics(
            group_by=group_by,
            time_range=time_range
        )
        
        return {
            "status": "success",
            "data": {
                "statistics": stats,
                "generated_at": datetime.utcnow().isoformat(),
                "group_by": group_by,
                "time_range": time_range
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get agent statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Advanced search
@router.post("/agents/search", response_model=Dict[str, Any])
async def search_agents(
    search_criteria: AgentSearchRequest,
    current_user: Dict[str, Any] = Depends(get_current_admin_user)
):
    """Advanced search for agents with multiple criteria"""
    try:
        # Check permissions
        if not current_user.get("permissions", {}).get("read_agents", False):
            raise HTTPException(status_code=403, detail="Insufficient permissions to search agents")
        
        # Search agents using Neo4j
        agents = await neo4j_agent_manager.search_agents(
            text_query=search_criteria.text_query,
            status=search_criteria.status,
            groups=search_criteria.groups,
            min_efficiency=search_criteria.min_efficiency,
            limit=search_criteria.limit,
            offset=search_criteria.offset
        )
        
        # Format results
        formatted_agents = []
        for agent in agents:
            formatted_agents.append({
                "id": agent.get("id"),
                "erp_agent_id": agent.get("erp_agent_id"),
                "name": agent.get("name"),
                "status": agent.get("status"),
                "group_names": agent.get("group_names", []),
                "efficiency_score": agent.get("efficiency_score", 0.0),
                "current_workload": agent.get("current_workload", 0),
                "skills": agent.get("skills", []),
                "email": agent.get("email"),
                "phone": agent.get("phone"),
                "last_active": agent.get("last_active")
            })
        
        return {
            "status": "success",
            "data": {
                "agents": formatted_agents,
                "total": len(formatted_agents),
                "search_criteria": search_criteria.dict(),
                "limit": search_criteria.limit,
                "offset": search_criteria.offset
            }
        }
        
    except Exception as e:
        logger.error(f"Agent search failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# System health endpoint
@router.get("/system/health", response_model=Dict[str, Any])
async def get_system_health(
    current_user: Dict[str, Any] = Depends(get_current_admin_user)
):
    """Get system health and status information"""
    try:
        # Check permissions
        if not current_user.get("permissions", {}).get("view_statistics", False):
            raise HTTPException(status_code=403, detail="Insufficient permissions to view system status")
        
        # Get system health metrics
        health_data = {
            "neo4j_status": "connected",  # Would check actual connection
            "agent_count": await neo4j_agent_manager.get_total_agent_count(),
            "active_agents": await neo4j_agent_manager.get_active_agent_count(),
            "system_uptime": "24h",  # Would calculate actual uptime
            "last_error": None,
            "memory_usage": "45%",  # Would get actual metrics
            "cpu_usage": "12%"  # Would get actual metrics
        }
        
        return {
            "status": "success",
            "data": health_data
        }
        
    except Exception as e:
        logger.error(f"Failed to get system health: {e}")
        raise HTTPException(status_code=500, detail=str(e))