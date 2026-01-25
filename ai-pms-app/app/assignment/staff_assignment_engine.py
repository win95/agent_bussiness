# app/assignment/staff_assignment_engine.py
"""
Staff Assignment Engine - Multi-factor scoring algorithm for intelligent task assignment.
Considers skills, workload, performance, schedule availability, and location proximity.
"""

import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
import math

from core.neo4j_db import neo4j_manager
from core.neo4j_schemas_staff import (
    StaffAvailabilityStatus, StaffDepartment, StaffTaskStatus
)

logger = logging.getLogger(__name__)

class AssignmentCriteria:
    """Criteria configuration for staff assignment scoring"""
    
    def __init__(
        self,
        skills_weight: float = 0.30,
        workload_weight: float = 0.25,
        performance_weight: float = 0.20,
        schedule_weight: float = 0.15,
        location_weight: float = 0.10,
        max_workload: int = 10
    ):
        self.skills_weight = skills_weight
        self.workload_weight = workload_weight
        self.performance_weight = performance_weight
        self.schedule_weight = schedule_weight
        self.location_weight = location_weight
        self.max_workload = max_workload
        
        # Normalize weights
        total = skills_weight + workload_weight + performance_weight + schedule_weight + location_weight
        if total > 0:
            self.skills_weight /= total
            self.workload_weight /= total
            self.performance_weight /= total
            self.schedule_weight /= total
            self.location_weight /= total

class StaffAssignmentEngine:
    """Intelligent staff assignment engine with multi-factor scoring"""
    
    def __init__(self, criteria: AssignmentCriteria = None):
        self.criteria = criteria or AssignmentCriteria()
        self.neo4j_manager = neo4j_manager
    
    async def find_optimal_staff(
        self, 
        task_request: Dict[str, Any],
        exclude_busy: bool = True,
        limit: int = 5
    ) -> Dict[str, Any]:
        """
        Find optimal staff member for task using multi-factor scoring
        """
        try:
            # 1. Get qualified candidates
            candidates = await self._find_qualified_candidates(
                task_request, exclude_busy, limit * 2  # Get more candidates for scoring
            )
            
            if not candidates:
                raise ValueError("No qualified staff candidates found")
            
            # 2. Score candidates based on multiple factors
            scored_candidates = await self._score_candidates(candidates, task_request)
            
            # 3. Sort by total score and return top candidate
            scored_candidates.sort(key=lambda x: x['total_score'], reverse=True)
            
            optimal_candidate = scored_candidates[0]
            
            logger.info(f"Optimal staff found: {optimal_candidate['employee_id']} "
                       f"with score {optimal_candidate['total_score']:.3f}")
            
            return optimal_candidate
            
        except Exception as e:
            logger.error(f"Failed to find optimal staff: {e}")
            raise
    
    async def get_assignment_recommendations(
        self, 
        task_request: Dict[str, Any],
        num_recommendations: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Get multiple staff assignment recommendations with scoring breakdown
        """
        try:
            candidates = await self._find_qualified_candidates(
                task_request, exclude_busy=True, limit=20
            )
            
            if not candidates:
                return []
            
            scored_candidates = await self._score_candidates(candidates, task_request)
            scored_candidates.sort(key=lambda x: x['total_score'], reverse=True)
            
            # Add scoring explanations for top recommendations
            for i, candidate in enumerate(scored_candidates[:num_recommendations]):
                candidate['recommendation_rank'] = i + 1
                candidate['explanation'] = await self._generate_scoring_explanation(
                    candidate, task_request
                )
            
            return scored_candidates[:num_recommendations]
            
        except Exception as e:
            logger.error(f"Failed to get assignment recommendations: {e}")
            return []
    
    async def analyze_assignment_impact(
        self, 
        employee_id: str, 
        task_request: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Analyze the impact of assigning a task to a specific staff member
        """
        try:
            staff_info = await self._get_staff_details(employee_id)
            if not staff_info:
                return {"error": "Staff member not found"}
            
            current_workload = staff_info.get("current_workload", 0)
            task_duration = task_request.get("estimated_duration", 30) / 60  # Convert to hours
            
            # Calculate impacts
            impact_analysis = {
                "employee_id": employee_id,
                "current_workload": current_workload,
                "new_workload": current_workload + 1,
                "workload_increase_percentage": (1 / max(current_workload, 1)) * 100,
                "estimated_completion_time": self._calculate_task_completion_time(
                    staff_info, task_duration
                ),
                "skill_match_score": self._calculate_skills_match(
                    staff_info.get("skills", []), 
                    task_request.get("required_skills", [])
                ),
                "location_proximity": self._calculate_location_proximity(
                    staff_info.get("current_location", ""),
                    task_request.get("location", "")
                ),
                "schedule_conflicts": await self._check_schedule_conflicts(
                    employee_id, task_duration
                )
            }
            
            return impact_analysis
            
        except Exception as e:
            logger.error(f"Failed to analyze assignment impact: {e}")
            return {"error": str(e)}
    
    # Private methods for scoring algorithm
    
    async def _find_qualified_candidates(
        self, 
        task_request: Dict[str, Any],
        exclude_busy: bool = True,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Find staff members who meet basic qualification criteria
        """
        try:
            async with self.neo4j_manager.get_session() as session:
                query = """
                    MATCH (s:StaffEmployee)
                """
                params = {}
                
                # Department filter
                if task_request.get("department"):
                    query += """
                        MATCH (s)-[:MEMBER_OF_DEPARTMENT]->(d:Department {name: $department})
                    """
                    params["department"] = task_request["department"]
                
                # Availability filter
                if exclude_busy:
                    query += """
                        WHERE s.availability_status = $available_status
                    """
                    params["available_status"] = StaffAvailabilityStatus.AVAILABLE.value
                else:
                    query += """
                        WHERE s.availability_status IN $available_statuses
                    """
                    params["available_statuses"] = [
                        StaffAvailabilityStatus.AVAILABLE.value,
                        StaffAvailabilityStatus.BUSY.value
                    ]
                
                # Workload filter
                query += """
                    AND coalesce(s.current_workload, 0) < $max_workload
                """
                params["max_workload"] = self.criteria.max_workload
                
                # Skills filter
                required_skills = task_request.get("required_skills", [])
                if required_skills:
                    query += """
                        AND size([(s)-[:HAS_SKILL]->(skill) WHERE skill.name IN $required_skills]) >= size($required_skills)
                    """
                    params["required_skills"] = required_skills
                
                query += """
                    RETURN s.employee_id as employee_id,
                           s.name as name,
                           s.department as department,
                           s.efficiency_score as efficiency_score,
                           s.current_workload as workload,
                           s.performance_rating as performance_rating,
                           s.skills as skills,
                           s.languages as languages,
                           s.availability_status as status,
                           s.current_location as location
                    ORDER BY s.efficiency_score DESC
                    LIMIT $limit
                """
                params["limit"] = limit
                
                result = await session.run(query, **params)
                candidates = [dict(record) async for record in result]
                
                logger.debug(f"Found {len(candidates)} qualified candidates")
                return candidates
                
        except Exception as e:
            logger.error(f"Failed to find qualified candidates: {e}")
            return []
    
    async def _score_candidates(
        self, 
        candidates: List[Dict[str, Any]], 
        task_request: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Score each candidate based on multiple factors
        """
        required_skills = task_request.get("required_skills", [])
        task_location = task_request.get("location", "")
        task_duration = task_request.get("estimated_duration", 30)
        department = task_request.get("department")
        
        scored_candidates = []
        
        for candidate in candidates:
            # Skills Match Score (30%)
            skills_score = self._calculate_skills_match(
                candidate.get("skills", []), required_skills
            )
            
            # Workload Balance Score (25%)
            workload_score = self._calculate_workload_score(
                candidate.get("workload", 0), self.criteria.max_workload
            )
            
            # Performance/Efficiency Score (20%)
            performance_score = self._calculate_performance_score(
                candidate.get("efficiency_score", 0), 
                candidate.get("performance_rating", "average")
            )
            
            # Schedule Availability Score (15%)
            schedule_score = await self._calculate_schedule_score(
                candidate["employee_id"], task_duration
            )
            
            # Location Proximity Score (10%)
            location_score = self._calculate_location_score(
                candidate.get("location", ""), task_location
            )
            
            # Calculate total weighted score
            total_score = (
                skills_score * self.criteria.skills_weight +
                workload_score * self.criteria.workload_weight +
                performance_score * self.criteria.performance_weight +
                schedule_score * self.criteria.schedule_weight +
                location_score * self.criteria.location_weight
            )
            
            # Add score components to candidate for transparency
            candidate["skills_score"] = skills_score
            candidate["workload_score"] = workload_score
            candidate["performance_score"] = performance_score
            candidate["schedule_score"] = schedule_score
            candidate["location_score"] = location_score
            candidate["total_score"] = total_score
            
            scored_candidates.append(candidate)
        
        return scored_candidates
    
    def _calculate_skills_match(self, staff_skills: List[str], required_skills: List[str]) -> float:
        """Calculate skills matching score (0.0 to 1.0)"""
        if not required_skills:
            return 1.0  # No skills required, perfect match
        
        if not staff_skills:
            return 0.0  # Staff has no skills, no match
        
        matched_skills = len(set(staff_skills) & set(required_skills))
        total_required = len(required_skills)
        
        return matched_skills / total_required
    
    def _calculate_workload_score(self, current_workload: int, max_workload: int) -> float:
        """Calculate workload balance score (0.0 to 1.0)"""
        if current_workload >= max_workload:
            return 0.0  # At maximum capacity
        
        # Inverse relationship - lower workload = higher score
        score = 1.0 - (current_workload / max_workload)
        return max(0.0, min(1.0, score))
    
    def _calculate_performance_score(self, efficiency_score: float, performance_rating: str) -> float:
        """Calculate performance score based on efficiency and rating"""
        # Normalize efficiency score (0-100 to 0-1)
        efficiency_normalized = min(1.0, efficiency_score / 100.0)
        
        # Performance rating multiplier
        rating_multipliers = {
            "excellent": 1.0,
            "good": 0.85,
            "average": 0.7,
            "poor": 0.5
        }
        
        rating_multiplier = rating_multipliers.get(performance_rating.lower(), 0.7)
        
        return efficiency_normalized * rating_multiplier
    
    async def _calculate_schedule_score(self, employee_id: str, task_duration: float) -> float:
        """Calculate schedule availability score (0.0 to 1.0)"""
        try:
            # For now, return a default score - will be enhanced with schedule awareness
            # This could check if staff is on shift, has enough time remaining, etc.
            return 0.8  # Default good availability
            
        except Exception as e:
            logger.error(f"Failed to calculate schedule score: {e}")
            return 0.5  # Neutral score on error
    
    def _calculate_location_score(self, staff_location: str, task_location: str) -> float:
        """Calculate location proximity score (0.0 to 1.0)"""
        if not task_location or not staff_location:
            return 0.5  # Neutral score if location info missing
        
        # Simple string matching for now - could be enhanced with distance calculation
        if staff_location.lower() == task_location.lower():
            return 1.0  # Perfect location match
        
        # Check if locations are in same general area
        staff_area = staff_location.lower().split()[0]  # Get first word/area
        task_area = task_location.lower().split()[0]
        
        if staff_area == task_area:
            return 0.8  # Same general area
        
        return 0.3  # Different locations
    
    async def _calculate_task_completion_time(self, staff_info: Dict[str, Any], task_duration: float) -> float:
        """Calculate estimated task completion time based on staff efficiency"""
        base_duration = task_duration  # in hours
        efficiency_multiplier = staff_info.get("efficiency_score", 80) / 100.0
        
        # More efficient staff complete tasks faster
        estimated_time = base_duration / efficiency_multiplier
        
        return estimated_time
    
    async def _check_schedule_conflicts(self, employee_id: str, task_duration: float) -> List[Dict[str, Any]]:
        """Check for schedule conflicts with this task assignment"""
        # This will be enhanced when we implement schedule awareness
        return []
    
    async def _get_staff_details(self, employee_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed staff information"""
        try:
            async with self.neo4j_manager.get_session() as session:
                result = await session.run("""
                    MATCH (s:StaffEmployee {employee_id: $employee_id})
                    RETURN s.*
                """, employee_id=employee_id)
                
                record = await result.single()
                return dict(record) if record else None
                
        except Exception as e:
            logger.error(f"Failed to get staff details: {e}")
            return None
    
    async def _generate_scoring_explanation(
        self, 
        candidate: Dict[str, Any], 
        task_request: Dict[str, Any]
    ) -> str:
        """Generate human-readable explanation for the scoring"""
        explanations = []
        
        if candidate.get("skills_score", 0) > 0.8:
            explanations.append(f"Strong skills match ({candidate['skills_score']:.1%})")
        
        if candidate.get("workload_score", 0) > 0.7:
            explanations.append(f"Good availability ({candidate['workload_score']:.1%})")
        
        if candidate.get("performance_score", 0) > 0.8:
            explanations.append(f"High efficiency ({candidate['efficiency_score']:.0f})")
        
        if candidate.get("schedule_score", 0) > 0.7:
            explanations.append("Fits well with current schedule")
        
        if not explanations:
            explanations.append("Recommended by algorithm")
        
        return " | ".join(explanations)

# Create global assignment engine instance
staff_assignment_engine = StaffAssignmentEngine()