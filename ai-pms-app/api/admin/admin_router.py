# app/api/admin/admin_router.py
"""
Admin API Router - Comprehensive agent management endpoints
Provides full CRUD operations, bulk operations, and administrative functions
"""

from typing import Dict, List, Any, Optional
from datetime import datetime
import logging
import time

from fastapi import APIRouter, HTTPException, Query, Depends, Body
from pydantic import BaseModel

from agents.admin_agent_controller import admin_agent_controller
from models.domain.admin_agent import (
    AdminAgentCreate, AdminAgentUpdate, BulkAgentRequest, BulkAgentUpdate,
    AgentFilter, AgentOperationResult, BulkAgentOperationResult, AgentStats,
    SystemConfig, AdminAuditLog
)
from models.domain.agent import AgentPermission, AgentStatus
from models.domain.staff_agent import StaffRole
from agent_skills.skill_definitions import SkillLevel

logger = logging.getLogger(__name__)

# Create admin router
router = APIRouter(prefix="/admin/agents", tags=["Admin Agent Management"])


# ==================== AUTHENTICATION DEPENDENCY ====================
# Simple API key authentication (to be enhanced later)
async def admin_auth_dependency(api_key: str = Query(..., description="Admin API key required")):
    """Simple admin authentication dependency"""
    # TODO: Implement proper authentication system
    # For now, accept any non-empty key for development
    if not api_key or api_key.strip() == "":
        raise HTTPException(status_code=401, detail="Admin API key required")
    return {"api_key": api_key, "authenticated": True}


# ==================== SINGLE AGENT OPERATIONS ====================

@router.post("/", response_model=Dict[str, Any])
async def create_agent(
    name: str = Body(..., description="Agent name"),
    department_codes: List[str] = Body(..., description="Department codes"),
    permissions: Optional[List[AgentPermission]] = Body(None, description="Agent permissions"),
    staff_details: Optional[Dict[str, Any]] = Body(None, description="Staff agent details"),
    skills: Optional[List[str]] = Body(None, description="Skills to assign"),
    auth: dict = Depends(admin_auth_dependency)
):
    """Create a new agent"""
    try:
        result = await admin_agent_controller.create_agent(
            name=name,
            department_codes=department_codes,
            permissions=permissions,
            staff_details=staff_details,
            skills=skills
        )
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result.get("error", "Agent creation failed"))
            
    except Exception as e:
        logger.error(f"Failed to create agent: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/admin", response_model=Dict[str, Any])
async def create_admin_agent(
    name: str = Body(..., description="Admin agent name"),
    email: Optional[str] = Body(None, description="Admin email"),
    department_codes: Optional[List[str]] = Body(None, description="Department access codes"),
    metadata: Optional[Dict[str, Any]] = Body(None, description="Additional metadata"),
    auth: dict = Depends(admin_auth_dependency)
):
    """Create admin agent with full permissions and all skills"""
    try:
        result = await admin_agent_controller.create_admin_agent(
            name=name,
            email=email,
            department_codes=department_codes,
            metadata=metadata
        )
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result.get("error", "Admin agent creation failed"))
            
    except Exception as e:
        logger.error(f"Failed to create admin agent: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{agent_id}", response_model=Dict[str, Any])
async def get_agent_details(
    agent_id: str,
    auth: dict = Depends(admin_auth_dependency)
):
    """Get comprehensive agent details"""
    try:
        result = await admin_agent_controller.get_agent_details(agent_id)
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=404, detail=result.get("error", "Agent not found"))
            
    except Exception as e:
        logger.error(f"Failed to get agent details: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{agent_id}", response_model=Dict[str, Any])
async def update_agent(
    agent_id: str,
    name: Optional[str] = Body(None, description="Agent name"),
    permissions: Optional[List[AgentPermission]] = Body(None, description="Agent permissions"),
    status: Optional[AgentStatus] = Body(None, description="Agent status"),
    metadata: Optional[Dict[str, Any]] = Body(None, description="Agent metadata"),
    auth: dict = Depends(admin_auth_dependency)
):
    """Update agent"""
    try:
        result = await admin_agent_controller.update_agent(
            agent_id=agent_id,
            name=name,
            permissions=permissions,
            status=status,
            metadata=metadata
        )
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result.get("error", "Agent update failed"))
            
    except Exception as e:
        logger.error(f"Failed to update agent: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{agent_id}", response_model=Dict[str, Any])
async def delete_agent(
    agent_id: str,
    auth: dict = Depends(admin_auth_dependency)
):
    """Delete agent (soft delete)"""
    try:
        result = await admin_agent_controller.suspend_agent(agent_id, "Deleted by admin")
        
        if result["success"]:
            return {
                "success": True,
                "agent_id": agent_id,
                "message": "Agent marked as deleted (suspended)",
                "deleted_at": datetime.utcnow().isoformat()
            }
        else:
            raise HTTPException(status_code=400, detail=result.get("error", "Agent deletion failed"))
            
    except Exception as e:
        logger.error(f"Failed to delete agent: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== AGENT STATUS OPERATIONS ====================

@router.post("/{agent_id}/suspend", response_model=Dict[str, Any])
async def suspend_agent(
    agent_id: str,
    reason: str = Body("", description="Suspension reason"),
    auth: dict = Depends(admin_auth_dependency)
):
    """Suspend agent"""
    try:
        result = await admin_agent_controller.suspend_agent(agent_id, reason)
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result.get("error", "Agent suspension failed"))
            
    except Exception as e:
        logger.error(f"Failed to suspend agent: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{agent_id}/reactivate", response_model=Dict[str, Any])
async def reactivate_agent(
    agent_id: str,
    auth: dict = Depends(admin_auth_dependency)
):
    """Reactivate suspended agent"""
    try:
        result = await admin_agent_controller.reactivate_agent(agent_id)
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result.get("error", "Agent reactivation failed"))
            
    except Exception as e:
        logger.error(f"Failed to reactivate agent: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== PERMISSIONS & SKILLS OPERATIONS ====================

@router.put("/{agent_id}/permissions", response_model=Dict[str, Any])
async def set_agent_permissions(
    agent_id: str,
    permissions: List[AgentPermission] = Body(..., description="Permissions to set"),
    auth: dict = Depends(admin_auth_dependency)
):
    """Set agent permissions"""
    try:
        result = await admin_agent_controller.set_agent_permissions(agent_id, permissions)
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result.get("error", "Permission setting failed"))
            
    except Exception as e:
        logger.error(f"Failed to set agent permissions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{agent_id}/skills/all", response_model=Dict[str, Any])
async def assign_all_skills(
    agent_id: str,
    level: SkillLevel = Body(SkillLevel.EXPERT, description="Skill level to assign"),
    auth: dict = Depends(admin_auth_dependency)
):
    """Assign all available skills to agent"""
    try:
        result = await admin_agent_controller.assign_all_skills_to_agent(agent_id, level)
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result.get("error", "Skill assignment failed"))
            
    except Exception as e:
        logger.error(f"Failed to assign all skills: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== BULK OPERATIONS ====================

@router.post("/bulk", response_model=Dict[str, Any])
async def bulk_create_agents(
    agents_data: BulkAgentRequest,
    auth: dict = Depends(admin_auth_dependency)
):
    """Create multiple agents in bulk"""
    try:
        start_time = time.time()
        result = await admin_agent_controller.bulk_create_agents(agents_data.agents)
        
        # Add duration to result
        if result["success"]:
            result["duration_ms"] = int((time.time() - start_time) * 1000)
            result["started_at"] = datetime.utcnow().isoformat()
        
        return result
            
    except Exception as e:
        logger.error(f"Failed to bulk create agents: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/bulk", response_model=Dict[str, Any])
async def bulk_update_agents(
    updates_data: BulkAgentUpdate,
    auth: dict = Depends(admin_auth_dependency)
):
    """Update multiple agents in bulk"""
    try:
        start_time = time.time()
        result = await admin_agent_controller.bulk_update_agents(updates_data.updates)
        
        # Add duration to result
        if result["success"]:
            result["duration_ms"] = int((time.time() - start_time) * 1000)
            result["started_at"] = datetime.utcnow().isoformat()
        
        return result
            
    except Exception as e:
        logger.error(f"Failed to bulk update agents: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/bulk", response_model=Dict[str, Any])
async def bulk_delete_agents(
    agent_ids: List[str] = Body(..., description="Agent IDs to delete"),
    auth: dict = Depends(admin_auth_dependency)
):
    """Delete multiple agents in bulk (soft delete)"""
    try:
        start_time = time.time()
        updates = [{"agent_id": aid, "status": AgentStatus.OFFLINE} for aid in agent_ids]
        result = await admin_agent_controller.bulk_update_agents(updates)
        
        if result["success"]:
            result["duration_ms"] = int((time.time() - start_time) * 1000)
            result["started_at"] = datetime.utcnow().isoformat()
            result["message"] = f"Bulk deleted {len(agent_ids)} agents (suspended)"
        
        return result
            
    except Exception as e:
        logger.error(f"Failed to bulk delete agents: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== QUERY OPERATIONS ====================

@router.get("/", response_model=Dict[str, Any])
async def get_all_agents(
    status: Optional[AgentStatus] = Query(None, description="Filter by status"),
    group_names: Optional[List[str]] = Query(None, description="Filter by group names"),
    limit: int = Query(100, ge=1, le=1000, description="Result limit"),
    offset: int = Query(0, ge=0, description="Result offset"),
    auth: dict = Depends(admin_auth_dependency)
):
    """Get all agents with filtering"""
    try:
        result = await admin_agent_controller.get_all_agents(
            status=status,
            group_names=group_names,
            limit=limit,
            offset=offset
        )
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result.get("error", "Query failed"))
            
    except Exception as e:
        logger.error(f"Failed to get agents: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats", response_model=Dict[str, Any])
async def get_agent_stats(
    auth: dict = Depends(admin_auth_dependency)
):
    """Get agent statistics and metrics"""
    try:
        # For now, return basic stats from get_all_agents
        result = await admin_agent_controller.get_all_agents(limit=1000)
        
        if result["success"]:
            agents = result.get("agents", [])
            total_agents = len(agents)
            active_agents = len([a for a in agents if a.get("status") == "ready"])
            busy_agents = len([a for a in agents if a.get("status") == "busy"])
            offline_agents = len([a for a in agents if a.get("status") == "offline"])
            
            stats = {
                "total_agents": total_agents,
                "active_agents": active_agents,
                "busy_agents": busy_agents,
                "offline_agents": offline_agents,
                "admin_agents": 0,  # TODO: Track admin agents properly
                "agents_by_department": {},
                "agents_by_role": {},
                "agents_with_skills": 0,  # TODO: Track skill assignment
                "average_workload": 0.0,  # TODO: Calculate from workload data
                "last_updated": datetime.utcnow().isoformat()
            }
            
            return {"success": True, "stats": stats}
        else:
            raise HTTPException(status_code=400, detail=result.get("error", "Stats query failed"))
            
    except Exception as e:
        logger.error(f"Failed to get agent stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== ADMIN UTILITY ENDPOINTS ====================

@router.get("/health", response_model=Dict[str, Any])
async def admin_health_check(
    auth: dict = Depends(admin_auth_dependency)
):
    """Admin system health check"""
    try:
        return {
            "status": "healthy",
            "admin_controller": "available",
            "timestamp": datetime.utcnow().isoformat(),
            "features": [
                "agent_crud_operations",
                "bulk_operations",
                "skill_management",
                "permission_management",
                "status_management"
            ]
        }
    except Exception as e:
        logger.error(f"Admin health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }


@router.post("/create-default-admin", response_model=Dict[str, Any])
async def create_default_admin_agent(
    auth: dict = Depends(admin_auth_dependency)
):
    """Create default admin agent for system initialization"""
    try:
        result = await admin_agent_controller.create_admin_agent(
            name="System Administrator",
            email="admin@system.local",
            department_codes=["admin", "management", "system"],
            metadata={
                "default_admin": True,
                "auto_created": True,
                "initialization": True
            }
        )
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result.get("error", "Default admin creation failed"))
            
    except Exception as e:
        logger.error(f"Failed to create default admin: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== ERROR HANDLERS ====================

@router.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """HTTP exception handler for admin router"""
    return {
        "success": False,
        "error": exc.detail,
        "status_code": exc.status_code,
        "path": str(request.url),
        "timestamp": datetime.utcnow().isoformat()
    }


@router.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """General exception handler for admin router"""
    logger.error(f"Unhandled exception in admin router: {exc}")
    return {
        "success": False,
        "error": "Internal server error",
        "details": str(exc),
        "path": str(request.url),
        "timestamp": datetime.utcnow().isoformat()
    }