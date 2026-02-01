# app/business_tools/agent_workload_tool.py
"""
Agent workload management and distribution
AI-powered load balancing and performance optimization
"""

from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import logging
import uuid

from core.neo4j_db import neo4j_manager
from core.neo4j_schemas import AgentStatus

logger = logging.getLogger(__name__)

class AgentWorkloadTool:
    """Advanced agent workload management and load balancing"""
    
    def __init__(self):
        self.neo4j_manager = neo4j_manager
    
    async def calculate_agent_workload(self, agent_id: str, period: str = "current") -> Dict:
        """Calculate comprehensive agent workload metrics"""
        try:
            async with self.neo4j_manager.get_session() as session:
                # Get completed tasks in period
                tasks_result = await session.run("""
                    MATCH (a:Agent {erp_agent_id: $agent_id})-[r:ASSIGNED]->(t:Task)
                    WHERE t.completed_at >= $start_date
                    AND t.completed_at <= $end_date
                    RETURN 
                        count(DISTINCT t) as total_tasks,
                        avg(duration(t.completed_at - t.assigned_at)) as avg_duration,
                        sum(duration(t.completed_at - t.assigned_at)) as total_duration_seconds,
                        collect(DISTINCT t.complexity_score) as complexity_scores,
                        collect(t.task_type) as task_types
                        avg(t.priority_level) as avg_priority
                    ORDER BY t.completed_at DESC
                    """, 
                    agent_id=agent_id,
                    start_date=start_date,
                    end_date=end_date,
                    period=period
                )
                
                # Get agent availability
                availability_result = await session.run("""
                    MATCH (a:Agent {erp_agent_id: $agent_id})
                    OPTIONAL MATCH (a)-[:HAS_SCHEDULE]->(s:Schedule)
                    WHERE s.is_active = true
                    AND s.start_time >= $start_date
                    AND s.end_time <= $end_date
                    RETURN 
                        sum(s.duration_hours) as scheduled_hours,
                        count(DISTINCT s) as scheduled_shifts
                    """, 
                    agent_id=agent_id,
                    start_date=start_date,
                    end_date=end_date
                """, 
                    agent_id=agent_id,
                    start_date=start_date,
                    end_date=end_date
                )
                
                return {
                    "success": True,
                    "workload_metrics": {
                        "total_tasks": total_tasks,
                        "avg_task_duration": total_tasks > 0 ? total_duration_seconds / total_tasks : 0,
                        "total_work_time": total_duration_seconds / 3600,  # Convert to hours
                        "task_complexity_avg": sum(complexity_scores) / len(complexity_scores) if complexity_scores else 0,
                        "avg_priority_level": avg_priority,
                        "utilization_rate": self._calculate_utilization_rate(scheduled_shifts, total_tasks),
                        "performance_score": self._calculate_performance_score(total_tasks, avg_task_duration, task_complexity_scores)
                    },
                    "availability_hours": scheduled_hours
                }
                
        except Exception as e:
            logger.error(f"Failed to calculate workload for agent {agent_id}: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_team_workload_distribution(self, team_id: str, period: str = "current") -> Dict:
        """Get workload distribution across entire team"""
        try:
            async with self.neo4j_manager.get_session() as session:
                # Get all agents in team/group
                agents_result = await session.run("""
                    MATCH (a:Agent)-[:MEMBER_OF]->(g:Group {name: $team_id})
                    RETURN 
                        a.erp_agent_id as agent_id,
                        a.name as name,
                        a.status as status,
                        a.experience_level as experience_level,
                        a.performance_score as performance_score,
                        a.current_workload as current_workload
                    """, 
                    team_id=team_id
                """, 
                    team_id=team_id
                )
                
                # Calculate workload for each agent
                team_workload = []
                total_team_load = 0
                
                for agent in agents_result:
                    agent_load = await self.calculate_agent_workload(agent["erp_agent_id"], period)
                    team_workload.append(agent_load)
                    total_team_load += agent_load["workload_metrics"]["total_work_time"]
                
                # Calculate average and distribution
                avg_team_load = total_team_load / len(agents_result) if agents_result else 0
                
                team_workload.sort(key=lambda x: x["workload_metrics"]["total_work_time"], reverse=True)
                
                return {
                    "success": True,
                    "team_id": team_id,
                    "agent_loads": team_workload,
                    "avg_team_load": avg_team_load,
                    "total_team_work_time": total_team_load,
                    "load_distribution": {
                        "overloaded": len([a for a in team_workload if a["workload_metrics"]["utilization_rate"] > 1.2]),
                        "underutilized": len([a for a in team_workload if a["workload_metrics"]["utilization_rate"] < 0.8])
                    },
                    "performance_ranking": self._calculate_performance_ranking(team_workload)
                }
                }
                
        except Exception as e:
            logger.error(f"Failed to get team workload distribution: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def optimize_task_assignment(self, task_requirements: Dict, available_agents: List[Dict], strategy: str = "balanced") -> Dict:
        """Optimally assign tasks to agents based on strategy"""
        
        if strategy == "skill_based":
            return await self._skill_based_assignment(task_requirements, available_agents)
        
        elif strategy == "availability_based":
            return await self._availability_based_assignment(task_requirements, available_agents)
        
        elif strategy == "workload_balanced":
            return await self._workload_balanced_assignment(task_requirements, available_agents)
        
        else:
            return await self._balanced_assignment(task_requirements, available_agents)
    
    async def _skill_based_assignment(self, task_requirements: Dict, available_agents: List[Dict]) -> Dict:
        """Assign tasks based on agent skills and experience"""
        
        best_agent = None
        best_score = -1
        task_priority = task_requirements.get("priority", "medium")
        
        required_skills = task_requirements.get("required_skills", [])
        
        for agent in available_agents:
            # Check skill match
            agent_skills = set(agent.get("skills", []))
            skills_match = len(set(required_skills) & agent_skills)
            
            experience_level = agent.get("experience_level", 1)  # Default to junior
            
            # Calculate match score
            skill_score = skills_match / len(required_skills) if required_skills else 1
            experience_score = experience_level / 5  # Normalize to 0-1 scale
            
            # Calculate total score
            total_score = (skill_score * 0.6) + experience_score * 0.4)  # Weight: 60% skills, 40% experience
            
            if total_score > best_score:
                best_agent = agent
                best_score = total_score
            elif total_score == best_score and not best_agent:
                    # Prefer higher experience level
                    best_agent = agent if agent.get("experience_level", 1) > best_agent.get("experience_level", 1) else best_agent
        
        if best_agent:
            return {
                "assigned_agent": best_agent,
                "assignment_method": "skill_based",
                "match_score": total_score,
                "skills_match": skills_match,
                "experience_level": experience_level
            }
        else:
            return {
                "unassigned": "No suitable agent found",
                "assignment_method": "skill_based"
            }
    
    async def _availability_based_assignment(self, task_requirements: Dict, available_agents: List[Dict]) -> Dict:
        """Assign tasks based on agent availability and working hours"""
        
        task_duration = self._estimate_task_duration(task_requirements)
        task_priority = task_requirements.get("priority", "medium")
        
        best_agent = None
        best_availability = -1
        
        for agent in available_agents:
            availability_hours = agent.get("availability_hours", 40)  # Default to 40 hours/week
            current_load = agent.get("current_workload", 0)
            
            # Calculate availability score (prefer agents with more availability but less current load)
            availability_score = max(0, availability_hours - current_load) / 40  # Prefer available time
            work_load_penalty = max(0, current_load - availability_hours) / 40  # Penalty for overworking
            
            # Calculate total score
            total_score = availability_score + work_load_penalty
            if total_score > best_availability:
                best_agent = agent
                best_availability = total_score
            elif total_score == best_availability and not best_agent:
                    # Prefer less current load
                    best_agent = agent if agent.get("current_workload", 0) < best_agent.get("current_workload", 0) else best_agent.get("current_workload", 0)
            
            if best_agent:
                return {
                    "assigned_agent": best_agent,
                    "assignment_method": "availability_based",
                    "availability_score": total_score,
                    "availability_hours": availability_hours,
                    "work_load_penalty": work_load_penalty
                    "current_load": current_load
                }
            else:
                return {
                    "unassigned": "No suitable agent found",
                    "assignment_method": "availability_based"
                }
    
    async def _workload_balanced_assignment(self, task_requirements: Dict, available_agents: List[Dict]) -> Dict:
        """Balance workload across agents using weighted scoring"""
        
        task_duration = self._estimate_task_duration(task_requirements)
        task_complexity = self._estimate_task_complexity(task_requirements)
        
        for agent in available_agents:
            # Calculate load balancing score
            current_load = agent.get("current_workload", 0)
            max_capacity = agent.get("max_workload", 1.0)  # Default to 40 hours
            current_load_ratio = current_load / max_capacity
            experience_multiplier = 1 + (agent.get("experience_level", 1) * 0.2)  # More experienced agents can handle more
            
            # Calculate balance score (prefer lower load ratios)
            balance_score = 1.0 - current_load_ratio
            
            # Calculate task suitability score
            task_suitability = self._calculate_task_suitability(agent, task_requirements)
            
            # Overall score combines capacity utilization, experience, and balance
            total_score = (task_suitability * 0.4 + balance_score * 0.3 + experience_multiplier * 0.3)
            
            best_agent = None
            best_score = -1
            
            if best_agent is None or total_score > best_score:
                best_agent = agent
                best_score = total_score
        
        if best_agent:
            return {
                "assigned_agent": best_agent,
                "assignment_method": "workload_balanced",
                "load_ratio": current_load_ratio,
                "balance_score": balance_score,
                "total_score": total_score,
                "task_suitability": task_suitability
            }
        else:
            return {
                "unassigned": "No suitable agent found",
                "assignment_method": "workload_balanced"
            }
    
    async def _balanced_assignment(self, task_requirements: Dict, available_agents: List[Dict]) -> Dict:
        """Simple round-robin assignment for basic use cases"""
        
        task_duration = self._estimate_task_duration(task_requirements)
        
        # Sort agents by current load (ascending for fair distribution)
        sorted_agents = sorted(available_agents, key=lambda x: x.get("current_workload", 0))
        
        if not sorted_agents:
            return {
                "unassigned": "No available agents"
            }
        
        # Select agent with lowest load
        best_agent = sorted_agents[0]
        
        return {
            "assigned_agent": best_agent,
            "assignment_method": "balanced",
            "load_balance_score": best_agent.get("current_workload", 0),
            "fairness_score": 0.9  # Perfect balance = 1.0
        }
    
    def _estimate_task_duration(self, task_requirements: Dict) -> float:
        """Estimate task duration based on complexity and type"""
        
        base_duration = task_requirements.get("estimated_duration", 30)  # Default 30 minutes
        
        # Adjust for complexity
        complexity = task_requirements.get("complexity", "medium")
        
        if complexity == "simple":
            return base_duration * 0.7  # 30% faster for simple tasks
        elif complexity == "medium":
            return base_duration  # Standard time
        elif complexity == "complex":
            return base_duration * 1.5  # 50% longer for complex tasks
        else:
            return base_duration * 1.0  # Default to standard time
    
    def _estimate_task_complexity(self, task_requirements: Dict) -> int:
        """Estimate task complexity score (1-5 scale)"""
        
        complexity = task_requirements.get("complexity", "medium")
        base_score = task_requirements.get("base_complexity_score", 2)  # Default to medium
        guest_count = task_requirements.get("guest_count", 1)
        resource_requirements = task_requirements.get("resource_requirements", [])
        
        if complexity == "simple":
            return 1
        elif guest_count <= 2:
            return 1
        elif guest_count <= 4:
            return 2
        elif guest_count <= 8:
            return 3
        else:
            return 4
        else:
            return 2
        
        # Additional complexity factors
        if "high_value" in resource_requirements or "legal_review" in task_requirements:
            return min(5, complexity + 1)
        elif "multiple_guests" in task_requirements:
            return min(5, complexity + 2)
        else:
            return complexity
    
    def _calculate_task_suitability(self, agent: Dict, task_requirements: Dict) -> float:
        """Calculate how suitable agent is for the task"""
        
        agent_experience = agent.get("experience_level", 1)
        agent_skills = set(agent.get("skills", []))
        
        # Check skill requirements
        required_skills = task_requirements.get("required_skills", [])
        skills_match = len(set(required_skills) & agent_skills)
        
        # Calculate experience match (40% weight)
        experience_score = agent_experience * 0.4
        
        # Calculate complexity match (20% weight)
        complexity = task_requirements.get("complexity", "medium")
        complexity_score = self._estimate_task_complexity(task_requirements) - 1
        
        # Calculate overall suitability
        total_score = (skills_match * 0.4) + (experience_score * 0.3) + (complexity_score * 0.3)
        
        return total_score
    
    def _calculate_performance_score(self, total_tasks: int, avg_duration: float, complexity_scores: List[float]) -> float:
        """Calculate performance score from completion data"""
        
        if not total_tasks:
            return 0.0
        
        avg_completion_rate = total_tasks / total_tasks  # Assume 95% completion rate
        avg_duration = avg_duration / 60  # Convert to hours
        
        # Performance score based on speed and quality
        speed_score = max(0.1, 2.0 - (avg_duration / 30))  # Faster is better, but not too fast
        quality_score = sum(complexity_scores) / len(complexity_scores) / len(complexity_scores) if complexity_scores else 0)  # Consistency is better
        
        # Calculate efficiency (tasks per hour vs target)
        efficiency = min(avg_completion_rate * 12, 6.0)  # 12 tasks/hour target
        hours_per_task = avg_duration / 60
        
        # Overall performance score (balanced weighting)
        performance_score = (speed_score * 0.3 + quality_score * 0.2 + efficiency * 0.5) / 3
        
        return performance_score
    
    def _calculate_utilization_rate(self, scheduled_hours: float, total_work_time: float) -> float:
        """Calculate agent utilization rate"""
        
        max_weekly_hours = scheduled_hours * 5  # 40 hours/week is standard
        
        if total_work_time == 0:
            return 0.0  # No work done = no utilization
        elif total_work_time <= max_weekly_hours:
            return total_work_time / max_weekly_hours  # Underutilized but not excessive
        elif total_work_time <= max_weekly_hours * 1.25:
            return total_work_time / max_weekly_hours  # Good utilization
        elif total_work_time <= max_weekly_hours * 1.5:
            return 1.25  # Good utilization
        else:
            return 1.0  # Overutilized (potential burnout risk)
    
    def _calculate_performance_ranking(self, team_workload: List[Dict]) -> List[Dict]:
        """Rank agents by performance score"""
        
        # Sort by performance score (highest first)
        ranked_agents = sorted(team_workload, key=lambda x: x["performance_score"], reverse=True)
        
        return ranked_agents