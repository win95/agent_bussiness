# app/agent_skills/agent_skills_manager.py
"""
Agent Skills Manager - Unified Agent Skills Management System
Consolidates agent_*_tool functionality into comprehensive skills management
"""

from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import logging
import uuid

from core.neo4j_db import neo4j_manager
from core.neo4j_schemas import AgentStatus
from .skill_definitions import (
    SkillDefinition, SkillCategory, SkillLevel, SkillStatus,
    AgentSkillProfile, SkillEndorsement, SkillAssessment,
    skill_library
)

logger = logging.getLogger(__name__)


class AgentSkillsManager:
    """Unified agent skills, workload, schedule, and performance management"""
    
    def __init__(self):
        self.neo4j_manager = neo4j_manager
        self.skill_library = skill_library
    
    # ==================== SKILLS MANAGEMENT ====================
    
    async def assign_skill_to_agent(
        self, 
        agent_id: str, 
        skill_id: str, 
        level: SkillLevel = None,
        certified: bool = False,
        valid_until: datetime = None
    ) -> Dict[str, Any]:
        """Assign a skill to an agent"""
        try:
            skill_def = self.skill_library.get_skill(skill_id)
            if not skill_def:
                raise ValueError(f"Skill {skill_id} not found in library")
            
            # Validate prerequisites
            agent_skills = await self.get_agent_skills(agent_id)
            validation = self.skill_library.validate_skill_progression(
                list(agent_skills.keys()), skill_id
            )
            
            if not validation["valid"]:
                return {
                    "success": False,
                    "error": "Missing prerequisites",
                    "missing_prerequisites": validation["missing_prerequisites"]
                }
            
            async with self.neo4j_manager.get_session() as session:
                # Create skill assignment
                skill_assignment_id = str(uuid.uuid4())
                await session.run("""
                    MATCH (a:Agent {id: $agent_id})
                    MERGE (a)-[:HAS_SKILL]->(s:SkillAssignment {
                        assignment_id: $assignment_id,
                        skill_id: $skill_id,
                        level: $level,
                        certified: $certified,
                        valid_until: $valid_until,
                        assigned_at: $assigned_at,
                        status: $status,
                        updated_at: $updated_at
                    })
                """, 
                    agent_id=agent_id,
                    assignment_id=skill_assignment_id,
                    skill_id=skill_id,
                    level=level or skill_def.level,
                    certified=certified,
                    valid_until=valid_until or (datetime.utcnow() + timedelta(days=skill_def.valid_period_days)),
                    assigned_at=datetime.utcnow(),
                    status=SkillStatus.ACTIVE,
                    updated_at=datetime.utcnow()
                )
                
                logger.info(f"Assigned skill {skill_id} to agent {agent_id}")
                
                return {
                    "success": True,
                    "assignment_id": skill_assignment_id,
                    "skill_id": skill_id,
                    "level": level or skill_def.level,
                    "certified": certified
                }
                
        except Exception as e:
            logger.error(f"Failed to assign skill {skill_id} to agent {agent_id}: {e}")
            return {"success": False, "error": str(e)}
    
    async def get_agent_skills(self, agent_id: str) -> Dict[str, Dict[str, Any]]:
        """Get all skills for an agent"""
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (a:Agent {id: $agent_id})-[r:HAS_SKILL]->(s:SkillAssignment)
                    WHERE s.status = $active_status
                    RETURN s.skill_id as skill_id, s as skill_data
                """, 
                    agent_id=agent_id,
                    active_status=SkillStatus.ACTIVE
                )
                
                skills = {}
                async for record in result:
                    skill_id = record["skill_id"]
                    skills[skill_id] = dict(record["skill_data"])
                
                return skills
                
        except Exception as e:
            logger.error(f"Failed to get skills for agent {agent_id}: {e}")
            return {}
    
    async def assess_agent_skill(
        self,
        assessor_agent_id: str,
        target_agent_id: str,
        skill_id: str,
        score: float,
        notes: str = None
    ) -> Dict[str, Any]:
        """Assess an agent's skill proficiency"""
        try:
            assessment_id = str(uuid.uuid4())
            skill_def = self.skill_library.get_skill(skill_id)
            
            # Determine achieved level based on score
            if score >= 90:
                level_achieved = SkillLevel.EXPERT
            elif score >= 75:
                level_achieved = SkillLevel.ADVANCED
            elif score >= 60:
                level_achieved = SkillLevel.INTERMEDIATE
            else:
                level_achieved = SkillLevel.BEGINNER
            
            # Schedule next assessment (6 months from now)
            next_assessment = datetime.utcnow() + timedelta(days=180)
            
            async with self.neo4j_manager.get_session() as session:
                await session.run("""
                    MATCH (a:Agent {id: $target_agent_id})
                    MATCH (assessor:Agent {id: $assessor_agent_id})
                    CREATE (a)-[:HAS_ASSESSMENT]->(assessment:SkillAssessment {
                        assessment_id: $assessment_id,
                        skill_id: $skill_id,
                        score: $score,
                        level_achieved: $level_achieved,
                        assessment_date: $assessment_date,
                        next_reassessment_date: $next_assessment_date,
                        notes: $notes,
                        created_at: $created_at
                    })
                    CREATE (assessor)-[:PERFORMED_ASSESSMENT]->(assessment)
                """, 
                    target_agent_id=target_agent_id,
                    assessor_agent_id=assessor_agent_id,
                    assessment_id=assessment_id,
                    skill_id=skill_id,
                    score=score,
                    level_achieved=level_achieved,
                    assessment_date=datetime.utcnow(),
                    next_assessment_date=next_assessment,
                    notes=notes,
                    created_at=datetime.utcnow()
                )
                
                logger.info(f"Assessed agent {target_agent_id} skill {skill_id}: {score}")
                
                return {
                    "success": True,
                    "assessment_id": assessment_id,
                    "score": score,
                    "level_achieved": level_achieved,
                    "next_reassessment_date": next_assessment
                }
                
        except Exception as e:
            logger.error(f"Failed to assess agent skill: {e}")
            return {"success": False, "error": str(e)}
    
    # ==================== WORKLOAD MANAGEMENT ====================
    
    async def calculate_agent_workload(
        self, 
        agent_id: str, 
        period: str = "current"
    ) -> Dict[str, Any]:
        """Calculate comprehensive agent workload metrics"""
        try:
            async with self.neo4j_manager.get_session() as session:
                # Get active tasks count by priority
                tasks_result = await session.run("""
                    MATCH (a:Agent {id: $agent_id})-[r:ASSIGNED]->(t:Task)
                    WHERE t.status IN $active_statuses
                    RETURN 
                        count(DISTINCT t) as active_tasks_count,
                        count(CASE WHEN t.priority_level >= 8 THEN 1 END) as high_priority_tasks,
                        avg(t.priority_level) as avg_priority,
                        collect(DISTINCT t.task_type) as task_types,
                        max(t.complexity_score) as max_complexity
                """, 
                    agent_id=agent_id,
                    active_statuses=["assigned", "in_progress"]
                )
                
                # Get agent availability
                availability_result = await session.run("""
                    MATCH (a:Agent {id: $agent_id})
                    OPTIONAL MATCH (a)-[:HAS_SCHEDULE]->(s:Schedule)
                    WHERE s.is_active = true
                    RETURN a.status as agent_status, s as schedule
                """, agent_id=agent_id)
                
                # Process results
                task_record = await tasks_result.single()
                availability_record = await availability_result.single()
                
                active_tasks = task_record["active_tasks_count"] if task_record else 0
                high_priority = task_record["high_priority_tasks"] if task_record else 0
                avg_priority = task_record["avg_priority"] if task_record else 0
                task_types = task_record["task_types"] if task_record else []
                max_complexity = task_record["max_complexity"] if task_record else 0
                
                agent_status = availability_record["agent_status"] if availability_record else "unknown"
                
                # Calculate workload score
                workload_score = self._calculate_workload_score(
                    active_tasks, high_priority, avg_priority, max_complexity
                )
                
                return {
                    "agent_id": agent_id,
                    "period": period,
                    "active_tasks_count": active_tasks,
                    "high_priority_tasks": high_priority,
                    "avg_priority": avg_priority,
                    "task_types": task_types,
                    "max_complexity": max_complexity,
                    "workload_score": workload_score,
                    "agent_status": agent_status,
                    "calculated_at": datetime.utcnow().isoformat()
                }
                
        except Exception as e:
            logger.error(f"Failed to calculate workload for agent {agent_id}: {e}")
            return {"error": str(e)}
    
    def _calculate_workload_score(
        self, 
        active_tasks: int, 
        high_priority: int, 
        avg_priority: float, 
        max_complexity: int
    ) -> float:
        """Calculate normalized workload score (0-100)"""
        # Weighted components
        task_weight = min(active_tasks * 5, 40)  # Max 40 points
        priority_weight = min(high_priority * 8 + avg_priority * 2, 30)  # Max 30 points
        complexity_weight = min(max_complexity * 3, 30)  # Max 30 points
        
        return task_weight + priority_weight + complexity_weight
    
    # ==================== SCHEDULE MANAGEMENT ====================
    
    async def create_shift_schedule(
        self, 
        agent_id: str, 
        schedule_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create shift schedule for agent"""
        try:
            schedule_id = str(uuid.uuid4())
            
            async with self.neo4j_manager.get_session() as session:
                await session.run("""
                    MATCH (a:Agent {id: $agent_id})
                    CREATE (a)-[:HAS_SCHEDULE]->(s:Schedule {
                        schedule_id: $schedule_id,
                        agent_id: $agent_id,
                        type: $schedule_type,
                        timezone: $timezone,
                        start_time: $start_time,
                        end_time: $end_time,
                        recurring_pattern: $recurring_pattern,
                        shift_details: $shift_details,
                        exceptions: $exceptions,
                        created_by: $created_by,
                        created_at: $created_at,
                        is_active: $is_active,
                        updated_at: $updated_at
                    })
                """, 
                    agent_id=agent_id,
                    schedule_id=schedule_id,
                    schedule_type=schedule_config.get("type", "recurring"),
                    timezone=schedule_config.get("timezone", "UTC"),
                    start_time=schedule_config.get("start_time"),
                    end_time=schedule_config.get("end_time"),
                    recurring_pattern=schedule_config.get("recurring_pattern", {}),
                    shift_details=schedule_config.get("shift_details", {}),
                    exceptions=schedule_config.get("exceptions", []),
                    created_by=schedule_config.get("created_by", "system"),
                    created_at=datetime.utcnow(),
                    is_active=schedule_config.get("is_active", True),
                    updated_at=datetime.utcnow()
                )
                
                logger.info(f"Created schedule {schedule_id} for agent {agent_id}")
                
                return {
                    "success": True,
                    "schedule_id": schedule_id,
                    "agent_id": agent_id
                }
                
        except Exception as e:
            logger.error(f"Failed to create schedule for agent {agent_id}: {e}")
            return {"success": False, "error": str(e)}
    
    async def get_agent_availability(
        self, 
        agent_id: str, 
        start_time: datetime = None,
        end_time: datetime = None
    ) -> Dict[str, Any]:
        """Get agent availability for time period"""
        try:
            if not start_time:
                start_time = datetime.utcnow()
            if not end_time:
                end_time = start_time + timedelta(days=7)
            
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (a:Agent {id: $agent_id})
                    OPTIONAL MATCH (a)-[:HAS_SCHEDULE]->(s:Schedule)
                    WHERE s.is_active = true
                    AND s.start_time <= $end_time
                    AND s.end_time >= $start_time
                    RETURN a.status as agent_status, collect(s) as schedules
                """, 
                    agent_id=agent_id,
                    start_time=start_time,
                    end_time=end_time
                )
                
                record = await result.single()
                agent_status = record["agent_status"] if record else "unknown"
                schedules = record["schedules"] if record else []
                
                # Process availability
                availability_windows = []
                for schedule in schedules:
                    if self._is_agent_available_in_schedule(schedule, start_time, end_time):
                        availability_windows.append({
                            "start_time": schedule.get("start_time"),
                            "end_time": schedule.get("end_time"),
                            "schedule_type": schedule.get("type"),
                            "timezone": schedule.get("timezone")
                        })
                
                return {
                    "agent_id": agent_id,
                    "agent_status": agent_status,
                    "availability_windows": availability_windows,
                    "total_schedules": len(schedules),
                    "is_available": len(availability_windows) > 0 or agent_status == "ready",
                    "checked_at": datetime.utcnow().isoformat()
                }
                
        except Exception as e:
            logger.error(f"Failed to get availability for agent {agent_id}: {e}")
            return {"error": str(e)}
    
    def _is_agent_available_in_schedule(
        self, 
        schedule: Dict[str, Any], 
        check_start: datetime, 
        check_end: datetime
    ) -> bool:
        """Check if agent is available during schedule time"""
        try:
            schedule_start = schedule.get("start_time")
            schedule_end = schedule.get("end_time")
            
            if not schedule_start or not schedule_end:
                return True
            
            # Convert to datetime if needed
            if isinstance(schedule_start, str):
                schedule_start = datetime.fromisoformat(schedule_start)
            if isinstance(schedule_end, str):
                schedule_end = datetime.fromisoformat(schedule_end)
            
            # Check for overlap
            return (check_start < schedule_end) and (check_end > schedule_start)
            
        except Exception:
            return True  # Default to available if parsing fails
    
    # ==================== PERFORMANCE TRACKING ====================
    
    async def track_agent_performance(
        self, 
        agent_id: str, 
        performance_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Track and update agent performance metrics"""
        try:
            performance_id = str(uuid.uuid4())
            
            async with self.neo4j_manager.get_session() as session:
                await session.run("""
                    MATCH (a:Agent {id: $agent_id})
                    CREATE (a)-[:HAS_PERFORMANCE]->(p:Performance {
                        performance_id: $performance_id,
                        metrics: $metrics,
                        recorded_at: $recorded_at,
                        period: $period,
                        created_at: $created_at
                    })
                """, 
                    agent_id=agent_id,
                    performance_id=performance_id,
                    metrics=performance_data.get("metrics", {}),
                    recorded_at=performance_data.get("recorded_at", datetime.utcnow()),
                    period=performance_data.get("period", "daily"),
                    created_at=datetime.utcnow()
                )
                
                logger.info(f"Recorded performance for agent {agent_id}")
                
                return {
                    "success": True,
                    "performance_id": performance_id,
                    "agent_id": agent_id
                }
                
        except Exception as e:
            logger.error(f"Failed to track performance for agent {agent_id}: {e}")
            return {"success": False, "error": str(e)}
    
    async def get_agent_performance_summary(
        self, 
        agent_id: str, 
        days: int = 30
    ) -> Dict[str, Any]:
        """Get performance summary for agent"""
        try:
            start_date = datetime.utcnow() - timedelta(days=days)
            
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (a:Agent {id: $agent_id})-[r:HAS_PERFORMANCE]->(p:Performance)
                    WHERE p.recorded_at >= $start_date
                    RETURN 
                        collect(p.metrics) as all_metrics,
                        count(p) as total_records,
                        max(p.recorded_at) as latest_record
                    ORDER BY p.recorded_at DESC
                """, 
                    agent_id=agent_id,
                    start_date=start_date
                )
                
                record = await result.single()
                if not record or not record["all_metrics"]:
                    return {"agent_id": agent_id, "message": "No performance data found"}
                
                # Aggregate metrics
                all_metrics = record["all_metrics"]
                aggregated = self._aggregate_performance_metrics(all_metrics)
                
                return {
                    "agent_id": agent_id,
                    "period_days": days,
                    "total_records": record["total_records"],
                    "latest_record": record["latest_record"],
                    "aggregated_metrics": aggregated,
                    "calculated_at": datetime.utcnow().isoformat()
                }
                
        except Exception as e:
            logger.error(f"Failed to get performance summary for agent {agent_id}: {e}")
            return {"error": str(e)}
    
    def _aggregate_performance_metrics(
        self, 
        all_metrics: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Aggregate performance metrics across multiple records"""
        if not all_metrics:
            return {}
        
        # Common metrics to aggregate
        aggregated = {
            "task_completion_count": 0,
            "avg_task_duration": 0,
            "customer_satisfaction_score": 0,
            "error_rate": 0,
            "productivity_score": 0
        }
        
        for metrics in all_metrics:
            aggregated["task_completion_count"] += metrics.get("task_completion_count", 0)
            aggregated["avg_task_duration"] += metrics.get("avg_task_duration", 0)
            aggregated["customer_satisfaction_score"] += metrics.get("customer_satisfaction_score", 0)
            aggregated["error_rate"] += metrics.get("error_rate", 0)
            aggregated["productivity_score"] += metrics.get("productivity_score", 0)
        
        # Calculate averages
        count = len(all_metrics)
        for key in ["avg_task_duration", "customer_satisfaction_score", "error_rate", "productivity_score"]:
            aggregated[key] = aggregated[key] / count if count > 0 else 0
        
        return aggregated
    
    # ==================== SKILLS INTEGRATION ====================
    
    async def get_agent_complete_profile(
        self, 
        agent_id: str
    ) -> Dict[str, Any]:
        """Get complete agent profile including skills, workload, schedule, performance"""
        try:
            # Get all components in parallel for efficiency
            skills = await self.get_agent_skills(agent_id)
            workload = await self.calculate_agent_workload(agent_id)
            availability = await self.get_agent_availability(agent_id)
            performance = await self.get_agent_performance_summary(agent_id)
            
            # Get skill gaps based on current skills and requirements
            skill_gaps = await self._identify_skill_gaps(agent_id, list(skills.keys()))
            
            return {
                "agent_id": agent_id,
                "skills": skills,
                "workload": workload,
                "availability": availability,
                "performance": performance,
                "skill_gaps": skill_gaps,
                "profile_generated_at": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to get complete profile for agent {agent_id}: {e}")
            return {"error": str(e)}
    
    async def _identify_skill_gaps(
        self, 
        agent_id: str, 
        current_skills: List[str]
    ) -> List[str]:
        """Identify skill gaps based on agent's group and current skills"""
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (a:Agent {id: $agent_id})-[:MEMBER_OF]->(g:Group)
                    RETURN collect(g.name) as groups
                """, agent_id=agent_id)
                
                record = await result.single()
                groups = record["groups"] if record else []
                
                # Get required skills for agent's groups
                required_skills = set()
                for group in groups:
                    for skill_id, skill_def in self.skill_library.skills.items():
                        if group in skill_def.required_groups:
                            required_skills.add(skill_id)
                
                # Identify gaps (required skills not currently held)
                skill_gaps = list(required_skills - set(current_skills))
                
                return skill_gaps
                
        except Exception as e:
            logger.error(f"Failed to identify skill gaps for agent {agent_id}: {e}")
            return []


# Global skills manager instance
agent_skills_manager = AgentSkillsManager()