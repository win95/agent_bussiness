# app/assignment/multi_staff_assignment_engine.py
"""
Advanced Multi-Staff Assignment Engine for complex hotel operations.
Handles team composition, role-based assignment, and optimization algorithms.
"""

import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass
from enum import Enum
import asyncio
import math

from core.neo4j_db import neo4j_manager
from core.neo4j_schemas_complex import (
    StaffRole, TaskLevel, DependencyType
)

logger = logging.getLogger(__name__)

class AssignmentStrategy(str, Enum):
    WORKLOAD_BALANCED = "workload_balanced"
    SKILL_OPTIMIZED = "skill_optimized"
    COST_MINIMIZED = "cost_minimized"
    SPEED_PRIORITY = "speed_priority"
    QUALITY_FOCUSED = "quality_focused"

@dataclass
class TeamComposition:
    """Optimal team composition for complex tasks"""
    task_id: str
    total_estimated_duration: int
    team_size: int
    role_allocation: Dict[str, int]  # role: count
    total_estimated_cost: float
    confidence_score: float
    assignment_method: AssignmentStrategy

@dataclass
class StaffSkillMatrix:
    """Staff skill compatibility matrix for team assignment"""
    employee_id: str
    skills: List[str]
    proficiency_levels: Dict[str, float]  # skill: proficiency
    role_suitability_scores: Dict[str, float]  # role: suitability
    availability_schedule: Dict[str, List[str]]  # day: available_times
    historical_performance: Dict[str, float]  # task_type: avg_quality_score

@dataclass
class AssignmentConstraints:
    """Constraints for multi-staff assignment"""
    max_team_size: int = 10
    min_team_size: int = 1
    required_role_balance: float = 0.3  # Minimum ratio for role distribution
    max_cost_variance: float = 0.2  # Maximum cost difference between team members
    min_skill_coverage: float = 0.8  # Minimum percentage of required skills covered
    max_workload_variance: float = 0.15  # Maximum workload difference between team members

@dataclass
class TeamAssignmentResult:
    """Result of multi-staff team assignment"""
    task_id: str
    team_assignments: List[Dict[str, Any]]
    team_confidence_score: float
    total_estimated_cost: float
    estimated_completion_time: datetime
    role_fulfillment: Dict[str, float]  # role: fulfillment_percentage
    skill_coverage: Dict[str, float]  # skill: coverage_percentage
    optimization_metrics: Dict[str, Any]
    assignment_strategy: AssignmentStrategy
    alternative_teams: List[TeamComposition]

class MultiStaffAssignmentEngine:
    """Advanced engine for assigning optimal teams to complex tasks"""
    
    def __init__(self, constraints: AssignmentConstraints = None):
        self.neo4j_manager = neo4j_manager
        self.constraints = constraints or AssignmentConstraints()
        self.staff_skill_cache = {}  # Cache for staff skill matrices
        
    async def assign_team_to_task(
        self, 
        task_request: Dict[str, Any],
        subtasks: List[Dict[str, Any]] = None,
        preferred_strategy: AssignmentStrategy = AssignmentStrategy.WORKLOAD_BALANCED,
        team_size_limits: Optional[Dict[str, Tuple[int, int]]] = None
    ) -> TeamAssignmentResult:
        """
        Assign optimal team to complex task with multiple considerations
        """
        
        try:
            # 1. Analyze task requirements and complexity
            task_analysis = await self._analyze_task_requirements(task_request, subtasks)
            
            # 2. Build candidate pool with skill matrices
            candidates = await self._build_candidate_pool(task_analysis)
            
            # 3. Generate team compositions based on strategy
            team_compositions = await self._generate_team_compositions(
                task_analysis, candidates, preferred_strategy, team_size_limits
            )
            
            # 4. Score and rank team compositions
            scored_teams = await self._score_team_compositions(
                task_analysis, team_compositions
            )
            
            # 5. Select optimal team
            optimal_team = await self._select_optimal_team(scored_teams, task_analysis)
            
            # 6. Create detailed assignments
            assignments = await self._create_team_assignments(
                task_request, subtasks, optimal_team, task_analysis
            )
            
            # 7. Generate optimization metrics
            metrics = await self._calculate_optimization_metrics(
                optimal_team, assignments, task_analysis
            )
            
            # 8. Store assignment results in Neo4j
            await self._store_team_assignment_results(task_request, optimal_team, assignments)
            
            return TeamAssignmentResult(
                task_id=task_request.get("task_id"),
                team_assignments=assignments,
                team_confidence_score=optimal_team.confidence_score,
                total_estimated_cost=optimal_team.total_estimated_cost,
                estimated_completion_time=optimal_team.estimated_completion_time,
                role_fulfillment=optimal_team.role_fulfillment,
                skill_coverage=optimal_team.skill_coverage,
                optimization_metrics=metrics,
                assignment_strategy=optimal_team.assignment_method,
                alternative_teams=scored_teams[:3]  # Top 3 alternatives
            )
            
        except Exception as e:
            logger.error(f"Team assignment failed: {e}")
            raise
    
    async def optimize_team_composition(
        self,
        task_request: Dict[str, Any],
        current_team: List[Dict[str, Any]],
        performance_feedback: Dict[str, float] = None
    ) -> TeamComposition:
        """
        Optimize existing team composition based on performance feedback
        """
        
        try:
            # Analyze current team performance
            performance_analysis = await self._analyze_team_performance(current_team, performance_feedback)
            
            # Identify optimization opportunities
            optimization_opportunities = await self._identify_optimization_opportunities(
                task_request, current_team, performance_analysis
            )
            
            # Generate optimized team composition
            optimized_composition = await self._generate_optimized_composition(
                task_request, optimization_opportunities
            )
            
            return optimized_composition
            
        except Exception as e:
            logger.error(f"Team optimization failed: {e}")
            raise
    
    # Private methods
    
    async def _analyze_task_requirements(
        self, 
        task_request: Dict[str, Any],
        subtasks: List[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Analyze comprehensive task requirements for team assignment"""
        
        subtasks = subtasks or []
        
        return {
            "task_id": task_request.get("task_id"),
            "task_type": task_request.get("task_type"),
            "total_complexity_score": self._calculate_overall_complexity(task_request, subtasks),
            "estimated_total_duration": sum(st.get("estimated_duration", 0) for st in subtasks) + task_request.get("estimated_duration", 0),
            "required_skill_combinations": self._determine_required_skill_combinations(task_request, subtasks),
            "required_roles": self._determine_required_roles(task_request, subtasks),
            "location_requirements": task_request.get("location", ""),
            "time_constraints": task_request.get("time_constraints", {}),
            "priority_level": task_request.get("priority", "medium"),
            "concurrent_requirements": task_request.get("concurrent_requirements", False)
        }
    
    async def _build_candidate_pool(
        self, 
        task_analysis: Dict[str, Any]
    ) -> List[StaffSkillMatrix]:
        """Build comprehensive candidate pool with skill matrices"""
        
        try:
            # Get staff candidates with detailed skill information
            candidates = await self._get_staff_candidates_with_skills(task_analysis)
            
            # Build skill matrices for each candidate
            skill_matrices = []
            for candidate in candidates:
                skill_matrix = await self._build_skill_matrix(candidate, task_analysis)
                skill_matrices.append(skill_matrix)
            
            logger.info(f"Built candidate pool: {len(skill_matrices)} candidates with comprehensive skill data")
            return skill_matrices
            
        except Exception as e:
            logger.error(f"Failed to build candidate pool: {e}")
            return []
    
    async def _generate_team_compositions(
        self,
        task_analysis: Dict[str, Any],
        candidates: List[StaffSkillMatrix],
        strategy: AssignmentStrategy,
        team_size_limits: Optional[Dict[str, Tuple[int, int]]] = None
    ) -> List[TeamComposition]:
        """Generate multiple team composition options"""
        
        compositions = []
        estimated_duration = task_analysis["estimated_total_duration"]
        
        # Generate compositions based on strategy
        if strategy == AssignmentStrategy.WORKLOAD_BALANCED:
            compositions.extend(await self._generate_workload_balanced_teams(task_analysis, candidates, team_size_limits))
        elif strategy == AssignmentStrategy.SKILL_OPTIMIZED:
            compositions.extend(await self._generate_skill_optimized_teams(task_analysis, candidates, team_size_limits))
        elif strategy == AssignmentStrategy.COST_MINIMIZED:
            compositions.extend(await self._generate_cost_optimized_teams(task_analysis, candidates, team_size_limits))
        elif strategy == AssignmentStrategy.SPEED_PRIORITY:
            compositions.extend(await self._generate_speed_priority_teams(task_analysis, candidates, team_size_limits))
        elif strategy == AssignmentStrategy.QUALITY_FOCUSED:
            compositions.extend(await self._generate_quality_focused_teams(task_analysis, candidates, team_size_limits))
        
        return compositions
    
    async def _score_team_compositions(
        self,
        task_analysis: Dict[str, Any],
        team_compositions: List[TeamComposition]
    ) -> List[TeamComposition]:
        """Score team compositions against multiple criteria"""
        
        scored_compositions = []
        
        for composition in team_compositions:
            # Multiple scoring factors
            skill_coverage_score = await self._calculate_skill_coverage_score(composition, task_analysis)
            workload_balance_score = await self._calculate_workload_balance_score(composition)
            cost_efficiency_score = await self._calculate_cost_efficiency_score(composition, task_analysis)
            role_fulfillment_score = await self._calculate_role_fulfillment_score(composition, task_analysis)
            time_efficiency_score = await self._calculate_time_efficiency_score(composition, task_analysis)
            
            # Combine scores with strategy-specific weights
            strategy_weights = self._get_strategy_weights()
            
            total_score = (
                skill_coverage_score * strategy_weights["skill_coverage"] +
                workload_balance_score * strategy_weights["workload_balance"] +
                cost_efficiency_score * strategy_weights["cost_efficiency"] +
                role_fulfillment_score * strategy_weights["role_fulfillment"] +
                time_efficiency_score * strategy_weights["time_efficiency"]
            )
            
            # Calculate confidence based on score distribution
            confidence_score = self._calculate_confidence_score([total_score])
            
            # Create enriched composition
            enriched_composition = TeamComposition(
                task_id=task_analysis["task_id"],
                total_estimated_duration=composition.total_estimated_duration,
                team_size=composition.team_size,
                role_allocation=composition.role_allocation,
                total_estimated_cost=composition.total_estimated_cost,
                confidence_score=confidence_score,
                assignment_method=composition.assignment_method
            )
            
            scored_compositions.append(enriched_composition)
        
        # Sort by total score
        scored_compositions.sort(key=lambda x: x.confidence_score, reverse=True)
        
        return scored_compositions
    
    async def _create_team_assignments(
        self,
        task_request: Dict[str, Any],
        subtasks: List[Dict[str, Any]],
        optimal_team: TeamComposition,
        task_analysis: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Create detailed team assignments with role-specific responsibilities"""
        
        assignments = []
        
        # Distribute subtasks among team members based on roles
        if subtasks:
            assignments = await self._assign_subtasks_to_team(optimal_team, subtasks, task_request)
        else:
            # Single task assignment to team
            assignments = await self._assign_single_task_to_team(optimal_team, task_request, task_analysis)
        
        return assignments
    
    async def _get_staff_candidates_with_skills(
        self,
        task_analysis: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Get staff candidates with comprehensive skill and performance data"""
        
        try:
            async with self.neo4j_manager.get_session() as session:
                # Complex query for staff with skills, performance, and availability
                result = await session.run("""
                    MATCH (s:StaffEmployee {
                        availability_status: $available_status,
                        department: $department
                    })
                    OPTIONAL MATCH (p:PerformanceProfile)-[:RECORDED_FOR]->(s:StaffEmployee)
                    WHERE date(p.recorded_date) >= date() - duration('P30D')
                    OPTIONAL MATCH (h:Skill)<-[:HAS_SKILL]-(s:StaffEmployee)
                    RETURN s.employee_id as employee_id,
                           s.name as name,
                           s.current_workload as current_workload,
                           s.efficiency_score as efficiency_score,
                           s.performance_rating as performance_rating,
                           s.available_skills as available_skills,
                           s.hourly_rate as hourly_rate,
                           p.avg_quality_score as avg_quality_score,
                           collect(skill.name) as skills
                ORDER BY s.efficiency_score DESC, s.current_workload ASC
                    LIMIT $limit
                """, 
                    available_status="available",
                    department=task_analysis.get("department"),
                    limit=50
                )
                
                candidates = []
                async for record in result:
                    candidate = {
                        "employee_id": record["employee_id"],
                        "name": record["name"],
                        "current_workload": record["current_workload"],
                        "efficiency_score": record["efficiency_score"],
                        "performance_rating": record["performance_rating"],
                        "skills": record["skills"],
                        "hourly_rate": record.get("hourly_rate", 20.0),  # Default rate
                        "avg_quality_score": record.get("avg_quality_score", 4.0),
                        "availability_schedule": await self._get_availability_schedule(record["employee_id"])
                    }
                    candidates.append(candidate)
                
                logger.info(f"Retrieved {len(candidates)} staff candidates with comprehensive skill data")
                return candidates
                
        except Exception as e:
            logger.error(f"Failed to get staff candidates: {e}")
            return []
    
    # Private helper methods for scoring and optimization
    
    def _calculate_overall_complexity(self, task_request: Dict[str, Any], subtasks: List[Dict[str, Any]]) -> float:
        """Calculate overall task complexity score"""
        
        base_complexity = 0.5  # Base complexity
        
        # Add complexity for subtasks
        if subtasks:
            subtask_complexity = len(subtasks) * 0.1
            base_complexity += subtask_complexity
        
        # Add task-specific complexity factors
        task_type = task_request.get("task_type", "")
        complexity_multipliers = {
            "room_preparation_suite": 1.2,
            "maintenance_repair": 1.0,
            "vip_guest_service": 0.8,
            "event_setup": 1.1,
            "security_patrol": 0.6
        }
        
        task_multiplier = complexity_multipliers.get(task_type, 1.0)
        
        return min(1.0, base_complexity * task_multiplier)
    
    def _determine_required_skill_combinations(self, task_request: Dict[str, Any], subtasks: List[Dict[str, Any]]) -> List[List[str]]:
        """Determine required skill combinations for task execution"""
        
        base_skills = task_request.get("required_skills", [])
        subtask_skills = []
        
        # Collect skills from all subtasks
        for subtask in subtasks:
            subtask_skills.extend(subtask.get("required_skills", []))
        
        # Generate optimal combinations
        all_skills = list(set(base_skills + subtask_skills))
        
        # Create combinations based on team size constraints
        min_team = max(2, int(len(all_skills) * 0.3))
        max_team = min(self.constraints.max_team_size, len(all_skills))
        
        combinations = []
        
        # Simple greedy algorithm for skill combinations
        from itertools import combinations
        for team_size in range(min_team, min(max_team, len(all_skills)) + 1):
            for skill_combo in combinations(all_skills, team_size):
                combinations.append(list(skill_combo))
        
        return combinations[:10]  # Limit to top 10 combinations
    
    def _determine_required_roles(self, task_request: Dict[str, Any], subtasks: List[Dict[str, Any]]) -> List[str]:
        """Determine required roles for task execution"""
        
        base_roles = task_request.get("required_roles", [])
        
        # Add roles from subtasks
        subtask_roles = []
        for subtask in subtasks:
            subtask_roles.extend(subtask.get("required_roles", []))
        
        return list(set(base_roles + subtask_roles))
    
    def _get_strategy_weights(self) -> Dict[str, float]:
        """Get scoring weights based on assignment strategy"""
        
        weights_map = {
            AssignmentStrategy.WORKLOAD_BALANCED: {
                "skill_coverage": 0.25,
                "workload_balance": 0.30,
                "cost_efficiency": 0.20,
                "role_fulfillment": 0.15,
                "time_efficiency": 0.10
            },
            AssignmentStrategy.SKILL_OPTIMIZED: {
                "skill_coverage": 0.35,
                "workload_balance": 0.20,
                "cost_efficiency": 0.20,
                "role_fulfillment": 0.15,
                "time_efficiency": 0.10
            },
            AssignmentStrategy.COST_MINIMIZED: {
                "skill_coverage": 0.20,
                "workload_balance": 0.25,
                "cost_efficiency": 0.35,
                "role_fulfillment": 0.15,
                "time_efficiency": 0.05
            },
            AssignmentStrategy.SPEED_PRIORITY: {
                "skill_coverage": 0.15,
                "workload_balance": 0.25,
                "cost_efficiency": 0.15,
                "role_fulfillment": 0.20,
                "time_efficiency": 0.25
            },
            AssignmentStrategy.QUALITY_FOCUSED: {
                "skill_coverage": 0.25,
                "workload_balance": 0.25,
                "cost_efficiency": 0.20,
                "role_fulfillment": 0.25,
                "time_efficiency": 0.05
            }
        }
        
        return weights_map.get(AssignmentStrategy.WORKLOAD_BALANCED, weights_map[AssignmentStrategy.WORKLOAD_BALANCED])

# Create global multi-staff assignment engine instance
multi_staff_assignment_engine = MultiStaffAssignmentEngine()