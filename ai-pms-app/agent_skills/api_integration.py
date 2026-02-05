# app/agent_skills/api_integration.py
"""
API Integration for Agent Skills System
Provides FastAPI endpoints for the unified agent skills management
"""

from typing import Dict, List, Any, Optional
from datetime import datetime
import logging

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from .agent_skills_manager import agent_skills_manager
from .skill_definitions import SkillCategory, SkillLevel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agent-skills", tags=["Agent Skills Management"])


# Pydantic models for API requests/responses
class SkillAssignmentRequest(BaseModel):
    agent_id: str
    skill_id: str
    level: Optional[SkillLevel] = None
    certified: bool = False
    valid_until: Optional[datetime] = None


class SkillAssessmentRequest(BaseModel):
    assessor_agent_id: str
    target_agent_id: str
    skill_id: str
    score: float
    notes: Optional[str] = None


class ScheduleRequest(BaseModel):
    agent_id: str
    schedule_type: str = "recurring"
    timezone: str = "UTC"
    start_time: datetime
    end_time: datetime
    recurring_pattern: Dict[str, Any] = {}
    shift_details: Dict[str, Any] = {}
    exceptions: List[Dict[str, Any]] = []
    created_by: str = "system"
    is_active: bool = True


class PerformanceDataRequest(BaseModel):
    agent_id: str
    metrics: Dict[str, Any]
    period: str = "daily"
    recorded_at: Optional[datetime] = None


@router.get("/skills/library")
async def get_skill_library(
    category: Optional[SkillCategory] = Query(None),
    level: Optional[SkillLevel] = Query(None)
):
    """Get comprehensive skill library"""
    try:
        if category and level:
            skills = [
                skill.dict() 
                for skill in agent_skills_manager.skill_library.get_skills_by_category(category)
                if skill.level == level
            ]
        elif category:
            skills = [
                skill.dict() 
                for skill in agent_skills_manager.skill_library.get_skills_by_category(category)
            ]
        elif level:
            skills = [
                skill.dict() 
                for skill in agent_skills_manager.skill_library.get_skills_by_level(level)
            ]
        else:
            skills = [skill.dict() for skill in agent_skills_manager.skill_library.skills.values()]
        
        return {
            "success": True,
            "skills": skills,
            "total_count": len(skills)
        }
    except Exception as e:
        logger.error(f"Failed to get skill library: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/skills/assign")
async def assign_skill(request: SkillAssignmentRequest):
    """Assign skill to agent"""
    try:
        result = await agent_skills_manager.assign_skill_to_agent(
            request.agent_id,
            request.skill_id,
            request.level,
            request.certified,
            request.valid_until
        )
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result.get("error", "Assignment failed"))
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to assign skill: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/agents/{agent_id}/skills")
async def get_agent_skills(agent_id: str):
    """Get all skills for an agent"""
    try:
        skills = await agent_skills_manager.get_agent_skills(agent_id)
        return {
            "success": True,
            "agent_id": agent_id,
            "skills": skills,
            "total_skills": len(skills)
        }
    except Exception as e:
        logger.error(f"Failed to get agent skills: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/skills/assess")
async def assess_skill(request: SkillAssessmentRequest):
    """Assess agent's skill proficiency"""
    try:
        result = await agent_skills_manager.assess_agent_skill(
            request.assessor_agent_id,
            request.target_agent_id,
            request.skill_id,
            request.score,
            request.notes
        )
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result.get("error", "Assessment failed"))
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to assess skill: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/agents/{agent_id}/workload")
async def get_agent_workload(
    agent_id: str,
    period: str = Query("current")
):
    """Get agent workload metrics"""
    try:
        workload = await agent_skills_manager.calculate_agent_workload(agent_id, period)
        return {
            "success": True,
            "workload": workload
        }
    except Exception as e:
        logger.error(f"Failed to get workload: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/agents/{agent_id}/schedule")
async def create_schedule(agent_id: str, request: ScheduleRequest):
    """Create shift schedule for agent"""
    try:
        schedule_config = request.dict()
        schedule_config["agent_id"] = agent_id
        
        result = await agent_skills_manager.create_shift_schedule(agent_id, schedule_config)
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result.get("error", "Schedule creation failed"))
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create schedule: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/agents/{agent_id}/availability")
async def get_agent_availability(
    agent_id: str,
    start_time: Optional[datetime] = Query(None),
    end_time: Optional[datetime] = Query(None)
):
    """Get agent availability for time period"""
    try:
        availability = await agent_skills_manager.get_agent_availability(
            agent_id, start_time, end_time
        )
        return {
            "success": True,
            "availability": availability
        }
    except Exception as e:
        logger.error(f"Failed to get availability: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/agents/{agent_id}/performance")
async def track_performance(agent_id: str, request: PerformanceDataRequest):
    """Track and update agent performance metrics"""
    try:
        performance_data = request.dict()
        performance_data["agent_id"] = agent_id
        
        result = await agent_skills_manager.track_agent_performance(
            agent_id, performance_data
        )
        
        if result["success"]:
            return result
        else:
            raise HTTPException(status_code=400, detail=result.get("error", "Performance tracking failed"))
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to track performance: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/agents/{agent_id}/performance")
async def get_performance_summary(
    agent_id: str,
    days: int = Query(30)
):
    """Get performance summary for agent"""
    try:
        performance = await agent_skills_manager.get_agent_performance_summary(agent_id, days)
        return {
            "success": True,
            "performance": performance
        }
    except Exception as e:
        logger.error(f"Failed to get performance summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/agents/{agent_id}/profile")
async def get_agent_complete_profile(agent_id: str):
    """Get complete agent profile including skills, workload, schedule, performance"""
    try:
        profile = await agent_skills_manager.get_agent_complete_profile(agent_id)
        return {
            "success": True,
            "profile": profile
        }
    except Exception as e:
        logger.error(f"Failed to get complete profile: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/skills/validate/{skill_id}")
async def validate_skill_prerequisites(skill_id: str, agent_id: str = Query(...)):
    """Validate if agent has prerequisites for target skill"""
    try:
        # Get agent's current skills
        agent_skills = await agent_skills_manager.get_agent_skills(agent_id)
        current_skill_ids = list(agent_skills.keys())
        
        # Validate prerequisites
        validation = agent_skills_manager.skill_library.validate_skill_progression(
            current_skill_ids, skill_id
        )
        
        return {
            "success": True,
            "skill_id": skill_id,
            "agent_id": agent_id,
            "validation": validation
        }
    except Exception as e:
        logger.error(f"Failed to validate skill prerequisites: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/skills/categories")
async def get_skill_categories():
    """Get all available skill categories"""
    try:
        categories = [
            {"category": category.value, "description": category.value.replace("_", " ").title()}
            for category in SkillCategory
        ]
        return {
            "success": True,
            "categories": categories
        }
    except Exception as e:
        logger.error(f"Failed to get skill categories: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/skills/levels")
async def get_skill_levels():
    """Get all available skill levels"""
    try:
        levels = [
            {"level": level.value, "description": level.value.title()}
            for level in SkillLevel
        ]
        return {
            "success": True,
            "levels": levels
        }
    except Exception as e:
        logger.error(f"Failed to get skill levels: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Health check endpoint
@router.get("/health")
async def health_check():
    """Agent skills system health check"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "system": "agent_skills",
        "version": "1.0.0"
    }